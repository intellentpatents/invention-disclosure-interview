import re
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "invention-disclosure-interview" / "references"


def _read(name):
    return (REF / name).read_text(encoding="utf-8")


def test_memo_template_has_all_form_sections():
    text = _read("memo-template.md")
    required = [
        "## Background",
        "## Disclosure & Timing",
        "## Problem Being Solved",
        "## What Exists Now",
        "## Associated Products / Technology Areas",
        "## How It Works",
        "## Components and How They Fit Together",
        "## What Is Different",
        "## Key Features",
        "## Prototype Challenges Overcome",
        "## Materials, Parameters & Ranges",
        "## Alternative Embodiments",
        "## Drawings & References Provided",
        "## Open Items for the Practitioner",
    ]
    for heading in required:
        assert heading in text, f"missing memo section: {heading}"


def test_memo_template_states_no_opinions():
    text = _read("memo-template.md").lower()
    assert "no legal opinion" in text or "documentation only" in text
    assert "facts and dates only" in text


def test_rubric_has_both_tiers_and_domain_table():
    text = _read("coverage-rubric.md")
    assert "Technical substance" in text
    assert "Housekeeping" in text
    assert "Domain-adaptive parameter hooks" in text
    # the fluidic/pneumatic domain row must be present and specific
    assert "Fluidic / pneumatic" in text and "kPa" in text
    assert "when you're ready to file" in text.lower()


def test_rubric_defines_done():
    text = _read("coverage-rubric.md").lower()
    assert "done" in text
    assert "open_gaps" in text


def test_entity_status_reference_is_maintainable_and_cited():
    text = _read("entity-status-reference.md")
    assert "262380" in text or "262,380" in text
    assert "https://www.uspto.gov/patents/laws/micro-entity-status" in text
    assert "three times" in text.lower() or "3x" in text.lower()
    assert "median household income" in text.lower()
    assert "update annually" in text.lower()


def test_guidance_has_probing_and_banned_outputs():
    text = _read("interview-guidance.md")
    low = text.lower()
    assert "anti-thin" in low or "vague" in low
    assert "self-calibrat" in low
    assert "banned" in low
    for term in ["patentab", "infring", "grace period", "statutory bar"]:
        assert term in low, f"guardrail term missing: {term}"
    assert "facts, not effects" in low or "facts and dates only" in low


SKILL = Path(__file__).resolve().parent.parent / "invention-disclosure-interview" / "SKILL.md"


def test_skill_frontmatter_and_guardrails():
    text = SKILL.read_text(encoding="utf-8")
    low = text.lower()
    assert text.startswith("---")
    assert "name: invention-disclosure-interview" in text
    assert "description:" in text
    assert "not legal advice" in low
    assert "assemble_output.py" in text
    # the skill must never ask anyone to send a disclosure to Intellent Patents
    assert re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text) is None
    assert "mailto:" not in text.lower()
    assert "nothing has been sent" in low


README = Path(__file__).resolve().parent.parent / "README.md"


def _readme():
    return README.read_text(encoding="utf-8")


def test_readme_has_required_sections():
    for heading in ["## Pick your tool", "## What you get", "## Your data",
                    "## What it does not do", "## About Intellent Patents"]:
        assert heading in _readme(), f"missing README section: {heading}"


def test_readme_covers_every_tool_and_says_what_was_tested():
    text = _readme()
    for tool in ["Claude app", "Claude Code", "Codex", "Gemini CLI", "Cursor", "GitHub Copilot",
                 "Gemini app", "ChatGPT", "Any other chat app"]:
        assert tool in text, f"missing tool: {tool}"
    assert "not tested by us" in text.lower()
    assert "chat/interview-prompt.md" in text


def test_readme_states_where_data_goes():
    low = " ".join(_readme().lower().split())
    assert "nothing is sent to, logged by, or collected for intellent patents" in low
    assert "under your own account" in low
    assert "training" in low
    assert "your own claude" not in low  # it is not only for Claude


def test_readme_states_scope():
    low = " ".join(_readme().lower().split())
    assert "not legal advice" in low and "no attorney or agent relationship" in low
    assert "patentab" in low
    for ext in [".md", ".json", ".docx", ".pdf"]:
        assert ext in low, ext


def test_readme_describes_the_practice_plainly():
    low = _readme().lower()
    assert "registered patent agent" in low
    assert "patent attorney" not in low
    assert "$220" not in low and "/hr" not in low
    # the README must not invite strangers to email their inventions
    assert re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", low) is None
    assert "mailto:" not in low


def test_skill_wires_document_rendering():
    text = SKILL.read_text(encoding="utf-8")
    assert "render_documents.py" in text
    assert ".docx" in text and ".pdf" in text
    assert re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text) is None


def test_instructions_agree_on_the_inventors_legal_questions():
    # every route records them: in chat apps the memo is the only place they can go
    template = " ".join(_read("memo-template.md").split())
    assert "any legal question the inventor asked" in template
    assert "List only the factual gaps" not in template


def test_instructions_do_not_hint_at_legal_effect_or_contradict_the_fixed_order():
    for text in [_read("coverage-rubric.md"), SKILL.read_text(encoding="utf-8")]:
        assert "sinks" not in text
    assert "omit this section entirely" not in " ".join(_read("memo-template.md").split())


def test_readme_gives_each_agent_a_ready_first_line():
    text = _readme()
    for folder in [".claude", ".agents", ".copilot"]:
        assert f'$skills = "$HOME\\{folder}\\skills"' in text, folder
        assert f'skills="$HOME/{folder}/skills"' in text, folder
    assert "`~/" not in text  # a quoted ~ is not expanded, so it must not be offered for pasting


def test_skill_is_not_tied_to_one_tool():
    text = SKILL.read_text(encoding="utf-8")
    for gone in ["/mnt/user-data", "present_files", "or anyone else"]:
        assert gone not in text, gone
    for kept in ["outputs.py", "full path", "ask before replacing", "could not be made",
                 "pdf_missing_characters", "git repository", "license: MIT", "compatibility:"]:
        assert kept in text, kept
