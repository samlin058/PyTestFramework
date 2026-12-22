from __future__ import annotations

import re
from typing import Any


TYPE_BUTTON = "Button"
TYPE_INPUT = "Input"
TYPE_TEXTAREA = "Textarea"
TYPE_SELECT = "Select"
TYPE_COMBOBOX = "Combobox"
TYPE_CHECKBOX = "Checkbox"
TYPE_RADIO = "Radio"
TYPE_SWITCH = "Switch"
TYPE_LINK = "Link"
TYPE_MENU = "Menu"
TYPE_MENU_ITEM = "MenuItem"
TYPE_TAB = "Tab"
TYPE_TABLE = "Table"
TYPE_ROW = "Row"
TYPE_CELL = "Cell"
TYPE_COLUMN = "Column"
TYPE_DATEPICKER = "DatePicker"
TYPE_DIALOG = "Dialog"
TYPE_DRAWER = "Drawer"
TYPE_IMAGE = "Image"
TYPE_TEXT = "Text"
TYPE_ICON = "Icon"
TYPE_PAGINATION = "Pagination"
TYPE_TREE = "Tree"
TYPE_UPLOAD = "Upload"
TYPE_CUSTOM = "Custom"

TYPE_ZH = {
    TYPE_BUTTON: "按钮",
    TYPE_INPUT: "输入框",
    TYPE_TEXTAREA: "多行文本框",
    TYPE_SELECT: "下拉框",
    TYPE_COMBOBOX: "下拉框",
    TYPE_CHECKBOX: "复选框",
    TYPE_RADIO: "单选框",
    TYPE_SWITCH: "开关",
    TYPE_LINK: "链接",
    TYPE_MENU: "菜单",
    TYPE_MENU_ITEM: "菜单项",
    TYPE_TAB: "标签页",
    TYPE_TABLE: "表格",
    TYPE_ROW: "表格行",
    TYPE_CELL: "单元格",
    TYPE_COLUMN: "列",
    TYPE_DATEPICKER: "日期选择器",
    TYPE_DIALOG: "弹窗",
    TYPE_DRAWER: "抽屉",
    TYPE_IMAGE: "图片",
    TYPE_ICON: "图标",
    TYPE_TEXT: "文本",
    TYPE_PAGINATION: "分页",
    TYPE_TREE: "树形控件",
    TYPE_UPLOAD: "上传控件",
    TYPE_CUSTOM: "自定义组件",
}

ROLE_MAP = {
    "button": TYPE_BUTTON,
    "link": TYPE_LINK,
    "textbox": TYPE_INPUT,
    "searchbox": TYPE_INPUT,
    "checkbox": TYPE_CHECKBOX,
    "radio": TYPE_RADIO,
    "switch": TYPE_SWITCH,
    "combobox": TYPE_COMBOBOX,
    "listbox": TYPE_SELECT,
    "option": TYPE_MENU_ITEM,
    "menuitem": TYPE_MENU_ITEM,
    "menu": TYPE_MENU,
    "menubar": TYPE_MENU,
    "tab": TYPE_TAB,
    "tablist": TYPE_TAB,
    "table": TYPE_TABLE,
    "grid": TYPE_TABLE,
    "row": TYPE_ROW,
    "cell": TYPE_CELL,
    "gridcell": TYPE_CELL,
    "columnheader": TYPE_COLUMN,
    "rowheader": TYPE_COLUMN,
    "dialog": TYPE_DIALOG,
    "alertdialog": TYPE_DIALOG,
    "tree": TYPE_TREE,
    "treeitem": TYPE_MENU_ITEM,
    "img": TYPE_IMAGE,
    "pagination": TYPE_PAGINATION,
}


def _cls(raw: dict[str, Any]) -> str:
    return (raw.get("class_name") or "").lower()


def _role(raw: dict[str, Any]) -> str:
    return (raw.get("aria_role") or "").lower().strip()


def classify_element(raw: dict[str, Any]) -> str:
    """Classify by role/tag/attrs/class — never by tag alone when role contradicts."""
    tag = (raw.get("tag") or "").lower()
    role = _role(raw)
    typ = (raw.get("type_attr") or "").lower()
    cls = _cls(raw)
    placeholder = (raw.get("placeholder") or "").lower()
    text = (raw.get("text") or "").lower()

    if role in ROLE_MAP:
        return ROLE_MAP[role]

    if tag == "button" or typ in {"button", "submit", "reset"}:
        return TYPE_BUTTON
    if tag == "a" and (raw.get("href") or role == "link"):
        return TYPE_LINK
    if tag == "textarea":
        return TYPE_TEXTAREA
    if tag == "select":
        return TYPE_SELECT
    if tag == "input":
        if typ in {"checkbox"}:
            return TYPE_CHECKBOX
        if typ in {"radio"}:
            return TYPE_RADIO
        if typ in {"file"}:
            return TYPE_UPLOAD
        if typ in {"date", "datetime-local", "month", "week", "time"}:
            return TYPE_DATEPICKER
        if typ in {"button", "submit", "reset", "image"}:
            return TYPE_BUTTON
        return TYPE_INPUT

    if tag in {"table"} or "ant-table" in cls or re.search(r"\b(table|grid)\b", cls):
        return TYPE_TABLE
    if tag == "tr":
        return TYPE_ROW
    if tag in {"td", "th"}:
        return TYPE_CELL if tag == "td" else TYPE_COLUMN
    if tag in {"img"}:
        return TYPE_IMAGE
    if tag in {"svg", "i"} or re.search(r"\bicon\b|anticon", cls):
        return TYPE_ICON

    if re.search(r"switch|toggle", cls) or "开关" in text:
        return TYPE_SWITCH
    if re.search(r"drawer|drawer-", cls) or "抽屉" in text:
        return TYPE_DRAWER
    if re.search(r"modal|dialog|ant-modal", cls):
        return TYPE_DIALOG
    if re.search(r"pagination|pager", cls):
        return TYPE_PAGINATION
    if re.search(r"\btree\b|ant-tree", cls):
        return TYPE_TREE
    if re.search(r"upload|uploader", cls):
        return TYPE_UPLOAD
    if re.search(r"datepicker|date-picker|ant-picker", cls) or "日期" in placeholder:
        return TYPE_DATEPICKER
    if re.search(r"\btab\b|ant-tabs", cls):
        return TYPE_TAB
    if re.search(r"menu|nav-item|cate_menu", cls):
        if tag in {"li", "div", "span"} and (text or raw.get("aria_label")):
            return TYPE_MENU_ITEM
        return TYPE_MENU
    if re.search(r"\bbtn\b|button", cls) and (raw.get("tabindex") is not None or text):
        return TYPE_BUTTON
    if re.search(r"combobox|select|dropdown", cls):
        return TYPE_COMBOBOX

    if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "span", "label"} and (
        raw.get("text") or raw.get("aria_label")
    ):
        return TYPE_TEXT

    if raw.get("tabindex") not in ("", None) or "onclick" in cls:
        return TYPE_CUSTOM

    if raw.get("text"):
        return TYPE_TEXT
    return TYPE_CUSTOM


def type_zh(element_type: str) -> str:
    return TYPE_ZH.get(element_type, "组件")
