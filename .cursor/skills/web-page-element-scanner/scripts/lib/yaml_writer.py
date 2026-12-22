from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Any

import yaml

from .models import ScanInventory, ValidationResult


class _OrderedDumper(yaml.SafeDumper):
    pass


def _represent_ordered(dumper: yaml.SafeDumper, data: OrderedDict):
    return dumper.represent_mapping("tag:yaml.org,2002:map", data.items())


_OrderedDumper.add_representer(OrderedDict, _represent_ordered)


def _safe_page_name(title: str, url: str) -> str:
    name = (title or "").strip() or "page"
    name = "".join(
        ch if (ch.isalnum() or ch in "-_" or "\u4e00" <= ch <= "\u9fff") else "_"
        for ch in name
    )
    name = name.strip("_")[:40] or "page"
    if name == "page":
        from urllib.parse import urlparse

        host = urlparse(url).netloc.replace(":", "_") or "page"
        name = host
    return f"{name}_elements"


def build_yaml_document(
    inventory: ScanInventory,
    results: list[ValidationResult],
) -> dict[str, Any]:
    by_id = {r.element_id: r for r in results}
    elements = OrderedDict()
    failed = OrderedDict()
    ambiguous = OrderedDict()
    pending = OrderedDict()

    passed = ambiguous_n = failed_n = 0

    for el in inventory.elements:
        vr = by_id.get(el.element_id)
        if vr is None:
            failed_n += 1
            failed[el.key] = {
                "status": "failed",
                "quality": "F",
                "type": el.element_type,
                "region": el.region,
                "message": "missing validation",
            }
            continue

        entry = OrderedDict()
        if vr.locator:
            entry["locator"] = vr.locator
        else:
            entry["locator"] = None
            entry["note"] = "无可靠定位，未伪造"
        entry["type"] = el.element_type
        entry["region"] = el.region
        entry["quality"] = vr.quality
        entry["validation"] = vr.status
        if el.pending_confirm:
            entry["pending_confirm"] = True
        if el.occluded:
            entry["occluded"] = True
        if vr.message and vr.status != "passed":
            entry["message"] = vr.message
        if vr.suggestions:
            entry["suggestions"] = vr.suggestions

        if vr.status == "passed":
            passed += 1
            elements[el.key] = entry
        elif vr.status == "ambiguous":
            ambiguous_n += 1
            ambiguous[el.key] = entry
            elements[el.key] = entry  # still include for reuse, marked ambiguous
        else:
            failed_n += 1
            failed[el.key] = entry

        if el.pending_confirm:
            pending[el.key] = {
                "name_zh": el.name_zh,
                "type": el.element_type,
                "region": el.region,
                "text": el.text,
            }

    summary = OrderedDict(
        [
            ("url", inventory.final_url or inventory.url),
            ("title", inventory.title),
            ("scanned_at", inventory.scanned_at),
            ("page_stable", inventory.page_stable),
            ("element_total", len(inventory.elements)),
            ("type_counts", inventory.type_counts),
            ("locator_passed", passed),
            ("locator_ambiguous", ambiguous_n),
            ("locator_failed", failed_n),
            ("stability_notes", inventory.stability_notes),
            ("scan_warnings", inventory.scan_warnings),
        ]
    )

    doc = OrderedDict()
    doc["扫描摘要"] = summary
    doc["页面元素"] = elements
    if ambiguous:
        doc["存在定位歧义"] = ambiguous
    if failed:
        doc["定位失败"] = failed
    if pending:
        doc["待人工确认"] = pending
    return doc


def write_yaml(
    inventory: ScanInventory,
    results: list[ValidationResult],
    output_path: Path | None = None,
    *,
    flat: bool = False,
) -> Path:
    doc = build_yaml_document(inventory, results)
    if output_path is None:
        base = _safe_page_name(inventory.title, inventory.final_url or inventory.url)
        output_path = Path("output") / f"{base}.yaml"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if flat:
        # PyTestFramework UiPage compatible: Chinese key -> CSS / enter-frame selector
        from .locators import ENTER_FRAME_MARKER
        import re

        flat_map: dict[str, str] = {}
        for key, entry in (doc.get("页面元素") or {}).items():
            if not isinstance(entry, dict):
                continue
            if entry.get("validation") not in {"passed", "ambiguous"}:
                continue
            loc = entry.get("locator")
            if not loc:
                continue
            # already UiPage enter-frame string
            if ENTER_FRAME_MARKER in loc:
                flat_map[key] = loc.split(".nth(", 1)[0]
                continue
            # page.frame_locator("iframe#x").locator("#y") → enter-frame form
            m = re.search(
                r"page\.frame_locator\((['\"])(.*?)\1\)\.locator\((['\"])(.*?)\3\)",
                loc,
            )
            if m:
                flat_map[key] = f"{m.group(2)}{ENTER_FRAME_MARKER}{m.group(4)}"
                continue
            # page.locator("css") → css
            m = re.search(r"page\.locator\((['\"])(.*?)\1\)", loc)
            if m:
                flat_map[key] = m.group(2)
            else:
                # semantic PW expression — keep for manual adaptation
                flat_map[key] = loc
        payload: Any = flat_map
    else:
        payload = doc

    with output_path.open("w", encoding="utf-8") as f:
        yaml.dump(
            payload,
            f,
            Dumper=_OrderedDumper,
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
            width=120,
        )
    return output_path


def merge_validation_json(
    inventory: ScanInventory,
    results: list[ValidationResult],
) -> dict[str, Any]:
    return {
        "inventory_meta": {
            "url": inventory.url,
            "final_url": inventory.final_url,
            "title": inventory.title,
            "scanned_at": inventory.scanned_at,
            "page_stable": inventory.page_stable,
        },
        "results": [r.to_dict() for r in results],
        "elements": [e.to_dict() for e in inventory.elements],
    }
