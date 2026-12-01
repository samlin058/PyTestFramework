#!/usr/bin/env python3
"""Remove a single project from PyTestFramework without touching others.

Usage (from repo root)::

    python .cursor/skills/clear-project/scripts/clear_project.py --project DemoAPI --dry-run
    python .cursor/skills/clear-project/scripts/clear_project.py --project DemoAPI --yes
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore


PROJECT_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
ENV_FILES = ("dev.yaml", "test.yaml", "prod.yaml")

# Relative directory roots that may contain a per-project folder.
PROJECT_DIR_ROOTS = (
    "project",
    "domain/assets/api",
    "domain/assets/ui",
    "domain/business/api",
    "domain/business/ui",
    "domain/datafactory/api",
    "domain/datafactory/db",
    "domain/datafactory/ui",
    "testCases/api",
    "testCases/ui",
)


def repo_root() -> Path:
    # scripts/ -> clear-project/ -> skills/ -> .cursor/ -> repo root
    return Path(__file__).resolve().parents[4]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clear one PyTestFramework project (dirs + config) without affecting others."
    )
    parser.add_argument("--project", required=True, help="Exact project name to remove")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Actually delete (required unless --dry-run)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview deletions only; do not modify anything",
    )
    return parser.parse_args()


def ensure_project_name(name: str) -> str:
    name = name.strip()
    if not name or not PROJECT_NAME_RE.match(name):
        raise SystemExit(
            f"Invalid project name {name!r}. Use letters/digits/underscore, "
            "starting with a letter (e.g. DemoAPI)."
        )
    if any(sep in name for sep in ("/", "\\", "..")):
        raise SystemExit(f"Refusing unsafe project name: {name!r}")
    return name


def project_dir_candidates(root: Path, project: str) -> list[Path]:
    paths: list[Path] = []
    for rel in PROJECT_DIR_ROOTS:
        candidate = (root / rel / project).resolve()
        parent = (root / rel).resolve()
        # Safety: must be direct child of the known root
        if candidate.parent != parent:
            continue
        if candidate.exists():
            paths.append(candidate)
    return paths


def _project_key_exists(text: str, project: str) -> bool:
    return re.search(rf"(?m)^[ \t]*{re.escape(project)}:[ \t]*(#.*)?$", text) is not None


def remove_project_block(text: str, project: str) -> tuple[str, bool]:
    """Remove projects.<name> block; preserve comments and other projects."""
    if not _project_key_exists(text, project):
        return text, False
    pattern = re.compile(
        rf"(?ms)^[ \t]*{re.escape(project)}:[ \t]*(?:#.*)?\n(?:^[ \t]+.*\n?)*"
    )
    new_text, n = pattern.subn("", text, count=1)
    if n == 0:
        return text, False
    # collapse excessive blank lines left by removal
    new_text = re.sub(r"\n{3,}", "\n\n", new_text)
    if not new_text.endswith("\n"):
        new_text += "\n"
    return new_text, True


def plan_config_updates(root: Path, project: str) -> list[Path]:
    hits: list[Path] = []
    config_dir = root / "service" / "config"
    for name in ENV_FILES:
        path = config_dir / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if yaml is not None:
            data = yaml.safe_load(text) or {}
            projects = data.get("projects") or {}
            if isinstance(projects, dict) and project in projects:
                hits.append(path)
                continue
        if _project_key_exists(text, project):
            hits.append(path)
    return hits


def apply_config_updates(paths: list[Path], project: str) -> list[str]:
    updated: list[str] = []
    root = repo_root()
    for path in paths:
        text = path.read_text(encoding="utf-8")
        new_text, changed = remove_project_block(text, project)
        if not changed:
            continue
        # Verify other projects still present if yaml available
        if yaml is not None:
            before = yaml.safe_load(text) or {}
            after = yaml.safe_load(new_text) or {}
            before_keys = set((before.get("projects") or {}) if isinstance(before.get("projects"), dict) else [])
            after_keys = set((after.get("projects") or {}) if isinstance(after.get("projects"), dict) else [])
            removed = before_keys - after_keys
            if removed != {project}:
                raise SystemExit(
                    f"Abort: config edit would remove unexpected keys {removed} in {path}"
                )
            if before_keys - {project} != after_keys:
                raise SystemExit(
                    f"Abort: config edit would alter other projects in {path}"
                )
        path.write_text(new_text, encoding="utf-8")
        updated.append(str(path.relative_to(root)).replace("\\", "/"))
    return updated


def main() -> int:
    args = parse_args()
    project = ensure_project_name(args.project)

    if not args.dry_run and not args.yes:
        raise SystemExit(
            "Refusing to delete without --yes. Re-run with --dry-run to preview, "
            "or --yes to confirm."
        )

    root = repo_root()
    dirs = project_dir_candidates(root, project)
    configs = plan_config_updates(root, project)

    if not dirs and not configs:
        print(f"Nothing to clear for project {project!r} (no matching dirs/config).")
        return 0

    print(f"{'DRY-RUN' if args.dry_run else 'CLEAR'}: project {project!r}")
    print()
    print("Directories to remove:")
    if not dirs:
        print("  (none)")
    for d in dirs:
        print(f"  - {d.relative_to(root).as_posix()}/")
    print()
    print("Config files to edit (remove projects.%s only):" % project)
    if not configs:
        print("  (none)")
    for c in configs:
        print(f"  - {c.relative_to(root).as_posix()}")

    if args.dry_run:
        print()
        print("Dry-run only; no changes made.")
        return 0

    allowed = {(root / rel / project).resolve() for rel in PROJECT_DIR_ROOTS}
    removed_dirs: list[str] = []
    for d in dirs:
        if d.resolve() not in allowed or d.name != project:
            raise SystemExit(f"Abort: refusing to delete unexpected path {d}")
        shutil.rmtree(d)
        removed_dirs.append(d.relative_to(root).as_posix() + "/")

    updated = apply_config_updates(configs, project)

    print()
    print("Removed directories:")
    for item in removed_dirs or ["(none)"]:
        print(f"  - {item}")
    print()
    print("Updated config files:")
    for item in updated or ["(none)"]:
        print(f"  - {item}")
    print()
    print(f"Done. Other projects were left untouched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
