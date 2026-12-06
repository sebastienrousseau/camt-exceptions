# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Coverage-guided fuzzing of ``validate_xml`` with Atheris.

Each input is decoded as one XML document (invalid UTF-8 replaced, so
libFuzzer's byte mutations of the seed corpus stay XML-shaped) and
validated against every bundled E&I schema through the ``validate_xml``
tool. The tool must answer with a report, ``{"message_type", "is_valid",
"errors"}``, whatever it is handed; an exception or any other shape is a
crash libFuzzer reports and minimises.

``tests/test_fuzz_corpus.py`` replays the committed corpus
(``fuzz/corpus/fuzz_validate_xml``) through ``test_one_input`` in
``make check``, so a regression fails without Atheris installed.

Run (Linux x86_64; ClusterFuzzLite builds it from ``.clusterfuzzlite``)::

    pip install atheris
    pip install -e .
    python fuzz/fuzz_validate_xml.py -max_total_time=60 -max_len=16384 \
        work-corpus/ fuzz/corpus/fuzz_validate_xml/
"""

import sys

import atheris

with atheris.instrument_imports():
    from camt_exceptions import generator
    from camt_exceptions import server as srv

MESSAGE_TYPES = tuple(generator.MESSAGE_TYPES)


def test_one_input(data: bytes) -> None:
    """Validate one fuzzed document against every bundled schema."""
    xml = data.decode("utf-8", errors="replace")
    for message_type in MESSAGE_TYPES:
        report = srv.validate_xml(message_type, xml)
        if not isinstance(report.get("is_valid"), bool):
            raise TypeError(f"validate_xml answered {report!r}")
        if report["is_valid"] == bool(report["errors"]):
            raise AssertionError(f"is_valid disagrees with errors: {report}")


def main() -> None:
    """Hand the target to libFuzzer."""
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
