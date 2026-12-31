# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""The commands in the texts are programs that the package installs.

The README said ``uvx camt-exceptions``. The package has no program of
that name, so uvx ended with an error. Every command that a text gives for
this package is held against the entry points of the installed package.
"""

from __future__ import annotations

import re
from importlib.metadata import distribution
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "camt-exceptions"
TEXTS = ("README.md", "docs/index.md", "glama.json")

SHELL_BLOCK = re.compile(r"^```(?:sh|bash|console)\n(.*?)^```", re.M | re.S)
JSON_COMMAND = re.compile(r'"command":\s*"([^"]+)"')
INLINE_COMMAND = re.compile(rf"`({PACKAGE}\S* --[^`]+)`")


def _programs() -> set[str]:
    points = distribution(PACKAGE).entry_points
    return {point.name for point in points if point.group == "console_scripts"}


def _program_of(line: str) -> str | None:
    """Name the program of this package that a command line starts."""
    words = line.split("#")[0].removeprefix("$ ").split()
    if words[:2] == ["uvx", "--from"]:
        return words[3] if words[2].startswith(PACKAGE) else None
    if words[:1] == ["uvx"]:
        words = words[1:]
    return words[0] if words and words[0].startswith(PACKAGE) else None


def _commands(text: str) -> list[str]:
    lines = [
        line
        for block in SHELL_BLOCK.findall(text)
        for line in block.splitlines()
    ]
    lines += INLINE_COMMAND.findall(text)
    named = [_program_of(line) for line in lines]
    return [name for name in named if name] + JSON_COMMAND.findall(text)


@pytest.mark.parametrize("name", TEXTS)
def test_every_command_in_a_text_is_an_installed_program(name: str) -> None:
    commands = _commands((ROOT / name).read_text(encoding="utf-8"))
    assert commands, f"{name} names no command of {PACKAGE}"
    assert set(commands) <= _programs()


@pytest.mark.parametrize(
    ("line", "program"),
    [
        ("uvx camt-exceptions", "camt-exceptions"),
        ("uvx --from camt-exceptions camt-exceptions-mcp", f"{PACKAGE}-mcp"),
        ("$ camt-exceptions-mcp --version  # check", f"{PACKAGE}-mcp"),
        ("pip install camt-exceptions", None),
        ("uvx --from other camt-exceptions", None),
        ("# a comment", None),
    ],
)
def test_a_command_line_is_read_as_uvx_reads_it(
    line: str, program: str | None
) -> None:
    assert _program_of(line) == program
