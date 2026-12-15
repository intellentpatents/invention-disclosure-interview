"""Build chat/interview-prompt.md, the version for chat apps that cannot load skills.

It is chat/opening.md followed by the skill's own reference files, word for word,
so the interview rules are written in one place only. Run it after changing either.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPENING = ROOT / "chat" / "opening.md"
PROMPT = ROOT / "chat" / "interview-prompt.md"
REFERENCES = ROOT / "invention-disclosure-interview" / "references"

PARTS = [
    ("Part 1: how to interview, and what never to say", "interview-guidance.md"),
    ("Part 2: what to cover", "coverage-rubric.md"),
    ("Part 3: the micro-entity reference figure", "entity-status-reference.md"),
    ("Part 4: how to write the memo", "memo-template.md"),
]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def compose() -> str:
    sections = [_read(OPENING)]
    sections += [f"=== {title} ===\n\n{_read(REFERENCES / name)}" for title, name in PARTS]
    sections.append("=== End of instructions. Begin the interview now. ===")
    return "\n\n".join(sections) + "\n"


if __name__ == "__main__":
    PROMPT.write_text(compose(), encoding="utf-8", newline="\n")
    print(PROMPT)
