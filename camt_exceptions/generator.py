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

"""Generate and validate ISO 20022 Exceptions & Investigations (E&I) messages.

This is the ``camt`` counterpart to the generation engines elsewhere in the
suite: each supported message type bundles its official XSD plus a Jinja2
``template.xml``; :func:`generate_message` renders a record into XML and
:func:`validate_xml` checks any XML against the bundled schema.

Currently supported:

* ``camt.056.001.12`` -- FI to FI Payment Cancellation Request (recall or
  cancel a previously sent payment, e.g. a duplicate or erroneous transfer).

Additional E&I messages (camt.029 resolution of investigation, camt.026 unable
to apply, camt.027 claim non-receipt, camt.087 request to modify) plug in by
dropping their XSD + ``template.xml`` alongside and registering them in
:data:`MESSAGE_TYPES`.
"""

from __future__ import annotations

import functools
import io
from importlib.resources import files
from typing import Any

import jinja2
import xmlschema


class MessageSpec:
    """Static description of one supported E&I message type."""

    def __init__(
        self,
        message_type: str,
        name: str,
        required: tuple[str, ...],
    ) -> None:
        self.message_type = message_type
        self.name = name
        self.required = required


# Registry of supported message types. Adding a message = bundle its
# templates/<mt>/<mt>.xsd + template.xml and add a MessageSpec here.
MESSAGE_TYPES: dict[str, MessageSpec] = {
    "camt.056.001.12": MessageSpec(
        message_type="camt.056.001.12",
        name="FI to FI Payment Cancellation Request",
        required=(
            "assignment_id",
            "assigner_agent_bic",
            "assignee_agent_bic",
            "creation_date_time",
        ),
    ),
    "camt.029.001.14": MessageSpec(
        message_type="camt.029.001.14",
        name="Resolution of Investigation",
        required=(
            "assignment_id",
            "assigner_agent_bic",
            "assignee_agent_bic",
            "creation_date_time",
            "confirmation_code",
        ),
    ),
}


def list_message_types() -> list[dict[str, str]]:
    """Return every supported E&I message type and its human name."""
    return [
        {"message_type": s.message_type, "name": s.name}
        for s in MESSAGE_TYPES.values()
    ]


def _spec(message_type: str) -> MessageSpec:
    """Return the spec for a message type or raise a helpful ValueError."""
    spec = MESSAGE_TYPES.get(message_type)
    if spec is None:
        known = ", ".join(sorted(MESSAGE_TYPES))
        raise ValueError(
            f"unsupported message type {message_type!r}; supported: {known}"
        )
    return spec


def get_required_fields(message_type: str) -> list[str]:
    """Return the required top-level fields for a message type."""
    return list(_spec(message_type).required)


def _template_text(message_type: str) -> str:
    """Read the bundled Jinja template for a message type."""
    base = files("camt_exceptions") / "templates" / message_type
    return (base / "template.xml").read_text(encoding="utf-8")


@functools.cache
def _schema(message_type: str) -> xmlschema.XMLSchema:
    """Load (and cache) the bundled XSD for a message type."""
    base = files("camt_exceptions") / "templates" / message_type
    xsd = base / f"{message_type}.xsd"
    return xmlschema.XMLSchema(str(xsd))


@functools.cache
def _template(message_type: str) -> jinja2.Template:
    """Compile (and cache) the Jinja template for a message type."""
    env = jinja2.Environment(
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        autoescape=True,
    )
    return env.from_string(_template_text(message_type))


def _schema_errors(message_type: str, xml: str) -> list[str]:
    """Return the first line of every fault the bundled XSD finds in ``xml``.

    Raises:
        xmlschema.XMLResourceError, SyntaxError: not well-formed XML.
    """
    # Wrapped in a stream so xmlschema always reads the argument as XML
    # data: handed a bare string that does not start with ``<`` it would
    # try to open it as a file path or URL instead, and the error would
    # name a path on this machine.
    try:
        return [
            str(e).splitlines()[0]
            for e in _schema(message_type).iter_errors(io.StringIO(xml))
        ]
    except OverflowError as exc:
        # xmlschema reports a wrong date, but lets this one through: a
        # year too large for its date type. The document is as invalid.
        return [f"a date is out of range: {exc}"]


def generate_message(message_type: str, record: dict[str, Any]) -> str:
    """Render a validated E&I message to XML.

    Args:
        message_type: e.g. ``"camt.056.001.12"``.
        record: the message fields (see :func:`get_required_fields` for the
            required keys; ``transactions`` is a list of per-transaction dicts).

    Returns:
        The rendered ISO 20022 XML as a string.

    Raises:
        ValueError: unknown message type, a missing required field, a
            ``transactions`` value that is not a list, or output that is not
            well-formed or fails XSD validation.
    """
    spec = _spec(message_type)
    missing = [f for f in spec.required if not record.get(f)]
    if missing:
        raise ValueError(
            f"{message_type} is missing required field(s): "
            f"{', '.join(missing)}"
        )
    # The template loops over it; anything else either raises TypeError
    # inside Jinja (a number) or renders one transaction per character.
    if not isinstance(record.get("transactions", []), list):
        raise ValueError("'transactions' must be a list of objects")
    xml = _template(message_type).render(**record)
    try:
        errors = _schema_errors(message_type, xml)
    except (xmlschema.XMLResourceError, SyntaxError) as exc:
        # A field held a character XML forbids (a control character, say):
        # autoescaping covers markup, not those.
        first = str(exc).splitlines()[0]
        raise ValueError(
            f"generated {message_type} is not well-formed XML: {first}"
        ) from exc
    if errors:
        raise ValueError(
            f"generated {message_type} failed XSD validation: {errors[0]}"
        )
    return xml


def validate_xml(message_type: str, xml: str) -> dict[str, Any]:
    """Validate raw XML against a message type's bundled XSD.

    Returns:
        ``{"message_type": ..., "is_valid": bool, "errors": [...]}`` -- never
        raises on a validation failure or on malformed XML (only on an
        unknown message type).
    """
    _spec(message_type)
    try:
        errors = _schema_errors(message_type, xml)
    except (xmlschema.XMLResourceError, SyntaxError) as exc:
        # Not well-formed XML at all (xmlschema raises its own resource
        # error on 3.x and the parser's ``ParseError``, a ``SyntaxError``,
        # on 2.x). A validation report, not an exception, either way.
        errors = [f"not well-formed XML: {str(exc).splitlines()[0]}"]
    return {
        "message_type": message_type,
        "is_valid": not errors,
        "errors": errors,
    }
