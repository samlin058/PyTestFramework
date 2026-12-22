#!/usr/bin/env python3
"""YAML generation from inventory + validation results (Phase-2 closing step)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from paths import DEFAULT_OUTPUT_DIR, ensure_import_path

ensure_import_path()

from lib.models import ValidationResult  # noqa: E402
from lib.report import build_summary, format_summary_text  # noqa: E402
from lib.scanner import load_inventory  # noqa: E402
from lib.yaml_writer import write_yaml  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate elements YAML from validated inventory")
    p.add_argument(
        "--inventory",
        default=str(DEFAULT_OUTPUT_DIR / "element_inventory.json"),
    )
    p.add_argument(
        "--validation",
        default=str(DEFAULT_OUTPUT_DIR / "validation_results.json"),
    )
    p.add_argument(
        "--output",
        default=None,
        help="Output YAML path (default: output/<page>_elements.yaml)",
    )
    p.add_argument(
        "--flat",
        action="store_true",
        help="Emit flat Chinese-key -> selector map (PyTestFramework UiPage friendly)",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    inv_path = Path(args.inventory)
    val_path = Path(args.validation)
    if not inv_path.is_file():
        print(f"Inventory not found: {inv_path}", file=sys.stderr)
        return 1
    if not val_path.is_file():
        print(f"Validation not found: {val_path}", file=sys.stderr)
        return 1

    inventory = load_inventory(inv_path)
    payload = json.loads(val_path.read_text(encoding="utf-8"))
    results = [ValidationResult.from_dict(r) for r in payload.get("results") or []]

    out = Path(args.output) if args.output else DEFAULT_OUTPUT_DIR / "page_elements.yaml"
    yaml_path = write_yaml(inventory, results, out, flat=args.flat)
    summary = build_summary(inventory, results, yaml_path=str(yaml_path.resolve()))
    print(format_summary_text(summary))
    print(f"\nYAML written: {yaml_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
