#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Fail when a tracked Python file is longer than 500 lines.

AGENTS.md 0.4 caps a file at 500 lines. Every ``.py`` file git tracks is
measured, package, tests, scripts, examples and fuzz targets alike. There
is no baseline, no allowlist and no exemption, vendored files included: a
file over the ceiling fails until it is split.

Run::

    python3 scripts/check_file_length.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE_LINES = 500


def tracked_python_files() -> list[Path]:
    """Every ``.py`` file git tracks that exists in the working tree."""
    listing = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    paths = (ROOT / name for name in listing.split("\0") if name)
    return sorted(path for path in paths if path.is_file())


def main() -> int:
    """Measure every tracked file; print offenders and fail on any."""
    over = 0
    for path in tracked_python_files():
        text = path.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        if lines <= MAX_FILE_LINES:
            continue
        name = path.relative_to(ROOT).as_posix()
        print(f"ERROR: {name}: {lines} lines, over {MAX_FILE_LINES}")
        over += 1
    if over:
        print(f"FAILED: {over} file(s) over {MAX_FILE_LINES} lines")
        return 1
    print(f"OK: every tracked .py file is within {MAX_FILE_LINES} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
