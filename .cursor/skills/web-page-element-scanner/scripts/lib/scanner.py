from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import Frame, Page

from .classifier import classify_element
from .locators import build_candidate_locators
from .models import ElementRecord, ScanInventory
from .naming import assign_keys
from .region import infer_region
from .stability import navigate_and_wait

_DOM_SCAN_JS = (Path(__file__).with_name("dom_scan.js")).read_text(encoding="utf-8")


def _page_metrics(page: Page) -> tuple[float, float]:
    data = page.evaluate(
        """() => ({
          h: Math.max(
            document.body ? document.body.scrollHeight : 0,
            document.documentElement ? document.documentElement.scrollHeight : 0
          ),
          w: Math.max(
            document.body ? document.body.scrollWidth : 0,
            document.documentElement ? document.documentElement.scrollWidth : 0,
            window.innerWidth || 0
          )
        })"""
    )
    return float(data.get("h") or 0), float(data.get("w") or 0)


def scroll_to_trigger_lazy(page: Page, *, step: int = 700, pause_ms: int = 250) -> None:
    """Scroll full page to trigger lazy-load; restore to top. No clicks/forms."""
    height = page.evaluate(
        """() => Math.max(
          document.body ? document.body.scrollHeight : 0,
          document.documentElement ? document.documentElement.scrollHeight : 0
        )"""
    )
    y = 0
    while y < height:
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(pause_ms)
        y += step
        height = page.evaluate(
            """() => Math.max(
              document.body ? document.body.scrollHeight : 0,
              document.documentElement ? document.documentElement.scrollHeight : 0
            )"""
        )
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)


def _iframe_selector(frame: Frame, page: Page) -> str:
    """Prefer stable CSS for the iframe host: #id > name > src contains."""
    try:
        host = frame.frame_element()
        host_id = (host.get_attribute("id") or "").strip()
        if host_id and re.match(r"^[A-Za-z_][\w.-]*$", host_id):
            return f"iframe#{host_id}"
        host_name = (host.get_attribute("name") or "").strip()
        if host_name:
            return f'iframe[name="{host_name}"]'
    except Exception:  # noqa: BLE001
        pass
    try:
        name = (frame.name or "").strip()
        if name:
            return f'iframe[name="{name}"]'
    except Exception:  # noqa: BLE001
        pass
    try:
        url = frame.url or ""
        if url and url != page.url and url != "about:blank":
            short = url.split("?")[0]
            return f'iframe[src*="{short.split("/")[-1]}"]'
    except Exception:  # noqa: BLE001
        pass
    return "iframe"


def collect_raw_elements(page: Page) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    raw: list[dict[str, Any]] = []

    try:
        main = page.evaluate(_DOM_SCAN_JS)
        raw.extend(main or [])
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"main document scan failed: {exc}")

    # frames / iframes
    for frame in page.frames:
        if frame == page.main_frame:
            continue
        try:
            if frame.url in ("", "about:blank"):
                continue
            items = frame.evaluate(_DOM_SCAN_JS)
            sel = _iframe_selector(frame, page)
            for it in items or []:
                it["in_iframe"] = True
                it["iframe_selector"] = sel
            raw.extend(items or [])
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"iframe scan skipped ({frame.url}): {exc}")

    return raw, warnings


def _dedupe(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in raw:
        key = f"{item.get('iframe_selector','')}|{item.get('xpath','')}|{item.get('tag')}|{item.get('text','')[:30]}"
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def enrich_elements(raw: list[dict[str, Any]], *, page_height: float, page_width: float) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for i, item in enumerate(raw):
        etype = classify_element(item)
        region = infer_region(item, page_height, page_width)
        item = {
            **item,
            "element_type": etype,
            "region": region,
            "element_id": f"el_{i+1:04d}",
        }
        enriched.append(item)
    enriched = assign_keys(enriched, page_width=page_width)
    for item in enriched:
        item["candidate_locators"] = build_candidate_locators(item)
    return enriched


def scan_page(
    page: Page,
    url: str,
    *,
    extra_wait_ms: int = 0,
    skip_lazy_scroll: bool = False,
) -> ScanInventory:
    stability = navigate_and_wait(page, url, extra_wait_ms=extra_wait_ms)
    warnings: list[str] = []

    if not skip_lazy_scroll:
        try:
            scroll_to_trigger_lazy(page)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"lazy scroll incomplete: {exc}")

    page_height, page_width = _page_metrics(page)
    raw, scan_warnings = collect_raw_elements(page)
    warnings.extend(scan_warnings)
    raw = _dedupe(raw)
    enriched = enrich_elements(raw, page_height=page_height, page_width=page_width)

    records = [ElementRecord.from_dict(e) for e in enriched]
    type_counts = dict(Counter(r.element_type for r in records))

    if not stability.get("stable"):
        warnings.append(
            "页面未完全稳定：结果可能不完整，请勿将本次扫描视为完整页面元素清单。"
        )

    return ScanInventory(
        url=url,
        final_url=page.url,
        title=page.title(),
        scanned_at=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        page_stable=bool(stability.get("stable")),
        stability_notes=list(stability.get("notes") or []),
        scan_warnings=warnings,
        elements=records,
        type_counts=type_counts,
        meta={
            "page_height": page_height,
            "page_width": page_width,
            "element_count": len(records),
        },
    )


def save_inventory(inventory: ScanInventory, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(inventory.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def load_inventory(path: Path) -> ScanInventory:
    data = json.loads(path.read_text(encoding="utf-8"))
    return ScanInventory.from_dict(data)
