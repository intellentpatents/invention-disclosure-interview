import json
from pathlib import Path

import jsonschema
import pytest

SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "invention-disclosure-interview" / "references" / "output-schema.json"
)


def load_schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


MINIMAL_VALID = {
    "meta": {"title": "Drip Valve", "slug": "drip_valve", "schema_version": "1.0"},
    "problem": {"problem_statement": "Valves clog on hard water."},
    "invention": {"summary": "A self-cleaning drip valve."},
}


def test_schema_is_valid_jsonschema():
    jsonschema.Draft202012Validator.check_schema(load_schema())


def test_minimal_valid_instance_passes():
    jsonschema.validate(MINIMAL_VALID, load_schema())


def test_missing_required_meta_fails():
    bad = {"problem": {}, "invention": {}}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load_schema())


def test_bad_slug_pattern_fails():
    bad = json.loads(json.dumps(MINIMAL_VALID))
    bad["meta"]["slug"] = "Has Spaces"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load_schema())


def test_wrong_schema_version_fails():
    # The v1.0 schema pins schema_version via const, so it validates only 1.0 docs.
    bad = json.loads(json.dumps(MINIMAL_VALID))
    bad["meta"]["schema_version"] = "2.0"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load_schema())


def test_no_place_for_an_opinion_field():
    # additionalProperties:false means a stray opinion cannot be represented at all.
    bad = json.loads(json.dumps(MINIMAL_VALID))
    bad["opinion"] = "this looks patentable"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load_schema())
