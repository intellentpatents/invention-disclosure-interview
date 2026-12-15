import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_chat_prompt as bcp  # noqa: E402

REFS = ROOT / "invention-disclosure-interview" / "references"


def _text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def test_committed_prompt_is_up_to_date():
    assert _text(ROOT / "chat" / "interview-prompt.md") == bcp.compose(), \
        "run: python tools/build_chat_prompt.py"


def test_prompt_carries_the_skills_rules_word_for_word():
    prompt = bcp.compose()
    for name in ["interview-guidance.md", "coverage-rubric.md",
                 "entity-status-reference.md", "memo-template.md"]:
        assert _text(REFS / name).strip() in prompt, name


def test_prompt_does_not_depend_on_scripts_or_files():
    prompt = bcp.compose()
    for gone in [".py", "disclosure-output", "SKILL_DIR", "/mnt/"]:
        assert gone not in prompt, gone


def test_prompt_opening_states_the_limits():
    low = _text(ROOT / "chat" / "opening.md").lower()
    for kept in ["not legal advice", "open items for the practitioner", "open_gaps", "one copyable block",
                 "nothing is sent to intellent patents"]:
        assert kept in low, kept
    assert "@" not in low
