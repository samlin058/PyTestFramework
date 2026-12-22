#!/usr/bin/env python3
"""Collect failure evidence for one pytest run.

Usage (from repo root)::

    python .cursor/skills/analyze-test-failure/scripts/collect_run.py
    python .cursor/skills/analyze-test-failure/scripts/collect_run.py --run-id latest --project AITF
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from _bootstrap import resolve_run_id, run_dir_for


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect failed cases for one pytest run.")
    parser.add_argument("--run-id", default="latest", help="Run id, or latest")
    parser.add_argument("--project", default="", help="Only failures of this project")
    parser.add_argument("--case", default="", help="Only this pytest nodeid")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    run_id = resolve_run_id(args.run_id)
    run_dir = run_dir_for(run_id)
    manifest = _read_json(run_dir / "manifest.json", {})
    failures = _read_json(run_dir / "failures.json", [])
    if not isinstance(failures, list):
        failures = []

    project = (args.project or "").strip()
    case = (args.case or "").strip()
    selected = []
    for item in failures:
        if project and str(item.get("project") or "") != project:
            continue
        if case and str(item.get("nodeid") or "") != case:
            continue
        case_file = run_dir / str(item.get("case_file") or "")
        detail = _read_json(case_file, {}) if case_file.is_file() else {}
        selected.append(
            {
                **item,
                "detail": detail,
                "case_path": str(case_file) if case_file.is_file() else "",
            }
        )

    payload = {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "manifest": manifest,
        "framework_log": str(run_dir / "framework.log"),
        "failure_count": len(selected),
        "failures": selected,
    }
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2, default=str)
    sys.stdout.write("\n")
    if not failures:
        return 0
    if case and not selected:
        print(f"No failure matched case {case!r} in run {run_id}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
