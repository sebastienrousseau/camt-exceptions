<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Development

Developer entry point for `camt-exceptions`.

## Setup

```console
git clone https://github.com/sebastienrousseau/camt-exceptions.git
cd camt-exceptions
python3 -m venv .venv
source .venv/bin/activate
make dev
```

## Running Verification Gates

```console
make check
```

This runs:
1. `make lint`: `ruff` and `black --check`.
2. `make type-check`: `mypy` strict mode.
3. `make test`: `pytest` with 100% line and branch coverage requirement,
   including the fuzz corpus replay (see Fuzzing below).
4. `make verify-versions`: proves `pyproject.toml`, `glama.json`, `server.json`, `CITATION.cff`, and `CHANGELOG.md` agree.

## Fuzzing

Two [Atheris](https://github.com/google/atheris) targets cover the input
this server takes from clients it does not control:

- `fuzz/fuzz_validate_xml.py` decodes each input as one XML document and
  validates it against every bundled schema through `validate_xml`, which
  must answer with a report (`is_valid` agreeing with `errors`) whatever it
  is handed.
- `fuzz/fuzz_tools.py` sends each input as one JSON tool call, its
  arguments checked against the tool's signature as the MCP layer does, to
  `get_required_fields`, `generate_message`, `validate_xml`, the prompt and
  the required-fields resource. A tool must answer with a JSON-serialisable
  dict or an `{"error": ...}` payload; `generate_message` renders the record
  through the template, so a record that breaks the XML shows up here.

Any exception is a crash.

- **On pull requests**, ClusterFuzzLite (`.github/workflows/cflite-pr.yml`)
  builds the targets from `.clusterfuzzlite/` and fuzzes them for five
  minutes.
- **In `make check`**, `tests/test_fuzz_corpus.py` replays every file in
  `fuzz/corpus/<target>/` through its target, so a regression fails without
  Atheris installed. The `crash-*` files are inputs that once crashed a
  tool; keep each one there when fixing what it found.
- **Locally** (Linux x86_64; Atheris has no macOS wheels):

  ```console
  pip install atheris
  python fuzz/fuzz_validate_xml.py -max_total_time=60 \
      work-corpus/ fuzz/corpus/fuzz_validate_xml/
  ```

## Guidelines

- All commits follow Conventional Commits format (`feat:`, `fix:`, `docs:`, etc.) and signoffs.
- Releases increment strictly by 0.0.1 on `feat/v<next-version>`.
- Dual licensing is maintained under Apache-2.0 OR MIT.
