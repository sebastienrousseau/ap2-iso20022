#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Fail when a tracked Python file is longer than 500 lines.

AGENTS.md 0.4 caps a file at 500 lines. Every ``.py`` file git tracks is
measured, package, tests, scripts, examples and fuzz targets alike. There
is no baseline and no allowlist: a file over the ceiling fails until it is
split.

One kind of file is reported but not failed: a vendored copy of a
suite-wide file that proves it is the canonical copy, byte for byte. Its
``CANONICAL_SHA256`` stamp matches the digest of its own text, the same
check ``tests/test_suite_conformance.py`` makes of itself. CONTRIBUTING.md
forbids editing that file here, so it can only be split at its source. A
local edit breaks the digest, and the file is then measured like any other.

Run::

    python3 scripts/check_file_length.py
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE_LINES = 500

_STAMP = re.compile(r'^CANONICAL_SHA256 = "([0-9a-f]{64})"', re.MULTILINE)
_STAMP_LINE = re.compile(r"^CANONICAL_SHA256 = .*$", re.MULTILINE)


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


def is_canonical_copy(text: str) -> bool:
    """Whether ``text`` carries a canonical stamp that matches its digest."""
    stamp = _STAMP.search(text)
    if stamp is None:
        return False
    body = _STAMP_LINE.sub("CANONICAL_SHA256 = BLANK", text)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return digest == stamp.group(1)


def main() -> int:
    """Measure every tracked file; print offenders and fail on any."""
    over = 0
    for path in tracked_python_files():
        text = path.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        if lines <= MAX_FILE_LINES:
            continue
        name = path.relative_to(ROOT).as_posix()
        if is_canonical_copy(text):
            print(
                f"NOTE: {name}: {lines} lines; a vendored canonical copy, "
                f"to be split at its source"
            )
            continue
        print(f"ERROR: {name}: {lines} lines, over {MAX_FILE_LINES}")
        over += 1
    if over:
        print(f"FAILED: {over} file(s) over {MAX_FILE_LINES} lines")
        return 1
    print(f"OK: every tracked .py file is within {MAX_FILE_LINES} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
