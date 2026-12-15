import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invention-disclosure-interview" / "scripts"))
import assemble_output as ao  # noqa: E402

VALID = {
    "meta": {"title": "Drip Valve Mk II", "slug": "drip_valve_mk_ii", "schema_version": "1.0"},
    "problem": {"problem_statement": "Valves clog on hard water."},
    "invention": {
        "summary": "A self-cleaning drip valve.",
        "parameters_global": [
            {"name": "line pressure", "value_or_range": "200", "units": "kPa", "notes": ""}
        ],
    },
}
MEMO = "# Invention Disclosure: Drip Valve Mk II\n\n## Problem\n...\n"


def test_slugify():
    assert ao.slugify("Drip Valve Mk II!") == "drip_valve_mk_ii"
    assert ao.slugify("   ") == "disclosure"


def test_assemble_writes_both_files(tmp_path):
    res = ao.assemble(VALID, MEMO, output_dir=str(tmp_path))
    jp, mp = Path(res["json_path"]), Path(res["memo_path"])
    assert jp.exists() and mp.exists()
    assert jp.name == "disclosure_drip_valve_mk_ii.json"
    assert mp.read_text(encoding="utf-8") == MEMO
    assert res["slug"] == "drip_valve_mk_ii"


def test_written_json_revalidates(tmp_path):
    res = ao.assemble(VALID, MEMO, output_dir=str(tmp_path))
    data = json.loads(Path(res["json_path"]).read_text(encoding="utf-8"))
    ao.validate(data)  # must not raise


def test_invalid_data_raises(tmp_path):
    bad = {"invention": {}}  # missing required meta + problem
    with pytest.raises(ao.DisclosureDataError):
        ao.assemble(bad, MEMO, output_dir=str(tmp_path))


def test_explicit_slug_is_sanitized(tmp_path):
    res = ao.assemble(VALID, MEMO, output_dir=str(tmp_path), slug="../evil name")
    assert res["slug"] == "evil_name"
    assert Path(res["json_path"]).parent == tmp_path
