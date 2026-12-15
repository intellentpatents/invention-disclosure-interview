"""Check a disclosure record against output-schema.json with the standard library.

Covers only the JSON Schema keywords that schema uses, so the skill runs in tools
that cannot install packages. The tests compare it with the ``jsonschema`` package.
"""
from __future__ import annotations

import re
from typing import Any

SUPPORTED_KEYWORDS = frozenset({
    "type", "required", "properties", "additionalProperties", "items",
    "const", "minLength", "pattern", "$ref",
})

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class DisclosureDataError(ValueError):
    """The captured data does not fit the disclosure schema."""


def check(data: Any, schema: dict[str, Any]) -> None:
    """Raise DisclosureDataError, naming the field, on the first problem found."""
    _check(data, schema, schema, "")


def _join(where: str, key: str) -> str:
    return f"{where}.{key}" if where else key


def _check(value: Any, rule: dict[str, Any], root: dict[str, Any], where: str) -> None:
    if "$ref" in rule:
        target: Any = root
        for part in rule["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        _check(value, target, root, where)
    name = where or "record"

    if "type" in rule:
        allowed = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
        if not any(_TYPES[t](value) for t in allowed):
            raise DisclosureDataError(f"{name}: expected {' or '.join(allowed)}, got {value!r:.60}")
    if "const" in rule and value != rule["const"]:
        raise DisclosureDataError(f"{name}: must be {rule['const']!r}, got {value!r:.60}")

    if isinstance(value, str):
        if len(value) < rule.get("minLength", 0):
            raise DisclosureDataError(f"{name}: must not be empty")
        if "pattern" in rule and not re.search(rule["pattern"], value):
            raise DisclosureDataError(f"{name}: {value!r:.60} does not match {rule['pattern']}")
    elif isinstance(value, dict):
        for key in rule.get("required", []):
            if key not in value:
                raise DisclosureDataError(f"{_join(where, key)}: is required but missing")
        props = rule.get("properties", {})
        for key, item in value.items():
            if key in props:
                _check(item, props[key], root, _join(where, key))
            elif rule.get("additionalProperties") is False:
                raise DisclosureDataError(f"{_join(where, key)}: is not a field in the schema")
    elif isinstance(value, list) and "items" in rule:
        for i, item in enumerate(value):
            _check(item, rule["items"], root, f"{where}[{i}]")
