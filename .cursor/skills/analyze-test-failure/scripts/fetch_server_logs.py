#!/usr/bin/env python3
"""Fetch server logs over SSH for one failed case time window.

Usage (from repo root)::

    python .cursor/skills/analyze-test-failure/scripts/fetch_server_logs.py --project AITF --run-id latest --case "testCases/AITF/api/test_user.py::test_user_add[case0]"
"""

from __future__ import annotations

import argparse
import json
import posixpath
import sys
from datetime import datetime, timedelta
from pathlib import Path

from _bootstrap import resolve_run_id, run_dir_for

from service.config.diagnosis import get_diagnosis_config, ssh_config_gaps
from service.execution.run_recorder import safe_nodeid

MAX_BYTES = 200_000
MAX_FILES = 20


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch remote logs for a failed case.")
    parser.add_argument("--project", required=True)
    parser.add_argument("--run-id", default="latest")
    parser.add_argument("--case", default="", help="pytest nodeid; empty means whole run window")
    parser.add_argument("--keyword", default="", help="Optional extra filter keyword")
    return parser.parse_args()


def _parse_time(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _case_window(run_dir: Path, nodeid: str, window_seconds: int) -> tuple[datetime | None, datetime | None]:
    manifest = {}
    manifest_path = run_dir / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    start = _parse_time(str(manifest.get("started_at") or ""))
    end = _parse_time(str(manifest.get("ended_at") or ""))
    if nodeid:
        failures = []
        failures_path = run_dir / "failures.json"
        if failures_path.exists():
            failures = json.loads(failures_path.read_text(encoding="utf-8"))
        for item in failures if isinstance(failures, list) else []:
            if str(item.get("nodeid") or "") != nodeid:
                continue
            start = _parse_time(str(item.get("started_at") or "")) or start
            end = _parse_time(str(item.get("ended_at") or "")) or end
            break
    pad = timedelta(seconds=max(0, int(window_seconds)))
    if start:
        start = start - pad
    if end:
        end = end + pad
    return start, end


def _normalize_remote(path: str) -> str:
    text = (path or "").strip().replace("\\", "/")
    if not text.startswith("/"):
        raise SystemExit(f"Log directory must be an absolute remote path: {path}")
    normalized = posixpath.normpath(text)
    if ".." in Path(normalized).parts or normalized.startswith(".."):
        raise SystemExit(f"Refusing log path with parent traversal: {path}")
    return normalized.rstrip("/") or "/"


def _under_allowed(candidate: str, allowed: list[str]) -> bool:
    target = posixpath.normpath(candidate)
    for root in allowed:
        base = posixpath.normpath(root)
        if target == base or target.startswith(base.rstrip("/") + "/"):
            return True
    return False


def _connect(diagnosis: dict):
    import paramiko

    ssh_cfg = diagnosis.get("ssh") or {}
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kwargs = {
        "hostname": str(ssh_cfg.get("host")),
        "port": int(ssh_cfg.get("port") or 22),
        "username": str(ssh_cfg.get("user")),
        "timeout": 15,
        "allow_agent": True,
        "look_for_keys": True,
    }
    auth = str(ssh_cfg.get("auth") or "key").strip().lower()
    if auth == "password":
        kwargs["password"] = str(ssh_cfg.get("password") or "")
        kwargs["look_for_keys"] = False
        kwargs["allow_agent"] = False
    else:
        key_path = Path(str(ssh_cfg.get("key_path") or "")).expanduser()
        kwargs["key_filename"] = str(key_path)
        if ssh_cfg.get("passphrase"):
            kwargs["passphrase"] = str(ssh_cfg.get("passphrase"))
    client.connect(**kwargs)
    return client


def _list_files(sftp, directory: str, allowed: list[str]) -> list[str]:
    found: list[str] = []
    try:
        entries = sftp.listdir_attr(directory)
    except OSError:
        return found
    for entry in entries:
        remote = posixpath.join(directory, entry.filename)
        if not _under_allowed(remote, allowed):
            continue
        mode = entry.st_mode or 0
        if mode & 0o170000 == 0o040000:
            if entry.filename in {".", ".."}:
                continue
            found.extend(_list_files(sftp, remote, allowed))
        else:
            found.append(remote)
        if len(found) >= MAX_FILES:
            break
    return found[:MAX_FILES]


def _line_in_window(line: str, start: datetime | None, end: datetime | None) -> bool:
    if start is None and end is None:
        return True
    # Keep lines without a recognizable timestamp; time filtering is best-effort.
    stamps = []
    for fmt, size in (("%Y-%m-%d %H:%M:%S", 19), ("%Y-%m-%dT%H:%M:%S", 19)):
        snippet = line[:size]
        try:
            stamps.append(datetime.strptime(snippet, fmt))
        except ValueError:
            continue
    if not stamps:
        return True
    stamp = stamps[0]
    if start and stamp < start.replace(tzinfo=None):
        return False
    if end and stamp > end.replace(tzinfo=None):
        return False
    return True


def main() -> int:
    args = parse_args()
    diagnosis = get_diagnosis_config(args.project)
    gaps = ssh_config_gaps(diagnosis)
    if gaps:
        print("SSH diagnosis config is incomplete; not connecting:", file=sys.stderr)
        for item in gaps:
            print(f"  - {item}", file=sys.stderr)
        return 2

    run_id = resolve_run_id(args.run_id)
    run_dir = run_dir_for(run_id)
    logs_cfg = diagnosis.get("logs") or {}
    allowed = [_normalize_remote(str(item)) for item in (logs_cfg.get("dirs") or [])]
    window = int(logs_cfg.get("window_seconds") or 30)
    start, end = _case_window(run_dir, (args.case or "").strip(), window)
    keyword = (args.keyword or "").strip().lower()

    client = _connect(diagnosis)
    excerpts: list[str] = []
    total = 0
    try:
        sftp = client.open_sftp()
        try:
            files: list[str] = []
            for directory in allowed:
                files.extend(_list_files(sftp, directory, allowed))
                if len(files) >= MAX_FILES:
                    break
            for remote in files[:MAX_FILES]:
                if not _under_allowed(remote, allowed):
                    continue
                try:
                    with sftp.open(remote, "r") as handle:
                        raw = handle.read(MAX_BYTES)
                except OSError as exc:
                    excerpts.append(f"# skip {remote}: {exc}")
                    continue
                if isinstance(raw, bytes):
                    text = raw.decode("utf-8", errors="replace")
                else:
                    text = str(raw)
                kept = []
                for line in text.splitlines():
                    if not _line_in_window(line, start, end):
                        continue
                    if keyword and keyword not in line.lower():
                        # Keep error-looking lines even when a keyword filter is set.
                        lowered = line.lower()
                        if not any(token in lowered for token in ("error", "exception", "traceback", "fail")):
                            continue
                    kept.append(line)
                if not kept:
                    continue
                block = f"## {remote}\n" + "\n".join(kept[-400:])
                excerpts.append(block)
                total += len(block)
                if total >= MAX_BYTES:
                    excerpts.append("# truncated: evidence size limit reached")
                    break
        finally:
            sftp.close()
    finally:
        client.close()

    evidence_dir = run_dir / "evidence" / (safe_nodeid(args.case) if args.case else "run")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    out = evidence_dir / "server_logs.txt"
    header = [
        f"run_id={run_id}",
        f"project={args.project}",
        f"case={args.case}",
        f"window_start={start.isoformat() if start else ''}",
        f"window_end={end.isoformat() if end else ''}",
        "",
    ]
    out.write_text("\n".join(header) + "\n".join(excerpts) + "\n", encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
