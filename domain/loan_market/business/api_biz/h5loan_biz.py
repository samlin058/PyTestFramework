from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from time import sleep
from typing import Any, TypeGuard

from jsonpath_ng import parse

from domain.loan_market.business.api import H5Loan
from service.http import ApiResponse, HttpClient

_TASK_STATUS = parse("$.data.status")
_MORE_CREDIT = parse("$.data.moreCredit")
_MORE_FINISHED = parse("$.data.finished")
_BIND_RESULT = parse("$.data.result")
_NEXT_ACTION = parse("$.data.nextAction")
_DEFAULT_MAX_QUERIES = 10
_DEFAULT_INTERVAL = 5
_DEFAULT_REAL_IP = "127.0.0.1"
_DEFAULT_BIND_TYPE = "loan"
_ASSESSMENT_FINISHED = ("SUCCEED", "FAILED")
_BIND_READY = ("VERIFY",)
_BIND_DONE = ("ALREADY_BIND", "BIND_SUCCEED")
_StopCondition = Callable[[ApiResponse], bool]


def _json_path(response: ApiResponse, expression: Any) -> Any:
    """读取响应中的第一个 JSONPath 匹配值，缺失时返回 None。

    Args:
        response: 接口原始响应。
        expression: 已编译的 jsonpath-ng 表达式。

    Returns:
        Any: 第一个匹配值；字段缺失时为 None。
    """
    matches = expression.find(response.body)
    return matches[0].value if matches else None


def _api_ok(response: ApiResponse) -> bool:
    """判断 H5 接口是否返回 HTTP 200 且业务码为成功。

    Args:
        response: 待判断的接口响应。业务成功码按契约视为 0。

    Returns:
        bool: HTTP 与业务码均成功时返回 True。
    """
    if response.status_code != 200 or not isinstance(response.body, dict):
        return False
    code = response.body.get("code")
    return code in (0, "0", None)


def _data(response: ApiResponse | None) -> dict[str, Any] | None:
    """提取响应中的 data 对象。

    Args:
        response: 接口响应；为 None 或 data 不是对象时返回 None。

    Returns:
        dict[str, Any] | None: 响应 data 对象；无法提取时为 None。
    """
    if response is None:
        return None
    data = response.get("data")
    return data if isinstance(data, dict) else None


def _login_headers(x_login_uid: str, headers: dict[str, str] | None, *, real_ip: str | None = None) -> dict[str, str]:
    """组装登录用户请求头，必要时补充授信创建所需的客户端 IP。

    Args:
        x_login_uid: 登录用户标识，写入 X-Login-Uid。
        headers: 调用方额外请求头，可覆盖默认值；None 表示不覆盖。
        real_ip: 授信创建接口需要的 x-real-ip；None 表示不自动补充。

    Returns:
        dict[str, str]: 合并后的请求头，不修改传入对象。
    """
    merged = {"X-Login-Uid": x_login_uid}
    if real_ip is not None:
        merged["x-real-ip"] = real_ip
    merged.update(headers or {})
    return merged


def _assessment_id(response: ApiResponse) -> str | None:
    """从授信任务创建响应中提取评估任务标识。

    Args:
        response: POST /credit-assessment/new 的响应，任务标识位于 data.id。

    Returns:
        str | None: 评估任务标识；缺失时为 None。
    """
    data = _data(response)
    if data is None or data.get("id") in (None, ""):
        return None
    return str(data["id"])


def _task_status(response: ApiResponse) -> str | None:
    """读取授信评估任务状态。

    Args:
        response: GET /credit-assessment/status 的响应。

    Returns:
        str | None: 任务状态字符串；字段缺失时为 None。
    """
    value = _json_path(response, _TASK_STATUS)
    return str(value) if value is not None else None


def _assessment_finished(response: ApiResponse) -> bool:
    """授信评估任务是否到达 SUCCEED 或 FAILED。

    Args:
        response: 授信评估状态查询响应。

    Returns:
        bool: 任务已结束时返回 True。
    """
    return _task_status(response) in _ASSESSMENT_FINISHED


def _more_credit(response: ApiResponse) -> bool:
    """判断授信评估是否走一推多结果页。

    Args:
        response: 授信评估状态查询响应，读取 data.moreCredit。

    Returns:
        bool: 需要走一推多结果页时返回 True。
    """
    return bool(_json_path(response, _MORE_CREDIT))


def _more_result_finished(response: ApiResponse) -> bool:
    """一推多授信结果是否全部完成。

    Args:
        response: 一推多授信结果查询响应。

    Returns:
        bool: data.finished 为 true 时返回 True。
    """
    return _json_path(response, _MORE_FINISHED) is True


def _passed_products(credit_result: ApiResponse) -> list[dict[str, Any]]:
    """收集授信结果中已通过的产品。

    Args:
        credit_result: 单产品 result 或一推多 moreResult 的响应。
            单产品通过时返回仅含该产品的列表；一推多返回 data.list。

    Returns:
        list[dict[str, Any]]: 已通过且带有产品编码的产品列表。
    """
    data = _data(credit_result)
    if data is None:
        return []
    products = data.get("list")
    if isinstance(products, list):
        return [item for item in products if isinstance(item, dict) and item.get("productCode")]
    if str(data.get("status")) == "PASSED" and data.get("productCode"):
        return [data]
    return []


def _credit_approved(result: ApiResponse | None) -> TypeGuard[ApiResponse]:
    """判断授信是否通过，至少存在一个 PASSED 产品。

    Args:
        result: create_and_query_credit 返回的结果响应；前序失败时为 None。

    Returns:
        bool: 至少存在一个通过产品时返回 True。
    """
    return result is not None and _api_ok(result) and bool(_passed_products(result))


def _product_code(credit_result: ApiResponse, explicit: Any = None) -> str:
    """确定后续绑卡、试算或提现使用的产品编码。

    Args:
        credit_result: 已通过的授信结果响应。
        explicit: 调用方指定的产品编码；一推多且通过多个产品时必须提供。

    Returns:
        str: 后续流程使用的产品编码。

    Raises:
        ValueError: 未能唯一确定产品编码时抛出。
    """
    if explicit not in (None, ""):
        return str(explicit)
    products = _passed_products(credit_result)
    codes = [str(item["productCode"]) for item in products]
    unique_codes = list(dict.fromkeys(codes))
    if len(unique_codes) == 1:
        return unique_codes[0]
    raise ValueError("授信通过多个产品，请在业务数据中提供 productCode")


def _bind_result(response: ApiResponse) -> str | None:
    """读取绑卡申请或验卡结果。

    Args:
        response: 绑卡申请或验卡响应，读取 data.result。

    Returns:
        str | None: 绑卡结果编码；字段缺失时为 None。
    """
    value = _json_path(response, _BIND_RESULT)
    return str(value) if value is not None else None


def _card_id(response: ApiResponse) -> int | None:
    """读取绑卡成功后返回的银行卡标识。

    Args:
        response: 绑卡申请或验卡响应，读取 data.cardId。

    Returns:
        int | None: 银行卡标识；尚未返回时为 None。
    """
    data = _data(response)
    if data is None or data.get("cardId") in (None, ""):
        return None
    return int(data["cardId"])


def _bind_done(response: ApiResponse) -> bool:
    """绑卡是否已经完成，含本次成功或此前已绑定。

    Args:
        response: 绑卡申请或验卡响应。

    Returns:
        bool: 已拿到 cardId 且结果为成功或已绑定时返回 True。
    """
    return _api_ok(response) and _bind_result(response) in _BIND_DONE and _card_id(response) is not None


def _apply_accepted(response: ApiResponse) -> bool:
    """提现申请是否受理成功并返回订单标识。

    Args:
        response: POST /order/create 的响应。

    Returns:
        bool: 申请状态为 SUCCESS 且返回 orderId 时为 True。
    """
    data = _data(response)
    return (
        _api_ok(response)
        and data is not None
        and str(data.get("status")) == "SUCCESS"
        and data.get("orderId") not in (None, "")
    )


def _need_card_reconfirm(response: ApiResponse) -> bool:
    """提现响应是否要求继续做二次绑卡确认。

    Args:
        response: 创建借款订单的响应。

    Returns:
        bool: data.nextAction 为 RECONFIRM_CARD 时返回 True。
    """
    return str(_json_path(response, _NEXT_ACTION) or "") == "RECONFIRM_CARD"


def _order_id(response: ApiResponse) -> str | None:
    """提取提现或订单详情中的订单标识。

    Args:
        response: 创建订单或订单详情响应。

    Returns:
        str | None: 订单标识；缺失时为 None。
    """
    data = _data(response)
    if data is None or data.get("orderId") in (None, ""):
        return None
    return str(data["orderId"])


class H5LoanQueries:
    """H5 查询接口的轮询封装，默认查询 10 次，间隔 5 秒。

    各方法首次立即查询，此后仅在两次请求之间等待。
    可传入 until(response) 提前结束，返回满足条件的响应或最后一次响应。
    授信评估状态默认在 SUCCEED 或 FAILED 时结束；一推多结果默认在 finished 为 true 时结束；
    其他查询默认执行指定次数。
    """

    def __init__(
        self,
        http_client: HttpClient | None = None,
        *,
        max_queries: int = _DEFAULT_MAX_QUERIES,
        interval: float = _DEFAULT_INTERVAL,
    ) -> None:
        """初始化查询轮询使用的客户端和默认次数。

        Args:
            http_client: 可复用的 HTTP 客户端，默认 None 时按 loan_market 配置创建。
            max_queries: 最大查询次数，默认 10 次，至少为 1 次。
            interval: 两次查询之间的等待秒数，默认 5 秒，允许为 0。

        Returns:
            None: 客户端和轮询参数保存在当前实例中。

        Raises:
            ValueError: 查询次数不是正整数，或间隔不是非负有限秒数时抛出。
        """
        if not isinstance(max_queries, int) or max_queries < 1:
            raise ValueError("max_queries 必须是正整数")
        if not isfinite(interval) or interval < 0:
            raise ValueError("interval 必须是非负的有限秒数")
        self.api = H5Loan(http_client=http_client)
        self.max_queries = max_queries
        self.interval = interval

    def _poll(self, request: Callable[[], ApiResponse], until: _StopCondition | None) -> ApiResponse:
        """按间隔重复调用查询接口，直到满足停止条件或达到次数上限。

        Args:
            request: 无参查询请求，每次调用返回最新接口响应。
            until: 接收响应的停止条件；None 表示不提前结束。

        Returns:
            ApiResponse: 满足停止条件的响应，或最后一次查询响应。
        """
        result: ApiResponse | None = None
        for attempt in range(self.max_queries):
            if attempt:
                sleep(self.interval)
            result = request()
            if until is not None and until(result):
                break
        assert result is not None
        return result

    def agreement(
        self,
        *,
        x_login_uid: str | None = None,
        until: _StopCondition | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询协议列表。

        Args:
            x_login_uid: 登录用户标识，默认 None 时由 kwargs.headers 提供。
            until: 提前结束条件，默认 None 时查询满次数。
            **kwargs: 透传给 H5Loan.get 的查询参数、请求头和其他选项。

        Returns:
            ApiResponse: 协议查询的最终响应。
        """
        return self._poll(lambda: self.api.get(x_login_uid=x_login_uid, **kwargs), until)

    def assessment_status(
        self,
        *,
        x_login_uid: str,
        id: str,
        until: _StopCondition | None = _assessment_finished,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询授信评估状态。传入 until=None 时不提前结束。

        Args:
            x_login_uid: 登录用户标识。
            id: 授信评估任务标识。
            until: 提前结束条件，默认在任务状态为 SUCCEED 或 FAILED 时停止。
            **kwargs: 透传给 H5Loan.status 的其他选项。

        Returns:
            ApiResponse: 授信评估状态的最终响应。
        """
        return self._poll(lambda: self.api.status(x_login_uid=x_login_uid, id=id, **kwargs), until)

    def credit_result(
        self,
        *,
        x_login_uid: str,
        id: str,
        until: _StopCondition | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询单产品授信结果。

        Args:
            x_login_uid: 登录用户标识。
            id: 授信评估任务标识。
            until: 提前结束条件，默认 None 时查询满次数。
            **kwargs: 透传给 H5Loan.result 的其他选项。

        Returns:
            ApiResponse: 单产品授信结果的最终响应。
        """
        return self._poll(lambda: self.api.result(x_login_uid=x_login_uid, id=id, **kwargs), until)

    def more_result(
        self,
        *,
        x_login_uid: str,
        id: str,
        until: _StopCondition | None = _more_result_finished,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询一推多授信结果。传入 until=None 时不提前结束。

        Args:
            x_login_uid: 登录用户标识。
            id: 授信评估任务标识。
            until: 提前结束条件，默认在 data.finished 为 true 时停止。
            **kwargs: 透传给 H5Loan.moreResult 的其他选项。

        Returns:
            ApiResponse: 一推多授信结果的最终响应。
        """
        return self._poll(lambda: self.api.moreResult(x_login_uid=x_login_uid, id=id, **kwargs), until)

    def support_list(
        self,
        *,
        x_login_uid: str | None = None,
        until: _StopCondition | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询渠道支持的银行卡列表。

        Args:
            x_login_uid: 登录用户标识；该接口封装未单独暴露该参数，因此写入请求头。
            until: 提前结束条件，默认 None 时查询满次数。
            headers: 补充或覆盖请求头。
            **kwargs: 透传给 H5Loan.supportList 的查询参数和其他选项。

        Returns:
            ApiResponse: 支持银行卡列表的最终响应。
        """
        merged = dict(headers or {})
        if x_login_uid is not None:
            merged.setdefault("X-Login-Uid", x_login_uid)
        return self._poll(lambda: self.api.supportList(headers=merged, **kwargs), until)

    def order_detail(
        self,
        *,
        x_login_uid: str,
        order_id: int,
        until: _StopCondition | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """轮询借款订单详情。

        Args:
            x_login_uid: 登录用户标识。
            order_id: 整数类型的订单标识。
            until: 提前结束条件，默认 None 时查询满次数。
            **kwargs: 透传给 H5Loan.detail 的其他选项。

        Returns:
            ApiResponse: 借款订单详情的最终响应。
        """
        return self._poll(lambda: self.api.detail(x_login_uid=x_login_uid, orderId=order_id, **kwargs), until)

    def enum_list(self, *, until: _StopCondition | None = None, **kwargs: Any) -> ApiResponse:
        """轮询借款流程枚举列表。

        Args:
            until: 提前结束条件，默认 None 时查询满次数。
            **kwargs: 透传给 H5Loan.H5借款流程api_get_enum_list 的其他选项。

        Returns:
            ApiResponse: 枚举列表的最终响应。
        """
        return self._poll(lambda: self.api.H5借款流程api_get_enum_list(**kwargs), until)


def create_and_query_credit(
    x_login_uid: str,
    *,
    product_code: str | None = None,
    headers: dict[str, str] | None = None,
    x_real_ip: str = _DEFAULT_REAL_IP,
    http_client: HttpClient | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """创建授信评估任务，轮询至任务结束，再按是否一推多查询授信结果。

    创建失败或未返回任务标识时返回创建响应。任务到达 SUCCEED 或 FAILED 后，
    moreCredit 为 true 时查询 moreResult，否则查询 result。
    查询 max_queries 次仍未到达终态则抛出 TimeoutError。

    Args:
        x_login_uid: 登录用户标识。
        product_code: 指定评估产品编码；None 表示由服务端按默认策略创建任务。
        headers: 补充或覆盖请求头；可覆盖默认的 X-Login-Uid 和 x-real-ip。
        x_real_ip: 创建授信任务需要的客户端 IP，默认 127.0.0.1。
        http_client: 本次流程共用的 HTTP 客户端，默认创建 loan_market 项目的客户端。
        max_queries: 授信状态的最大查询次数，默认 10 次，至少为 1 次。
        interval: 每次授信状态查询前的等待秒数，默认 5 秒。

    Returns:
        ApiResponse | None: 授信结果响应；创建失败时返回创建响应。

    Raises:
        TimeoutError: 授信评估在限定次数内未到达终态时抛出。
        ValueError: 轮询次数或间隔不合法时抛出。
    """
    queries = H5LoanQueries(http_client, max_queries=max_queries, interval=interval)
    api = queries.api
    init_headers = _login_headers(x_login_uid, headers, real_ip=x_real_ip)
    init_json = {"productCode": product_code} if product_code else {}
    init_response = api.init(x_login_uid=x_login_uid, json=init_json, headers=init_headers)
    if not _api_ok(init_response):
        return init_response

    assessment_id = _assessment_id(init_response)
    if not assessment_id:
        return init_response

    sleep(interval)
    status_response = queries.assessment_status(x_login_uid=x_login_uid, id=assessment_id, headers=headers)
    if not _assessment_finished(status_response):
        raise TimeoutError(
            f"授信评估查询 {max_queries} 次仍未到达终态，最后一次 status={_task_status(status_response)!r}"
        )
    if not _api_ok(status_response):
        return status_response

    if _more_credit(status_response):
        return queries.more_result(x_login_uid=x_login_uid, id=assessment_id, headers=headers)
    return api.result(x_login_uid=x_login_uid, id=assessment_id, headers=headers)


def bind_card_after_credit(
    x_login_uid: str,
    bind_data: dict[str, Any],
    *,
    verify_code: str,
    product_code: str | None = None,
    headers: dict[str, str] | None = None,
    x_real_ip: str = _DEFAULT_REAL_IP,
    http_client: HttpClient | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """创建并查询授信，仅在授信通过后完成绑卡。

    未通过授信时原样返回授信结果。绑卡任务创建、申请失败时返回对应响应。
    申请结果为 VERIFY 时提交验证码；已绑定或绑卡成功时直接返回该响应。

    Args:
        x_login_uid: 登录用户标识。
        bind_data: 绑卡业务数据，须包含 cardNo（银行卡号）和 mobile（预留手机号）。
            可包含 productCode、cardBindType（默认 loan）和 orderNo。
        verify_code: 验卡验证码。
        product_code: 创建授信任务时指定的产品编码，默认 None 由服务端决定。
        headers: 补充或覆盖请求头。
        x_real_ip: 创建授信任务需要的客户端 IP，默认 127.0.0.1。
        http_client: 本次流程共用的 HTTP 客户端。
        max_queries: 授信状态的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。

    Returns:
        ApiResponse | None: 绑卡最终响应；授信未通过时返回授信结果。

    Raises:
        TimeoutError: 授信评估在限定次数内未到达终态时抛出。
        ValueError: 无法唯一确定产品编码，或轮询参数不合法时抛出。
    """
    api = H5Loan(http_client=http_client)
    credit_result = create_and_query_credit(
        x_login_uid,
        product_code=product_code,
        headers=headers,
        x_real_ip=x_real_ip,
        http_client=api.client,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result
    return _bind_card(api, x_login_uid, credit_result, bind_data, verify_code, headers=headers)


def _bind_card(
    api: H5Loan,
    x_login_uid: str,
    credit_result: ApiResponse,
    bind_data: dict[str, Any],
    verify_code: str,
    *,
    headers: dict[str, str] | None,
) -> ApiResponse:
    """授信通过后创建绑卡任务并申请绑卡，需要验卡时提交验证码。

    Args:
        api: 本次流程共用的 H5 接口封装。
        x_login_uid: 登录用户标识。
        credit_result: 已通过的授信结果，用于补齐产品编码。
        bind_data: 绑卡业务数据。
        verify_code: 验卡验证码。
        headers: 补充或覆盖请求头。

        Returns:
            ApiResponse: 绑卡申请或验卡的最终响应。

        Raises:
            ValueError: 无法唯一确定产品编码时抛出。
    """
    product_code = _product_code(credit_result, bind_data.get("productCode"))
    card_bind_type = str(bind_data.get("cardBindType") or _DEFAULT_BIND_TYPE)
    init_response = api.initBindCardTask(
        x_login_uid=x_login_uid,
        cardNo=str(bind_data["cardNo"]),
        mobile=str(bind_data["mobile"]),
        productCode=product_code,
        cardBindType=card_bind_type,
        orderNo=None if bind_data.get("orderNo") in (None, "") else str(bind_data["orderNo"]),
        headers=headers,
    )
    if not _api_ok(init_response):
        return init_response

    init_data = _data(init_response) or {}
    task_id = init_data.get("taskId")
    if not task_id:
        return init_response

    apply_response = api.bindCardApply(
        x_login_uid=x_login_uid,
        productCode=product_code,
        cardNo=str(bind_data["cardNo"]),
        mobile=str(bind_data["mobile"]),
        cardBindType=card_bind_type,
        orderNo=None,
        taskId=str(task_id),
        headers=headers,
    )
    if not _api_ok(apply_response):
        return apply_response

    apply_result = _bind_result(apply_response)
    if apply_result in _BIND_DONE:
        return apply_response
    if apply_result not in _BIND_READY:
        return apply_response
    return api.verifyCard(taskId=str(task_id), verifyCode=verify_code, headers=headers)


def loan_trial_after_credit(
    x_login_uid: str,
    trial_data: dict[str, Any],
    *,
    product_code: str | None = None,
    headers: dict[str, str] | None = None,
    x_real_ip: str = _DEFAULT_REAL_IP,
    http_client: HttpClient | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """创建并查询授信，仅在授信通过后发起借款试算。

    未通过授信时原样返回授信结果，轮询超时抛出 TimeoutError，试算后返回试算响应。

    Args:
        x_login_uid: 登录用户标识。
        trial_data: 试算业务数据，须包含 loanAmt（借款金额，分）和 periods（借款期数）。
            可包含 productCode 和 benefit（是否勾选权益，默认不传）。
        product_code: 创建授信任务时指定的产品编码，默认 None 由服务端决定。
        headers: 补充或覆盖请求头。
        x_real_ip: 创建授信任务需要的客户端 IP，默认 127.0.0.1。
        http_client: 本次流程共用的 HTTP 客户端。
        max_queries: 授信状态的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。

    Returns:
        ApiResponse | None: 试算响应；授信未通过时返回授信结果。

    Raises:
        TimeoutError: 授信评估在限定次数内未到达终态时抛出。
        ValueError: 无法唯一确定产品编码，或轮询参数不合法时抛出。
    """
    api = H5Loan(http_client=http_client)
    credit_result = create_and_query_credit(
        x_login_uid,
        product_code=product_code,
        headers=headers,
        x_real_ip=x_real_ip,
        http_client=api.client,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result

    payload: dict[str, Any] = {
        "loanAmt": int(trial_data["loanAmt"]),
        "periods": int(trial_data["periods"]),
        "productCode": _product_code(credit_result, trial_data.get("productCode")),
    }
    if "benefit" in trial_data:
        payload["benefit"] = bool(trial_data["benefit"])
    return api.planCalculate(x_login_uid=x_login_uid, json=payload, headers=headers)


def loan_apply_after_bind_card(
    x_login_uid: str,
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    product_code: str | None = None,
    headers: dict[str, str] | None = None,
    x_real_ip: str = _DEFAULT_REAL_IP,
    http_client: HttpClient | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
) -> ApiResponse | None:
    """授信、绑卡后使用本次绑定的银行卡申请提现。

    前序流程未通过时原样返回对应结果，授信轮询超时抛出 TimeoutError。
    提现响应要求二次绑卡确认时，使用 verify_code 调用确认接口。
    提交提现后返回借款申请或二次绑卡确认响应，不代表已放款。

    Args:
        x_login_uid: 登录用户标识。
        bind_data: 与 bind_card_after_credit 相同的绑卡业务数据。
        loan_data: 须包含 loanAmt（金额，分）、periods（期数）和 usage（借款用途编码）。
            可包含 productCode、benefit（默认 False）、orderNo、smsCode 和 cardId。
        verify_code: 绑卡验卡验证码；提现需要二次绑卡确认时复用该验证码。
        product_code: 创建授信任务时指定的产品编码。
        headers: 补充或覆盖请求头。
        x_real_ip: 创建授信任务需要的客户端 IP，默认 127.0.0.1。
        http_client: 本次流程共用的 HTTP 客户端。
        max_queries: 授信状态的最大查询次数，默认 10 次。
        interval: 每次授信查询前的等待秒数，默认 5 秒。

    Returns:
        ApiResponse | None: 提现或二次绑卡确认响应；前序未通过时返回对应结果。

    Raises:
        TimeoutError: 授信评估在限定次数内未到达终态时抛出。
        ValueError: 无法唯一确定产品编码，或轮询参数不合法时抛出。
    """
    api = H5Loan(http_client=http_client)
    result, _ = _submit_loan(
        api,
        x_login_uid,
        bind_data,
        loan_data,
        verify_code=verify_code,
        product_code=product_code,
        headers=headers,
        x_real_ip=x_real_ip,
        max_queries=max_queries,
        interval=interval,
    )
    return result


def _submit_loan(
    api: H5Loan,
    x_login_uid: str,
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    product_code: str | None,
    headers: dict[str, str] | None,
    x_real_ip: str,
    max_queries: int,
    interval: float,
) -> tuple[ApiResponse | None, str | None]:
    """完成授信、绑卡和提现，返回流程响应及受理成功后的订单标识。

    Args:
        api: 本次流程共用的 H5 接口封装。
        x_login_uid: 登录用户标识。
        bind_data: 绑卡业务数据。
        loan_data: 提现业务数据。
        verify_code: 验卡及二次绑卡确认验证码。
        product_code: 创建授信任务时指定的产品编码。
        headers: 补充或覆盖请求头。
        x_real_ip: 创建授信任务需要的客户端 IP。
        max_queries: 授信状态的最大查询次数。
        interval: 查询间隔秒数。

        Returns:
            tuple[ApiResponse | None, str | None]: 流程最终响应；未拿到订单标识时第二项为 None。

        Raises:
            TimeoutError: 授信评估在限定次数内未到达终态时抛出。
            ValueError: 无法唯一确定产品编码时抛出。
    """
    credit_result = create_and_query_credit(
        x_login_uid,
        product_code=product_code,
        headers=headers,
        x_real_ip=x_real_ip,
        http_client=api.client,
        max_queries=max_queries,
        interval=interval,
    )
    if not _credit_approved(credit_result):
        return credit_result, None

    bind_result = _bind_card(api, x_login_uid, credit_result, bind_data, verify_code, headers=headers)
    if not _bind_done(bind_result):
        return bind_result, None

    card_id = loan_data.get("cardId", _card_id(bind_result))
    payload: dict[str, Any] = {
        "loanAmt": int(loan_data["loanAmt"]),
        "periods": int(loan_data["periods"]),
        "usage": str(loan_data["usage"]),
        "productCode": _product_code(credit_result, loan_data.get("productCode") or bind_data.get("productCode")),
        "cardId": int(card_id),
        "benefit": bool(loan_data.get("benefit", False)),
    }
    if loan_data.get("orderNo") not in (None, ""):
        payload["orderNo"] = str(loan_data["orderNo"])
    if loan_data.get("smsCode") not in (None, ""):
        payload["smsCode"] = str(loan_data["smsCode"])

    apply_response = api.create(x_login_uid=x_login_uid, json=payload, headers=headers)
    if not _apply_accepted(apply_response):
        return apply_response, None

    order_id = _order_id(apply_response)
    if _need_card_reconfirm(apply_response):
        confirm_response = api.cardReconfirm(orderId=order_id, verifyCode=verify_code, headers=headers)
        if not _api_ok(confirm_response):
            return confirm_response, order_id
        return confirm_response, order_id
    return apply_response, order_id


def loan_query_after_apply(
    x_login_uid: str,
    bind_data: dict[str, Any],
    loan_data: dict[str, Any],
    *,
    verify_code: str,
    product_code: str | None = None,
    headers: dict[str, str] | None = None,
    x_real_ip: str = _DEFAULT_REAL_IP,
    http_client: HttpClient | None = None,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    interval: float = _DEFAULT_INTERVAL,
    until: _StopCondition | None = None,
) -> ApiResponse | None:
    """授信、绑卡后发起一次提现，再轮询本次借款订单详情。

    前序流程未通过、提现请求失败或未明确受理时，原样返回对应响应。
    仅重复查询订单详情，不重复提现。若只需查询已有订单，请使用 H5LoanQueries.order_detail。

    Args:
        x_login_uid: 登录用户标识。
        bind_data: 本次提现使用的绑卡业务数据。
        loan_data: 与 loan_apply_after_bind_card 相同的提现参数。
        verify_code: 绑卡验卡及二次绑卡确认验证码。
        product_code: 创建授信任务时指定的产品编码。
        headers: 补充或覆盖请求头。
        x_real_ip: 创建授信任务需要的客户端 IP，默认 127.0.0.1。
        http_client: 本次流程共用的 HTTP 客户端。
        max_queries: 授信状态和订单详情各自的最大查询次数，默认各 10 次。
        interval: 查询间隔秒数，默认 5 秒。
        until: 仅用于订单详情查询，返回 True 时提前结束；未指定时返回最后一次查询响应。

    Returns:
        ApiResponse | None: 订单详情查询响应；前序未完成时返回对应结果。

    Raises:
        TimeoutError: 授信评估在限定次数内未到达终态时抛出。
        ValueError: 无法唯一确定产品编码，或轮询参数不合法时抛出。
    """
    queries = H5LoanQueries(http_client, max_queries=max_queries, interval=interval)
    result, order_id = _submit_loan(
        queries.api,
        x_login_uid,
        bind_data,
        loan_data,
        verify_code=verify_code,
        product_code=product_code,
        headers=headers,
        x_real_ip=x_real_ip,
        max_queries=max_queries,
        interval=interval,
    )
    if result is None or not order_id or not _api_ok(result):
        return result
    return queries.order_detail(
        x_login_uid=x_login_uid,
        order_id=int(order_id),
        until=until,
        headers=headers,
    )
