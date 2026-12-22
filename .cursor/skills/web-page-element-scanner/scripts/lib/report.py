from __future__ import annotations

from collections import Counter
from typing import Any

from .models import ScanInventory, ValidationResult


def build_summary(
    inventory: ScanInventory,
    results: list[ValidationResult] | None = None,
    *,
    yaml_path: str | None = None,
) -> dict[str, Any]:
    results = results or []
    status_counts = Counter(r.status for r in results)
    quality_counts = Counter(r.quality for r in results)

    summary = {
        "url": inventory.final_url or inventory.url,
        "title": inventory.title,
        "scanned_at": inventory.scanned_at,
        "page_stable": inventory.page_stable,
        "element_total": len(inventory.elements),
        "type_counts": inventory.type_counts,
        "locator_passed": status_counts.get("passed", 0),
        "locator_failed": status_counts.get("failed", 0),
        "locator_ambiguous": status_counts.get("ambiguous", 0),
        "quality_counts": dict(quality_counts),
        "yaml_path": yaml_path,
        "stability_notes": inventory.stability_notes,
        "scan_warnings": inventory.scan_warnings,
        "pending_confirm": [
            {"key": e.key, "name_zh": e.name_zh, "type": e.element_type}
            for e in inventory.elements
            if e.pending_confirm
        ],
        "failed_elements": [
            {"key": r.key, "message": r.message, "suggestions": r.suggestions}
            for r in results
            if r.status == "failed"
        ],
        "ambiguous_elements": [
            {"key": r.key, "locator": r.locator, "message": r.message}
            for r in results
            if r.status == "ambiguous"
        ],
    }
    return summary


def format_summary_text(summary: dict[str, Any]) -> str:
    lines = [
        "=== Web Page Element Scanner Report ===",
        f"URL: {summary.get('url')}",
        f"Title: {summary.get('title')}",
        f"Scanned at: {summary.get('scanned_at')}",
        f"Page stable: {summary.get('page_stable')}",
        f"Element total: {summary.get('element_total')}",
        f"Type counts: {summary.get('type_counts')}",
        f"Locator passed: {summary.get('locator_passed')}",
        f"Locator failed: {summary.get('locator_failed')}",
        f"Locator ambiguous: {summary.get('locator_ambiguous')}",
        f"Quality counts: {summary.get('quality_counts')}",
        f"YAML: {summary.get('yaml_path')}",
    ]
    if summary.get("scan_warnings"):
        lines.append("Warnings:")
        for w in summary["scan_warnings"]:
            lines.append(f"  - {w}")
    if summary.get("failed_elements"):
        lines.append("Failed locators (sample up to 20):")
        for item in summary["failed_elements"][:20]:
            lines.append(f"  - {item['key']}: {item.get('message')}")
    if summary.get("ambiguous_elements"):
        lines.append("Ambiguous locators (sample up to 20):")
        for item in summary["ambiguous_elements"][:20]:
            lines.append(f"  - {item['key']}: {item.get('message')}")
    if summary.get("pending_confirm"):
        lines.append(f"Pending confirm names: {len(summary['pending_confirm'])}")
    return "\n".join(lines)
