import copy
import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "invention-disclosure-interview" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import assemble_output as ao  # noqa: E402
import schema_check as sc  # noqa: E402

SCHEMA = ao.load_schema()
GOOD = {
    "meta": {"title": "Valve", "slug": "valve", "schema_version": "1.0"},
    "background": None,
    "disclosure_timeline": {"external_disclosures": [{"date": "2026-01-02", "under_nda": None}]},
    "problem": {"problem_statement": "Valves clog."},
    "invention": {"components": [{"name": "Seat", "materials": ["PTFE"],
                                  "parameters": [{"name": "width", "value_or_range": "4", "units": "mm"}]}]},
    "open_gaps": ["Seat life not measured."],
}


def _bad(path, value):
    d = copy.deepcopy(GOOD)
    node = d
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return d


def _without(key):
    d = copy.deepcopy(GOOD)
    del d[key]
    return d


BAD = {
    "missing meta": (_without("meta"), "meta"),
    "bad slug": (_bad(["meta", "slug"], "Has Spaces"), "meta.slug"),
    "wrong version": (_bad(["meta", "schema_version"], "2.0"), "meta.schema_version"),
    "stray key": (_bad(["opinion"], "x"), "opinion"),
    "wrong type": (_bad(["problem"], "text"), "problem"),
    "empty title": (_bad(["meta", "title"], ""), "meta.title"),
    "nested component": (_bad(["invention", "components", 0, "parameters", 0, "value_or_range"], 4),
                         "invention.components[0].parameters[0].value_or_range"),
    "nda as text": (_bad(["disclosure_timeline", "external_disclosures", 0, "under_nda"], "yes"),
                    "disclosure_timeline.external_disclosures[0].under_nda"),
    "number for flag": (_bad(["disclosure_timeline", "external_disclosures", 0, "under_nda"], 1),
                        "under_nda"),
    "not an object": ([], "record"),
}


def _keywords(node, inside_properties=False):
    if isinstance(node, dict):
        for k, v in node.items():
            if not inside_properties:
                yield k
            yield from _keywords(v, inside_properties=(k in {"properties", "$defs"} and not inside_properties))
    elif isinstance(node, list):
        for v in node:
            yield from _keywords(v)


def test_schema_uses_only_keywords_the_checker_knows():
    assert set(_keywords(SCHEMA)) - {"$schema", "$id", "title", "$defs"} <= sc.SUPPORTED_KEYWORDS


def test_good_record_passes_both():
    sc.check(GOOD, SCHEMA)
    jsonschema.validate(GOOD, SCHEMA)


@pytest.mark.parametrize("name", BAD)
def test_bad_records_fail_both_and_name_the_field(name):
    data, where = BAD[name]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, SCHEMA)
    with pytest.raises(sc.DisclosureDataError) as e:
        sc.check(data, SCHEMA)
    assert where in str(e.value)


def _run(script, *args, cwd, block=True):
    """Run a script the way an agent would, with jsonschema made unimportable."""
    code = ("import sys, runpy; sys.modules['jsonschema'] = None; "
            "sys.argv = sys.argv[1:]; sys.path.insert(0, %r); "
            "runpy.run_path(sys.argv[0], run_name='__main__')" % str(SCRIPTS))
    return subprocess.run([sys.executable, "-B", "-c", code, str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd)


def test_both_scripts_run_without_jsonschema_and_accept_a_byte_order_mark(tmp_path):
    data, memo = tmp_path / "d.json", tmp_path / "m.md"
    data.write_text(json.dumps(GOOD), encoding="utf-8-sig")
    memo.write_text("# Invention Disclosure: Valve\n\nBody.\n", encoding="utf-8-sig")
    a = _run("assemble_output.py", data, memo, cwd=tmp_path)
    assert a.returncode == 0, a.stderr
    written = Path(json.loads(a.stdout)["memo_path"])
    assert written == tmp_path / "disclosure-output" / "disclosure_valve.md"
    assert written.read_text(encoding="utf-8").startswith("# Invention")
    r = _run("render_documents.py", memo, "--slug", "valve", "--no-convert", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "disclosure-output" / "disclosure_valve.docx").exists()


@pytest.mark.parametrize("text, hint", [
    (json.dumps(BAD["bad slug"][0]), "meta.slug"),
    ("{not json", "not valid JSON"),
])
def test_bad_data_gives_one_readable_line_and_a_failing_exit_code(tmp_path, text, hint):
    data, memo = tmp_path / "d.json", tmp_path / "m.md"
    data.write_text(text, encoding="utf-8")
    memo.write_text("# T\n", encoding="utf-8")
    r = _run("assemble_output.py", data, memo, cwd=tmp_path)
    assert r.returncode == 1
    assert hint in r.stderr and "Traceback" not in r.stderr
    assert len(r.stderr.strip().splitlines()) == 1
