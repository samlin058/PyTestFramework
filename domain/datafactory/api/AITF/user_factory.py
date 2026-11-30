from __future__ import annotations

from typing import Any

from domain.assets.api.AITF.function import LoginView
from domain.business.api.AITF.user_biz import create_user as biz_create_user
from service.config import get_project_config
from service.http import HttpClient
from service.utils.random_generator.email_generator import generate_email
from service.utils.random_generator.name_generator import generate_chinese_name
from service.utils.random_generator.string_generator import generate_string

PROJECT = "AITF"
DEFAULT_PASSWORD = "123456"


def get_admin_token(http_client: HttpClient | None = None) -> str:
    """获取管理员 token。"""
    cfg = get_project_config(PROJECT)
    global_var = cfg.get("global_var") or {}
    response = LoginView(http_client=http_client).post(
        account=str(global_var.get("user") or "admin"),
        password=str(global_var.get("password") or DEFAULT_PASSWORD),
    )
    if response.status_code >= 400 or "token" not in response:
        raise RuntimeError(
            f"get_admin_token failed: status={response.status_code} body={response.body}"
        )
    return str(response["token"])


def create_user() -> Any:
    """随机生成一个用户，密码为 123456；返回响应 body。"""
    return biz_create_user(
        account=generate_string(prefix="user_"),
        username=generate_chinese_name(),
        email=generate_email(),
        password=DEFAULT_PASSWORD,
    ).body


if __name__ == "__main__":
    print(get_admin_token())
