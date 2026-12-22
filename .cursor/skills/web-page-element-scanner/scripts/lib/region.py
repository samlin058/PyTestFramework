from __future__ import annotations

from typing import Any


def infer_region(raw: dict[str, Any], page_height: float, page_width: float) -> str:
    """Infer Chinese page region from bbox / landmarks / class / ancestors."""
    bbox = raw.get("bbox") or {}
    y = float(bbox.get("top") or bbox.get("y") or 0)
    x = float(bbox.get("left") or bbox.get("x") or 0)
    cls = (raw.get("class_name") or "").lower()
    tag = (raw.get("tag") or "").lower()
    role = (raw.get("aria_role") or "").lower()
    xpath = (raw.get("xpath") or "").lower()
    parent_text = (raw.get("parent_text") or "").lower()
    text = (raw.get("text") or "")

    blob = " ".join([cls, tag, role, xpath, parent_text, text.lower()])

    if raw.get("in_iframe") and ("login" in blob or "passport" in blob):
        return "页面弹窗"
    if role in {"dialog", "alertdialog"} or any(
        k in blob for k in ("modal", "dialog", "ant-modal", "popup")
    ):
        return "页面弹窗"
    if any(k in blob for k in ("drawer", "ant-drawer")):
        return "页面抽屉"
    if any(k in blob for k in ("header", "navbar", "topbar", "shortcut", "nav-top", "logo")):
        return "顶部导航"
    if any(k in blob for k in ("footer", "bottom-bar", "page-footer")):
        return "页面底部"
    if any(k in blob for k in ("sidebar", "side-menu", "sider", "cate_menu", "left-menu", "aside")):
        return "左侧菜单"
    if any(k in blob for k in ("right-panel", "right-side", "aside-right")):
        return "右侧区域"
    if any(k in blob for k in ("search", "filter", "query", "toolbar", "form-search")):
        return "查询区域"
    if any(k in blob for k in ("table", "grid", "list-body", "data-list", "ant-table")):
        return "数据区域"
    if any(k in blob for k in ("pagination", "pager")):
        return "分页区域"
    if any(k in blob for k in ("breadcrumb",)):
        return "面包屑"
    if any(k in blob for k in ("tab", "tabs")):
        return "标签区域"
    if tag in {"nav"} or role == "navigation":
        return "顶部导航" if y < page_height * 0.25 else "左侧菜单"
    if tag == "header":
        return "顶部导航"
    if tag == "footer":
        return "页面底部"
    if tag == "aside":
        return "左侧菜单" if x < page_width * 0.4 else "右侧区域"
    if tag == "main" or role == "main":
        return "主要内容区域"

    # geometry fallback
    if page_height > 0 and y < min(120, page_height * 0.12):
        return "顶部导航"
    if page_height > 0 and y > page_height * 0.88:
        return "页面底部"
    if page_width > 0 and x < min(260, page_width * 0.22):
        return "左侧菜单"
    if page_width > 0 and x > page_width * 0.78:
        return "右侧区域"
    return "主要内容区域"
