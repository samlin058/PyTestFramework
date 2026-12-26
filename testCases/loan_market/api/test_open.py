from time import time

import allure
import pytest

from domain.loan_market.business.api import Open
from service.assert_utils import AssertUtils
from service.data_driver import parametrize_data
from service.http import HttpClient


@allure.story("Open权益结果查询")
@allure.title("校验权益结果查询接口的响应结构")
@pytest.mark.parametrize("case", parametrize_data("open.yaml"), ids=lambda case: case["name"])
def test_benefit_result_query(http_client: HttpClient, case: dict) -> None:
    timestamp = str(int(time()))
    payload = {**case["request"], "reqid": timestamp, "timestamp": timestamp}
    response = Open(http_client).BenefitResultQueryService(json=payload)

    AssertUtils.status_code(response, case["assert"]["status_code"])
    with allure.step("校验 OpenAPI 规定的必填字段和类型"):
        body = response.body
        assert isinstance(body, dict), "响应体应为 JSON 对象"
        assert {"code", "message", "error", "data"} <= body.keys()
        assert type(body["code"]) is int, "code 应为整数"
        assert isinstance(body["message"], str), "message 应为字符串"
        assert isinstance(body["error"], str), "error 应为字符串"
        AssertUtils.equal(body["data"], case["assert"]["data"])

@allure.title("撞库成功")
def test_check_user_success(http_client: HttpClient) -> None:
    pass

@allure.title("撞库失败")
def test_check_user_fail(http_client: HttpClient) -> None:
    pass