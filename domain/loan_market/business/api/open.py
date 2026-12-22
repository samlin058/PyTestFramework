from __future__ import annotations

from typing import Any

import allure

from service.http import ApiResponse, HttpClient, authorization_value


class Open:
    """Open 单接口调用封装（由 asset/api/外部采量方.json.json 生成）。"""

    def __init__(self, http_client: HttpClient | None = None) -> None:
        self.client = http_client or HttpClient(project="loan_market")


    @allure.step("协议查询，接口请求: Open.AgreementService")
    def AgreementService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.AgreementService — POST /test/open/api/getContract（协议查询）。"""
        method = "POST"
        url = "/test/open/api/getContract"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.AgreementService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.UserCheckService")
    def UserCheckService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.UserCheckService — POST /test/open/api/checkUser（准入（撞库））。"""
        method = "POST"
        url = "/test/open/api/checkUser"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.UserCheckService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.CreditApplyAndPushService")
    def CreditApplyAndPushService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.CreditApplyAndPushService — POST /test/open/api/creditApply（进件（授信）推送）。"""
        method = "POST"
        url = "/test/open/api/creditApply"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.CreditApplyAndPushService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.CreditResultQueryService")
    def CreditResultQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: int | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.CreditResultQueryService — POST /test/open/api/creditResult（进件（授信）结果查询）。"""
        method = "POST"
        url = "/test/open/api/creditResult"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.CreditResultQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.BindCardListService")
    def BindCardListService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.BindCardListService — POST /test/open/api/queryBindCard（查询已绑定的银行卡）。"""
        method = "POST"
        url = "/test/open/api/queryBindCard"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.BindCardListService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.BindCardApplyService")
    def BindCardApplyService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.BindCardApplyService — POST /test/open/api/bindCardApply（绑卡申请（发送验证码））。"""
        method = "POST"
        url = "/test/open/api/bindCardApply"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.BindCardApplyService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.BindCardConfirmService")
    def BindCardConfirmService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.BindCardConfirmService — POST /test/open/api/bindCardConfirm（绑卡确认）。"""
        method = "POST"
        url = "/test/open/api/bindCardConfirm"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.BindCardConfirmService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.LoanTrialService")
    def LoanTrialService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.LoanTrialService — POST /test/open/api/loanTrial（借款试算）。"""
        method = "POST"
        url = "/test/open/api/loanTrial"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.LoanTrialService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.LoanApplyService")
    def LoanApplyService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.LoanApplyService — POST /test/open/api/submitLoan（借款申请）。"""
        method = "POST"
        url = "/test/open/api/submitLoan"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.LoanApplyService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.LoanResultQueryService")
    def LoanResultQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.LoanResultQueryService — POST /test/open/api/queryLoan（借款查询）。"""
        method = "POST"
        url = "/test/open/api/queryLoan"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.LoanResultQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.RepayPlanQueryService")
    def RepayPlanQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.RepayPlanQueryService — POST /test/open/api/queryRepayPlan（还款计划查询）。"""
        method = "POST"
        url = "/test/open/api/queryRepayPlan"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.RepayPlanQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.RepayTrialService")
    def RepayTrialService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.RepayTrialService — POST /test/open/api/repayTrial（还款试算）。"""
        method = "POST"
        url = "/test/open/api/repayTrial"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.RepayTrialService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.RepayApplyService")
    def RepayApplyService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.RepayApplyService — POST /test/open/api/submitRepay（还款申请）。"""
        method = "POST"
        url = "/test/open/api/submitRepay"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.RepayApplyService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.RepayResultQueryService")
    def RepayResultQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.RepayResultQueryService — POST /test/open/api/queryRepay（还款结果查询）。"""
        method = "POST"
        url = "/test/open/api/queryRepay"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.RepayResultQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.SupportBankQueryService")
    def SupportBankQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.SupportBankQueryService — POST /test/open/api/supportBank（查询支持的银行机构）。"""
        method = "POST"
        url = "/test/open/api/supportBank"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.SupportBankQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.LimitQueryService")
    def LimitQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: str | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.LimitQueryService — POST /test/open/api/userQuota（额度查询）。"""
        method = "POST"
        url = "/test/open/api/userQuota"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.LimitQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.OpenH5LinkService")
    def OpenH5LinkService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: str | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.OpenH5LinkService — POST /test/open/api/h5Link（查询H5链接）。"""
        method = "POST"
        url = "/test/open/api/h5Link"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.OpenH5LinkService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.BenefitResultQueryService")
    def BenefitResultQueryService(
        self,
        *,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.BenefitResultQueryService — POST /test/open/api/benefitResult（权益结果查询）。"""
        method = "POST"
        url = "/test/open/api/benefitResult"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
        return self.client.send(
            method,
            url,
            name="Open.BenefitResultQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.CreditApplyService")
    def CreditApplyService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: str | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.CreditApplyService — POST /open/api/creditApply（进件）。"""
        method = "POST"
        url = "/open/api/creditApply"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.CreditApplyService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )


    @allure.step("接口请求: Open.LoanListQueryService")
    def LoanListQueryService(
        self,
        *,
        channelCode: str | None = None,
        reqid: str | None = None,
        data: dict[str, Any] | None = None,
        timestamp: float | None = None,
        encryptAesKey: str | None = None,
        sign: str | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = None,
        **kwargs: Any,
    ) -> ApiResponse:
        """调用 Open.LoanListQueryService — POST /test/open/api/loanList（查询借款单）。"""
        method = "POST"
        url = "/test/open/api/loanList"
        default_headers = {"Content-Type": "application/json"}
        merged_headers = {**default_headers, **(headers or {})}
        if token:
            merged_headers["Authorization"] = authorization_value(token)
        path_params = None
        if json is not None:
            payload = json
        else:
            payload = {}
            if channelCode is not None:
                payload["channelCode"] = channelCode
            if reqid is not None:
                payload["reqid"] = reqid
            if data is not None:
                payload["data"] = data
            if timestamp is not None:
                payload["timestamp"] = timestamp
            if encryptAesKey is not None:
                payload["encryptAesKey"] = encryptAesKey
            if sign is not None:
                payload["sign"] = sign
        return self.client.send(
            method,
            url,
            name="Open.LoanListQueryService",
            json=payload,
            path_params=path_params,
            params=params,
            headers=merged_headers,
            **kwargs,
        )
