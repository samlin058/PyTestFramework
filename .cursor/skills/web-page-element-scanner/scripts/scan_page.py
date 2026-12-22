#!/usr/bin/env python3
"""Phase 1: Element Discovery — open URL, wait stable, scan visible DOM, write element_inventory.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from paths import DEFAULT_OUTPUT_DIR, ensure_import_path

ensure_import_path()

from lib.browser import browser_session  # noqa: E402
from lib.report import build_summary, format_summary_text  # noqa: E402
from lib.scanner import save_inventory, scan_page  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Phase 1: scan page elements into element_inventory.json")
    p.add_argument("--url", required=True, help="Target page URL")
    p.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_DIR / "element_inventory.json"),
        help="Output inventory JSON path",
    )
    p.add_argument("--wait-ms", type=int, default=0, help="Extra wait after stability checks (ms)")
    p.add_argument("--storage-state", default=None, help="Playwright storage_state.json for logged-in session")
    p.add_argument("--user-data-dir", default=None, help="Chromium user data dir with existing login")
    p.add_argument("--headed", action="store_true", help="Run headed browser")
    p.add_argument("--skip-lazy-scroll", action="store_true", help="Do not scroll to trigger lazy load")
    p.add_argument("--summary-json", default=None, help="Optional summary JSON path")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out = Path(args.output)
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
        save_inventory(inventory, out)

    summary = build_summary(inventory)
    summary["inventory_path"] = str(out.resolve())
    text = format_summary_text(summary)
    print(text)
    if args.summary_json:
        Path(args.summary_json).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(f"\nInventory written: {out.resolve()}")
    if not inventory.page_stable:
        print("WARNING: page was not fully stable; treat results as incomplete.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
