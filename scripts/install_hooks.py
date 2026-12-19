#!/usr/bin/env python3
"""Enable the repository-managed Git hooks for this clone."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK_PATH = ROOT / ".githooks" / "pre-commit"


def main() -> int:
    if not HOOK_PATH.is_file():
        print(f"Missing hook file: {HOOK_PATH}", file=sys.stderr)
        return 1

    if os.name != "nt":
        mode = HOOK_PATH.stat().st_mode
        HOOK_PATH.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    try:
        subprocess.run(
            ["git", "-C", str(ROOT), "config", "core.hooksPath", ".githooks"],
            check=True,
        )
        configured_path = subprocess.check_output(
            ["git", "-C", str(ROOT), "config", "--get", "core.hooksPath"],
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"Could not enable Git hooks: {exc}", file=sys.stderr)
        return 1

    print(f"Git hooks enabled: core.hooksPath={configured_path}")
    print(
        "Pre-commit runs Ruff lint/format checks and "
        "python scripts/check_docs.py (install backend/requirements.txt locally)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
