from __future__ import annotations

import allure
import pytest

from domain.business.api.AITF.user_biz import create_user
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data

@pytest.fixture
def data():
    print("执行前")
    yield
    print("执行后")


@allure.story("新增用户")
@pytest.mark.parametrize("case", parametrize_data("user.yaml"))
def test_user_add(data,case):
    resp = create_user(case['account'], case['username'], case['email'], case['password'])
    AssertUtils.status_code(resp, case['assert']['status_code'])


@allure.story("新增用户2")
@pytest.mark.parametrize("case", parametrize_data("user.yaml"))
def test_user_add2(data,case):
    resp = create_user(case['account'], case['username'], case['email'], case['password'])
    AssertUtils.status_code(resp, case['assert']['status_code'])


