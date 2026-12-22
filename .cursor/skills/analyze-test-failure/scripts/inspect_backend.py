#!/usr/bin/env python3
"""Search local backend source for keywords related to a failed case.

Usage (from repo root)::

    python .cursor/skills/analyze-test-failure/scripts/inspect_backend.py --project loan_market --keyword /api/open
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from _bootstrap import ROOT  # noqa: F401

from service.config.diagnosis import get_diagnosis_config

_TEXT_SUFFIXES = {
    ".py",
    ".java",
    ".go",
    ".js",
    ".ts",
    ".xml",
    ".yml",
    ".yaml",
    ".json",
    ".properties",
    ".kt",
    ".php",
    ".rb",
}
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
MAX_HITS = 30
CONTEXT = 3


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search backend source for a keyword.")
    parser.add_argument("--project", required=True)
    parser.add_argument("--keyword", required=True)
    parser.add_argument("--limit", type=int, default=MAX_HITS)
    return parser.parse_args()


def _git_info(source_dir: Path) -> dict[str, str]:
    if not (source_dir / ".git").exists():
        return {}
    info: dict[str, str] = {}
    for key, cmd in (
        ("branch", ["git", "-C", str(source_dir), "rev-parse", "--abbrev-ref", "HEAD"]),
        ("commit", ["git", "-C", str(source_dir), "rev-parse", "HEAD"]),
    ):
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if proc.returncode == 0:
            info[key] = (proc.stdout or "").strip()
    return info


def main() -> int:
    args = parse_args()
    keyword = (args.keyword or "").strip()
    if not keyword:
        raise SystemExit("keyword is empty")
    diagnosis = get_diagnosis_config(args.project)
    backend = diagnosis.get("backend") or {}
    source_dir = Path(str(backend.get("source_dir") or ""))
    limit = max(1, min(int(args.limit or MAX_HITS), MAX_HITS))

    result: dict = {
        "project": args.project,
        "source_dir": str(source_dir),
        "configured_branch": backend.get("branch") or "",
        "configured_commit": backend.get("commit") or "",
        "exists": source_dir.is_dir(),
        "git": {},
        "hits": [],
    }
    if not source_dir.is_dir():
        result["message"] = "Backend source directory is missing"
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0

    result["git"] = _git_info(source_dir)
    hits: list[dict] = []
    needle = keyword.lower()
    for path in source_dir.rglob("*"):
        if len(hits) >= limit:
            break
        if not path.is_file() or path.suffix.lower() not in _TEXT_SUFFIXES:
            continue
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        try:
            if path.stat().st_size > 1_000_000:
                continue
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for index, line in enumerate(lines):
            if needle not in line.lower():
                continue
            start = max(0, index - CONTEXT)
            end = min(len(lines), index + CONTEXT + 1)
            hits.append(
                {
                    "file": str(path.relative_to(source_dir)).replace("\\", "/"),
                    "line": index + 1,
                    "snippet": "\n".join(lines[start:end]),
                }
            )
            if len(hits) >= limit:
                break
    result["hits"] = hits
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
