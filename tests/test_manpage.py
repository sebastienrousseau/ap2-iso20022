# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The manual page says what the program does, and all of it.

``make man`` builds the page from the argument parser. These tests build
it the same way, start the program as a person does, and compare the two.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ap2_iso20022 import __version__, server

ROOT = Path(__file__).resolve().parents[1]
PROG = "ap2-iso20022-mcp"
MODULE = "ap2_iso20022.server"
SECTIONS = (
    "NAME",
    "SYNOPSIS",
    "DESCRIPTION",
    "OPTIONS",
    "EXIT STATUS",
    "EXAMPLES",
    "REPORTING BUGS",
    "SEE ALSO",
)

pytestmark = pytest.mark.skipif(
    shutil.which("make") is None, reason="the page is built with make"
)


def _run(*args: str) -> str:
    """Start the program without input; it must end well and quietly."""
    done = subprocess.run(
        [sys.executable, "-m", MODULE, *args],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert (done.returncode, done.stderr) == (0, "")
    return done.stdout


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The manual page, built by ``make man`` in a folder of its own."""
    build = tmp_path_factory.mktemp("build")
    subprocess.run(
        ["make", "man", f"MAN_PYTHON={sys.executable}", f"BUILD={build}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        timeout=60,
    )
    return (build / "man" / f"{PROG}.1").read_text(encoding="utf-8")


def _documented(page: str) -> set[str]:
    """The options that have an entry of their own in the page."""
    entries = re.findall(r"^\.TP\n(\\fB\\-.*)$", page, re.MULTILINE)
    plain = re.sub(r"\\f[BIR]", " ", " ".join(entries)).replace("\\", "")
    return set(re.findall(r"(?<= )--?[a-z][a-z-]*", plain))


def _offered(usage: str) -> set[str]:
    """The options that ``--help`` lists, without the explanations."""
    entries = re.findall(r"^  (-\S+(?:,? \S+)*)", usage, re.MULTILINE)
    return set(re.findall(r"(?<= )--?[a-z][a-z-]*", " " + " ".join(entries)))


def test_the_page_and_the_help_have_the_same_options(page: str) -> None:
    offered = _offered(_run("--help"))
    assert {"-h", "--help", "--version", "--transport"} <= offered
    assert _documented(page) == offered


def test_the_page_is_built_from_the_parser_that_main_uses(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as info:
        server.main(["--help"])
    assert info.value.code == 0
    assert capsys.readouterr().out == server.build_parser().format_help()


def test_the_page_has_every_section_in_order(page: str) -> None:
    found = re.findall(r"^\.SH (.+)$", page, re.MULTILINE)
    assert [name for name in found if name in SECTIONS] == list(SECTIONS)


def test_the_page_names_the_version_it_was_made_for(page: str) -> None:
    title = page.splitlines()[0].replace("\\", "")
    assert f'"{PROG} {__version__}"' in title
    assert _run("--version") == f"{PROG} {__version__}\n"
