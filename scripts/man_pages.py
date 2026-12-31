# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""What the manual pages say that the parsers do not know.

``scripts/gen_cli_docs.py`` puts this beside the options and commands it
reads from each program's own parser. Every example here has been run.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

Terms = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Page:
    """The hand-written part of one program's manual page."""

    program: str
    summary: str
    parser: str
    description: tuple[str, ...]
    exit_status: Terms
    examples: Terms
    see_also: tuple[str, ...]
    environment: Terms = ()
    files: Terms = ()


REPOSITORY = "https://github.com/sebastienrousseau/camt-exceptions"


def parser() -> argparse.ArgumentParser:
    """The parser of the program."""
    from camt_exceptions import __version__, _cli

    return _cli.build_parser("camt-exceptions-mcp", __version__)


PAGES = (
    Page(
        program="camt-exceptions-mcp",
        summary="MCP server to cancel payments with ISO 20022 messages",
        parser="man_pages:parser",
        description=(
            "camt-exceptions-mcp is a Model Context Protocol (MCP) server. "
            "It gives an AI assistant tools to write and check two ISO 20022 "
            "messages: camt.056, which asks a bank to cancel a payment, and "
            "camt.029, which answers that request. It sends nothing to a "
            "bank.",
            "An MCP client starts it and speaks to it on the standard input "
            "and output. With --transport it listens for HTTP instead; that "
            "way has no sign-in, so keep it on this computer or behind a "
            "proxy that has one.",
        ),
        exit_status=(
            ("0", "The server ended, or printed its help or version."),
            ("1", "The server could not start, for example on a wrong port."),
            ("2", "The options are wrong."),
        ),
        examples=(
            (
                "Add the server to an MCP client, in the client's "
                "configuration:",
                '{ "mcpServers": { "camt-exceptions": '
                '{ "command": "camt-exceptions-mcp" } } }',
            ),
            (
                "Listen on this computer at http://127.0.0.1:8000/mcp:",
                "camt-exceptions-mcp --transport streamable-http",
            ),
            (
                "Listen on another port, for clients with HTTP+SSE:",
                "camt-exceptions-mcp --transport sse --port 8053",
            ),
            (
                "Check which version is installed:",
                "camt-exceptions-mcp --version",
            ),
        ),
        see_also=("https://github.com/sebastienrousseau/camt-exceptions",),
    ),
)
