<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Contributing

Thanks for looking. This package does one thing: it turns an agent-payment
authorisation into a bank instruction, with the checks that belong in
between.

## Before you open a pull request

Everything CI checks, you can run locally:

```sh
pip install -e ".[oracle]" pytest pytest-cov respx ruff black mypy
pytest                                  # tests plus the coverage gate
ruff check ap2_iso20022/ tests/ examples/ benches/ fuzz/
black --check ap2_iso20022/ tests/ examples/ benches/ fuzz/
mypy ap2_iso20022/
python benches/bench_bridge.py --quick  # the benchmark still runs
```

`pytest` fails below **100% branch coverage**. That is not ambitious for a
package this size, and the branches that go untested are the refusal paths —
which is where a payments bridge earns its keep.

## Sign-off

Every commit **must** carry a `Signed-off-by:` trailer, which is you
certifying the [Developer Certificate of Origin](DCO.txt). `git commit -s`
adds it; the `DCO` workflow fails a pull request that lacks one. To fix an
existing branch: `git rebase --signoff main && git push --force-with-lease`.

## The rule that matters most

**Nothing in this package may move money.** The bridge transforms and
validates. If a change would let this code initiate a payment, send a
message, or call a settlement endpoint, it belongs in a different package.
That separation is what lets an agent hold this library without holding the
ability to spend.

## Changing a guardrail

`verify_x402_signature`, `validate_eip712_permit`,
`check_agent_spend_limits` and `validate_mandate_expiry` are the security
boundary. A change to any of them needs:

- a test for the **refusal** path, not only the acceptance path;
- a note in `SECURITY.md` if the shape of what is refused changes;
- for signature verification, a check that rejection still costs roughly
  what acceptance costs — `benches/bench_bridge.py` reports the ratio, and a
  rejection that returns early would leak how far the check got.

## Decisions

A change that shapes the package (a new transport, a new registration
pattern, a new guardrail class) gets a record in
[`docs/adr/`](docs/adr/index.md).

## Benchmarks

`benches/` measures per-payment cost, because an agent making many small
payments is the case that matters. It asserts nothing — wall-clock is not
comparable between machines — but CI runs it with `--quick` so a benchmark
that stops compiling fails the build rather than rotting.

If you make signature verification cheaper, say so in the changelog with the
before and after. It is currently ~1,450x the dearest other step and is the
only number here worth optimising.

## Fuzzing

`fuzz/fuzz_tools.py` is an [Atheris](https://github.com/google/atheris)
target for the MCP tool arguments, the input this server takes from agents
it does not control. Each input is one JSON tool call; its arguments are
checked against the tool's signature as the MCP layer does, then passed to
every tool except `get_token_fiat_rate` (which calls CoinGecko; a fuzzer
must not reach the network), the prompt and the guardrail resource. A tool
must answer with a JSON-serialisable dict or an `{"error": ...}` payload;
any exception is a crash.

- **On pull requests**, ClusterFuzzLite (`.github/workflows/cflite-pr.yml`)
  builds the target from `.clusterfuzzlite/` and fuzzes it for five
  minutes.
- **In `make check`**, `tests/test_fuzz_corpus.py` replays every file in
  `fuzz/corpus/fuzz_tools/` through the same target, so a regression fails
  without Atheris installed. The `crash-*` files are inputs that once
  crashed a tool; keep each one there when fixing what it found.
- **Locally** (Linux x86_64; Atheris has no macOS wheels):

  ```sh
  pip install atheris
  python fuzz/fuzz_tools.py -max_total_time=60 work-corpus/ fuzz/corpus/fuzz_tools/
  ```

## The shared conformance files

`tests/test_suite_conformance.py` and
`tests/test_suite_conformance_tooling.py` are generated from one canonical
set shared across every repository in the suite, split by theme so each
stays within the 500-line file ceiling. **Do not edit them here.** A local
edit fails that file's `test_this_file_is_the_canonical_copy` by design;
the point is that no repository can quietly weaken a shared gate.

## Versioning

**Versions increment by 0.0.1.** `0.1.0` follows `0.0.999`, not `0.0.9`.

The version appears in `pyproject.toml`, `ap2_iso20022/__init__.py`,
`glama.json` and `server.json`. Change all four and add a `CHANGELOG.md`
entry; `scripts/verify_versions.py` and the conformance tests check they
agree. The release process is in [`RELEASING.md`](RELEASING.md).

## Governance

Roles, decision making and how to become a maintainer are in
[`GOVERNANCE.md`](GOVERNANCE.md).

## Licence

Apache-2.0 OR MIT, at your option. By contributing you agree your work is
released under the same dual grant.
