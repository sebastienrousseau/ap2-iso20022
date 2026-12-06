# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Coverage-guided fuzzing of the MCP tool arguments with Atheris.

Each input is one tool call as JSON, ``{"tool": <name>, "args": {...}}``:
the shape an MCP client sends. The arguments are checked against the
tool's signature with pydantic, as the MCP layer does before a tool
runs, so a call that layer would reject is skipped rather than reported.
A call that passes must answer with a JSON-serialisable dict (a result
or an ``{"error": ...}`` payload), or a string for the prompt and the
resource, and never raise; anything else is a crash libFuzzer reports
and minimises.

``tests/test_fuzz_corpus.py`` replays the committed corpus
(``fuzz/corpus/fuzz_tools``) through ``test_one_input`` in ``make check``,
so a regression fails without Atheris installed.

Run (Linux x86_64; ClusterFuzzLite builds it from ``.clusterfuzzlite``)::

    pip install atheris
    pip install -e .
    python fuzz/fuzz_tools.py -max_total_time=60 -max_len=16384 \
        work-corpus/ fuzz/corpus/fuzz_tools/
"""

import json
import os
import sys
from typing import Any

import atheris

# pycryptodome (reached through eth_account) loads its native helpers with
# RTLD_DEEPBIND, which the AddressSanitizer runtime refuses, so the ASan
# build died at startup. This is pycryptodome's documented switch to load
# them without it; it must be set before anything imports Crypto.
os.environ.setdefault("PYCRYPTODOME_DISABLE_DEEPBIND", "1")

with atheris.instrument_imports():
    import pydantic

    from ap2_iso20022 import server as srv

# Every tool, prompt and resource handler that takes caller-supplied
# arguments, wrapped in the argument validation the MCP layer applies.
# get_token_fiat_rate is left out: it calls the CoinGecko API, and a
# fuzzer must not reach the network.
TOOLS = {
    name: pydantic.validate_call(getattr(srv, name))
    for name in (
        "normalize_ap2",
        "normalize_x402",
        "check_mandate",
        "to_pain001",
        "to_pacs008",
        "check_agent_spend_limits",
        "validate_mandate_expiry",
        "normalize_token_amount",
        "verify_x402_signature",
        "validate_eip712_permit",
        "audit_agent_spending_mandate",
        "guardrail_policy",
    )
}


def _decode(data: bytes) -> tuple[str, dict[str, Any]] | None:
    """Return ``(tool, args)`` from one input, or None if it is not a call."""
    try:
        call = json.loads(data)
    except (ValueError, RecursionError):
        # Not JSON (or nested past the parser's limit): the JSON-RPC layer
        # rejects it before any tool sees it.
        return None
    if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
        return None
    tool = call.get("tool")
    # Only a string can name a tool; a list or object here is unhashable
    # and would make the lookup itself raise.
    if not isinstance(tool, str) or tool not in TOOLS:
        return None
    return tool, call["args"]


def test_one_input(data: bytes) -> None:
    """Run one fuzzed tool call and check the answer's contract."""
    decoded = _decode(data)
    if decoded is None:
        return
    tool, args = decoded
    try:
        result = TOOLS[tool](**args)
    except pydantic.ValidationError:
        return
    if not isinstance(result, (dict, str)):
        raise TypeError(f"{tool} returned {type(result).__name__}")
    json.dumps(result)


def main() -> None:
    """Hand the target to libFuzzer."""
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
