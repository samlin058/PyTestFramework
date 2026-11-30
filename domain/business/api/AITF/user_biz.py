from __future__ import annotations

from domain.assets.api.AITF.function import LoginView, UserViewSet
from service.http import ApiResponse, HttpClient
from service.utils.random_generator import *


def create_user(
    account: str,
    username: str,
    email: str,
    password: str,
    *,
    token: str | None = None,
    http_client: HttpClient | None = None,
) -> ApiResponse:
    """创建新用户。

    可不传 token（内部登录 admin）；也可注入已有 token / http_client。
    """
    if token is None:
        token = LoginView(http_client=http_client).post(
            account="admin",
            password="123456",
        )["token"]
    return UserViewSet(http_client=http_client).create(
        token=token,
        account=account,
        username=username,
        email=email,
        password=password,
    )


if __name__ == "__main__":
    # 独立调试：python -m domain.business.api.AITF.user_biz
    response = create_user(
        account=generate_string(prefix="user_"),
        username=generate_chinese_name(),
        email=generate_email(),
        password="123456",
    )
    print(f"status={response.status_code}, body={response.body}")
