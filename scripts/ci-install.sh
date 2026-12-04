#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Install a hash-pinned requirement set, then this package on top.
#
#   scripts/ci-install.sh requirements/ci.txt
#
# Every dependency comes from the hash-pinned file (pip --require-hashes)
# and the package goes on editable with --no-deps (so coverage and
# mutmut see the source tree), so nothing in CI resolves an unpinned
# package (OpenSSF Scorecard Pinned-Dependencies).
set -euo pipefail

requirements="${1:?usage: scripts/ci-install.sh <requirements.txt>}"

pip install --require-hashes -r "$requirements"
pip install --no-deps -e .
pip check
