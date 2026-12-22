from __future__ import annotations

from pathlib import Path
from typing import Literal

from playwright.sync_api import FloatRect, Locator, Page

from service.ui.elements_loader import ensure_project_ui_elements, get_ui_element

WaitState = Literal["attached", "detached", "visible", "hidden"]


class UiPage:
    """通用页面元素操作：绑定 Playwright Page + 预加载的元素注册表。

    默认定位为 ``中文元素名``（使用 ``default_page``）；跨页时传 ``page=页面名``，
    例如 ``click("登录按钮")`` / ``click("搜索按钮", page="search")``。
    """

    def __init__(
        self,
        page: Page,
        *,
        project: str,
        timeout_ms: int = 10000,
        default_page: str | None = None,
    ) -> None:
        self.page = page
        self.project = project
        self.timeout_ms = timeout_ms
        self.default_page = default_page
        ensure_project_ui_elements(project)

    def _timeout(self, timeout_ms: int | None) -> int:
        return self.timeout_ms if timeout_ms is None else timeout_ms

    def _page(self, page: str | None) -> str:
        name = self.default_page if page is None else page
        if not name:
            raise ValueError(
                "未指定页面名：请传 page='页面名'，或在业务类上设置 page_name / "
                "创建 UiPage 时传入 default_page"
            )
        return name

    def el(self, keyword: str, *, page: str | None = None) -> str:
        """按页面名 + 元素名取 selector。"""
        return get_ui_element(self.project, self._page(page), keyword)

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
            timeout=self._timeout(timeout_ms),
        )

    def reload(self) -> None:
        self.page.reload(wait_until="domcontentloaded", timeout=self.timeout_ms)

    def locator(self, keyword: str, *, page: str | None = None) -> Locator:
        """解析元素 selector；含 ``enter-frame`` 时走 ``frame_locator``。"""
        sel = self.el(keyword, page=page)
        marker = " >> internal:control=enter-frame >> "
        if marker in sel:
            iframe_sel, inner = sel.split(marker, 1)
            return self.page.frame_locator(iframe_sel.strip()).locator(inner.strip())
        return self.page.locator(sel)

    # ---- 交互 ----

    def click(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
        force: bool = False,
    ) -> None:
        self.locator(keyword, page=page).click(
            timeout=self._timeout(timeout_ms),
            force=force,
        )

    def dblclick(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).dblclick(timeout=self._timeout(timeout_ms))

    def hover(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).hover(timeout=self._timeout(timeout_ms))

    def focus(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).focus(timeout=self._timeout(timeout_ms))

    def blur(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).blur(timeout=self._timeout(timeout_ms))

    def type(
        self,
        keyword: str,
        text: str | int | float,
        clear: bool = True,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        # YAML 未加引号时数字会变成 int/float；Playwright fill/type 只接受 str
        value = text if isinstance(text, str) else str(text)
        loc = self.locator(keyword, page=page)
        timeout = self._timeout(timeout_ms)
        if clear:
            loc.fill(value, timeout=timeout)
        else:
            loc.type(value, timeout=timeout)

    def clear(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        """清空输入框（fill 空串）。"""
        self.locator(keyword, page=page).fill("", timeout=self._timeout(timeout_ms))

    def press(
        self,
        keyword: str,
        key: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        """对元素按键，如 ``Enter`` / ``Control+A`` / ``Backspace``。"""
        self.locator(keyword, page=page).press(key, timeout=self._timeout(timeout_ms))

    def select_option(
        self,
        keyword: str,
        *,
        page: str | None = None,
        value: str | list[str] | None = None,
        label: str | list[str] | None = None,
        index: int | list[int] | None = None,
        timeout_ms: int | None = None,
    ) -> list[str]:
        """选择 ``<select>`` 选项；``value`` / ``label`` / ``index`` 三选一。"""
        kwargs: dict = {"timeout": self._timeout(timeout_ms)}
        if value is not None:
            kwargs["value"] = value
        elif label is not None:
            kwargs["label"] = label
        elif index is not None:
            kwargs["index"] = index
        else:
            raise ValueError("select_option 需要指定 value / label / index 之一")
        return self.locator(keyword, page=page).select_option(**kwargs)

    def check(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).check(timeout=self._timeout(timeout_ms))

    def uncheck(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).uncheck(timeout=self._timeout(timeout_ms))

    def set_checked(
        self,
        keyword: str,
        checked: bool,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).set_checked(
            checked, timeout=self._timeout(timeout_ms)
        )

    def set_input_files(
        self,
        keyword: str,
        files: str | Path | list[str | Path],
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        """上传文件到 ``<input type=file>``。"""
        self.locator(keyword, page=page).set_input_files(
            files, timeout=self._timeout(timeout_ms)
        )

    def scroll_into_view(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).scroll_into_view_if_needed(
            timeout=self._timeout(timeout_ms)
        )

    def drag_to(
        self,
        keyword: str,
        target_keyword: str,
        *,
        page: str | None = None,
        target_page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        """将源元素拖到目标元素。跨页时分别传 ``page`` / ``target_page``。"""
        self.locator(keyword, page=page).drag_to(
            self.locator(target_keyword, page=target_page),
            timeout=self._timeout(timeout_ms),
        )

    # ---- 等待 / 状态 ----

    def wait_for(
        self,
        keyword: str,
        state: WaitState = "visible",
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.locator(keyword, page=page).wait_for(
            state=state,
            timeout=self._timeout(timeout_ms),
        )

    def wait_visible(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.wait_for(keyword, state="visible", page=page, timeout_ms=timeout_ms)

    def wait_hidden(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        self.wait_for(keyword, state="hidden", page=page, timeout_ms=timeout_ms)

    def is_visible(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = 0,
    ) -> bool:
        """元素是否可见。默认不等待（``timeout_ms=0``）；可传超时做短等。"""
        return self.locator(keyword, page=page).is_visible(
            timeout=self._timeout(timeout_ms)
        )

    def is_hidden(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = 0,
    ) -> bool:
        return self.locator(keyword, page=page).is_hidden(
            timeout=self._timeout(timeout_ms)
        )

    def is_enabled(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> bool:
        return self.locator(keyword, page=page).is_enabled(
            timeout=self._timeout(timeout_ms)
        )

    def is_disabled(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> bool:
        return self.locator(keyword, page=page).is_disabled(
            timeout=self._timeout(timeout_ms)
        )

    def is_checked(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> bool:
        return self.locator(keyword, page=page).is_checked(
            timeout=self._timeout(timeout_ms)
        )

    def is_editable(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> bool:
        return self.locator(keyword, page=page).is_editable(
            timeout=self._timeout(timeout_ms)
        )

    def count(self, keyword: str, *, page: str | None = None) -> int:
        return self.locator(keyword, page=page).count()

    def exists(self, keyword: str, *, page: str | None = None) -> bool:
        """DOM 中是否至少有一个匹配元素（不等待可见）。"""
        return self.count(keyword, page=page) > 0

    # ---- 取值 ----

    def text_of(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> str:
        return self.locator(keyword, page=page).inner_text(
            timeout=self._timeout(timeout_ms)
        )

    def value_of(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> str:
        """取 input/textarea/select 的当前值。"""
        return self.locator(keyword, page=page).input_value(
            timeout=self._timeout(timeout_ms)
        )

    def get_attribute(
        self,
        keyword: str,
        attr: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> str | None:
        return self.locator(keyword, page=page).get_attribute(
            attr,
            timeout=self._timeout(timeout_ms),
        )

    def bounding_box(
        self,
        keyword: str,
        *,
        page: str | None = None,
        timeout_ms: int | None = None,
    ) -> FloatRect | None:
        return self.locator(keyword, page=page).bounding_box(
            timeout=self._timeout(timeout_ms)
        )

    def screenshot_png(self) -> bytes:
        return self.page.screenshot(type="png", full_page=True)
