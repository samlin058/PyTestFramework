from __future__ import annotations

import json
from collections.abc import Callable
from math import isfinite
from time import sleep, time, time_ns
from typing import Any, TypeGuard

from jsonpath_ng import parse

from domain.loan_market.business.api import Open
from service.http import ApiResponse, HttpClient

_CREDIT_STATUS = parse("$.data.creditOrderStatus")
_BIND_STATUS = parse("$.data.status")
_DEFAULT_MAX_QUERIES = 10
_DEFAULT_INTERVAL = 5
_StopCondition = Callable[[ApiResponse], bool]


def _credit_order_no(data: dict[str, Any] | str) -> str:
    """提取授信订单号。

    Args:
        data: 进件请求中的 data 字段，支持包含 creditOrderNo 的字典或 JSON 字符串。
    """
    if isinstance(data, str):
        data = json.loads(data)
    return data["creditOrderNo"]


def _credit_status(response: ApiResponse) -> str | None:
    """读取授信状态并转为字符串，字段缺失时返回 None。

    Args:
        response: 授信结果查询接口的响应，从中读取 data.creditOrderStatus。
    """
    matches = _CREDIT_STATUS.find(response.body)
    return str(matches[0].value) if matches else None


def _credit_approved(result: ApiResponse | None) -> TypeGuard[ApiResponse]:
    """判断授信是否通过（HTTP 200 且授信状态为 1）。

    Args:
        result: check_and_push_credit 返回的响应，撞库失败或未准入时为 None。
    """
    return result is not None and result.status_code == 200 and _credit_status(result) == "1"


def _channel_payload(credit_payload: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    """复用进件的渠道字段和 data 格式，不复用进件请求号。"""
    return {
        "channelCode": credit_payload["channelCode"],
        "data": json.dumps(data, ensure_ascii=False) if isinstance(credit_payload["data"], str) else data,
        "encryptAesKey": credit_payload["encryptAesKey"],
        "sign": credit_payload["sign"],
    }


def _fresh_payload(payload: dict[str, Any], *, numeric_timestamp: bool = False) -> dict[str, Any]:
    """逐次刷新请求号和秒级时间戳，不修改调用方的请求体。"""
    timestamp = int(time())
    return {
        **payload,
        "reqid": str(time_ns()),
        "timestamp": timestamp if numeric_timestamp else str(timestamp),
    }


def _after_credit_payload(credit_payload: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    """组装授信后绑卡、试算或提现的请求体。"""
    return _fresh_payload(_channel_payload(credit_payload, data))


def _credit_finished(response: ApiResponse) -> bool:
    return _credit_status(response) in ("1", "2", "3", "99")


class OpenQueries:
    """Open 查询接口的轮询封装，默认查询 10 次，间隔 5 秒。

    各方法接收完整查询请求体 payload，首次立即查询，此后仅在两次请求之间等待。
    可传入 until(response) 提前结束，返回满足条件的响应或最后一次响应。
    授信查询默认在状态为 1、2、3、99 时结束，其他查询默认执行指定次数。
    """

    def __init__(
        self,
        http_client: HttpClient | None = None,
        *,
        max_queries: int = _DEFAULT_MAX_QUERIES,
        interval: float = _DEFAULT_INTERVAL,
    ) -> None:
        if not isinstance(max_queries, int) or max_queries < 1:
            raise ValueError("max_queries 必须是正整数")
        if not isfinite(interval) or interval < 0:
            raise ValueError("interval 必须是非负的有限秒数")
        self.api = Open(http_client=http_client)
        self.max_queries = max_queries
        self.interval = interval

    def _poll(
        self,
        request: Callable[..., ApiResponse],
        payload: dict[str, Any],
        until: _StopCondition | None,
        *,
        numeric_timestamp: bool = False,
    ) -> ApiResponse:
        for attempt in range(self.max_queries):
            if attempt:
                sleep(self.interval)
            result = request(json=_fresh_payload(payload, numeric_timestamp=numeric_timestamp))
            if until is not None and until(result):
                break
        return result

    def agreement(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """协议查询。"""
        return self._poll(self.api.AgreementService, payload, until)

    def credit_result(self, payload: dict[str, Any], *, until: _StopCondition | None = _credit_finished) -> ApiResponse:
        """授信结果查询。传入 until=None 时不提前结束。"""
        return self._poll(self.api.CreditResultQueryService, payload, until, numeric_timestamp=True)

    def bind_card_list(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """查询已绑定的银行卡。"""
        return self._poll(self.api.BindCardListService, payload, until)

    def loan_result(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """查询借款订单，不发起提现。"""
        return self._poll(self.api.LoanResultQueryService, payload, until)

    def repay_plan(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """还款计划查询。"""
        return self._poll(self.api.RepayPlanQueryService, payload, until)

    def repay_result(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """还款结果查询。"""
        return self._poll(self.api.RepayResultQueryService, payload, until)

    def support_bank(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """查询支持的银行机构。"""
        return self._poll(self.api.SupportBankQueryService, payload, until)

    def limit(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """额度查询。"""
        return self._poll(self.api.LimitQueryService, payload, until)

    def h5_link(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """查询 H5 链接。"""
        return self._poll(self.api.OpenH5LinkService, payload, until)

    def benefit_result(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """权益结果查询。"""
        return self._poll(self.api.BenefitResultQueryService, payload, until)

    def loan_list(self, payload: dict[str, Any], *, until: _StopCondition | None = None) -> ApiResponse:
        """查询借款单列表。"""
        return self._poll(self.api.LoanListQueryService, payload, until, numeric_timestamp=True)


def check_and_push_credit(
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    *,
    http_client: HttpClient | None = None,
    is_admitted: Callable[[ApiResponse], bool] | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """撞库准入后推送授信申请，轮询直到授信状态为 1、2、3 或 99。

    撞库请求失败或未准入时返回 None，推送请求失败时返回推送响应。
    到达终态时返回查询响应，查询 max_queries 次仍未到达终态则抛出 TimeoutError。

    Args:
        check_payload: 撞库准入接口的完整请求体，原样提交给 UserCheckService。
        credit_payload: 授信进件的完整请求体。data 可为字典或 JSON 字符串，须包含
            授信订单号 creditOrderNo。查询时复用 channelCode、encryptAesKey 和 sign。
        http_client: 本次流程共用的 HTTP 客户端，默认创建 loan_market 项目的客户端。
        is_admitted: 接收撞库响应的回调，返回 True 时允许进件。默认判断
            data.checkResult 是否为 "true" 或 "ture"（忽略大小写）。
        max_queries: 授信结果的最大查询次数，默认 10 次，至少为 1 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。
    """
    queries = OpenQueries(http_client, max_queries=max_queries, interval=interval)
    api = queries.api
    check_response = api.UserCheckService(json=check_payload)
    if check_response.status_code != 200:
        return None
    if is_admitted is not None:
        admitted = is_admitted(check_response)
    else:
        data = check_response.get("data")
        admitted = isinstance(data, dict) and str(data.get("checkResult")).lower() in ("true", "ture")
    if not admitted:
        return None

    order = {"creditOrderNo": _credit_order_no(credit_payload["data"])}
    credit_response = api.CreditApplyAndPushService(json=credit_payload)
    if credit_response.status_code != 200:
        return credit_response

    sleep(interval)  # 保留进件后首次查询前的等待。
    result = queries.credit_result(_channel_payload(credit_payload, order))
    if not _credit_finished(result):
        raise TimeoutError(f"授信结果查询 {max_queries} 次仍未到达终态，最后一次 creditOrderStatus={_credit_status(result)!r}")
    return result


def bind_card_after_credit(
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    bind_data: dict[str, Any],
    *,
    verify_code: str,
    http_client: HttpClient | None = None,
    is_admitted: Callable[[ApiResponse], bool] | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """执行撞库和授信流程，仅在授信通过（状态为 1）后申请绑卡。

    未通过授信时原样返回前序结果，绑卡申请失败时返回申请响应。
    申请成功后提交验证码并返回绑卡确认响应。

    Args:
        check_payload: 撞库准入接口的完整请求体。
        credit_payload: 授信进件的完整请求体，绑卡时从 data 中提取授信订单号 creditOrderNo。
        bind_data: 绑卡业务数据，须包含 requestNo（绑卡请求号）、bankCardNumber（银行卡号）、
            phoneNumber（手机号）、idCardNumber（身份证号）和 name（持卡人姓名）。
        verify_code: 绑卡确认时提交的验证码，对应 verifyCode 字段。
        http_client: 本次流程共用的 HTTP 客户端，默认创建 loan_market 项目的客户端。
        is_admitted: 接收撞库响应的回调，返回 True 时允许进件，默认根据 data.checkResult 判断。
        max_queries: 授信结果的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。
    """
    api = Open(http_client=http_client)
    credit_result = check_and_push_credit(
        check_payload,
        credit_payload,
        http_client=api.client,
        is_admitted=is_admitted,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result

    return _bind_card(api, credit_payload, bind_data, verify_code)


def _bind_succeeded(result: ApiResponse) -> bool:
    """绑卡申请或确认须返回 HTTP 200 且 data.status 为 success。"""
    matches = _BIND_STATUS.find(result.body)
    return result.status_code == 200 and bool(matches) and matches[0].value == "success"


def _bind_card(
    api: Open,
    credit_payload: dict[str, Any],
    bind_data: dict[str, Any],
    verify_code: str,
) -> ApiResponse:
    """授信通过后申请绑卡，申请失败直接返回，成功后提交验证码并返回确认响应。"""
    card = {
        "creditOrderNo": _credit_order_no(credit_payload["data"]),
        "requestNo": bind_data["requestNo"],
        "bankCardNumber": bind_data["bankCardNumber"],
        "phoneNumber": bind_data["phoneNumber"],
        "idCardNumber": bind_data["idCardNumber"],
        "name": bind_data["name"],
    }

    apply_result = api.BindCardApplyService(json=_after_credit_payload(credit_payload, card))
    if not _bind_succeeded(apply_result):
        return apply_result

    confirm = {**card, "verifyCode": verify_code}
    return api.BindCardConfirmService(json=_after_credit_payload(credit_payload, confirm))


def loan_trial_after_credit(
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    trial_data: dict[str, Any],
    *,
    http_client: HttpClient | None = None,
    is_admitted: Callable[[ApiResponse], bool] | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """撞库准入并推送进件，仅在授信通过（状态为 1）后发起借款试算。

    未通过授信时原样返回前序结果，轮询超时抛出 TimeoutError，试算后返回试算响应。

    Args:
        check_payload: 撞库准入接口的完整请求体。
        credit_payload: 授信进件的完整请求体，试算时从 data 中提取授信订单号 creditOrderNo。
        trial_data: 试算业务数据，须包含 loanAmount（借款金额）和 loanPeriod（借款期数）。
            若授信结果中没有有效的 thirdCreditOrderNo（第三方授信订单号），需在此补充。
        http_client: 本次流程共用的 HTTP 客户端，默认创建 loan_market 项目的客户端。
        is_admitted: 接收撞库响应的回调，返回 True 时允许进件，默认根据 data.checkResult 判断。
        max_queries: 授信结果的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。
    """
    api = Open(http_client=http_client)
    credit_result = check_and_push_credit(
        check_payload,
        credit_payload,
        http_client=api.client,
        is_admitted=is_admitted,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result

    third_order_no = credit_result["data"].get("thirdCreditOrderNo") or trial_data.get("thirdCreditOrderNo")
    if not third_order_no:
        raise ValueError("借款试算缺少 thirdCreditOrderNo，请在 trial_data 中提供")

    trial = {
        "creditOrderNo": _credit_order_no(credit_payload["data"]),
        "thirdCreditOrderNo": third_order_no,
        "loanAmount": str(trial_data["loanAmount"]),
        "loanPeriod": str(trial_data["loanPeriod"]),
    }
    return api.LoanTrialService(json=_after_credit_payload(credit_payload, trial))


def loan_apply_after_bind_card(
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    http_client: HttpClient | None = None,
    is_admitted: Callable[[ApiResponse], bool] | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """撞库、进件授信并绑卡，仅在绑卡确认成功后使用本次绑定的银行卡申请提现。

    前序流程未通过时原样返回对应结果，授信轮询超时抛出 TimeoutError。
    提交提现后返回借款申请响应，不代表已放款。

    Args:
        check_payload: 撞库准入接口的完整请求体。
        credit_payload: 授信进件的完整请求体，data 中须包含 creditOrderNo。
        bind_data: 与 bind_card_after_credit 相同的绑卡业务数据，bankCardNumber 用作提现卡号。
        loan_data: 提供 loanOrderNo（借款订单号）、loanAmount（金额）、loanPeriod（期数）、
            loanReason（借款用途）。授信结果未返回 thirdCreditOrderNo 时需在此补充。
        verify_code: 绑卡确认验证码。
        http_client: 本次流程共用的 HTTP 客户端。
        is_admitted: 自定义撞库准入判断，默认根据 data.checkResult 判断。
        max_queries: 授信结果的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。
    """
    api = Open(http_client=http_client)
    result, _ = _submit_loan(
        api, check_payload, credit_payload, bind_data, loan_data,
        verify_code=verify_code, is_admitted=is_admitted, max_queries=max_queries, interval=interval,
    )
    return result


def _submit_loan(
    api: Open,
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    is_admitted: Callable[[ApiResponse], bool] | None,
    max_queries: int,
    interval: float,
) -> tuple[ApiResponse | None, str | None]:
    """返回流程响应和实际提交的借款订单号。未走到提现步骤时订单号为 None。"""
    credit_result = check_and_push_credit(
        check_payload,
        credit_payload,
        http_client=api.client,
        is_admitted=is_admitted,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result, None

    bind_result = _bind_card(api, credit_payload, bind_data, verify_code)
    if not _bind_succeeded(bind_result):
        return bind_result, None

    third_order_no = credit_result["data"].get("thirdCreditOrderNo") or loan_data.get("thirdCreditOrderNo")
    if not third_order_no:
        raise ValueError("提现缺少 thirdCreditOrderNo，请在 loan_data 中提供")

    loan = {
        "creditOrderNo": _credit_order_no(credit_payload["data"]),
        "thirdCreditOrderNo": third_order_no,
        "loanOrderNo": loan_data["loanOrderNo"],
        "loanAmount": str(loan_data["loanAmount"]),
        "loanPeriod": str(loan_data["loanPeriod"]),
        "bankCardNum": bind_data["bankCardNumber"],
        "loanReason": str(loan_data["loanReason"]),
    }
    result = api.LoanApplyService(json=_after_credit_payload(credit_payload, loan))
    return result, loan["loanOrderNo"]


def loan_query_after_apply(
    check_payload: dict[str, Any],
    credit_payload: dict[str, Any],
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    http_client: HttpClient | None = None,
    is_admitted: Callable[[ApiResponse], bool] | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
    until: _StopCondition | None = None,
) -> ApiResponse | None:
    """撞库、授信、绑卡后发起一次提现，再轮询本次借款订单。

    前序流程未通过、提现请求失败或未明确受理时，原样返回对应响应。
    提现响应的 data.status 为 success，或未提供状态但返回了第三方借款订单号时查询。
    仅重复查询，不重复提现。若只需查询已有订单，请使用 OpenQueries.loan_result。

    Args:
        check_payload: 撞库准入接口的完整请求体。
        credit_payload: 授信进件的完整请求体，查询时沿用其渠道和 data 格式。
        bind_data: 本次提现使用的绑卡业务数据。
        loan_data: 与 loan_apply_after_bind_card 相同的提现参数。提现受理后若未返回
            thirdLoanOrderNo（第三方借款订单号），需在此补充，不可用授信订单号代替。
        verify_code: 绑卡确认验证码。
        http_client: 本次流程共用的 HTTP 客户端。
        is_admitted: 自定义撞库准入判断，默认根据 data.checkResult 判断。
        max_queries: 授信和借款各自的最大查询次数，默认各 10 次。
        interval: 查询间隔秒数，默认 5 秒。
        until: 仅用于借款查询，返回 True 时提前结束；未指定时返回最后一次查询响应。
    """
    queries = OpenQueries(http_client, max_queries=max_queries, interval=interval)
    result, loan_order_no = _submit_loan(
        queries.api, check_payload, credit_payload, bind_data, loan_data,
        verify_code=verify_code, is_admitted=is_admitted, max_queries=max_queries, interval=interval,
    )
    if result is None or not loan_order_no or result.status_code != 200:
        return result

    data = result.get("data")
    if not isinstance(data, dict):
        return result
    third_order_no = data.get("thirdLoanOrderNo")
    if "status" in data:
        if data["status"] != "success":
            return result
    elif not third_order_no:
        return result

    third_order_no = third_order_no or loan_data.get("thirdLoanOrderNo")
    if not third_order_no:
        raise ValueError("提现已提交，查询缺少 thirdLoanOrderNo，请核实借款订单号，勿重复提现")

    query = {"loanOrderNo": loan_order_no, "thirdLoanOrderNo": third_order_no}
    return queries.loan_result(_channel_payload(credit_payload, query), until=until)
