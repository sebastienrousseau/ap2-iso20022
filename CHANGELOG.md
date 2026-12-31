<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.0.8] - 2026-12-05

### Added

- A manual page, `ap2-iso20022-mcp(1)`. `make man` builds it from the argument
  parser with `argparse-manpage`; what the parser cannot say (exit status,
  examples, where to report a bug) stands in `man/ap2-iso20022-mcp.include`.
  `make install-man` and `make uninstall-man` take `PREFIX` and `DESTDIR`.
  A test compares the page with `--help` both ways, and CI fails when the
  page is missing or `man` warns about it. The wheel does not carry the
  page: poetry-core cannot put files under `share/man`.

### Security

- `docutils` 0.23.2 in the build tools, with a floor of 0.23.1: older
  releases have two advisories. `ruff` 0.17.8 and `mypy` 2.5.0.

### Added

- Fuzzing (AGENTS.md 6.1). `fuzz/fuzz_tools.py` is an Atheris target that
  sends JSON tool calls, checked against each tool's signature as the MCP
  layer does, to every tool but the network-bound `get_token_fiat_rate`,
  the prompt and the guardrail resource. ClusterFuzzLite builds it from
  `.clusterfuzzlite/` (base image pinned by digest, moved by Dependabot)
  and runs it on every pull request (`.github/workflows/cflite-pr.yml`).
  `make check` replays the committed corpus in `fuzz/corpus/fuzz_tools/`,
  so a regression fails without Atheris installed.

- Nano (`XNO`) in `normalize_token_amount` (30 decimal places, exact to
  every raw digit) and in `get_token_fiat_rate` (CoinGecko id `nano`), so
  x402 mandates denominated in XNO can be normalised and priced (#28).

### Security

- The release tooling (`requirements/build.txt`) floors `filelock >= 4.2.1`
  (GHSA-9vhv-jxww-xfm5, GHSA-567q-5qvw-pf92, GHSA-v4x8-3wr5-3wq8; it pinned
  4.0.10) and `certifi >= 2026.10.19` (PYSEC-2026-4320; it pinned
  2026.7.22), and keeps `virtualenv >= 21.14.13` (GHSA-cx6f-vjhg-g3cc).
  filelock 4.2.1 needs Python 3.11 and only 3.12 jobs install the tree, so
  it is compiled for 3.12, universally: that restores the pins (cachecontrol
  among them) a non-universal Dependabot recompile dropped, without which
  `pip install --require-hashes -r requirements/build.txt` failed.
- The release tooling floors `filelock >= 4.3.0` and locks 4.3.3 (it
  pinned 4.2.4), so none of the 30 filelock advisories published on
  2026-12-04 (GHSA-jcf5-mpj4-xfg8 and 29 others, all fixed in 4.3.0) can
  resolve. Only filelock moved in `requirements/build.txt`.
- The release SBOM job points `cyclonedx-py environment` and `pip-licenses`
  at the Poetry venv (`poetry env info --executable`). Run through `poetry
  run`, they described their own interpreter, so the SBOM listed the SBOM
  tooling instead of the runtime set.
- `mcp >= 1.30.0, != 2.0.*, != 2.1.*` (GHSA-84m7-p3x7-pcfv), so neither
  affected range can resolve.

### Fixed

- `check_mandate` raised `TypeError` ("can't compare offset-naive and
  offset-aware datetimes") when one of `expiry` and `as_of` carried a UTC
  offset and the other did not, as in a date-only expiry checked against a
  `...Z` timestamp. A value without an offset is now read as UTC.
- A `NaN` or infinite number raised `decimal.InvalidOperation` out of
  `normalize_ap2`, `normalize_x402`, `check_mandate`, `to_pain001`,
  `to_pacs008`, `check_agent_spend_limits` and `validate_eip712_permit`
  instead of returning an error or a violation. Such a value is now treated
  as not a number. Both bugs were found by the new fuzz target.
- `CITATION.cff` (0.0.6) and the supported-versions table in `SECURITY.md`
  (0.0.5) had fallen behind the releases; both now name 0.0.8.

### Changed

- `scripts/check_file_length.py` fails on any tracked `.py` file over 500
  lines, with no baseline and no exemption, vendored files included; it
  runs in `make check` and, through `tests/test_file_length.py`, in CI.
- The shared suite conformance file (678 lines) is split by theme into
  `tests/test_suite_conformance.py` (versioning, the coverage gate, the
  Python floor) and `tests/test_suite_conformance_tooling.py` (shipped
  files, toolchain, CI), each with its own canonical stamp. Every
  assertion is unchanged; `_dev_spec` is split into helpers to bring it
  under the complexity ceilings, and a new check fails if either file goes
  missing.
- `bridge.py` (596 lines) is split into cohesive modules under the
  500-line file ceiling (`_guardrails.py`, `_oracle.py`, `_numbers.py`),
  and its tests with it; `bridge` still re-exports every name, so imports
  and behaviour are unchanged.
- `requirements/build.in` floors `dulwich >= 1.2.19` (it pinned 1.2.17), in
  place of Dependabot #45.
- CI installs every dependency from the hash-pinned `requirements/ci.txt`
  (OpenSSF Scorecard PinnedDependencies); `cyclonedx-bom` 9.0.2, `tomli`
  and the GitHub Actions group moved up with Dependabot.
- `glama.json` and the README badge row follow the MCP server standard.
- `pip-licenses` 6.0.1 in the release SBOM tooling
  (`requirements/sbom.txt`), in place of Dependabot #61, and a new
  digest for the ClusterFuzzLite base image (Dependabot #62).

## [0.0.7] - 2026-10-04

### Documentation

- Standardized README license section header and reference.
- Synchronized release version metadata across packaging descriptors.

## [0.0.6] - 2026-10-03

### Added

- Framework adapter module (`ap2_iso20022.adapters`) exporting AP2/x402 bridge
  tools for LangChain, CrewAI, and LlamaIndex agents.
- Animated terminal `demo.gif` rendered via VHS from `.github/demo.tape`.
- `AGENTS.md` defining AI collaboration invariants and verification gates.
- SPDX Apache-2.0 OR MIT dual license compliance with `LICENSES/` tree.
- `--transport streamable-http` and `--transport sse`, with `--host` and
  `--port`. Streamable HTTP serves both current protocol revisions
  (2026-07-28 stateless with `server/discover`, and 2025-11-25 with the
  `initialize` handshake) on one endpoint and streams responses as
  server-sent events; `sse` serves the older HTTP+SSE transport. stdio
  stays the default and is unchanged. `--version` prints the version.
  ADR 0001 records the decision.

### Changed

- The server is built through a small compatibility shim so it runs on
  both supported majors of the `mcp` SDK: 2.x (`MCPServer`, the
  2026-07-28 stateless revision with `server/discover`) and 1.x
  (`FastMCP`). The dependency range is now `mcp>=1.2,<3`, so a fresh
  install gets 2.x and speaks the current protocol revision.

## [0.0.5] - 2026-08-29

Adds the scheduled release-consistency check this repository was
missing, and refreshes the shared conformance gate.

### Added

- `scripts/check_suite_consistency.py` and a scheduled **Release
  Consistency** workflow compare this tree against what is actually
  published on PyPI. A version bumped in the tree and never released
  breaks nothing — the tree is consistent, the tests pass, the changelog
  is written — and only the index disagrees. That has happened three
  times in this suite, each time stranding a security floor that reached
  nobody.
- The check distinguishes the two directions: a tree ahead of the index
  is the expected transient between merging a bump and pushing its tag,
  while a tree *behind* it means a release was cut from somewhere other
  than this branch.

### Changed

- Refreshed `tests/test_suite_conformance.py` to the current canonical
  copy. This repository was carrying a 24-invariant version; the
  twenty-fifth is the one that requires the check added above, so it had
  been conformant only against an older bar.

## [0.0.4] - 2026-08-29

The first release since 0.0.2. **`0.0.3` was bumped in the tree but never
tagged or published**, so everything below has been sitting unreleased —
including a `cryptography` advisory floor that has therefore never reached a
dependent.

This release also brings the repository onto the suite conformance gate. It
had no `CHANGELOG.md`, no `CONTRIBUTING.md`, no `SECURITY.md`, and no
`docs/`, `examples/` or `benches/` directory.

### Fixed

- **`cryptography` floored at 50.0.0**, the release patching a
  high-severity advisory (#7, #8). Cut as `0.0.3` in the tree and never
  published, so no dependent has had it until now.

### Added

- **`benches/bench_bridge.py`** — per-payment cost, which is the only cost
  that matters for an agent making many small payments.

  The result is stark and was not previously measured: **signature recovery
  costs about 1,450x the dearest other step**, and roughly **360x the whole
  rest of the pipeline combined**. Normalising, checking and converting a
  mandate is around 10 microseconds; verifying its signature is about
  **3.8 milliseconds**.

  The practical consequence is a design rule: **verify once per mandate,
  not once per conversion**, and treat roughly **266 verifications per
  second** as the single-core ceiling. An x402 client paying per API call
  meets that long before it meets anything else here.

  Rejection is measured against acceptance too (~1.05). Recovery has to
  happen either way, so a rejection returning markedly faster would mean an
  early exit whose timing leaks how far the check got.

- **`docs/index.md`** — the canonical mandate, every function, and a
  section on what conversion does *not* check.

- **`examples/`** — three runnable examples: AP2 to `pain.001`, x402 to
  `pacs.008`, and the guardrails.

- **`SECURITY.md`** and **`CONTRIBUTING.md`**, both stating the rule that
  matters most: nothing in this package may move money.

- **`tests/test_suite_conformance.py`** — invariants shared across the
  suite, vendored from one canonical copy and checksummed by its own test.

### Documented

Writing the examples surfaced three behaviours that were not written down
anywhere. None is changed here; all three are now recorded in
`docs/index.md`:

- **`from_x402` does not read agent BICs.** A `pacs.008` built from an x402
  payload carries **empty** `debtor_agent_bic` and `creditor_agent_bic`.
- **A missing `execution_date` becomes `1970-01-01`** in
  `interbank_settlement_date` — the Unix epoch, silently.
- **A token symbol passes straight through**: `asset: "USDC"` becomes
  `interbank_settlement_currency: "USDC"`, where ISO 20022 expects ISO 4217.

`check_mandate` returns `ok: True` for all three. Schema validation
downstream at generation is the intended backstop; that split is
deliberate, but a caller who is not validating before sending should check
these.

- **An API inconsistency, recorded rather than smoothed over.**
  `check_mandate` answers under `ok`, while `validate_mandate_expiry` and
  `verify_x402_signature` answer under `is_valid` and
  `check_agent_spend_limits` under `is_allowed`.

## [0.0.2] - 2026-07-16

### Added

- Spend-cap, expiry, token-normalisation, Web3 signature and price-oracle
  tools (#5).
- Prompts and resources, for parity across the MCP suite (#4).
- `glama.json`, so Glama can build the server.

### Fixed

- `mcp` capped below 2.0. 2.0 removed `mcp.server.fastmcp`, the import this
  server uses (#3).
- The MCP inspector spawns the `ap2-iso20022-mcp` console script rather
  than `ap2-iso20022`.

### Changed

- Release workflow emits real provenance and an SBOM on publish (#2).
- Licensing ships as `Apache-2.0 OR MIT` (#9).

## [0.0.1] - 2026-07-02

Initial release: the AP2/x402 to ISO 20022 bridge, with `from_ap2`,
`from_x402`, `check_mandate`, `to_pain001` and `to_pacs008`, and an MCP
server exposing them as agent tools.

[0.0.7]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.7
[0.0.6]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.6
[0.0.5]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.5
[0.0.4]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.4
[0.0.2]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.2
[0.0.1]: https://github.com/sebastienrousseau/ap2-iso20022/releases/tag/v0.0.1
