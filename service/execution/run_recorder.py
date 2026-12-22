from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import uuid
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any

from service.utils.path_util import PROJECT_ROOT, ensure_dir

RUNS_DIR = PROJECT_ROOT / "reports" / "runs"
ACTIVE_RUN_FILE = RUNS_DIR / ".active_run_id"
LATEST_RUN_FILE = RUNS_DIR / "latest.txt"
KEEP_RUNS = 20
_RUN_ID_RE = re.compile(r"^\d{8}T\d{6}_[0-9a-f]{8}$")

_run_id_var: ContextVar[str] = ContextVar("pytestframework_run_id", default="-")
_nodeid_var: ContextVar[str] = ContextVar("pytestframework_nodeid", default="-")

_SENSITIVE_KEY = re.compile(
    r"(password|passwd|secret|token|authorization|cookie|api[_-]?key|access[_-]?key)",
    re.IGNORECASE,
)

_state: dict[str, Any] = {
    "run_id": "",
    "run_dir": None,
    "is_worker": False,
    "started_at": "",
    "started_ts": 0.0,
    "cases": {},
    "projects": set(),
}


def current_run_id() -> str:
    return _run_id_var.get()


def current_nodeid() -> str:
    return _nodeid_var.get()


def current_run_dir() -> Path | None:
    run_dir = _state.get("run_dir")
    return run_dir if isinstance(run_dir, Path) else None


def set_log_context(*, run_id: str | None = None, nodeid: str | None = None) -> None:
    if run_id is not None:
        _run_id_var.set(run_id or "-")
    if nodeid is not None:
        _nodeid_var.set(nodeid or "-")


def redact(value: Any) -> Any:
    """Mask secrets in nested request/response payloads before they are written."""
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if _SENSITIVE_KEY.search(str(key)):
                redacted[str(key)] = "***"
            else:
                redacted[str(key)] = redact(item)
        return redacted
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, tuple):
        return [redact(item) for item in value]
    return value


def safe_nodeid(nodeid: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", nodeid).strip("_") or "case"
    if len(cleaned) > 120:
        digest = hashlib.sha1(nodeid.encode("utf-8")).hexdigest()[:12]
        cleaned = f"{cleaned[:80]}_{digest}"
    return cleaned


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def _new_run_id() -> str:
    return datetime.now().strftime("%Y%m%dT%H%M%S") + "_" + uuid.uuid4().hex[:8]


def _is_worker(config: Any) -> bool:
    return getattr(config, "workerinput", None) is not None


def _read_active_run_id(*, wait: bool) -> str:
    attempts = 20 if wait else 1
    for _ in range(attempts):
        try:
            text = ACTIVE_RUN_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            text = ""
        if text:
            return text
        if wait:
            time.sleep(0.05)
    return ""


def _write_json(path: Path, payload: Any) -> None:
    ensure_dir(path.parent)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _project_from_path(path: str | Path) -> str:
    try:
        from service.config import resolve_project_name

        return resolve_project_name(path)
    except ValueError:
        return ""


def start_run(config: Any) -> str:
    """Create or join the run directory for this pytest invocation."""
    ensure_dir(RUNS_DIR)
    worker = _is_worker(config)
    env_id = (os.getenv("PYTEST_RUN_ID") or "").strip()
    if worker:
        run_id = env_id or _read_active_run_id(wait=True) or _new_run_id()
    else:
        run_id = env_id or _new_run_id()
        ACTIVE_RUN_FILE.write_text(run_id + "\n", encoding="utf-8")
        LATEST_RUN_FILE.write_text(run_id + "\n", encoding="utf-8")
        os.environ["PYTEST_RUN_ID"] = run_id

    run_dir = ensure_dir(RUNS_DIR / run_id)
    ensure_dir(run_dir / "cases")
    ensure_dir(run_dir / "screenshots")
    ensure_dir(run_dir / "evidence")

    _state["run_id"] = run_id
    _state["run_dir"] = run_dir
    _state["is_worker"] = worker
    _state["started_at"] = _now_iso()
    _state["started_ts"] = time.time()
    _state["cases"] = {}
    _state["projects"] = set()
    set_log_context(run_id=run_id, nodeid="-")
    config._pytestframework_run_id = run_id  # type: ignore[attr-defined]
    try:
        from service.logger import logger

        logger.info(f"pytest run started run_id={run_id}")
    except Exception:
        pass
    return run_id


def begin_case(nodeid: str, location: tuple[Any, ...] | None = None) -> None:
    if not _state.get("run_id"):
        return
    file_path = ""
    function_name = ""
    if location:
        file_path = str(location[0]) if location[0] is not None else ""
        if len(location) > 2 and location[2] is not None:
            function_name = str(location[2])
    project = _project_from_path(file_path) if file_path else ""
    if project:
        _state["projects"].add(project)
    attempt = {
        "started_at": _now_iso(),
        "ended_at": "",
        "outcome": "running",
        "when": "",
        "assertion": "",
        "traceback": "",
        "exchanges": [],
        "screenshot": "",
    }
    _state["cases"][nodeid] = {
        "nodeid": nodeid,
        "project": project,
        "file": file_path,
        "function": function_name,
        "attempt": attempt,
    }
    set_log_context(nodeid=nodeid)


def record_http_exchange(exchange: dict[str, Any]) -> None:
    nodeid = current_nodeid()
    case = _state["cases"].get(nodeid)
    if not case:
        return
    case["attempt"]["exchanges"].append(redact(exchange))


def record_report(item: Any, report: Any) -> None:
    nodeid = getattr(item, "nodeid", "") or current_nodeid()
    case = _state["cases"].get(nodeid)
    if not case:
        begin_case(nodeid, getattr(item, "location", None))
        case = _state["cases"].get(nodeid)
    if not case:
        return
    path = getattr(item, "path", None) or getattr(item, "fspath", "")
    if path and not case.get("file"):
        case["file"] = str(path)
    if path and not case.get("project"):
        case["project"] = _project_from_path(str(path))
        if case["project"]:
            _state["projects"].add(case["project"])
    if not case.get("function"):
        case["function"] = getattr(item, "originalname", None) or getattr(item, "name", "")

    attempt = case["attempt"]
    outcome = getattr(report, "outcome", "") or ""
    if report.failed:
        attempt["outcome"] = "error" if report.when != "call" else "failed"
        attempt["when"] = report.when
        longrepr = getattr(report, "longreprtext", None) or str(getattr(report, "longrepr", "") or "")
        attempt["traceback"] = longrepr
        attempt["assertion"] = _assertion_from_report(report, longrepr)
    elif report.when == "call" and outcome == "skipped" and attempt["outcome"] == "running":
        attempt["outcome"] = "skipped"
        attempt["when"] = report.when
        attempt["assertion"] = str(getattr(report, "longrepr", "") or "")
    elif report.when == "setup" and outcome == "skipped":
        attempt["outcome"] = "skipped"
        attempt["when"] = "setup"
        attempt["assertion"] = str(getattr(report, "longrepr", "") or "")
    elif report.when == "call" and outcome == "passed" and attempt["outcome"] == "running":
        attempt["outcome"] = "passed"
        attempt["when"] = "call"
    elif report.when == "teardown" and attempt["outcome"] == "running":
        attempt["outcome"] = "passed" if outcome == "passed" else outcome or "passed"
        attempt["when"] = "teardown"


def _assertion_from_report(report: Any, longrepr: str) -> str:
    longrepr_obj = getattr(report, "longrepr", None)
    reprcrash = getattr(longrepr_obj, "reprcrash", None)
    message = getattr(reprcrash, "message", None)
    if message:
        return str(message)
    lines = [line.strip() for line in (longrepr or "").splitlines() if line.strip()]
    for line in reversed(lines):
        if line.startswith("E ") or "assert" in line.lower() or "Error" in line:
            return line.lstrip("E ").strip()
    return lines[-1] if lines else ""


def save_failure_screenshot(item: Any, png: bytes) -> str:
    run_dir = current_run_dir()
    if run_dir is None or not png:
        return ""
    nodeid = getattr(item, "nodeid", "") or current_nodeid()
    name = safe_nodeid(nodeid) + ".png"
    path = ensure_dir(run_dir / "screenshots") / name
    path.write_bytes(png)
    rel = str(path.relative_to(run_dir)).replace("\\", "/")
    case = _state["cases"].get(nodeid)
    if case:
        case["attempt"]["screenshot"] = rel
    return rel


def finish_case(nodeid: str) -> None:
    case = _state["cases"].get(nodeid)
    run_dir = current_run_dir()
    if not case or run_dir is None:
        set_log_context(nodeid="-")
        return
    attempt = case["attempt"]
    attempt["ended_at"] = _now_iso()
    if attempt.get("outcome") == "running":
        attempt["outcome"] = "passed"

    path = run_dir / "cases" / f"{safe_nodeid(nodeid)}.json"
    existing = _read_json(path, None)
    attempts: list[dict[str, Any]] = []
    if isinstance(existing, dict):
        attempts = list(existing.get("attempts") or [])
    attempts.append(attempt)
    last = attempts[-1]
    payload = {
        "nodeid": nodeid,
        "project": case.get("project") or "",
        "file": case.get("file") or "",
        "function": case.get("function") or "",
        "started_at": attempts[0].get("started_at") or attempt.get("started_at"),
        "ended_at": last.get("ended_at") or "",
        "outcome": last.get("outcome") or "",
        "when": last.get("when") or "",
        "assertion": last.get("assertion") or "",
        "traceback": last.get("traceback") or "",
        "screenshot": last.get("screenshot") or "",
        "exchanges": list(last.get("exchanges") or []),
        "attempts": attempts,
    }
    _write_json(path, payload)
    _state["cases"].pop(nodeid, None)
    set_log_context(nodeid="-")


def _load_cases(run_dir: Path) -> list[dict[str, Any]]:
    cases_dir = run_dir / "cases"
    if not cases_dir.exists():
        return []
    loaded: list[dict[str, Any]] = []
    for path in sorted(cases_dir.glob("*.json")):
        data = _read_json(path, None)
        if isinstance(data, dict):
            loaded.append(data)
    return loaded


def _slice_framework_log(run_id: str, run_dir: Path) -> None:
    log_dir = PROJECT_ROOT / "logs"
    lines: list[str] = []
    if log_dir.exists():
        for path in sorted(log_dir.glob("framework_*.log*")):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for line in text.splitlines():
                if run_id in line:
                    lines.append(line)
    (run_dir / "framework.log").write_text(
        ("\n".join(lines) + ("\n" if lines else "")),
        encoding="utf-8",
    )


def _prune_old_runs() -> None:
    if not RUNS_DIR.exists():
        return
    dirs = [path for path in RUNS_DIR.iterdir() if path.is_dir() and _RUN_ID_RE.match(path.name)]
    dirs.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    for old in dirs[KEEP_RUNS:]:
        shutil.rmtree(old, ignore_errors=True)


def finish_run(config: Any, exitstatus: int | None = None) -> None:
    run_dir = current_run_dir()
    run_id = str(_state.get("run_id") or "")
    if run_dir is None or not run_id:
        return
    if _state.get("is_worker"):
        return

    cases = _load_cases(run_dir)
    failures = [
        {
            "nodeid": case.get("nodeid"),
            "project": case.get("project"),
            "file": case.get("file"),
            "function": case.get("function"),
            "started_at": case.get("started_at"),
            "ended_at": case.get("ended_at"),
            "outcome": case.get("outcome"),
            "when": case.get("when"),
            "assertion": case.get("assertion"),
            "case_file": f"cases/{safe_nodeid(str(case.get('nodeid') or ''))}.json",
            "screenshot": case.get("screenshot") or "",
        }
        for case in cases
        if case.get("outcome") in {"failed", "error"}
    ]
    _write_json(run_dir / "failures.json", failures)

    stats = {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": len(cases)}
    projects: set[str] = set(_state.get("projects") or [])
    for case in cases:
        outcome = str(case.get("outcome") or "")
        if outcome in stats:
            stats[outcome] += 1
        if case.get("project"):
            projects.add(str(case["project"]))

    manifest = {
        "run_id": run_id,
        "started_at": _state.get("started_at") or "",
        "ended_at": _now_iso(),
        "env": (os.getenv("ENV", "test") or "test").strip().lower(),
        "argv": list(getattr(config, "invocation_params", None).args)
        if getattr(config, "invocation_params", None) is not None
        else [],
        "projects": sorted(projects),
        "stats": stats,
        "exitstatus": exitstatus,
        "failure_count": len(failures),
    }
    _write_json(run_dir / "manifest.json", manifest)
    try:
        from service.logger import logger

        logger.info(f"pytest run finished run_id={run_id} failures={len(failures)}")
    except Exception:
        pass
    _slice_framework_log(run_id, run_dir)
    LATEST_RUN_FILE.write_text(run_id + "\n", encoding="utf-8")
    _prune_old_runs()
    set_log_context(nodeid="-")
