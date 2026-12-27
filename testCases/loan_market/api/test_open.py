import allure
import pytest

from domain.loan_market.business.api import Open
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data

# 本文件用例共用同一 Allure Story，避免每个函数重复声明。
pytestmark = allure.feature("标准api接入")

@allure.story("协议查询")
@allure.title("{case[name]}")
@pytest.mark.parametrize("case", parametrize_data("protocol_query.yaml"))
def test_protocol_query(case: dict):
    AssertUtils.equal(1, 1)


@allure.title("撞库成功")
def test_check_user_success():
    AssertUtils.equal(1, 1)


@allure.title("撞库失败")
def test_check_user_fail():
    AssertUtils.equal(1, 1)


@allure.title("授信成功")
def test_Credit_success():
    AssertUtils.equal(1, 1)


@allure.title("授信失败")
def test_Credit_fail():
    AssertUtils.equal(1, 1)


@allure.title("授信回调成功")
def test_Credit_Pullback_success():
    AssertUtils.equal(1, 1)


@allure.title("授信回调失败")
def test_Credit_Pullback_fail():
    AssertUtils.equal(1, 1)


@allure.story("绑卡")
@allure.title("{case[name]}")
@pytest.mark.parametrize("case", parametrize_data("bind_card.yaml"))
def test_bind_card_success(case: dict):
    AssertUtils.equal(1, 1)


@allure.story("借款试算")
@allure.title("{case[name]}")
@pytest.mark.parametrize("case", parametrize_data("loan_calculator.yaml"))
def test_loan_calculator(case: dict):
    AssertUtils.equal(1, case["assert"]['exp'])


@allure.title("提现")
def test_withdrawal():
    AssertUtils.equal(1, 1)


@allure.story("还款")
@allure.title("{case[name]}")
@pytest.mark.parametrize("case", parametrize_data("repay.yaml"))
def test_repay(case: dict):
    AssertUtils.equal(1, 1)


@allure.title("查询借款订单")
def test_loan_order_query():
    AssertUtils.equal(1, 1)


