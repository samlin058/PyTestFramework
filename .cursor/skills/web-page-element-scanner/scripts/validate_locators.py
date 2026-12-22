#!/usr/bin/env python3
"""Phase 2: Locator Validation — validate candidate locators against live page."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from paths import DEFAULT_OUTPUT_DIR, ensure_import_path

ensure_import_path()

from lib.browser import browser_session  # noqa: E402
from lib.report import build_summary, format_summary_text  # noqa: E402
from lib.scanner import load_inventory  # noqa: E402
from lib.stability import navigate_and_wait  # noqa: E402
from lib.validator import validate_inventory  # noqa: E402
from lib.yaml_writer import merge_validation_json  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Phase 2: validate locators from element_inventory.json")
    p.add_argument(
        "--inventory",
        default=str(DEFAULT_OUTPUT_DIR / "element_inventory.json"),
        help="Phase-1 inventory JSON",
    )
    p.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_DIR / "validation_results.json"),
        help="Validation results JSON path",
    )
    p.add_argument("--url", default=None, help="Override URL (default: inventory url)")
    p.add_argument("--wait-ms", type=int, default=0)
    p.add_argument("--storage-state", default=None)
    p.add_argument("--user-data-dir", default=None)
    p.add_argument("--headed", action="store_true")
    p.add_argument(
        "--reuse-page",
        action="store_true",
        help="Internal: page already open (used by run_scanner full mode via API, not CLI)",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    inv_path = Path(args.inventory)
    if not inv_path.is_file():
        print(f"Inventory not found: {inv_path}", file=sys.stderr)
        return 1

    inventory = load_inventory(inv_path)
    url = args.url or inventory.final_url or inventory.url
    if not url:
        print("No URL in inventory; pass --url", file=sys.stderr)
        return 1

    with browser_session(
        headless=not args.headed,
        storage_state=args.storage_state,
        user_data_dir=args.user_data_dir,
    ) as session:
        stability = navigate_and_wait(session.page, url, extra_wait_ms=args.wait_ms)
        if not stability.get("stable"):
            print("WARNING: page not stable during validation; identity checks may drift.", file=sys.stderr)
        results = validate_inventory(session.page, inventory)

    payload = merge_validation_json(inventory, results)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = build_summary(inventory, results)
    summary["validation_path"] = str(out.resolve())
    print(format_summary_text(summary))
    print(f"\nValidation written: {out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
