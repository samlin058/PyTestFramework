from __future__ import annotations

import re
from typing import Any

from playwright.sync_api import Frame, Page

from .locators import ENTER_FRAME_MARKER, quality_from_strategy
from .models import ElementRecord, ScanInventory, ValidationResult


def _resolve_root(page: Page, iframe_selector: str | None):
    """Resolve search root: Page or FrameLocator via CSS iframe selector."""
    if not iframe_selector:
        return page
    try:
        # Ensure iframe host is attached before entering
        page.locator(iframe_selector).first.wait_for(state="attached", timeout=3000)
    except Exception:  # noqa: BLE001
        pass
    try:
        return page.frame_locator(iframe_selector)
    except Exception:  # noqa: BLE001
        return page


def _resolve_frame_fallback(page: Page, iframe_selector: str) -> Frame | None:
    """Fallback: match a live Frame by id/name parsed from CSS selector."""
    sel = iframe_selector.strip()
    name = ""
    m = re.search(r'iframe#([A-Za-z_][\w.-]*)', sel)
    if m:
        name = m.group(1)
    if not name:
        m = re.search(r'iframe\[name=["\']([^"\']+)["\']\]', sel)
        if m:
            name = m.group(1)
    if name:
        try:
            fr = page.frame(name=name)
            if fr:
                return fr
        except Exception:  # noqa: BLE001
            pass
        for fr in page.frames:
            try:
                if (fr.name or "") == name:
                    return fr
                host = fr.frame_element()
                if (host.get_attribute("id") or "") == name or (
                    host.get_attribute("name") or ""
                ) == name:
                    return fr
            except Exception:  # noqa: BLE001
                continue
    return None


def _eval_locator(page: Page, cand: dict[str, Any]):
    """Build a Playwright Locator from candidate metadata / expr."""
    iframe = (cand.get("iframe_selector") or "").strip()
    root = _resolve_root(page, iframe if iframe else None)
    strategy = cand.get("strategy")
    role = cand.get("role")
    name = cand.get("name")

    def _inner(root_obj):
        if strategy == "getByRole" and role and name:
            return root_obj.get_by_role(role, name=name, exact=True)
        if strategy == "getByLabel":
            label = cand.get("label")
            if label:
                return root_obj.get_by_label(label, exact=True)
        if strategy == "getByPlaceholder":
            ph = cand.get("placeholder")
            if ph:
                return root_obj.get_by_placeholder(ph, exact=True)
        if strategy == "getByTestId":
            tid = cand.get("test_id")
            if tid:
                return root_obj.get_by_test_id(tid)
        if strategy == "getByText":
            tx = cand.get("text")
            if tx:
                return root_obj.get_by_text(tx, exact=True)
        if strategy in {"css", "css_path"} and cand.get("css"):
            return root_obj.locator(cand["css"])
        if strategy == "xpath" and cand.get("xpath"):
            return root_obj.locator(f"xpath={cand['xpath']}")
        # UiPage enter-frame string: iframe#x >> internal:control=enter-frame >> #y
        expr = cand.get("expr") or ""
        if ENTER_FRAME_MARKER in expr:
            _iframe_sel, inner = expr.split(ENTER_FRAME_MARKER, 1)
            return root_obj.locator(inner.strip())
        m = re.search(r"page\.locator\((['\"])(.*?)\1\)", expr)
        if m:
            return root_obj.locator(m.group(2))
        raise ValueError(f"cannot build locator for {cand}")

    try:
        return _inner(root)
    except Exception:
        # FrameLocator path failed — try raw Frame API (helps flaky passport iframes)
        if iframe:
            fr = _resolve_frame_fallback(page, iframe)
            if fr is not None:
                return _inner(fr)
        raise


def _identity_match(el: ElementRecord, attrs: dict[str, Any]) -> bool:
    tag = (attrs.get("tag") or "").lower()
    if tag and tag != (el.tag or "").lower():
        # role-based wrappers may differ; soft check
        if el.aria_role and tag in {"div", "span"}:
            pass
        elif tag not in {(el.tag or "").lower()}:
            return False
    text = (attrs.get("text") or "").strip()
    if el.text and text:
        if el.text[:20] not in text and text[:20] not in el.text:
            # allow empty mismatch for icons
            if el.element_type not in {"Icon", "Image", "Custom"}:
                return False
    if el.id_attr and attrs.get("id") and el.id_attr != attrs.get("id"):
        return False
    return True


def _read_attrs(locator) -> dict[str, Any]:
    return locator.evaluate(
        """el => ({
          tag: el.tagName.toLowerCase(),
          id: el.id || '',
          text: (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 120),
          aria_label: (el.getAttribute('aria-label') || '').trim(),
          role: (el.getAttribute('role') || '').trim(),
          visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length)
        })"""
    )


def _prefer_css_candidate(el: ElementRecord) -> dict[str, Any] | None:
    """Among candidates, prefer css/#id for UiPage flat YAML when validating iframe."""
    for cand in el.candidate_locators:
        if cand.get("strategy") == "css" and cand.get("css", "").startswith("#"):
            return cand
    for cand in el.candidate_locators:
        if cand.get("strategy") in {"css", "css_path"} and cand.get("css"):
            return cand
    return None


def validate_element(page: Page, el: ElementRecord) -> ValidationResult:
    tried: list[str] = []
    suggestions: list[str] = []

    if el.occluded:
        suggestions.append("元素可能被遮挡，定位到后请再确认可交互性")

    # Prefer trying stable CSS (#id) earlier for iframe elements (UiPage-friendly)
    candidates = list(el.candidate_locators)
    if el.in_iframe or el.iframe_selector:
        preferred = _prefer_css_candidate(el)
        if preferred and preferred in candidates:
            candidates.remove(preferred)
            candidates.insert(0, preferred)

    for cand in candidates:
        expr = cand.get("expr") or ""
        tried.append(expr)
        used_nth = False
        try:
            loc = _eval_locator(page, cand)
            count = loc.count()
        except Exception as exc:  # noqa: BLE001
            tried.append(f"error:{exc}")
            continue

        if count == 0:
            continue

        if count > 1:
            suggestions.append(f"匹配 {count} 个：建议增加父级范围或 exact 文本")
            target_y = (el.bbox or {}).get("top") or (el.bbox or {}).get("y")
            best_idx = 0
            if target_y is not None:
                best_dist = 1e18
                for i in range(min(count, 20)):
                    try:
                        box = loc.nth(i).bounding_box()
                        if not box:
                            continue
                        dist = abs((box.get("y") or 0) - float(target_y))
                        if dist < best_dist:
                            best_dist = dist
                            best_idx = i
                    except Exception:  # noqa: BLE001
                        continue
            scoped_expr = f"{expr}.nth({best_idx})"
            try:
                nth_loc = loc.nth(best_idx)
                attrs = _read_attrs(nth_loc)
                identity_ok = _identity_match(el, attrs) and bool(attrs.get("visible"))
                if identity_ok:
                    return ValidationResult(
                        element_id=el.element_id,
                        key=el.key,
                        locator=scoped_expr,
                        quality="D",
                        status="ambiguous",
                        match_count=count,
                        identity_ok=True,
                        message=f"非唯一匹配({count})，已用 nth({best_idx}) 消歧",
                        suggestions=suggestions,
                        tried=tried,
                    )
            except Exception as exc:  # noqa: BLE001
                tried.append(f"nth_error:{exc}")
            used_nth = True
            if used_nth:
                continue

        # unique
        try:
            attrs = _read_attrs(loc.first)
            identity_ok = _identity_match(el, attrs)
            visible = bool(attrs.get("visible"))
            quality = quality_from_strategy(
                cand.get("strategy") or "",
                used_nth=False,
                match_count=1,
                identity_ok=identity_ok and visible,
            )
            if identity_ok and visible:
                return ValidationResult(
                    element_id=el.element_id,
                    key=el.key,
                    locator=expr,
                    quality=quality,
                    status="passed",
                    match_count=1,
                    identity_ok=True,
                    message="ok",
                    suggestions=suggestions,
                    tried=tried,
                )
            suggestions.append("定位命中但身份校验未通过")
        except Exception as exc:  # noqa: BLE001
            tried.append(f"identity_error:{exc}")
            continue

    return ValidationResult(
        element_id=el.element_id,
        key=el.key,
        locator=None,
        quality="F",
        status="failed",
        match_count=0,
        identity_ok=False,
        message="无可靠定位表达式，未伪造 locator",
        suggestions=suggestions or ["补充 aria-label / data-testid / 稳定 id"],
        tried=tried,
    )


def validate_inventory(page: Page, inventory: ScanInventory) -> list[ValidationResult]:
    results: list[ValidationResult] = []
    for el in inventory.elements:
        results.append(validate_element(page, el))
    return results
