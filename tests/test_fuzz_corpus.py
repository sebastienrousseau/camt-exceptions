# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Replay the committed fuzz corpora through the Atheris harnesses.

``fuzz/fuzz_*.py`` are run by ClusterFuzzLite with Atheris, which is not
installed here. Each harness's ``test_one_input`` holds its contract, so
loading it with a stand-in ``atheris`` module and feeding it every
committed input makes ``make check`` fail on a regression of any input
the fuzzer once found, without the fuzzer.
"""

import contextlib
import importlib.util
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

FUZZ = Path(__file__).resolve().parent.parent / "fuzz"
TARGETS = ("fuzz_tools", "fuzz_validate_xml")


def _load(target: str) -> types.ModuleType:
    """Import one harness with a stand-in for the ``atheris`` module."""
    stub = types.ModuleType("atheris")
    stub.instrument_imports = contextlib.nullcontext  # type: ignore[attr-defined]
    spec = importlib.util.spec_from_file_location(
        target, FUZZ / f"{target}.py"
    )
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


HARNESSES = {target: _load(target) for target in TARGETS}
CASES = [
    (target, path)
    for target in TARGETS
    for path in sorted((FUZZ / "corpus" / target).iterdir())
]


@pytest.mark.parametrize("target", TARGETS)
def test_corpus_is_not_empty(target: str) -> None:
    """An empty corpus would make the replay below pass vacuously."""
    assert len(list((FUZZ / "corpus" / target).iterdir())) >= 5


@pytest.mark.parametrize(
    ("target", "path"), CASES, ids=[f"{t}/{p.name}" for t, p in CASES]
)
def test_corpus_input_keeps_the_contract(target: str, path: Path) -> None:
    """Every committed input runs through its harness without a crash."""
    HARNESSES[target].test_one_input(path.read_bytes())


@pytest.mark.parametrize(
    "data",
    [b"", b"\xff", b"[]", b'{"tool": "nope", "args": {}}', b"[" * 100_000],
)
def test_non_calls_are_skipped(data: bytes) -> None:
    """Input that is not a tool call never reaches a tool."""
    HARNESSES["fuzz_tools"].test_one_input(data)


def test_rejected_arguments_are_skipped() -> None:
    """Arguments the MCP layer would reject are not reported as crashes."""
    HARNESSES["fuzz_tools"].test_one_input(
        b'{"tool": "generate_message", "args": {}}'
    )


def test_a_non_dict_answer_is_a_crash() -> None:
    """The tools harness fails when a tool breaks the answer contract."""
    harness = HARNESSES["fuzz_tools"]
    with (
        mock.patch.dict(harness.TOOLS, {"validate_xml": lambda **_: 42}),
        pytest.raises(TypeError),
    ):
        harness.test_one_input(b'{"tool": "validate_xml", "args": {}}')


@pytest.mark.parametrize(
    ("report", "error"),
    [
        ({"error": "unsupported"}, TypeError),
        ({"is_valid": True, "errors": ["x"]}, AssertionError),
    ],
)
def test_a_malformed_report_is_a_crash(report: dict, error: type) -> None:
    """The XML harness fails when validate_xml breaks its report shape."""
    harness = HARNESSES["fuzz_validate_xml"]
    with (
        mock.patch.object(harness.srv, "validate_xml", lambda *_: report),
        pytest.raises(error),
    ):
        harness.test_one_input(b"<Document/>")
