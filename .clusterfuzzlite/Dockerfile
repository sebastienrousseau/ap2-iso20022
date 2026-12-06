# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# ClusterFuzzLite's build image for Python (AGENTS.md 6.1): it brings
# Atheris and PyInstaller. Pinned by digest so the tag cannot change what
# builds; Dependabot (docker, /.clusterfuzzlite) moves it.
FROM gcr.io/oss-fuzz-base/base-builder-python:v1@sha256:1947f3209728b76f2fdc47c51ced3a7655ad4f8fe084130693de7b18548d1a13
COPY . $SRC/ap2-iso20022
WORKDIR $SRC/ap2-iso20022
COPY .clusterfuzzlite/build.sh $SRC/
