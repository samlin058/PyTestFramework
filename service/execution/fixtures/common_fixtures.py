from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any

import pytest

from service.config import get_config, get_project_config, resolve_project_name
from service.database import DatabaseClient


@pytest.fixture
def project_name(request: pytest.FixtureRequest) -> str:
    """从当前用例路径解析项目名（testCases/<project>/...）。

    Args:
        request: 当前用例的 pytest 请求对象，用于读取用例文件路径。

    Returns:
        str: 用例所属项目名。
    """
    return resolve_project_name(request.path)


@pytest.fixture
def project_config(project_name: str) -> dict[str, Any]:
    """返回当前用例所属项目的合并配置。

    Args:
        project_name: 当前用例所属项目名。

    Returns:
        dict[str, Any]: defaults 与项目配置合并后的结果。
    """
    return get_project_config(project_name)


@pytest.fixture(scope="session")
def env_config() -> dict[str, Any]:
    """返回当前环境完整配置（含 defaults / projects）。

    Returns:
        dict[str, Any]: 当前 ENV 对应的完整配置字典。
    """
    return get_config()


@pytest.fixture(scope="session")
def _db_clients() -> dict[str, DatabaseClient]:
    """按项目缓存 DatabaseClient，会话结束统一关闭。

    Returns:
        dict[str, DatabaseClient]: 项目名到数据库客户端的缓存；会话结束时关闭全部连接。
    """
    clients: dict[str, DatabaseClient] = {}
    yield clients
    for client in clients.values():
        client.close()


@pytest.fixture
def db(project_name: str, project_config: dict[str, Any], _db_clients: dict[str, DatabaseClient]):
    """按项目获取数据库客户端；未启用时为 no-op。

    Args:
        project_name: 当前用例所属项目名，用作客户端缓存键。
        project_config: 当前项目合并配置，其中 ``db`` 为数据库连接信息。
        _db_clients: 会话级数据库客户端缓存。

    Returns:
        DatabaseClient: 当前项目的数据库客户端；未启用时仍返回客户端对象。
    """
    if project_name not in _db_clients:
        client = DatabaseClient(project_config.get("db"))
        if client.enabled:
            client.connect()
        _db_clients[project_name] = client
    return _db_clients[project_name]


@pytest.fixture
def user_factory(project_name: str) -> ModuleType:
    """按当前用例所属项目加载造数模块。

    Args:
        project_name: 从用例路径解析出的项目名，对应
            ``domain.<项目>/datafactory/api/user_factory.py``。

    Returns:
        ModuleType: 当前项目的造数模块，供用例调用其中的造数方法。

    Raises:
        pytest.UsageError: 项目尚未提供 ``user_factory`` 模块时抛出。
    """
    module_name = f"domain.{project_name}.datafactory.api.user_factory"
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        raise pytest.UsageError(
            f"项目 {project_name!r} 未提供造数模块 {module_name}"
        ) from exc
