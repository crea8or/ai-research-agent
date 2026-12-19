#!/usr/bin/env python3
"""Check that maintained project docs reference current code artifacts.

This is a deterministic freshness gate: it catches new routes, models, schemas,
services, repositories, tests, or settings env vars that were never added to
PROJECT_GUIDE.md (and env vars missing from .env.example). It cannot judge
whether prose explanations are semantically up to date, so the checklist in
AGENTS.md still applies.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
GUIDE_PATH = ROOT / "PROJECT_GUIDE.md"
ENV_EXAMPLE_PATH = ROOT / ".env.example"

ENDPOINT_ROW = re.compile(
    r"^\|\s*`(GET|POST|PUT|PATCH|DELETE)`\s*\|\s*`([^`]+)`\s*\|",
    re.MULTILINE,
)
ENV_EXAMPLE_KEY = re.compile(r"^([A-Z][A-Z0-9_]*)=", re.MULTILINE)
GUIDE_CONFIG_KEY = re.compile(r"^- `([A-Z][A-Z0-9_]*)`", re.MULTILINE)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def registered_endpoints(routes_path: Path) -> set[tuple[str, str]]:
    tree = ast.parse(read(routes_path))
    endpoints: set[tuple[str, str]] = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue

        for decorator in node.decorator_list:
            if not (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and isinstance(decorator.func.value, ast.Name)
                and decorator.func.value.id == "router"
                and decorator.func.attr
                in {"get", "post", "put", "patch", "delete"}
                and decorator.args
                and isinstance(decorator.args[0], ast.Constant)
                and isinstance(decorator.args[0].value, str)
            ):
                continue

            endpoints.add((decorator.func.attr.upper(), decorator.args[0].value))

    return endpoints


def settings_env_vars(config_path: Path) -> set[str]:
    tree = ast.parse(read(config_path))
    env_vars: set[str] = set()

    for node in tree.body:
        if not (isinstance(node, ast.ClassDef) and node.name == "Settings"):
            continue

        for statement in node.body:
            if isinstance(statement, ast.AnnAssign) and isinstance(
                statement.target, ast.Name
            ):
                env_vars.add(statement.target.id.upper())

    return env_vars


def guide_section(guide: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\s*$", guide, re.MULTILINE)
    if match is None:
        return ""

    rest = guide[match.end() :]
    next_heading = re.search(r"^## ", rest, re.MULTILINE)
    return rest[: next_heading.start()] if next_heading else rest


def referenced_files(
    errors: list[str],
    label: str,
    directory: Path,
    guide: str,
    pattern: str = "*.py",
    prefix: str | None = None,
    recursive: bool = False,
) -> int:
    files = sorted(directory.rglob(pattern) if recursive else directory.glob(pattern))
    checked = 0

    for path in files:
        if path.name == "__init__.py" or path.name.startswith("__"):
            continue

        checked += 1
        reference = (
            f"{prefix}/{path.name}" if prefix else path.name
        )
        if reference not in guide:
            errors.append(
                f"{label}: {path.relative_to(ROOT)} is not referenced in "
                f"PROJECT_GUIDE.md (expected `{reference}`)"
            )

    return checked


def main() -> int:
    guide = read(GUIDE_PATH)
    env_example = read(ENV_EXAMPLE_PATH)
    errors: list[str] = []

    endpoints = registered_endpoints(BACKEND / "app" / "routes.py")
    documented_endpoints = {
        (match.group(1), match.group(2))
        for match in ENDPOINT_ROW.finditer(guide)
    }

    for method, path in sorted(endpoints - documented_endpoints):
        errors.append(
            f"endpoint: `{method} {path}` is registered in routes.py but missing "
            "from the PROJECT_GUIDE.md endpoint table"
        )
    for method, path in sorted(documented_endpoints - endpoints):
        errors.append(
            f"endpoint: `{method} {path}` is documented in PROJECT_GUIDE.md but "
            "not registered in routes.py"
        )

    env_vars = settings_env_vars(BACKEND / "app" / "config.py")
    documented_env_vars = set(
        GUIDE_CONFIG_KEY.findall(guide_section(guide, "Configuration"))
    )
    env_example_vars = set(ENV_EXAMPLE_KEY.findall(env_example))

    for name in sorted(env_vars - documented_env_vars):
        errors.append(
            f"env var: `{name}` is a Settings field but is missing from the "
            "PROJECT_GUIDE.md Configuration section"
        )
    for name in sorted(env_vars - env_example_vars):
        errors.append(
            f"env var: `{name}` is a Settings field but is missing from .env.example"
        )

    references = 0
    references += referenced_files(
        errors, "model", BACKEND / "app" / "models", guide, prefix="models"
    )
    references += referenced_files(
        errors, "schema", BACKEND / "app" / "schemas", guide, prefix="schemas"
    )
    references += referenced_files(
        errors, "service", BACKEND / "app" / "services", guide, prefix="services"
    )
    references += referenced_files(
        errors,
        "repository",
        BACKEND / "app" / "repositories",
        guide,
        prefix="repositories",
    )
    references += referenced_files(
        errors, "test", BACKEND / "tests", guide, pattern="test_*.py", recursive=True
    )

    if errors:
        print("Documentation freshness check failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(
            "Update the docs using the checklist in AGENTS.md, then rerun "
            "`python scripts/check_docs.py`.",
            file=sys.stderr,
        )
        return 1

    print(
        "Documentation freshness check passed: "
        f"{len(endpoints)} endpoints, {len(env_vars)} settings env vars, "
        f"{references} code/test files referenced."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
