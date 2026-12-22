from __future__ import annotations

import sys
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from service.config import resolve_test_layer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest_plugins: list[str] = [
    "service.execution.fixtures.api_fixtures",
    "service.execution.fixtures.ui_fixtures",
    "service.execution.fixtures.common_fixtures",
    "service.execution.hooks.pytest_hooks",
]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """按路径自动打上 api / ui 标记：testCases/<project>/api|ui。"""
    for item in items:
        layer = resolve_test_layer(item.path)
        if layer == "api":
            item.add_marker(pytest.mark.api)
        elif layer == "ui":
            item.add_marker(pytest.mark.ui)


@pytest.fixture(autouse=True)
def _allure_layer_feature(request: pytest.FixtureRequest) -> None:
    """按路径自动打上 Allure Feature=API / UI。"""
    layer = resolve_test_layer(request.path)
    if layer == "api":
        allure.dynamic.feature("API")
    elif layer == "ui":
        allure.dynamic.feature("UI")


@pytest.fixture(autouse=True)
def open_ui_entry(request: pytest.FixtureRequest) -> None:
    """每个 UI 用例执行前自动打开该项目入口页（ui.base_url）。"""
    if resolve_test_layer(request.path) != "ui":
        yield
        return
    page: Page = request.getfixturevalue("page")
    ui_base_url: str = request.getfixturevalue("ui_base_url")
    with allure.step(f"前置: 打开 UI 入口 {ui_base_url}"):
        page.goto(ui_base_url, wait_until="domcontentloaded")
    yield
