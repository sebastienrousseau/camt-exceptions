# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.0.24] - Unreleased

### Added

- The wheel and the source archive carry the manual page: `pip install` puts
  `camt-exceptions-mcp(1)` into `share/man/man1` below the prefix. `make
  wheel-man` stages the page in the data folder of the wheel format,
  `pyproject.toml` includes it, and `make wheel-check`, run in CI and before
  a release, fails when a wheel has no page.

### Changed

- The `langchain` extra asks for `langchain-core >= 1.9.4` and installs from
  Python 3.11, which that release needs. On 3.10 it now installs nothing.
- The documentation builds on Python 3.13, with Sphinx 9.2 and myst-parser 5.

### Removed

- The `llamaindex` extra. `as_llamaindex_tools()` is unchanged and works with
  a LlamaIndex you install yourself (`pip install llama-index-core`).

### Fixed

- The README and the documentation gave `uvx camt-exceptions`, a program that
  the package does not have, so uvx ended with an error. They now give `uvx
  --from camt-exceptions camt-exceptions-mcp`. A test holds every command in
  the texts against the installed programs.

### Security

- No extra pulls orjson any more. Every release from 3.10.6 up to 3.13.0, the
  newest, is advised with no fix (GHSA-x24x-6cph-g679, critical;
  GHSA-8w9h-qcf8-jg86 and GHSA-gxwc-9pfr-x84p, high; GHSA-xx49-6mph-j9xm).
  It came with `langchain-core` by way of langsmith, which uses the fork
  meteorjson since 0.16.11.
- No extra pulls Pillow any more. Every release up to 13.0.0, the newest, is
  advised with no fix (GHSA-rr9w-vmjp-9cg9), and `llama-index-core` requires
  it. This package never used Pillow itself.
- `docutils >= 0.23.1` in the documentation toolchain
  (GHSA-v94f-35v7-v735, GHSA-c3cf-rq9c-2hg9).

## [0.0.23] - 2026-12-31

### Added

- A manual page, `camt-exceptions-mcp(1)`. `make man` generates it from the
  parser of the command line, with `scripts/gen_cli_docs.py`; what the
  parser does not know (exit status, examples) is in
  `scripts/man_pages.py`. A test compares the page with `--help`, in both
  directions.
- `GNUmakefile`: `make install` and `make uninstall` with `PREFIX` and
  `DESTDIR` for the launcher and its page, as in pain001. `make man-check`,
  run in CI, installs into an empty folder and fails when a program has
  no page or `man` gives a warning.

### Changed

- With GNU make, `make install` is now the Unix install. For the Python
  package, use `pip install -e .` or `make dev`.
- Dependency updates folded from Dependabot (#74 to #77) into
  `requirements/`: mypy 2.5.0, ruff 0.17.8 and pip-licenses 6.0.2; and the
  action pins.
- `_cli.build_parser` returns the parser that `_cli.serve` uses, as in
  bankstatementparser-mcp, so that the manual page comes from it.

### Fixed

- A date with a year too large for the schema validator ended
  `generate_message` and `validate_xml` with an `OverflowError`. The
  first now refuses it with the usual `ValueError`, the second with an
  error in its report. The fuzzer found it; its input is in the corpus.

### Security

- `docutils >= 0.23.1` in the build tree: earlier releases have
  GHSA-c3cf-rq9c-2hg9 and GHSA-v94f-35v7-v735.

## [0.0.22] - 2026-12-06

### Changed

- The shared suite conformance file is split by theme into
  `tests/test_suite_conformance.py` (versioning, the coverage gate, the
  Python floor) and `tests/test_suite_conformance_tooling.py` (shipped
  files, toolchain, CI), each within the 500-line file ceiling and each
  with its own canonical stamp. Every assertion is unchanged;
  `_dev_spec` is split into helpers to bring it under the complexity
  ceilings, and a new check fails if either file goes missing.
- `tests/test_suite_conformance.py` and
  `tests/test_suite_conformance_tooling.py` take the current canonical
  copies from code-portfolio-compliance (`suite_conformance/`, rolled
  out with `tools/suite_rollout.py`): their docstrings and the
  self-check's failure message now say where to change them. No
  assertion changes. `CONTRIBUTING.md` now say the same, and no longer
  describe one file from one canonical set.
- Dependencies: pip-licenses 5.5.5 to 6.0.1 in the SBOM lockfile, and
  the ClusterFuzzLite base-builder-python image digest moved to
  1947f32.

## [0.0.21] - 2026-12-05

### Added

- Fuzzing (AGENTS.md 6.1). Two Atheris targets: `fuzz/fuzz_validate_xml.py`
  validates arbitrary documents against both bundled schemas, and
  `fuzz/fuzz_tools.py` sends JSON tool calls, checked against each tool's
  signature as the MCP layer does, to every tool, the prompt and the
  resource. ClusterFuzzLite builds them from `.clusterfuzzlite/` (base image
  pinned by digest, moved by Dependabot) and runs them on every pull request
  (`.github/workflows/cflite-pr.yml`). `make check` replays the committed
  corpora in `fuzz/corpus/`, so a regression fails without Atheris
  installed.

### Fixed

- `generate_message` raised instead of returning an `{"error": ...}`
  payload on two records the fuzzer found: a field holding a character XML
  forbids (`\u0000`; autoescaping does not cover it) let the parser's
  `XMLResourceParseError` escape, and a `transactions` that is a number
  raised `TypeError` from the template's loop. The first is now a "not
  well-formed XML" error, and `transactions` must be a list.
- `CITATION.cff` (0.0.19) and the supported-versions table in `SECURITY.md`
  (0.0.18) had fallen behind the releases; both now name 0.0.21.

### Removed

- **Breaking:** the `crewai` extra. crewai pins `chromadb ~= 1.5.9`, and
  every chromadb release carries unfixed advisories (GHSA-36p7-vc44-83pf and
  GHSA-f4j7-r4q5-qw2c, critical; GHSA-xph7-9rjv-w5fr and
  GHSA-2wm9-hf6c-p5cr, high). `as_crewai_tools()` is unchanged and works
  with a crewai you install yourself (`pip install crewai`).

### Security

- The `llamaindex` extra installs from Python 3.11 only and pulls
  `pillow >= 13.0.0` (every earlier Pillow is advised, 5 critical); the fix
  needs Python 3.11, and on 3.10 it had resolved Pillow 12.3.0. The core
  package still supports 3.10, and on 3.10 that extra now installs nothing.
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
- `crewai` (optional) is declared for Python < 3.14, the range it supports.
  Without the marker Poetry could not resolve the project at all, which
  failed the release SBOM job since 0.0.19.
- The docs group installs `furo` from Python 3.11.5 with
  `soupsieve >= 4.0.0` (GHSA-6655-6qjp-jx7x, GHSA-7g44-g9rc-x53w,
  GHSA-mmhr-3c5m-f64f; 4.x needs Python 3.11.5), so no affected soupsieve
  can resolve.
- Every `pip install` in CI installs from a hash-pinned set
  (`requirements/runtime.txt`, `ci.txt`, `docs.txt`) through
  `scripts/ci-install.sh`, with the package on top via `--no-deps`. This
  clears the OpenSSF Scorecard Pinned-Dependencies alerts on `ci.yml`,
  `docs.yml`, `mutation.yml` and `mcp-inspect.yml`.
- Release SBOM tooling: `cyclonedx-bom` 9.0.2, `tomli` 2.5.0; GitHub
  Actions group updates (codeql-action 4.39.5, cosign-installer 4.1.4,
  sbom-action 0.24.4, scorecard-action 2.6.0).

### Changed

- The Glama score badge is the last badge in the README badge row, and
  `glama.json` states the licence as `Apache-2.0 OR MIT` and the tool count.

## [0.0.20] - 2026-10-04

### Changed

- Standardize license section heading in README to License for Glama directory and registry matcher consistency.
- Update locked dependencies to resolve transitive vulnerabilities.

## [0.0.19] - 2026-10-03

### Added

- Agent framework adapters in `camt_exceptions.adapters` wrapping all E&I
  tools into native tool formats for LangChain (`as_langchain_tools`),
  CrewAI (`as_crewai_tools`), and LlamaIndex (`as_llamaindex_tools`) via
  optional extras.
- Structured Tool Definition Quality Score (TDQS) descriptions across all 4
  MCP tools with explicit Purpose, When to use, When NOT to use,
  Behavioral transparency, and parameter constraints.
- Mutation testing of the tool handlers and the generator with mutmut 3,
  gated in CI by `scripts/mutation_gate.py` (workflow `mutation.yml`).
  Tools, the prompt and the resources are now registered in one block
  instead of with decorators, because mutmut never mutates a decorated
  function; the catalogue a client sees is unchanged.
- Property-based tests (Hypothesis) over the logic this package owns:
  every generated camt.056 and camt.029 message validates against its
  XSD whatever the record holds, every missing required field is named,
  an unknown message type always yields an `{"error": ...}` payload,
  `validate_xml` never raises and its report is internally consistent,
  the resources agree with the tools, and the prompt is a pure function
  of its argument.
- A 100% docstring gate (`interrogate`) in the lint job.
- A rendered documentation site (Sphinx, furo) at
  <https://sebastienrousseau.github.io/camt-exceptions/> with the README,
  the API reference, the ADRs, the roadmap and this changelog; built with
  warnings as errors and deployed from `main`.
- `--transport streamable-http` and `--transport sse`, with `--host` and
  `--port`. Streamable HTTP serves both current protocol revisions
  (2026-07-28 stateless with `server/discover`, and 2025-11-25 with the
  `initialize` handshake) on one endpoint and streams responses as
  server-sent events; `sse` serves the older HTTP+SSE transport. stdio
  stays the default and is unchanged. `--version` prints the version.
  ADR 0001 records the decision.
- Governance and supply-chain files at suite parity: `AGENTS.md`, `Makefile`,
  `DEVELOPMENT.md`, `.editorconfig`, `.pre-commit-config.yaml`,
  `ARCHITECTURE.md`, `GOVERNANCE.md`, `ROADMAP.md`, `MAINTAINERS.md`,
  `RELEASING.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `CITATION.cff`,
  `DCO.txt` and `docs/adr/`; OpenSSF Scorecard and DCO workflows;
  Dependabot; every action in every workflow pinned by commit SHA.
- Dual-licensing standard with full Apache-2.0 `LICENSE`, `LICENSE-APACHE`,
  `LICENSE-MIT`, and `LICENSES/` tree.

### Fixed

- `validate_xml` reports malformed input (empty, not XML, unbalanced
  tags) as `is_valid: false` with a `not well-formed XML: ...` error
  instead of raising. Before, the exception escaped the tool's
  `ValueError` translation and reached the client as a bare error, and
  a string that did not start with `<` was handed to xmlschema as a
  file path to open, so the message named a path on the server.

### Changed

- The server is built through a small compatibility shim so it runs on
  both supported majors of the `mcp` SDK: 2.x (`MCPServer`, the
  2026-07-28 stateless revision with `server/discover`) and 1.x
  (`FastMCP`). The dependency range is now `mcp>=1.2,<3`, so a fresh
  install gets 2.x and speaks the current protocol revision.

## [0.0.18] - 2026-08-29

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

## [0.0.17] - 2026-08-29

The first release since 0.0.15. **`0.0.16` was bumped in the tree but never
tagged or published**, so the `cryptography` advisory floor cut then has
never reached a dependent. This release ships it.

Also brings the repository onto the suite conformance gate: it had no
`CONTRIBUTING.md`, `SECURITY.md`, `docs/`, `examples/` or `benches/`.

### Fixed

- **`cryptography` floored at 50.0.0** (#9, #10), the release patching a
  high-severity advisory. Cut as `0.0.16` and never published. If you are
  pinned below `0.0.17`, upgrade.

### Added

- **`benches/bench_investigations.py`**. E&I messages are small, so there is
  no size axis worth sweeping — the cost is per call, which is how they
  arrive.

  About **0.25 ms per message** warm, so a queue of a few thousand
  investigations is a background job rather than a capacity problem.
  Validation costs about the same as generation (0.99x), so generating and
  then validating pays for the schema twice. Refusal is essentially free
  (~0.001 ms), the work skipped rather than done and discarded.

  **The first message in a process costs about 205 ms** against 0.32 ms for
  the second — a **640x** difference while the XSD compiles. Measured in a
  fresh interpreter, because timing it in-process reports the warm number.

- **`docs/index.md`**, **`examples/`** (two runnable examples),
  **`SECURITY.md`** and **`CONTRIBUTING.md`**.

- **`tests/test_suite_conformance.py`** — invariants shared across the
  suite, vendored from one canonical copy and checksummed by its own test.

### Documented

- **The two types do not require the same fields.** `camt.029` needs a
  `confirmation_code` that `camt.056` does not. Ask `get_required_fields`
  rather than assuming.

- **`generate_message` returns an error dict rather than raising.** A caller
  that does not check `"error"` will treat a refusal as a message. The
  benchmark here did exactly that on its first run — timing the rejection
  path for one of the two types and reporting it as throughput — which is
  why both the docs and `SECURITY.md` now say so.

### Changed

- CI lints, formats and runs `examples/` and `benches/`.

## [0.0.15] - 2026-07-16

Undocumented at the time; reconstructed from the commit history.

### Added

- Prompts and resources, for parity across the MCP suite (#7).
- `glama.json`, so Glama can build the server.

### Fixed

- `mcp` capped below 2.0. 2.0 removed `mcp.server.fastmcp`, the import this
  server uses (#6).

### Changed

- Release workflow emits real provenance and an SBOM on publish (#5).
- Licensing ships as `Apache-2.0 OR MIT` (#11).

## [0.0.14] - 2026-07-16

### Changed

- **Version** — suite-wide lockstep bump to `0.0.14`, following the core
  `camt053` 0.0.14 release, to keep the ISO 20022 MCP suite packages on
  the same version. No functional changes to the library or MCP server.

## [0.0.13] - 2026-07-16

### Changed

- **Version** — suite-wide lockstep bump to `0.0.13` to keep the ISO 20022
  MCP suite packages on the same version. No functional changes to the
  library or MCP server.

### Added

- **Load/stress test suite** (`tests/test_stress.py`, marker `perf`,
  excluded from the default coverage-gated run): sustained concurrent
  camt.056 generation + validation (32 workers × 300 iterations, zero
  errors, p95/p99 latency tripwires), a tracemalloc soak loop asserting
  bounded memory growth, and large-batch cases (500 transactions in one
  message; a 250-document burst). Run with
  `pytest tests/test_stress.py -m perf --no-cov`.

## [0.0.2] - 2026-07-12

### Added

- Initial public release: `camt.056.001.12` (FI to FI Payment Cancellation
  Request) and `camt.029.001.14` (Resolution of Investigation) generation
  and XSD validation, plus an MCP server exposing 4 tools over stdio.
