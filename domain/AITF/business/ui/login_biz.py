from __future__ import annotations

import allure
from playwright.sync_api import Page

from service.config import get_project_config
from service.ui import UiBizBase


class LoginBiz(UiBizBase):
    """AITF UI 登录业务：封装登录页操作流程。"""

    page_name = "login"

    def __init__(self, page: Page | None = None, *, project: str = "AITF") -> None:
        super().__init__(page, project=project)

    @allure.step("业务: UI 登录")
    def login(self, username: str, password: str) -> None:
        base_url = get_project_config("AITF").get("ui").get("base_url")
        self.ui.open(base_url)
        self.ui.type("账号输入框", username)
        self.ui.type("密码输入框", password)
        self.ui.click("登录按钮")
        # 等登录成功后从 /login 跳回首页，再读 url 才准
        self.ui.wait_url(base_url)


if __name__ == "__main__":
    # 独立调试：python -m domain.AITF.business.ui.login_biz
    username = get_project_config("AITF").get("global_var").get("user")
    password = get_project_config("AITF").get("global_var").get("password")
    biz = LoginBiz()
    try:
        biz.login(username, password)
        biz.ui.page.wait_for_timeout(3000)
    finally:
        biz.close()
