#!/usr/bin/env python3
"""Unified CLI: modes full | scan | validate.

full: Phase1 + Phase2 + YAML in one browser session.
scan: Phase1 only.
validate: Phase2 + YAML from existing inventory (reopens page).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from paths import DEFAULT_OUTPUT_DIR, ensure_import_path

ensure_import_path()

from lib.browser import browser_session  # noqa: E402
from lib.report import build_summary, format_summary_text  # noqa: E402
from lib.scanner import load_inventory, save_inventory, scan_page  # noqa: E402
from lib.stability import navigate_and_wait  # noqa: E402
from lib.validator import validate_inventory  # noqa: E402
from lib.yaml_writer import merge_validation_json, write_yaml  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Web page element scanner (two-phase)")
    p.add_argument("--mode", choices=["full", "scan", "validate"], default="full")
    p.add_argument("--url", default=None, help="Required for full/scan; optional override for validate")
    p.add_argument("--wait-ms", type=int, default=0)
    p.add_argument("--storage-state", default=None, help="Logged-in Playwright storage state JSON")
    p.add_argument("--user-data-dir", default=None, help="Existing Chromium profile with login")
    p.add_argument("--headed", action="store_true")
    p.add_argument("--skip-lazy-scroll", action="store_true")
    p.add_argument(
        "--inventory",
        default=str(DEFAULT_OUTPUT_DIR / "element_inventory.json"),
    )
    p.add_argument(
        "--validation",
        default=str(DEFAULT_OUTPUT_DIR / "validation_results.json"),
    )
    p.add_argument("--yaml-output", default=None, help="Final YAML path")
    p.add_argument("--flat-yaml", action="store_true", help="Also write flat key->selector YAML")
    p.add_argument("--summary-json", default=str(DEFAULT_OUTPUT_DIR / "scan_summary.json"))
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    inv_path = Path(args.inventory)
    val_path = Path(args.validation)
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.mode in {"full", "scan"} and not args.url:
        print("--url is required for mode full/scan", file=sys.stderr)
        return 1

    if args.mode == "scan":
        with browser_session(
            headless=not args.headed,
            storage_state=args.storage_state,
            user_data_dir=args.user_data_dir,
        ) as session:
            inventory = scan_page(
                session.page,
                args.url,
                extra_wait_ms=args.wait_ms,
                skip_lazy_scroll=args.skip_lazy_scroll,
            )
            save_inventory(inventory, inv_path)
        summary = build_summary(inventory)
        summary["inventory_path"] = str(inv_path.resolve())
        Path(args.summary_json).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(format_summary_text(summary))
        print(f"Inventory: {inv_path.resolve()}")
        return 0 if inventory.page_stable else 2

    if args.mode == "validate":
        if not inv_path.is_file():
            print(f"Inventory not found: {inv_path}", file=sys.stderr)
            return 1
        inventory = load_inventory(inv_path)
        url = args.url or inventory.final_url or inventory.url
        with browser_session(
            headless=not args.headed,
            storage_state=args.storage_state,
            user_data_dir=args.user_data_dir,
        ) as session:
            navigate_and_wait(session.page, url, extra_wait_ms=args.wait_ms)
            # Re-confirm identity against live DOM; do not trust stale nth/coords alone
            results = validate_inventory(session.page, inventory)
        val_path.write_text(
            json.dumps(merge_validation_json(inventory, results), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        yaml_path = write_yaml(inventory, results, Path(args.yaml_output) if args.yaml_output else None)
        if args.flat_yaml:
            flat_path = yaml_path.with_name(yaml_path.stem + "_flat.yaml")
            write_yaml(inventory, results, flat_path, flat=True)
        summary = build_summary(inventory, results, yaml_path=str(yaml_path.resolve()))
        Path(args.summary_json).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(format_summary_text(summary))
        return 0

    # full mode: reuse one browser/page
    with browser_session(
        headless=not args.headed,
        storage_state=args.storage_state,
        user_data_dir=args.user_data_dir,
    ) as session:
        inventory = scan_page(
            session.page,
            args.url,
            extra_wait_ms=args.wait_ms,
            skip_lazy_scroll=args.skip_lazy_scroll,
        )
        save_inventory(inventory, inv_path)
        results = validate_inventory(session.page, inventory)
        val_path.write_text(
            json.dumps(merge_validation_json(inventory, results), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        yaml_path = write_yaml(inventory, results, Path(args.yaml_output) if args.yaml_output else None)
        if args.flat_yaml:
            flat_path = yaml_path.with_name(yaml_path.stem + "_flat.yaml")
            write_yaml(inventory, results, flat_path, flat=True)

    summary = build_summary(inventory, results, yaml_path=str(yaml_path.resolve()))
    summary["inventory_path"] = str(inv_path.resolve())
    summary["validation_path"] = str(val_path.resolve())
    Path(args.summary_json).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(format_summary_text(summary))
    if not inventory.page_stable:
        print("WARNING: page was not fully stable; results may be incomplete.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
