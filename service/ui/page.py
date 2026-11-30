from __future__ import annotations

from playwright.sync_api import Locator, Page

from service.ui.elements_loader import ensure_project_ui_elements, get_ui_element


class UiPage:
    """通用页面元素操作：绑定 Playwright Page + 预加载的元素注册表。

    定位统一为 ``页面名 + keyword``，例如 ``click("login", "submit")``。
    """

    def __init__(
        self,
        page: Page,
        *,
        project: str,
        timeout_ms: int = 10000,
    ) -> None:
        self.page = page
        self.project = project
        self.timeout_ms = timeout_ms
        ensure_project_ui_elements(project)

    def el(self, page_name: str, keyword: str) -> str:
        """按页面名 + 元素名取 selector。"""
        return get_ui_element(self.project, page_name, keyword)

    def open(self, url: str) -> None:
        self.page.goto(url, wait_until="domcontentloaded")

    def url(self) -> str:
        """当前浏览器地址栏 URL。"""
        return self.page.url

    def title(self) -> str:
        """当前页面 title。"""
        return self.page.title()

    def wait_url(self, url_or_pattern: str, *, timeout_ms: int | None = None) -> None:
        """等待地址栏匹配指定 URL 或正则（如 ``**/dashboard**``）。"""
        self.page.wait_for_url(
            url_or_pattern,
            timeout=self.timeout_ms if timeout_ms is None else timeout_ms,
        )

    def reload(self) -> None:
        self.page.reload(wait_until="domcontentloaded", timeout=self.timeout_ms)

    def locator(self, page_name: str, keyword: str) -> Locator:
        return self.page.locator(self.el(page_name, keyword))

    def click(self, page_name: str, keyword: str) -> None:
        self.locator(page_name, keyword).click(timeout=self.timeout_ms)

    def type(
        self,
        page_name: str,
        keyword: str,
        text: str | int | float,
        clear: bool = True,
    ) -> None:
        # YAML 未加引号时数字会变成 int/float；Playwright fill/type 只接受 str
        value = text if isinstance(text, str) else str(text)
        loc = self.locator(page_name, keyword)
        if clear:
            loc.fill(value, timeout=self.timeout_ms)
        else:
            loc.type(value, timeout=self.timeout_ms)

    def text_of(self, page_name: str, keyword: str) -> str:
        return self.locator(page_name, keyword).inner_text(timeout=self.timeout_ms)

    def get_attribute(self, page_name: str, keyword: str, attr: str) -> str | None:
        return self.locator(page_name, keyword).get_attribute(attr, timeout=self.timeout_ms)

    def screenshot_png(self) -> bytes:
        return self.page.screenshot(type="png", full_page=True)
