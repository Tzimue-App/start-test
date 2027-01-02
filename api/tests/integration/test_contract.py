"""The code must produce what api/openapi.yaml describes: no more, no less."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from app.main import app

CONTRACT = Path(__file__).resolve().parents[2] / "openapi.yaml"

# All that the comparison ignores: the texts, the examples and the names FastAPI makes up.
# "info" holds only texts and the version number.
IGNORED = {
    "info",
    "title",
    "summary",
    "description",
    "example",
    "examples",
    "operationId",
}

# Under these keys, the keys are names chosen by the project: a property may be called
# "title". None of them is ignored.
NAMED = {
    "$defs",
    "callbacks",
    "content",
    "dependentSchemas",
    "encoding",
    "headers",
    "links",
    "parameters",
    "pathItems",
    "paths",
    "patternProperties",
    "properties",
    "requestBodies",
    "responses",
    "schemas",
    "securitySchemes",
    "variables",
    "webhooks",
}

# Under these keys, there are only values: they are compared as they are
VALUES = {
    "const",
    "default",
    "dependentRequired",
    "enum",
    "mapping",
    "scopes",
    "security",
}


def compared(node: Any, named: bool = False) -> Any:
    """The part of an OpenAPI description that the comparison looks at."""
    if isinstance(node, list):
        return [compared(item) for item in node]
    if not isinstance(node, dict):
        return node
    if named:
        return {name: compared(value) for name, value in node.items()}
    return {
        key: value if key in VALUES else compared(value, named=key in NAMED)
        for key, value in node.items()
        if key not in IGNORED
    }


def differences(contract: Any, code: Any, place: str = "") -> list[str]:
    """Each difference between two descriptions, with its place."""
    if not isinstance(contract, dict) or not isinstance(code, dict):
        if contract == code:
            return []
        return [f"{place}: {contract!r} in the contract, {code!r} in the code"]
    found = []
    for key in sorted(contract.keys() | code.keys(), key=str):
        inner = f"{place} > {key}" if place else str(key)
        if key not in code:
            found.append(f"{inner}: only in the contract")
        elif key not in contract:
            found.append(f"{inner}: only in the code")
        else:
            found += differences(contract[key], code[key], inner)
    return found


def compare(contract: dict[str, Any]) -> list[str]:
    return differences(compared(contract), compared(app.openapi()))


@pytest.fixture
def contract() -> Any:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def change(contract: dict[str, Any], place: str, value: Any) -> None:
    """Writes a value at a place of the contract, or removes what is there if None."""
    *parents, last = place.split(" > ")
    for key in parents:
        contract = contract[key]
    if value is None:
        del contract[last]
    else:
        contract[last] = value


def test_the_code_follows_the_contract(contract: dict[str, Any]) -> None:
    assert compare(contract) == []


def test_every_route_is_compared() -> None:
    """FastAPI leaves some routes out of its description: none may hide there."""
    routes = [getattr(route, "path", repr(route)) for route in app.routes]

    assert routes == list(app.openapi()["paths"])


OPERATION = "paths > /version > get"
ANSWER = f"{OPERATION} > responses > 200"
SCHEMA = "components > schemas > Versions"


@pytest.mark.parametrize(
    ("place", "value", "expected"),
    [
        # Intentionally wrong: a route that the code does not have
        pytest.param(
            "paths > /health",
            {"get": {"responses": {"200": {"description": "Healthy"}}}},
            "paths > /health: only in the contract",
            id="route added",
        ),
        # Intentionally wrong: the route of the code is missing
        pytest.param(
            "paths > /version",
            None,
            "paths > /version: only in the code",
            id="route missing",
        ),
        # Intentionally wrong: a method that the code does not have
        pytest.param(
            "paths > /version > post",
            {"responses": {"200": {"description": "Done"}}},
            "paths > /version > post: only in the contract",
            id="method added",
        ),
        # Intentionally wrong: a status code that the code does not declare
        pytest.param(
            f"{OPERATION} > responses > 503",
            {"description": "Not ready"},
            f"{OPERATION} > responses > 503: only in the contract",
            id="status code added",
        ),
        # Intentionally wrong: a media type that the code does not declare
        pytest.param(
            f"{ANSWER} > content > text/plain",
            {"schema": {"type": "string"}},
            f"{ANSWER} > content > text/plain: only in the contract",
            id="media type added",
        ),
        # Intentionally wrong: a parameter that the code does not take
        pytest.param(
            f"{OPERATION} > parameters",
            [{"name": "module", "in": "query", "schema": {"type": "string"}}],
            f"{OPERATION} > parameters: only in the contract",
            id="parameter added",
        ),
        # Intentionally wrong: a request body that the code does not take
        pytest.param(
            f"{OPERATION} > requestBody",
            {"content": {"application/json": {"schema": {"type": "object"}}}},
            f"{OPERATION} > requestBody: only in the contract",
            id="request body added",
        ),
        # Intentionally wrong: the version is a number, the code gives a string
        pytest.param(
            f"{SCHEMA} > properties > version > type",
            "integer",
            f"{SCHEMA} > properties > version > type: "
            "'integer' in the contract, 'string' in the code",
            id="another type",
        ),
        # Intentionally wrong: modules is no longer required, the code always gives it
        pytest.param(
            f"{SCHEMA} > required",
            ["version"],
            f"{SCHEMA} > required: "
            "['version'] in the contract, ['version', 'modules'] in the code",
            id="field no longer required",
        ),
        # Intentionally wrong: the versions of the modules are numbers
        pytest.param(
            f"{SCHEMA} > properties > modules > additionalProperties > type",
            "number",
            f"{SCHEMA} > properties > modules > additionalProperties > type: "
            "'number' in the contract, 'string' in the code",
            id="another type of additionalProperties",
        ),
        # Intentionally wrong: a field that the code does not give, named like a text
        # that the comparison ignores elsewhere
        pytest.param(
            f"{SCHEMA} > properties > title",
            {"type": "string"},
            f"{SCHEMA} > properties > title: only in the contract",
            id="field called title",
        ),
    ],
)
def test_reports_a_wrong_contract(
    contract: dict[str, Any], place: str, value: Any, expected: str
) -> None:
    change(contract, place, value)

    assert compare(contract) == [expected]


def test_reports_every_difference(contract: dict[str, Any]) -> None:
    # Intentionally wrong: a schema that the code does not have, and a version that
    # is a boolean
    change(contract, "components > schemas > Health", {"type": "object"})
    change(contract, f"{SCHEMA} > properties > version > type", "boolean")

    assert len(compare(contract)) == 2


@pytest.mark.parametrize(
    ("place", "value"),
    [
        pytest.param("info > version", "9.9.9", id="version number"),
        pytest.param(f"{OPERATION} > summary", "Another text", id="summary"),
        pytest.param(f"{ANSWER} > description", "Another text", id="description"),
        pytest.param(f"{SCHEMA} > title", "Another text", id="title of a schema"),
        pytest.param(f"{OPERATION} > operationId", "another", id="operationId"),
        pytest.param(
            f"{ANSWER} > content > application/json > example", {}, id="example"
        ),
    ],
)
def test_ignores_what_changes_no_exchange(
    contract: dict[str, Any], place: str, value: Any
) -> None:
    change(contract, place, value)

    assert compare(contract) == []
