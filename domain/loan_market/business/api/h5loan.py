from __future__ import annotations

from typing import Any

import allure
from requests.structures import CaseInsensitiveDict

from service.http import ApiResponse, HttpClient


def _fields(**values: Any) -> dict[str, Any]:
    """筛选已提供的非空字段，保留零值、空串和布尔假值。

    Args:
        **values: 以接口原始字段名为键的查询参数或请求体字段，None 表示未提供。

    Returns:
        dict[str, Any]: 可用于组装查询参数或 JSON 对象的字段字典。
    """
    return {key: value for key, value in values.items() if value is not None}


def _headers(
    headers: dict[str, str] | None,
    x_login_uid: str | None = None,
    *,
    is_json: bool = False,
) -> dict[str, str]:
    """组装 H5 请求头，允许调用方不区分大小写地覆盖默认值。

    Args:
        headers: 调用方提供的请求头键值对，None 表示不覆盖默认值。
        x_login_uid: 登录用户标识，默认 None 时不自动添加 X-Login-Uid。
        is_json: 是否声明 JSON 请求体，默认 False 用于不带请求体的接口。

    Returns:
        dict[str, str]: 独立的请求头字典，不修改传入对象。
    """
    merged = CaseInsensitiveDict()
    if is_json:
        merged["Content-Type"] = "application/json"
    if x_login_uid is not None:
        merged["X-Login-Uid"] = x_login_uid
    merged.update(headers or {})
    return dict(merged)


class H5Loan:
    """封装 asset/api/H5借款流程api.json 中的授信、绑卡、借款和还款单接口。

    Attributes:
        client: 负责向 loan_market 服务发送请求并返回原始接口响应的 HTTP 客户端。
    """

    def __init__(self, http_client: HttpClient | None = None) -> None:
        """初始化 H5 借款接口使用的客户端。

        Args:
            http_client: 可复用的 HTTP 客户端，默认 None 时按 loan_market 配置创建。

        Returns:
            None: 客户端保存在当前实例中。
        """
        self.client = http_client if http_client is not None else HttpClient(project="loan_market")

    @allure.step("协议查询，接口请求: H5Loan.get")
    def get(
        self,
        *,
        x_login_uid: str | None = None,
        noStoreTimeStamp: str | None = None,
        typeList: str | None = None,
        productCode: str | None = None,
        loanCardId: str | None = None,
        periods: str | None = None,
        loanAmt: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询指定产品及借款条件下的协议列表（GET /agreement/list）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            noStoreTimeStamp: 防缓存时间戳，默认 None 不传。
            typeList: 协议类型字符串，默认 None 不限定类型。
            productCode: 产品编码，默认 None 不传。
            loanCardId: 借款银行卡标识，默认 None 不传。
            periods: 借款期数字符串，默认 None 不传。
            loanAmt: 借款金额字符串，默认 None 不传。
            params: 补充或覆盖同名查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 协议查询的原始响应。
        """
        query = _fields(
            noStoreTimeStamp=noStoreTimeStamp, typeList=typeList, productCode=productCode,
            loanCardId=loanCardId, periods=periods, loanAmt=loanAmt,
        )
        return self.client.send(
            "GET", "/agreement/list", name="H5Loan.get",
            params=query | (params or {}), headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("授信任务创建，接口请求: H5Loan.init")
    def init(
        self,
        *,
        x_login_uid: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """创建授信评估任务（POST /credit-assessment/new）。

        Args:
            x_login_uid: 可选登录用户标识，默认 None 不自动添加 X-Login-Uid。
            json: 完整 JSON 对象或数组，默认 None 时按契约发送空对象。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 授信任务创建的原始响应。
        """
        return self.client.send(
            "POST", "/credit-assessment/new", name="H5Loan.init",
            json=json if json is not None else {}, params=params,
            headers=_headers(headers, x_login_uid, is_json=True), **kwargs,
        )

    @allure.step("授信评估查询，接口请求: H5Loan.status")
    def status(
        self,
        *,
        x_login_uid: str | None = None,
        id: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询授信评估状态（GET /credit-assessment/status）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            id: 授信任务标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 包含评估状态及一推多标识的原始响应。
        """
        return self.client.send(
            "GET", "/credit-assessment/status", name="H5Loan.status",
            params=_fields(id=id) | (params or {}), headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("授信结果查询，接口请求: H5Loan.result")
    def result(
        self,
        *,
        x_login_uid: str | None = None,
        id: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询授信结果（GET /credit-assessment/result）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            id: 授信任务标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 授信结果的原始响应。
        """
        return self.client.send(
            "GET", "/credit-assessment/result", name="H5Loan.result",
            params=_fields(id=id) | (params or {}), headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("一推多授信结果查询，接口请求: H5Loan.moreResult")
    def moreResult(
        self,
        *,
        x_login_uid: str | None = None,
        id: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询一推多页面的授信结果（GET /credit-assessment/moreResult）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            id: 授信任务标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 多产品授信结果及完成状态的原始响应。
        """
        return self.client.send(
            "GET", "/credit-assessment/moreResult", name="H5Loan.moreResult",
            params=_fields(id=id) | (params or {}), headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("校验银行卡是否支持，接口请求: H5Loan.check")
    def check(
        self,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """校验银行卡是否受支持（POST /card/check），契约未声明请求体。

        Args:
            params: 附加查询键值对，默认 None 不追加。
            headers: 自定义请求头键值对，默认 None 不追加。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 银行卡支持情况的原始响应。
        """
        return self.client.send(
            "POST", "/card/check", name="H5Loan.check",
            params=params, headers=_headers(headers), **kwargs,
        )

    @allure.step("创建借款订单，接口请求: H5Loan.create")
    def create(
        self,
        *,
        x_login_uid: str | None = None,
        loanAmt: int | None = None,
        periods: int | None = None,
        usage: str | None = None,
        productCode: str | None = None,
        cardId: int | None = None,
        benefit: bool | None = None,
        orderNo: str | None = None,
        smsCode: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """提交提现申请并创建借款订单（POST /order/create）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            loanAmt: 必填借款金额，默认 None 时由 json 提供。
            periods: 必填借款期数，默认 None 时由 json 提供。
            usage: 必填借款用途编码，默认 None 时由 json 提供。
            productCode: 必填产品编码，默认 None 时由 json 提供。
            cardId: 必填银行卡标识，默认 None 时由 json 提供。
            benefit: 必填权益勾选状态，默认 None 时由 json 提供。
            orderNo: 订单编号，默认 None 不传。
            smsCode: 短信验证码，默认 None 不传。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 借款订单创建的原始响应。
        """
        payload = json if json is not None else _fields(
            loanAmt=loanAmt, periods=periods, usage=usage, productCode=productCode,
            cardId=cardId, benefit=benefit, orderNo=orderNo, smsCode=smsCode,
        )
        return self.client.send(
            "POST", "/order/create", name="H5Loan.create",
            json=payload, params=params, headers=_headers(headers, x_login_uid, is_json=True), **kwargs,
        )

    @allure.step("订单申请二次绑卡确认，接口请求: H5Loan.cardReconfirm")
    def cardReconfirm(
        self,
        *,
        orderId: str | None = None,
        verifyCode: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """确认借款订单的二次绑卡（POST /order/create/card-reconfirm）。

        Args:
            orderId: 必填订单标识，默认 None 时由 json 提供。
            verifyCode: 必填绑卡验证码，默认 None 时由 json 提供。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 二次绑卡确认的原始响应。
        """
        payload = json if json is not None else _fields(orderId=orderId, verifyCode=verifyCode)
        return self.client.send(
            "POST", "/order/create/card-reconfirm", name="H5Loan.cardReconfirm",
            json=payload, params=params, headers=_headers(headers, is_json=True), **kwargs,
        )

    @allure.step("还款试算，接口请求: H5Loan.repayablePeriod")
    def repayablePeriod(
        self,
        *,
        x_login_uid: str | None = None,
        orderId: str | None = None,
        settleAll: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询还款试算信息（GET /order/repay/cashier-info）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            orderId: 订单标识字符串，默认 None 不传。
            settleAll: 是否全部结清的字符串标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 还款试算的原始响应。
        """
        query = _fields(orderId=orderId, settleAll=settleAll)
        return self.client.send(
            "GET", "/order/repay/cashier-info", name="H5Loan.repayablePeriod",
            params=query | (params or {}), headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("订单还款，接口请求: H5Loan.payment")
    def payment(
        self,
        *,
        orderId: str | None = None,
        cardId: int | None = None,
        periods: int | None = None,
        settleAll: bool | None = None,
        repayAmt: int | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """提交订单还款请求（POST /order/repay/payment）。

        Args:
            orderId: 必填订单标识，默认 None 时由 json 提供。
            cardId: 必填还款银行卡标识，默认 None 时由 json 提供。
            periods: 必填还款期数，默认 None 时由 json 提供。
            settleAll: 必填是否全部结清标识，默认 None 时由 json 提供。
            repayAmt: 必填还款金额，默认 None 时由 json 提供。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 还款申请的原始响应。
        """
        payload = json if json is not None else _fields(
            orderId=orderId, cardId=cardId, periods=periods, settleAll=settleAll, repayAmt=repayAmt,
        )
        return self.client.send(
            "POST", "/order/repay/payment", name="H5Loan.payment",
            json=payload, params=params, headers=_headers(headers, is_json=True), **kwargs,
        )

    @allure.step("借款试算，接口请求: H5Loan.planCalculate")
    def planCalculate(
        self,
        *,
        x_login_uid: str | None = None,
        loanAmt: int | None = None,
        periods: int | None = None,
        productCode: str | None = None,
        benefit: bool | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """按产品、金额和期数试算借款计划（POST /order/repay/plan-calculate2）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            loanAmt: 必填借款金额，默认 None 时由 json 提供。
            periods: 必填借款期数，默认 None 时由 json 提供。
            productCode: 必填产品编码，默认 None 时由 json 提供。
            benefit: 仅在文档请求示例中出现的权益勾选标识，默认 None 不传。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 借款试算的原始响应。
        """
        payload = json if json is not None else _fields(
            loanAmt=loanAmt, periods=periods, productCode=productCode, benefit=benefit,
        )
        return self.client.send(
            "POST", "/order/repay/plan-calculate2", name="H5Loan.planCalculate",
            json=payload, params=params, headers=_headers(headers, x_login_uid, is_json=True), **kwargs,
        )

    @allure.step("订单还款计划查询，接口请求: H5Loan.myRepayPlan")
    def myRepayPlan(
        self,
        *,
        x_login_uid: str | None = None,
        orderId: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询订单还款计划（GET /order/repay/my-repay-plan）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            orderId: 订单标识字符串，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 订单还款计划的原始响应。
        """
        return self.client.send(
            "GET", "/order/repay/my-repay-plan", name="H5Loan.myRepayPlan",
            params=_fields(orderId=orderId) | (params or {}),
            headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("获取渠道支持的银行卡列表，接口请求: H5Loan.supportList")
    def supportList(
        self,
        *,
        productCode: str | None = None,
        uid: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询渠道支持的银行卡列表（GET /card/support-list）。

        Args:
            productCode: 产品编码，默认 None 不传。
            uid: 查询参数中的用户标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 请求头键值对，默认 None 不追加。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 支持的银行卡列表的原始响应。
        """
        return self.client.send(
            "GET", "/card/support-list", name="H5Loan.supportList",
            params=_fields(productCode=productCode, uid=uid) | (params or {}),
            headers=_headers(headers), **kwargs,
        )

    @allure.step("借款订单详情，接口请求: H5Loan.detail")
    def detail(
        self,
        *,
        x_login_uid: str | None = None,
        orderId: int | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """查询借款订单详情（GET /order/detail）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            orderId: 整数类型的订单标识，默认 None 不传。
            params: 补充或覆盖查询字段的键值对，默认 None 不覆盖。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 借款订单详情的原始响应。
        """
        return self.client.send(
            "GET", "/order/detail", name="H5Loan.detail",
            params=_fields(orderId=orderId) | (params or {}),
            headers=_headers(headers, x_login_uid), **kwargs,
        )

    @allure.step("创建绑卡任务，接口请求: H5Loan.initBindCardTask")
    def initBindCardTask(
        self,
        *,
        x_login_uid: str | None = None,
        cardNo: str | None = None,
        mobile: str | None = None,
        productCode: str | None = None,
        cardBindType: str | None = None,
        orderNo: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """为指定产品创建绑卡任务（POST /card/init-card-task）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            cardNo: 必填银行卡号，默认 None 时由 json 提供。
            mobile: 必填手机号，默认 None 时由 json 提供。
            productCode: 必填产品编码，默认 None 时由 json 提供。
            cardBindType: 必填绑卡类型，默认 None 时由 json 提供。
            orderNo: 必填订单编号字符串，默认 None 时由 json 提供。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 绑卡任务创建的原始响应。
        """
        payload = json if json is not None else _fields(
            cardNo=cardNo, mobile=mobile, productCode=productCode,
            cardBindType=cardBindType, orderNo=orderNo,
        )
        return self.client.send(
            "POST", "/card/init-card-task", name="H5Loan.initBindCardTask",
            json=payload, params=params, headers=_headers(headers, x_login_uid, is_json=True), **kwargs,
        )

    @allure.step("绑卡申请，接口请求: H5Loan.bindCardApply")
    def bindCardApply(
        self,
        *,
        x_login_uid: str | None = None,
        productCode: str | None = None,
        cardNo: str | None = None,
        mobile: str | None = None,
        cardBindType: str | None = None,
        orderNo: None = None,
        taskId: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """使用绑卡任务标识提交申请（POST /card/bind-card-apply）。

        Args:
            x_login_uid: 必填登录用户标识，默认 None 时由 headers 提供 X-Login-Uid。
            productCode: 必填产品编码，默认 None 时由 json 提供。
            cardNo: 必填银行卡号，默认 None 时由 json 提供。
            mobile: 必填手机号，默认 None 时由 json 提供。
            cardBindType: 必填绑卡类型，默认 None 时由 json 提供。
            orderNo: 契约要求字段存在且值为 null，默认 None 按 JSON 空值发送。
            taskId: 必填绑卡任务标识，默认 None 时由 json 提供。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 绑卡申请的原始响应。
        """
        if json is not None:
            payload = json
        else:
            payload = _fields(
                productCode=productCode, cardNo=cardNo, mobile=mobile,
                cardBindType=cardBindType, taskId=taskId,
            )
            payload["orderNo"] = orderNo
        return self.client.send(
            "POST", "/card/bind-card-apply", name="H5Loan.bindCardApply",
            json=payload, params=params, headers=_headers(headers, x_login_uid, is_json=True), **kwargs,
        )

    @allure.step("验卡，接口请求: H5Loan.verifyCard")
    def verifyCard(
        self,
        *,
        taskId: str | None = None,
        verifyCode: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """提交绑卡任务的验证码（POST /card/verify）。

        Args:
            taskId: 必填绑卡任务标识，默认 None 时由 json 提供。
            verifyCode: 必填验证码，默认 None 时由 json 提供。
            json: 完整 JSON 对象或数组，优先于分字段入参，默认 None 时按字段组装。
            params: 附加查询键值对，默认 None 不追加。
            headers: 补充或覆盖请求头的键值对，默认 None 不覆盖。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 验卡结果的原始响应。
        """
        payload = json if json is not None else _fields(taskId=taskId, verifyCode=verifyCode)
        return self.client.send(
            "POST", "/card/verify", name="H5Loan.verifyCard",
            json=payload, params=params, headers=_headers(headers, is_json=True), **kwargs,
        )

    @allure.step("获取枚举列表，接口请求: H5Loan.H5借款流程api_get_enum_list")
    def H5借款流程api_get_enum_list(
        self,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """获取借款流程使用的业务枚举列表（GET /enum/list）。

        Args:
            params: 附加查询键值对，默认 None 不追加。
            headers: 自定义请求头键值对，默认 None 不追加。
            **kwargs: 透传给 HTTP 客户端的选项，如超时时间。

        Returns:
            ApiResponse: 业务枚举列表的原始响应。
        """
        return self.client.send(
            "GET", "/enum/list", name="H5Loan.H5借款流程api_get_enum_list",
            params=params, headers=_headers(headers), **kwargs,
        )
