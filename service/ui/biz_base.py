from __future__ import annotations

from playwright.sync_api import Page

from service.config import get_project_config
from service.ui.elements_loader import ensure_project_ui_elements
from service.ui.page import UiPage
from service.ui.session import UiSession


class UiBizBase:
    """UI 业务基类：可注入 pytest page，或独立自启 UiSession（固定有头）。

    自启时由本类持有会话，调用 ``close()`` 关闭；注入 page 时 ``close()`` 为空操作。
    子类设置 ``page_name`` 后，``self.ui.click("登录按钮")`` 默认取该页元素；
    跨页时再传 ``page="其它页"``。
    """

    #: 本业务默认页面名（对应 domain/<project>/asset/ui/<page>.yaml）
    page_name: str | None = None

    def __init__(
        self,
        page: Page | None = None,
        *,
        project: str,
        page_name: str | None = None,
    ) -> None:
        self.project = project
        self._session: UiSession | None = None

        cfg = get_project_config(project)
        ui_cfg = cfg.get("ui") or {}
        self.base_url = (ui_cfg.get("base_url") or "").strip().rstrip("/")
        timeout_ms = int(ui_cfg.get("default_timeout", 10)) * 1000

        if page is not None:
            pw_page = page
        else:
            self._session = UiSession(project)
            pw_page = self._session.start()

        default_page = type(self).page_name if page_name is None else page_name
        ensure_project_ui_elements(project)
        self.ui = UiPage(
            pw_page,
            project=project,
            timeout_ms=timeout_ms,
            default_page=default_page,
        )

    def close(self) -> None:
        """关闭本对象自启的浏览器会话（幂等）；pytest 注入的 page 不处理。"""
        if self._session is not None:
            self._session.close()
            self._session = None
