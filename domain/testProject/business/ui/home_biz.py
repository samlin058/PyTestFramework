from __future__ import annotations

import re

import allure
from playwright.sync_api import Page

from service.ui import UiBizBase

# 京东登录 iframe（与 home.yaml 中 enter-frame 前缀一致）
_LOGIN_IFRAME = "iframe#login2025-content"


class HomeBiz(UiBizBase):
    """testProject 京东首页业务：打开首页、关闭底部登录条、密码登录、搜索。"""

    page_name = "home"

    def __init__(self, page: Page | None = None, *, project: str = "testProject") -> None:
        super().__init__(page, project=project)

    def _login_frame(self):
        return self.ui.page.frame_locator(_LOGIN_IFRAME)

    @allure.step("业务: 打开京东首页")
    def open_home(self) -> None:
        self.ui.open(self.base_url)


    def _ensure_password_login_panel(self) -> None:
        """切到密码登录面板。京东 passport 标签 click 常点中但不切页，失败则展开 #formlogin。"""
        self.ui.wait_visible("主要内容区域-输入框-请输入手机号")
        self.ui.wait_visible("页面弹窗-文本-密码登录")
        frame = self._login_frame()
        for _ in range(5):
            self.ui.click("页面弹窗-文本-密码登录", force=True)
            try:
                if frame.locator("#loginname").is_visible(timeout=800):
                    return
            except Exception:
                pass
        frame.locator("body").evaluate(
            """() => {
              const pwd = document.querySelector('#pwd-login');
              const sms = document.querySelector('#sms-login');
              const formlogin = document.querySelector('#formlogin');
              const smslogin = document.querySelector('#smslogin');
              const smsLoginForm = document.querySelector('#sms-login-form');
              sms && sms.classList.remove('select-toggle');
              pwd && pwd.classList.add('select-toggle');
              if (formlogin) formlogin.style.display = 'block';
              if (smslogin) smslogin.style.display = 'none';
              if (smsLoginForm) smsLoginForm.style.display = 'none';
            }"""
        )
        frame.locator("#loginname").wait_for(state="visible", timeout=self.ui.timeout_ms)

    @allure.step("业务: 京东首页账号密码登录")
    def password_login(self, iphone: str, password: str) -> None:
        """打开首页登录弹窗，切换密码登录并提交账号密码。"""
        self.open_home()
        # 弹窗出现：关闭按钮 / 手机号框均在扫描结果中
        self.ui.wait_visible("页面弹窗-图片-login2025-dialog-close")
        self._ensure_password_login_panel()
        # 账号/密码/#loginsubmit 扫描时在隐藏面板，未进 home.yaml，iframe 内直连
        frame = self._login_frame()
        frame.locator("#loginname").fill(iphone, timeout=self.ui.timeout_ms)
        frame.locator("#nloginpwd").fill(password, timeout=self.ui.timeout_ms)
        frame.locator("#loginsubmit").click(timeout=self.ui.timeout_ms)




if __name__ == "__main__":
    # 独立调试：python -m domain.testProject.business.ui.home_biz
    iphone = "13916815214"
    password = "Lwb520058"
    biz = HomeBiz()
    try:
        biz.password_login(iphone, password)
        biz.ui.page.wait_for_timeout(3000)
    finally:
        biz.close()
