#!/usr/bin/env python3
"""Scaffold a new project in PyTestFramework.

Usage (from repo root)::

    python .cursor/skills/init-project/scripts/init_project.py \\
      --project DemoAPI \\
      --api-base-url http://127.0.0.1:8000/ \\
      --db-user root --db-password 123456 \\
      --db-host 127.0.0.1 --db-port 3306 --db-name demo
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore


PROJECT_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
ENV_FILES = ("dev.yaml", "test.yaml", "prod.yaml")


def repo_root() -> Path:
    # scripts/ -> init-project/ -> skills/ -> .cursor/ -> repo root
    return Path(__file__).resolve().parents[4]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize a PyTestFramework project skeleton.")
    parser.add_argument("--project", required=True, help="Project name, e.g. DemoAPI")
    parser.add_argument("--api-base-url", required=True, help="API base URL")
    parser.add_argument("--ui-base-url", default="", help="UI base URL (optional)")
    parser.add_argument("--db-host", default="127.0.0.1")
    parser.add_argument("--db-port", type=int, default=3306)
    parser.add_argument("--db-user", default="root")
    parser.add_argument("--db-password", default="")
    parser.add_argument("--db-name", default="")
    parser.add_argument(
        "--db",
        default="",
        help="Shortcut: user/password@host:port/database",
    )
    parser.add_argument("--no-db", action="store_true", help="Disable DB (enabled=false)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing project dirs/config")
    parser.add_argument(
        "--global-user",
        default="admin",
        help="projects.<name>.global_var.user",
    )
    parser.add_argument(
        "--global-password",
        default="123456",
        help="projects.<name>.global_var.password",
    )
    return parser.parse_args()


def parse_db_shortcut(raw: str) -> dict[str, str | int]:
    """Parse user/password@host:port/database."""
    pattern = re.compile(
        r"^(?P<user>[^/@]+)/(?P<password>[^@]*)@(?P<host>[^:/]+):(?P<port>\d+)/(?P<database>.+)$"
    )
    match = pattern.match(raw.strip())
    if not match:
        raise SystemExit(
            f"Invalid --db format: {raw!r}. Expected user/password@host:port/database"
        )
    return {
        "user": match.group("user"),
        "password": match.group("password"),
        "host": match.group("host"),
        "port": int(match.group("port")),
        "database": match.group("database"),
    }


def ensure_project_name(name: str) -> str:
    if not PROJECT_NAME_RE.match(name):
        raise SystemExit(
            f"Invalid project name {name!r}. Use letters/digits/underscore, "
            "starting with a letter (e.g. DemoAPI)."
        )
    return name


def write_text(path: Path, content: str, *, force: bool, created: list[str]) -> None:
    if path.exists() and not force:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    created.append(str(path.relative_to(repo_root())).replace("\\", "/"))


def touch(path: Path, *, force: bool, created: list[str]) -> None:
    if path.exists() and not force:
        if path.is_dir() or path.stat().st_size >= 0:
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("", encoding="utf-8")
        created.append(str(path.relative_to(repo_root())).replace("\\", "/"))


def scaffold_dirs(project: str, *, force: bool) -> list[str]:
    root = repo_root()
    created: list[str] = []
    p = project

    dirs = [
        root / "domain" / p / "asset" / "api",
        root / "domain" / p / "asset" / "ui",
        root / "domain" / p / "asset" / "requirements",
        root / "domain" / p / "business" / "api",
        root / "domain" / p / "business" / "api_biz",
        root / "domain" / p / "business" / "ui",
        root / "domain" / p / "datafactory" / "api",
        root / "domain" / p / "datafactory" / "db",
        root / "domain" / p / "datafactory" / "ui",
        root / "testCases" / p / "api",
        root / "testCases" / p / "ui",
        root / "testCases" / p / "data",
    ]

    conflict = []
    for d in dirs:
        marker_files = list(d.glob("*")) if d.exists() else []
        # treat non-empty existing project tree as conflict unless force
        if d.exists() and marker_files and not force:
            # allow re-run if only our placeholders
            meaningful = [
                f
                for f in marker_files
                if f.name not in {".gitkeep", "__init__.py"} and f.stat().st_size > 0
            ]
            if meaningful:
                conflict.append(str(d.relative_to(root)).replace("\\", "/"))

    if conflict and not force:
        raise SystemExit(
            "Project directories already contain files (use --force to overwrite placeholders):\n  - "
            + "\n  - ".join(conflict)
        )

    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        rel = str(d.relative_to(root)).replace("\\", "/")
        if rel not in created:
            created.append(rel + "/")

    empty_init = ""
    empty_all = 'from __future__ import annotations\n\n__all__: list[str] = []\n'

    write_text(root / "domain" / p / "__init__.py", empty_init, force=force, created=created)
    write_text(root / "domain" / p / "business" / "__init__.py", empty_init, force=force, created=created)
    write_text(
        root / "domain" / p / "business" / "api" / "__init__.py",
        empty_all,
        force=force,
        created=created,
    )
    write_text(
        root / "domain" / p / "business" / "api_biz" / "__init__.py",
        empty_all,
        force=force,
        created=created,
    )
    write_text(
        root / "domain" / p / "business" / "ui" / "__init__.py",
        empty_init,
        force=force,
        created=created,
    )
    write_text(root / "domain" / p / "datafactory" / "__init__.py", empty_init, force=force, created=created)
    write_text(
        root / "domain" / p / "datafactory" / "api" / "__init__.py",
        empty_all,
        force=force,
        created=created,
    )
    write_text(
        root / "domain" / p / "datafactory" / "db" / "__init__.py",
        empty_all,
        force=force,
        created=created,
    )
    write_text(
        root / "domain" / p / "datafactory" / "ui" / "__init__.py",
        empty_init,
        force=force,
        created=created,
    )

    touch(root / "domain" / p / "asset" / "api" / ".gitkeep", force=force, created=created)
    touch(root / "domain" / p / "asset" / "ui" / ".gitkeep", force=force, created=created)
    touch(root / "domain" / p / "asset" / "requirements" / ".gitkeep", force=force, created=created)
    touch(root / "testCases" / p / "api" / ".gitkeep", force=force, created=created)
    touch(root / "testCases" / p / "ui" / ".gitkeep", force=force, created=created)
    touch(root / "testCases" / p / "data" / ".gitkeep", force=force, created=created)

    return created


def _yaml_quote(value: str) -> str:
    """Quote scalars that YAML might mis-parse (digits, bool-like, empty, special)."""
    if value == "":
        return '""'
    if re.fullmatch(r"\d+", value) or value.lower() in {"true", "false", "null", "yes", "no"}:
        return f'"{value}"'
    if any(ch in value for ch in ":#{}[],&*?|>!%@`"):
        return json_dumps_str(value)
    return value


def json_dumps_str(value: str) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)


def render_project_yaml(project: str, args: argparse.Namespace) -> str:
    db_enabled = "false" if args.no_db else "true"
    database = args.db_name or project.lower()
    ui = args.ui_base_url or ""
    return "\n".join(
        [
            f"  {project}:",
            f"    api_base_url: {_yaml_quote(args.api_base_url)}",
            "    ui:",
            f"      base_url: {_yaml_quote(ui)}",
            "    db:",
            f"      enabled: {db_enabled}",
            f"      host: {_yaml_quote(str(args.db_host))}",
            f"      port: {int(args.db_port)}",
            f"      user: {_yaml_quote(str(args.db_user))}",
            f"      password: {_yaml_quote(str(args.db_password))}",
            f"      database: {_yaml_quote(str(database))}",
            "    global_var:",
            f"      user: {_yaml_quote(str(args.global_user))}",
            f"      password: {_yaml_quote(str(args.global_password))}",
            "    notify:",
            "      wecom:",
            '        webhook: ""',
            "      dingtalk:",
            '        webhook: ""',
            '        secret: ""',
            "    # 失败原因分析（可选）。口令放到 diagnosis.secrets.yaml 或环境变量，不要写进本文件。",
            "    # diagnosis:",
            "    #   backend:",
            f"    #     source_dir: domain/{project}/backend",
            '    #     branch: ""',
            '    #     commit: ""',
            "    #   ssh:",
            '    #     host: ""',
            "    #     port: 22",
            '    #     user: ""',
            "    #     auth: key",
            '    #     key_path: ""',
            f"    #     password_env: DIAG_{project}_SSH_PASSWORD",
            f"    #     passphrase_env: DIAG_{project}_SSH_PASSPHRASE",
            "    #   logs:",
            "    #     dirs: []",
            "    #     timezone: Asia/Shanghai",
            "    #     window_seconds: 30",
            "    #   db:",
            "    #     enabled: false",
            "    #     host: 127.0.0.1",
            "    #     port: 3306",
            "    #     user: readonly",
            f"    #     password_env: DIAG_{project}_DB_PASSWORD",
            '    #     database: ""',
            "",
        ]
    )


def _project_key_exists(text: str, project: str) -> bool:
    return re.search(rf"(?m)^[ \t]*{re.escape(project)}:[ \t]*$", text) is not None


def _remove_project_block(text: str, project: str) -> str:
    """Remove an existing top-level projects.<name> block (2-space indent under projects)."""
    pattern = re.compile(
        rf"(?ms)^[ \t]*{re.escape(project)}:[ \t]*\n(?:^[ \t]+.*\n)*"
    )
    return pattern.sub("", text)


def update_env_yaml(project: str, args: argparse.Namespace, *, force: bool) -> list[str]:
    root = repo_root()
    updated: list[str] = []
    config_dir = root / "service" / "config"
    snippet = render_project_yaml(project, args)

    for name in ENV_FILES:
        path = config_dir / name
        if not path.exists():
            raise SystemExit(f"Config file not found: {path}")

        text = path.read_text(encoding="utf-8")
        if yaml is not None:
            data = yaml.safe_load(text) or {}
            projects = data.get("projects") or {}
            if isinstance(projects, dict) and project in projects and not force:
                raise SystemExit(
                    f"Project {project!r} already exists in {path.relative_to(root)}. "
                    "Use --force to overwrite config entry."
                )
        elif _project_key_exists(text, project) and not force:
            raise SystemExit(
                f"Project {project!r} already exists in {path.relative_to(root)}. "
                "Use --force to overwrite config entry."
            )

        if force and _project_key_exists(text, project):
            text = _remove_project_block(text, project)

        if "projects:" not in text:
            text = text.rstrip() + "\n\nprojects:\n" + snippet
        else:
            text = _insert_under_projects(text, snippet)

        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
        updated.append(str(path.relative_to(root)).replace("\\", "/"))

    return updated


def _insert_under_projects(text: str, snippet: str) -> str:
    """Insert project snippet at the end of the top-level `projects:` block."""
    lines = text.splitlines(keepends=True)
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^projects:\s*(#.*)?$", line):
            start = i
            break
    if start is None:
        return text.rstrip() + "\n\nprojects:\n" + snippet

    end = len(lines)
    for j in range(start + 1, len(lines)):
        # next top-level key (no indent) ends the projects block
        if lines[j].strip() and not lines[j].startswith((" ", "\t", "#")):
            end = j
            break

    # ensure trailing newline before insertion
    before = "".join(lines[:end]).rstrip("\n") + "\n"
    after = "".join(lines[end:])
    if after and not after.startswith("\n"):
        return before + snippet + after
    return before + snippet + after


def mask_password(value: str) -> str:
    if not value:
        return "(empty)"
    if len(value) <= 2:
        return "*" * len(value)
    return value[0] + "*" * (len(value) - 2) + value[-1]


def main() -> int:
    args = parse_args()
    project = ensure_project_name(args.project)

    if args.db:
        parsed = parse_db_shortcut(args.db)
        args.db_user = str(parsed["user"])
        args.db_password = str(parsed["password"])
        args.db_host = str(parsed["host"])
        args.db_port = int(parsed["port"])
        args.db_name = str(parsed["database"])

    if not args.no_db and not args.db_name and not args.db:
        args.db_name = project.lower()

    created = scaffold_dirs(project, force=args.force)
    updated = update_env_yaml(project, args, force=args.force)

    print(f"OK: project {project!r} initialized at {repo_root()}")
    print()
    print("Config summary:")
    print(f"  api_base_url: {args.api_base_url}")
    print(f"  ui.base_url:  {args.ui_base_url or '(empty)'}")
    print(f"  db.enabled:   {not args.no_db}")
    print(f"  db: {args.db_user}@{args.db_host}:{args.db_port}/{args.db_name or project.lower()}")
    print(f"  db.password:  {mask_password(args.db_password)}")
    print()
    print("Created / ensured paths:")
    for item in created:
        print(f"  - {item}")
    print()
    print("Updated config files:")
    for item in updated:
        print(f"  - {item}")
    print()
    print(
        f"Next: put requirements in domain/{project}/asset/requirements/, "
        f"add API YAML under domain/{project}/asset/api/, "
        f"then write business/api, business/api_biz, testCases."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
