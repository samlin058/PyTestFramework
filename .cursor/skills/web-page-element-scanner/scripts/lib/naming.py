from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from .classifier import type_zh


_BAD = re.compile(r"^(div|span|button|a|li|ul|i|svg|path|input)\d*$", re.I)
_WS = re.compile(r"\s+")


def _sanitize_name(name: str, *, max_len: int = 24) -> str:
    name = name.strip()
    name = name.replace(":", "：").replace("/", "-").replace("\\", "-")
    name = re.sub(r"[\"'`]", "", name)
    # keep short phrases readable: collapse spaces, do not delete CJK spacing needs
    name = _WS.sub("", name) if re.search(r"[\u4e00-\u9fff]", name) else _WS.sub(" ", name).strip()
    name = name.replace(" ", "")
    if len(name) > max_len:
        name = name[: max_len - 1] + "…"
    return name


def _business_name(raw: dict[str, Any], element_type: str) -> tuple[str, bool]:
    """Return (name, pending_confirm)."""
    tag = (raw.get("tag") or "").lower()
    text = raw.get("text") or ""
    # prefer short text for headings/buttons; avoid dumping whole paragraphs into keys
    text_for_name = text
    if element_type == "Text" and tag in {"p", "div", "span"} and len(text) > 24:
        text_for_name = text[:24]

    candidates = [
        raw.get("aria_label") or "",
        raw.get("placeholder") or "",
        raw.get("title") or "",
        text_for_name,
        raw.get("name_attr") or "",
        raw.get("id_attr") or "",
    ]
    for c in candidates:
        n = _sanitize_name(str(c))
        if not n:
            continue
        if _BAD.match(n):
            continue
        if re.fullmatch(r"[\W_…]+", n):
            continue
        if n.lower() in {"button", "submit", "input", "text", "link", "item"}:
            continue
        pending = len(str(c).strip()) > 40 or element_type == "Text" and tag in {"p", "div"}
        return n, bool(pending)

    cls = raw.get("class_name") or ""
    for part in re.split(r"\s+", cls):
        if re.search(r"(login|search|submit|confirm|cancel|delete|edit|save|upload)", part, re.I):
            return _sanitize_name(part), True

    return f"{type_zh(element_type)}待确认", True


def _row_hint(raw: dict[str, Any]) -> str:
    xpath = raw.get("xpath") or ""
    m = re.search(r"/tr\[(\d+)\]", xpath, re.I)
    if m:
        idx = int(m.group(1))
        # often first tr is header
        if idx <= 1:
            return "表头行" if idx == 1 else ""
        mapping = {2: "第一行", 3: "第二行", 4: "第三行", 5: "第四行"}
        return mapping.get(idx, f"第{idx - 1}行")
    return ""


def _position_hint(raw: dict[str, Any], page_width: float) -> str:
    bbox = raw.get("bbox") or {}
    x = float(bbox.get("left") or bbox.get("x") or 0)
    if page_width <= 0:
        return ""
    if x < page_width * 0.33:
        return "左侧"
    if x > page_width * 0.66:
        return "右侧"
    return ""


def assign_keys(
    items: list[dict[str, Any]],
    *,
    page_width: float = 1440,
) -> list[dict[str, Any]]:
    """Mutate/return items with region, name_zh, key, pending_confirm."""
    used: dict[str, int] = defaultdict(int)
    result = []

    for raw in items:
        region = raw["region"]
        etype = raw["element_type"]
        type_label = type_zh(etype)
        name, pending = _business_name(raw, etype)
        raw["name_zh"] = name
        raw["pending_confirm"] = pending

        parts = [region, type_label, name]
        row = _row_hint(raw)
        if row and etype in {"Button", "Link", "Input", "Checkbox", "Switch"}:
            parts.append(row)
        else:
            pos = _position_hint(raw, page_width)
            # only add position when name is weak
            if pending and pos:
                parts.append(pos)

        base = "-".join(p for p in parts if p)
        used[base] += 1
        if used[base] == 1:
            key = base
        else:
            key = f"{base}-{used[base]}"
            raw["pending_confirm"] = True
            raw.setdefault("notes", []).append("duplicate_key_disambiguated")

        raw["key"] = key
        result.append(raw)

    return result
