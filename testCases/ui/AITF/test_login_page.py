import allure
import pytest

from domain.business.ui.AITF.login_biz import LoginBiz
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data


@pytest.fixture
def teardown():
    holder = {"username": None}
    yield holder          # 测试里用 holder 写入
    if holder["username"]:
        delete_user(holder["username"])

@allure.story("登录页面测试")
@pytest.mark.parametrize("case", parametrize_data("login_cases.yaml"))
def test_login_page(teardown, page, case):
    teardown["username"] = case["user"]["username"]
    biz = LoginBiz(page)
    biz.login(case["user"]["username"], case["user"]["password"])
    if case.get("expect"):
        AssertUtils.equal(page.url, case["expect"])
    

