# Copyright (C) 2023-2026 Sebastien Rousseau.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for the E&I generation engine (camt.056)."""

import re

import jinja2
import pytest

from camt_exceptions import generator

MT = "camt.056.001.12"


@pytest.fixture
def record():
    return {
        "assignment_id": "CXL-001",
        "assigner_agent_bic": "DEUTDEFF",
        "assignee_agent_bic": "COBADEFF",
        "creation_date_time": "2026-03-02T10:00:00",
        "original_msg_id": "MSG-ORIG-001",
        "original_msg_nm_id": "pacs.008.001.08",
        "transactions": [
            {
                "original_end_to_end_id": "E2E-001",
                "original_tx_id": "TX-001",
                "original_interbank_settlement_amount": "1000.00",
                "original_interbank_settlement_currency": "EUR",
                "cancellation_reason_cd": "DUPL",
            }
        ],
    }


def test_list_message_types():
    types = generator.list_message_types()
    assert {
        "message_type": MT,
        "name": "FI to FI Payment Cancellation Request",
    } in types
    assert [t["message_type"] for t in types] == list(generator.MESSAGE_TYPES)


def test_message_spec_holds_its_fields():
    spec = generator.MessageSpec("camt.999.001.01", "Probe", ("a", "b"))
    assert (spec.message_type, spec.name, spec.required) == (
        "camt.999.001.01",
        "Probe",
        ("a", "b"),
    )


def test_get_required_fields():
    req = generator.get_required_fields(MT)
    assert "assignment_id" in req and "assigner_agent_bic" in req


def test_get_required_fields_unknown_raises():
    with pytest.raises(ValueError) as info:
        generator.get_required_fields("camt.999.001.01")
    assert str(info.value) == (
        "unsupported message type 'camt.999.001.01'; "
        "supported: camt.029.001.14, camt.056.001.12"
    )


def test_generate_message_is_xsd_valid(record):
    xml = generator.generate_message(MT, record)
    assert xml.startswith("<?xml")
    assert "urn:iso:std:iso:20022:tech:xsd:camt.056.001.12" in xml
    # Round-trip: the generated XML validates against the bundled XSD.
    assert generator.validate_xml(MT, xml)["is_valid"] is True


def test_generate_message_minimal_without_transactions():
    # Only the required assignment fields -- still XSD-valid.
    xml = generator.generate_message(
        MT,
        {
            "assignment_id": "CXL-2",
            "assigner_agent_bic": "DEUTDEFF",
            "assignee_agent_bic": "COBADEFF",
            "creation_date_time": "2026-03-02T10:00:00",
        },
    )
    assert generator.validate_xml(MT, xml)["is_valid"] is True


def test_generate_message_missing_required_field():
    with pytest.raises(ValueError, match="missing required field"):
        generator.generate_message(MT, {"assignment_id": "X"})


def test_generate_message_unknown_type():
    with pytest.raises(ValueError, match="unsupported message type"):
        generator.generate_message("camt.999.001.01", {})


@pytest.mark.parametrize("transactions", [5, "E2E-001", {"a": 1}])
def test_generate_message_refuses_transactions_that_are_not_a_list(
    record, transactions
):
    # Found by fuzz/fuzz_tools.py: a number raised TypeError out of the
    # template's loop instead of an error payload.
    record["transactions"] = transactions
    with pytest.raises(ValueError) as info:
        generator.generate_message(MT, record)
    assert str(info.value) == "'transactions' must be a list of objects"


@pytest.mark.parametrize("bad", ["\x00", "CXL\x1f001"])
def test_generate_message_refuses_characters_xml_forbids(record, bad):
    # Found by fuzz/fuzz_tools.py: autoescaping leaves control characters
    # alone, and the parse error escaped generate_message.
    record["assignment_id"] = bad
    with pytest.raises(ValueError) as info:
        generator.generate_message(MT, record)
    # The parser's own first line follows, saying where and why.
    assert str(info.value).startswith(
        f"generated {MT} is not well-formed XML: "
    )
    assert "not well-formed (invalid token)" in str(info.value)


def test_generate_message_rejects_invalid_output(monkeypatch, record):
    # If a template ever renders schema-invalid XML, generation must refuse it
    # rather than emit bad output. Force that path with a broken template.
    generator._template.cache_clear()
    bad = jinja2.Environment(autoescape=True).from_string("<Document/>")
    monkeypatch.setattr(generator, "_template", lambda mt: bad)
    with pytest.raises(ValueError) as info:
        generator.generate_message(MT, record)
    # The refusal carries the schema's own first line for the very
    # document validate_xml would report on (xmlschema prints the
    # element's object address in that line, so it is masked).
    reason = generator.validate_xml(MT, "<Document/>")["errors"][0]
    mask = re.compile(r" at 0x[0-9a-f]+")
    assert mask.sub("", str(info.value)) == mask.sub(
        "", f"generated {MT} failed XSD validation: {reason}"
    )


def test_template_is_read_from_the_bundled_file(record):
    # The compiled template is cached per process; clearing the cache
    # forces the read from the package data so a wrong path or name
    # cannot hide behind a warm cache.
    generator._template.cache_clear()
    xml = generator.generate_message(MT, record)
    assert "<FIToFIPmtCxlReq>" in xml
    assert generator.validate_xml(MT, xml)["is_valid"] is True


def test_validate_xml_detects_invalid():
    result = generator.validate_xml(MT, "<Document>not valid</Document>")
    assert result["is_valid"] is False
    assert len(result["errors"]) == 1
    assert result["errors"][0].startswith("failed validating ")


def test_validate_xml_unknown_type_raises():
    with pytest.raises(ValueError, match="unsupported message type"):
        generator.validate_xml("camt.999.001.01", "<x/>")


# --- camt.029 Resolution of Investigation -----------------------------------

MT029 = "camt.029.001.14"


def test_camt029_listed_and_required():
    assert MT029 in {t["message_type"] for t in generator.list_message_types()}
    assert "confirmation_code" in generator.get_required_fields(MT029)


def test_camt029_generates_xsd_valid():
    xml = generator.generate_message(
        MT029,
        {
            "assignment_id": "RES-1",
            "assigner_agent_bic": "COBADEFF",
            "assignee_agent_bic": "DEUTDEFF",
            "creation_date_time": "2026-03-03T10:00:00",
            "confirmation_code": "CNCL",
        },
    )
    assert "urn:iso:std:iso:20022:tech:xsd:camt.029.001.14" in xml
    assert generator.validate_xml(MT029, xml)["is_valid"] is True


def test_camt029_with_resolved_case_is_valid():
    xml = generator.generate_message(
        MT029,
        {
            "assignment_id": "RES-2",
            "assigner_agent_bic": "COBADEFF",
            "assignee_agent_bic": "DEUTDEFF",
            "creation_date_time": "2026-03-03T10:00:00",
            "confirmation_code": "RJCR",
            "resolved_case_id": "CASE-9",
        },
    )
    assert generator.validate_xml(MT029, xml)["is_valid"] is True


def test_camt029_missing_confirmation_code():
    with pytest.raises(ValueError, match="missing required field"):
        generator.generate_message(
            MT029,
            {
                "assignment_id": "RES-3",
                "assigner_agent_bic": "COBADEFF",
                "assignee_agent_bic": "DEUTDEFF",
                "creation_date_time": "2026-03-03T10:00:00",
            },
        )


@pytest.mark.parametrize(
    "xml", ["", "   ", "not xml at all", "<a>", "<a></b>"]
)
def test_validate_xml_reports_malformed_input_instead_of_raising(xml):
    # Malformed input is a validation failure, not an exception: the MCP
    # tool only translates ValueError into its error envelope, so anything
    # else would reach the client as a bare "Error executing tool". A string
    # that is not XML must also never be treated as a path to open.
    result = generator.validate_xml(MT, xml)
    assert result["is_valid"] is False
    assert len(result["errors"]) == 1
    assert result["errors"][0].startswith("not well-formed XML: ")
    assert "line 1, column" in result["errors"][0]
    assert "file:" not in result["errors"][0]


# A year the schema validator cannot hold; found by the fuzzer.
HUGE_YEAR = "202666666666666666666666666666-06-21T10:00:00"


def test_generate_message_refuses_a_year_out_of_range(record):
    """The usual ValueError, not the validator's OverflowError."""
    record["creation_date_time"] = HUGE_YEAR
    with pytest.raises(ValueError, match="failed XSD validation: .*year"):
        generator.generate_message("camt.056.001.12", record)


def test_validate_xml_reports_a_year_out_of_range(record):
    """The document is refused in the report; nothing is raised."""
    xml = generator.generate_message("camt.056.001.12", record)
    bad = xml.replace(record["creation_date_time"], HUGE_YEAR)
    assert bad != xml
    report = generator.validate_xml("camt.056.001.12", bad)
    assert report["is_valid"] is False
    assert len(report["errors"]) == 1
    assert "year" in report["errors"][0]
