# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Replay the committed fuzz corpus through the Atheris harness.

``fuzz/fuzz_tools.py`` is run by ClusterFuzzLite with Atheris, which is
not installed here. Its ``test_one_input`` holds the contract (a tool
answers with a JSON-serialisable dict or an ``{"error": ...}`` payload,
never an exception), so loading it with a stand-in ``atheris`` module and
feeding it every committed input makes ``make check`` fail on a
regression of any input the fuzzer once found, without the fuzzer.
"""

import contextlib
import importlib.util
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "fuzz" / "fuzz_tools.py"
CORPUS = sorted((ROOT / "fuzz" / "corpus" / "fuzz_tools").iterdir())


def _load_harness() -> types.ModuleType:
    """Import the harness with a stand-in for the ``atheris`` module."""
    stub = types.ModuleType("atheris")
    stub.instrument_imports = contextlib.nullcontext  # type: ignore[attr-defined]
    spec = importlib.util.spec_from_file_location("fuzz_tools", HARNESS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Only the stub is swapped in and out: modules the harness imports
    # stay loaded, so the rest of the suite shares them.
    saved = sys.modules.get("atheris")
    sys.modules["atheris"] = stub
    try:
        spec.loader.exec_module(module)
    finally:
        if saved is None:
            del sys.modules["atheris"]
        else:
            sys.modules["atheris"] = saved
    return module


HARNESS_MODULE = _load_harness()


def test_corpus_is_not_empty() -> None:
    """An empty corpus would make the replay below pass vacuously."""
    assert len(CORPUS) >= 10


@pytest.mark.parametrize("path", CORPUS, ids=lambda p: p.name)
def test_corpus_input_keeps_the_contract(path: Path) -> None:
    """Every committed input runs through the harness without a crash."""
    HARNESS_MODULE.test_one_input(path.read_bytes())


@pytest.mark.parametrize(
    "data",
    [b"", b"\xff", b"[]", b'{"tool": "nope", "args": {}}', b"[" * 100_000],
)
def test_non_calls_are_skipped(data: bytes) -> None:
    """Input that is not a tool call never reaches a tool."""
    HARNESS_MODULE.test_one_input(data)


def test_rejected_arguments_are_skipped() -> None:
    """Arguments the MCP layer would reject are not reported as crashes."""
    HARNESS_MODULE.test_one_input(b'{"tool": "normalize_ap2", "args": {}}')


def test_a_non_dict_answer_is_a_crash() -> None:
    """The harness itself fails when a tool breaks the answer contract."""
    with (
        mock.patch.dict(
            HARNESS_MODULE.TOOLS, {"normalize_ap2": lambda **_: 42}
        ),
        pytest.raises(TypeError),
    ):
        HARNESS_MODULE.test_one_input(b'{"tool": "normalize_ap2", "args": {}}')
