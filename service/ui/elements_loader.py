from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from service.utils.path_util import PROJECT_ROOT

# project -> page_name -> keyword -> selector
_REGISTRY: dict[str, dict[str, dict[str, str]]] = {}

_DOMAIN_ROOT = PROJECT_ROOT / "domain"


def ui_assets_root(project: str | None = None) -> Path:
    """``domain`` 或 ``domain/<project>/asset/ui``。"""
    if project is None:
        return _DOMAIN_ROOT
    return _DOMAIN_ROOT / project / "asset" / "ui"


def elements_path(project: str, page_name: str) -> Path:
    """返回 `domain/<project>/asset/ui/<page_name>.yaml` 路径。"""
    return ui_assets_root(project) / f"{page_name}.yaml"


def _parse_elements_file(path: Path) -> dict[str, str]:
    """解析单个页面元素 YAML。"""
    with path.open("r", encoding="utf-8") as f:
        data: Any = yaml.safe_load(f) or {}

    # 支持扁平或 ``elements: {...}`` 两种形态
    raw = data.get("elements") if isinstance(data, dict) and "elements" in data else data
    if not isinstance(raw, dict) or not raw:
        raise ValueError(f"No element locators in {path}")

    locators: dict[str, str] = {}
    for name, selector in raw.items():
        if selector is None or str(selector).strip() == "":
            raise ValueError(f"Empty selector for element {name!r} in {path}")
        locators[str(name)] = str(selector)
    return locators


def load_project_ui_elements(project: str, *, force: bool = False) -> dict[str, dict[str, str]]:
    """加载某项目下全部页面 YAML，写入注册表并返回。

    文件名（不含后缀）即页面名，例如 ``login.yaml`` -> ``login``。
    """
    if not force and project in _REGISTRY:
        return _REGISTRY[project]

    root = ui_assets_root(project)
    if not root.is_dir():
        raise FileNotFoundError(f"UI assets directory not found: {root}")

    pages: dict[str, dict[str, str]] = {}
    for path in sorted(root.glob("*.yaml")):
        pages[path.stem] = _parse_elements_file(path)
    for path in sorted(root.glob("*.yml")):
        pages.setdefault(path.stem, _parse_elements_file(path))

    if not pages:
        raise FileNotFoundError(f"No UI element YAML files under {root}")

    _REGISTRY[project] = pages
    return pages


def preload_all_ui_elements(*, force: bool = False) -> dict[str, dict[str, dict[str, str]]]:
    """扫描 ``domain/*/asset/ui``，预加载所有项目的页面元素。"""
    root = ui_assets_root()
    if not root.is_dir():
        return {}

    for path in sorted(root.iterdir()):
        if not path.is_dir() or path.name.startswith((".", "_")):
            continue
        ui_dir = path / "asset" / "ui"
        # 初始化骨架可能只有 .gitkeep，无页面 YAML 时跳过，避免拖垮整个 UI 会话预加载
        if not ui_dir.is_dir():
            continue
        if not any(ui_dir.glob("*.yaml")) and not any(ui_dir.glob("*.yml")):
            continue
        load_project_ui_elements(path.name, force=force)
    return _REGISTRY


def ensure_project_ui_elements(project: str) -> dict[str, dict[str, str]]:
    """确保项目元素已加载（未加载则加载）。"""
    return load_project_ui_elements(project)


def get_ui_element(project: str, page_name: str, keyword: str) -> str:
    """按 项目 + 页面名 + keyword 取 selector。"""
    pages = ensure_project_ui_elements(project)
    try:
        page_els = pages[page_name]
    except KeyError as exc:
        raise KeyError(
            f"UI page {page_name!r} not found for project {project!r}; "
            f"available pages: {sorted(pages)}"
        ) from exc
    try:
        return page_els[keyword]
    except KeyError as exc:
        raise KeyError(
            f"Element {keyword!r} not found in {project}/{page_name}.yaml; "
            f"available: {sorted(page_els)}"
        ) from exc


def load_ui_elements(project: str, page_name: str) -> dict[str, str]:
    """加载单个页面元素表（兼容旧调用；走注册表）。"""
    pages = ensure_project_ui_elements(project)
    try:
        return pages[page_name]
    except KeyError as exc:
        raise FileNotFoundError(
            f"UI elements file not found: {elements_path(project, page_name)}"
        ) from exc


def clear_ui_elements_registry() -> None:
    """清空注册表（测试或热重载用）。"""
    _REGISTRY.clear()
