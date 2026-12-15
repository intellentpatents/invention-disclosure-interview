import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_skill  # noqa: E402


def _names(path):
    with zipfile.ZipFile(path) as z:
        return z.namelist()


def test_build_produces_identical_skill_and_zip(tmp_path):
    skill, plain = build_skill.build(dist_dir=tmp_path)
    assert (skill.suffix, plain.suffix) == (".skill", ".zip")
    assert skill.read_bytes() == plain.read_bytes()
    names = _names(skill)
    assert "invention-disclosure-interview/SKILL.md" in names
    assert "invention-disclosure-interview/references/output-schema.json" in names
    assert "invention-disclosure-interview/scripts/outputs.py" in names
    assert "invention-disclosure-interview/scripts/schema_check.py" in names
    assert "invention-disclosure-interview/LICENSE" in names  # MIT: the notice travels with copies


def test_build_ships_only_what_the_skill_needs(tmp_path):
    for out in build_skill.build(dist_dir=tmp_path):
        for n in _names(out):
            assert "__pycache__" not in n and not n.endswith(".pyc"), n
            assert "build_skill" not in n and "disclosure-output" not in n, n
