#!/bin/bash
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Builds every fuzz/fuzz_*.py Atheris target into a libFuzzer binary in
# $OUT for ClusterFuzzLite (AGENTS.md 6.1). Each target ships its
# committed corpus (fuzz/corpus/<target>/) as <target>_seed_corpus.zip.
#
# Runtime dependencies come from the hash-pinned requirements/fuzz.txt;
# the package itself is put on PyInstaller's search path (--paths)
# instead of an unpinnable `pip install .`. eth-hash and eth-keys load
# their backends with importlib, which PyInstaller cannot see, so the
# backends installed here are named as hidden imports.
set -euo pipefail
cd "${SRC:?}/ap2-iso20022"
: "${OUT:?}"

pip3 install --require-hashes -r requirements/fuzz.txt

built=0
for harness in fuzz/fuzz_*.py; do
  target="$(basename "$harness" .py)"
  compile_python_fuzzer "$harness" \
    --paths "$PWD" \
    --hidden-import eth_hash.backends.pycryptodome \
    --hidden-import eth_keys.backends.native
  (cd "fuzz/corpus/${target}" && zip -q "${OUT}/${target}_seed_corpus.zip" ./*)
  built=$((built + 1))
done

# An empty target list would otherwise pass as a build.
if [[ $built -eq 0 ]]; then
  echo "error: no fuzz/fuzz_*.py targets found" >&2
  exit 1
fi
