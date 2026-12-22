from __future__ import annotations

import json
import re
from typing import Any

# Compatible with service.ui.page.UiPage.locator enter-frame parsing.
ENTER_FRAME_MARKER = " >> internal:control=enter-frame >> "


def _js_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def _role_for_type(element_type: str, aria_role: str, tag: str, type_attr: str) -> str | None:
    if aria_role:
        return aria_role
    mapping = {
        "Button": "button",
        "Link": "link",
        "Input": "textbox",
        "Textarea": "textbox",
        "Checkbox": "checkbox",
        "Radio": "radio",
        "Switch": "switch",
        "Select": "combobox",
        "Combobox": "combobox",
        "MenuItem": "menuitem",
        "Menu": "menu",
        "Tab": "tab",
        "Table": "table",
        "Row": "row",
        "Cell": "cell",
        "Dialog": "dialog",
        "Image": "img",
        "Tree": "tree",
    }
    if element_type in mapping:
        return mapping[element_type]
    if tag == "a":
        return "link"
    if tag == "button" or type_attr in {"button", "submit", "reset"}:
        return "button"
    return None


def _stable_testid(test_id: str) -> bool:
    if not test_id:
        return False
    if re.search(r"\d{6,}|[0-9a-f]{8,}", test_id, re.I):
        return False
    return True


def _stable_id(id_attr: str) -> bool:
    if not id_attr:
        return False
    if re.search(r"^(ember|react|vue|ng|mui)-\d+", id_attr, re.I):
        return False
    if re.search(r"\d{5,}", id_attr):
        return False
    return True


def _stable_css_class(cls: str) -> str | None:
    parts = [p for p in re.split(r"\s+", cls.strip()) if p]
    for p in parts:
        if re.search(r"\d{5,}|^[a-z]{1,3}\d+$|css-|emotion-|sc-|styled-", p, re.I):
            continue
        if re.search(
            r"(btn|button|login|search|submit|input|menu|nav|logo|cart|dialog|modal)",
            p,
            re.I,
        ):
            return p
    return None


def wrap_iframe_expr(iframe: str, strategy: str, *, css: str = "", xpath: str = "", inner_pw: str = "") -> str:
    """Build an exportable locator string that enters iframe via CSS.

    - css / css_path / xpath → UiPage-compatible:
      ``iframe#x >> internal:control=enter-frame >> #inner``
    - semantic getBy* → Playwright chain:
      ``page.frame_locator("iframe#x").getByRole(...)``
    """
    iframe = (iframe or "").strip()
    if not iframe:
        if strategy in {"css", "css_path"} and css:
            return f"page.locator({_js_str(css)})"
        if strategy == "xpath" and xpath:
            return f"page.locator({_js_str('xpath=' + xpath)})"
        return inner_pw

    if strategy in {"css", "css_path"} and css:
        return f"{iframe}{ENTER_FRAME_MARKER}{css}"
    if strategy == "xpath" and xpath:
        return f"{iframe}{ENTER_FRAME_MARKER}xpath={xpath}"

    # page.getByRole(...) → page.frame_locator(...).getByRole(...)
    method = inner_pw[len("page.") :] if inner_pw.startswith("page.") else inner_pw
    return f"page.frame_locator({_js_str(iframe)}).{method}"


def build_candidate_locators(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Priority: getByRole > getByLabel > getByPlaceholder > getByTestId > getByText > CSS > XPath."""
    cands: list[dict[str, Any]] = []
    tag = (raw.get("tag") or "").lower()
    etype = raw.get("element_type") or ""
    text = (raw.get("text") or "").strip()
    aria_label = (raw.get("aria_label") or "").strip()
    placeholder = (raw.get("placeholder") or "").strip()
    test_id = (raw.get("test_id") or "").strip()
    id_attr = (raw.get("id_attr") or "").strip()
    name_attr = (raw.get("name_attr") or "").strip()
    title = (raw.get("title") or "").strip()
    role = _role_for_type(etype, raw.get("aria_role") or "", tag, raw.get("type_attr") or "")
    iframe = (raw.get("iframe_selector") or "").strip()

    accessible_name = aria_label or text or title

    if role and accessible_name and len(accessible_name) <= 60:
        inner = (
            f"page.getByRole({_js_str(role)}, "
            f"{{ name: {_js_str(accessible_name)}, exact: true }})"
        )
        cands.append(
            {
                "strategy": "getByRole",
                "expr": wrap_iframe_expr(iframe, "getByRole", inner_pw=inner),
                "tier": "A",
                "name": accessible_name,
                "role": role,
            }
        )

    if aria_label:
        inner = f"page.getByLabel({_js_str(aria_label)}, {{ exact: true }})"
        cands.append(
            {
                "strategy": "getByLabel",
                "expr": wrap_iframe_expr(iframe, "getByLabel", inner_pw=inner),
                "label": aria_label,
                "tier": "A",
            }
        )
    if placeholder:
        inner = f"page.getByPlaceholder({_js_str(placeholder)}, {{ exact: true }})"
        cands.append(
            {
                "strategy": "getByPlaceholder",
                "expr": wrap_iframe_expr(iframe, "getByPlaceholder", inner_pw=inner),
                "placeholder": placeholder,
                "tier": "A",
            }
        )
    if _stable_testid(test_id):
        inner = f"page.getByTestId({_js_str(test_id)})"
        cands.append(
            {
                "strategy": "getByTestId",
                "expr": wrap_iframe_expr(iframe, "getByTestId", inner_pw=inner),
                "test_id": test_id,
                "tier": "B",
            }
        )
    if text and len(text) <= 40 and etype in {
        "Button",
        "Link",
        "Tab",
        "MenuItem",
        "Text",
    }:
        inner = f"page.getByText({_js_str(text)}, {{ exact: true }})"
        cands.append(
            {
                "strategy": "getByText",
                "expr": wrap_iframe_expr(iframe, "getByText", inner_pw=inner),
                "text": text,
                "tier": "B",
            }
        )

    # CSS candidates
    if _stable_id(id_attr):
        css = f"#{id_attr}"
        cands.append(
            {
                "strategy": "css",
                "expr": wrap_iframe_expr(iframe, "css", css=css),
                "css": css,
                "tier": "B",
            }
        )
    if name_attr and tag in {"input", "textarea", "select"}:
        css = f'{tag}[name="{name_attr}"]'
        cands.append(
            {
                "strategy": "css",
                "expr": wrap_iframe_expr(iframe, "css", css=css),
                "css": css,
                "tier": "B",
            }
        )
    if aria_label:
        css = f'[aria-label="{aria_label}"]'
        cands.append(
            {
                "strategy": "css",
                "expr": wrap_iframe_expr(iframe, "css", css=css),
                "css": css,
                "tier": "B",
            }
        )
    stable_cls = _stable_css_class(raw.get("class_name") or "")
    if stable_cls:
        css = f".{stable_cls}"
        cands.append(
            {
                "strategy": "css",
                "expr": wrap_iframe_expr(iframe, "css", css=css),
                "css": css,
                "tier": "C",
            }
        )

    css_path = (raw.get("css_path") or "").strip()
    if css_path and not css_path.startswith("#"):
        cands.append(
            {
                "strategy": "css_path",
                "expr": wrap_iframe_expr(iframe, "css_path", css=css_path),
                "css": css_path,
                "tier": "C",
            }
        )

    xpath = (raw.get("xpath") or "").strip()
    if xpath:
        cands.append(
            {
                "strategy": "xpath",
                "expr": wrap_iframe_expr(iframe, "xpath", xpath=xpath),
                "xpath": xpath,
                "tier": "D",
            }
        )

    # de-dup by expr; always attach iframe_selector for validators (incl. xpath)
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for c in cands:
        e = c["expr"]
        if e in seen:
            continue
        seen.add(e)
        if iframe:
            c = {**c, "iframe_selector": iframe}
        uniq.append(c)
    return uniq


def quality_from_strategy(strategy: str, used_nth: bool, match_count: int, identity_ok: bool) -> str:
    if not identity_ok or match_count == 0:
        return "F"
    if match_count > 1 and not used_nth:
        return "F"
    if used_nth or strategy == "xpath":
        return "D"
    if strategy in {"getByRole", "getByLabel", "getByPlaceholder"}:
        return "A"
    if strategy in {"getByTestId", "getByText", "css"}:
        return "B"
    if strategy in {"css_path"}:
        return "C"
    return "C"
