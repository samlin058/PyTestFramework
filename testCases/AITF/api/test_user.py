from __future__ import annotations

import allure
import pytest

from domain.AITF.business.api_biz.user_biz import create_user
from domain.AITF.datafactory.db.user_db_factory import UserDbFactory
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data


@pytest.fixture
def after_do(db):
    user_data = {'email': None}
    yield user_data
    if user_data.get("email"):
       UserDbFactory(db).delete_user_by_email(user_data["email"])
    


@allure.story("创建用户创建")
@pytest.mark.parametrize("case", parametrize_data("user.yaml"))
def test_user_add(after_do,case):
    after_do['email'] = case['email']
    resp = create_user(case['account'], case['username'], case['email'], case['password'])
    AssertUtils.status_code(resp, case['assert']['status_code'])




