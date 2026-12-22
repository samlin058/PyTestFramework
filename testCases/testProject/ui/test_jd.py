import time

import allure
import pytest

from domain.testProject.business.ui.home_biz import HomeBiz
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data


@allure.story("京东首页登录测试")
@pytest.mark.parametrize("case", parametrize_data("jd_home_login_cases.yaml"))
def test_jd_home_login(page, case):
    biz = HomeBiz(page)
    biz.password_login(case["iphone"], case["password"])
    AssertUtils.contains(page.title(), "京东")
    time.sleep(15)



