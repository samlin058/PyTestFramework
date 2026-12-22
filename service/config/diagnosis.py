from __future__ import annotations

import os
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from service.utils.path_util import PROJECT_ROOT

SECRETS_PATH = PROJECT_ROOT / "service" / "config" / "diagnosis.secrets.yaml"

_DEFAULT_DIAGNOSIS: dict[str, Any] = {
    "backend": {
        "source_dir": "",
        "branch": "",
        "commit": "",
    },
    "ssh": {
        "host": "",
        "port": 22,
        "user": "",
        "auth": "key",
        "key_path": "",
        "password_env": "",
        "passphrase_env": "",
    },
    "logs": {
        "dirs": [],
        "timezone": "Asia/Shanghai",
        "window_seconds": 30,
    },
    "db": {},
}


def _load_dotenv() -> None:
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        return
    try:
        from dotenv import load_dotenv
    except Exception:
        return
    load_dotenv(env_file, override=False)


def _load_secrets() -> dict[str, Any]:
    if not SECRETS_PATH.exists():
        return {}
    try:
        data = yaml.safe_load(SECRETS_PATH.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def _secret_from_env(name: str) -> str:
    if not name:
        return ""
    return (os.getenv(name) or "").strip()


def _project_secrets(project: str, secrets: dict[str, Any]) -> dict[str, Any]:
    projects = secrets.get("projects") or {}
    raw = projects.get(project) or {}
    return raw if isinstance(raw, dict) else {}


def get_diagnosis_config(project: str) -> dict[str, Any]:
    """Load diagnosis settings for one project, with secrets resolved but not logged."""
    _load_dotenv()
    from service.config.settings import get_project_config

    project_cfg = get_project_config(project)
    diagnosis = _merge(_DEFAULT_DIAGNOSIS, project_cfg.get("diagnosis") or {})
    backend = diagnosis.setdefault("backend", {})
    if not str(backend.get("source_dir") or "").strip():
        backend["source_dir"] = f"domain/{project}/backend"

    source_dir = Path(str(backend.get("source_dir") or ""))
    if not source_dir.is_absolute():
        source_dir = PROJECT_ROOT / source_dir
    backend["source_dir"] = str(source_dir)

    secrets = _project_secrets(project, _load_secrets())
    ssh = diagnosis.setdefault("ssh", {})
    ssh_password = (
        _secret_from_env(str(ssh.get("password_env") or ""))
        or _secret_from_env(f"DIAG_{project}_SSH_PASSWORD")
        or str(secrets.get("ssh_password") or "")
    )
    ssh_passphrase = (
        _secret_from_env(str(ssh.get("passphrase_env") or ""))
        or _secret_from_env(f"DIAG_{project}_SSH_PASSPHRASE")
        or str(secrets.get("ssh_passphrase") or "")
    )
    ssh["password"] = ssh_password
    ssh["passphrase"] = ssh_passphrase

    db = dict(diagnosis.get("db") or {})
    if not db:
        fallback = dict(project_cfg.get("db") or {})
        db = {
            "enabled": bool(fallback.get("enabled", False)),
            "host": fallback.get("host", "127.0.0.1"),
            "port": fallback.get("port", 3306),
            "user": fallback.get("user", ""),
            "password": fallback.get("password", ""),
            "database": fallback.get("database", ""),
            "source": "project",
        }
    else:
        db_password = (
            _secret_from_env(str(db.get("password_env") or ""))
            or _secret_from_env(f"DIAG_{project}_DB_PASSWORD")
            or str(secrets.get("db_password") or "")
            or str(db.get("password") or "")
        )
        db["password"] = db_password
        db["source"] = "diagnosis"
        db["enabled"] = bool(db.get("enabled", True))
    diagnosis["db"] = db
    diagnosis["project"] = project
    diagnosis["env"] = project_cfg.get("env")
    return diagnosis


def ssh_config_gaps(diagnosis: dict[str, Any]) -> list[str]:
    """Return missing SSH/log fields required before connecting to a server."""
    gaps: list[str] = []
    ssh = diagnosis.get("ssh") or {}
    logs = diagnosis.get("logs") or {}
    if not str(ssh.get("host") or "").strip():
        gaps.append("diagnosis.ssh.host")
    if not str(ssh.get("user") or "").strip():
        gaps.append("diagnosis.ssh.user")
    auth = str(ssh.get("auth") or "key").strip().lower()
    if auth == "password":
        if not str(ssh.get("password") or ""):
            env_name = str(ssh.get("password_env") or f"DIAG_{diagnosis.get('project')}_SSH_PASSWORD")
            gaps.append(f"SSH password ({env_name} or diagnosis.secrets.yaml)")
    else:
        if not str(ssh.get("key_path") or "").strip():
            gaps.append("diagnosis.ssh.key_path")
    dirs = logs.get("dirs") or []
    if not dirs:
        gaps.append("diagnosis.logs.dirs")
    return gaps


def db_config_gaps(diagnosis: dict[str, Any]) -> list[str]:
    db = diagnosis.get("db") or {}
    gaps: list[str] = []
    if not db.get("enabled", False):
        gaps.append("diagnosis.db.enabled")
        return gaps
    for key in ("host", "user", "database"):
        if not str(db.get(key) or "").strip():
            gaps.append(f"diagnosis.db.{key}")
    return gaps


def public_diagnosis(diagnosis: dict[str, Any]) -> dict[str, Any]:
    """Copy diagnosis config with secret values replaced for printing."""
    safe = deepcopy(diagnosis)
    ssh = safe.get("ssh") or {}
    if ssh.get("password"):
        ssh["password"] = "***"
    if ssh.get("passphrase"):
        ssh["passphrase"] = "***"
    db = safe.get("db") or {}
    if db.get("password"):
        db["password"] = "***"
    return safe
