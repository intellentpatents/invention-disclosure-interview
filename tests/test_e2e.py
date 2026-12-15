import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invention-disclosure-interview" / "scripts"))
import assemble_output as ao  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
BANNED = ["patentab", "infring", "grace period", "statutory bar",
          "you should file", "novel over", "obvious over"]


def test_end_to_end_assembles_valid_outputs(tmp_path):
    data = json.loads((FIX / "sample_irrigation_valve.json").read_text(encoding="utf-8"))
    memo = (FIX / "sample_irrigation_valve_memo.md").read_text(encoding="utf-8")
    res = ao.assemble(data, memo, output_dir=str(tmp_path))
    written = json.loads(Path(res["json_path"]).read_text(encoding="utf-8"))
    ao.validate(written)  # re-validates
    # richness: the sample exercises the drafting-critical fields
    assert written["invention"]["components"]
    assert written["invention"]["parameters_global"]


def test_memo_and_json_contain_no_opinions():
    memo = (FIX / "sample_irrigation_valve_memo.md").read_text(encoding="utf-8").lower()
    data = (FIX / "sample_irrigation_valve.json").read_text(encoding="utf-8").lower()
    for term in BANNED:
        assert term not in memo, f"memo contains banned phrase: {term}"
        assert term not in data, f"json contains banned phrase: {term}"
