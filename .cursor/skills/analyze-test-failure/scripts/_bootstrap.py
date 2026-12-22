from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUNS_DIR = ROOT / "reports" / "runs"


def resolve_run_id(run_id: str | None) -> str:
    wanted = (run_id or "latest").strip()
    if wanted in {"", "latest"}:
        latest = RUNS_DIR / "latest.txt"
        if not latest.exists():
            raise SystemExit("No pytest run found. reports/runs/latest.txt is missing.")
        wanted = latest.read_text(encoding="utf-8").strip()
    if not wanted or any(sep in wanted for sep in ("/", "\\", "..")):
        raise SystemExit(f"Invalid run id: {run_id!r}")
    run_dir = RUNS_DIR / wanted
    if not run_dir.is_dir():
        raise SystemExit(f"Run directory not found: reports/runs/{wanted}")
    return wanted


def run_dir_for(run_id: str) -> Path:
    return RUNS_DIR / run_id
