"""The Word and PDF files must say what the memo says: no lost years, signs or numbers."""
import re
import sys
import zipfile
import io
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invention-disclosure-interview" / "scripts"))
import render_documents as rd  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def word_lines(md):
    data = rd.build_docx(rd.parse_memo(md))
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))
    lines = ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]
    return [x for x in lines if x]


@pytest.mark.parametrize("md, want", [
    ("It ran on the bench in January\n2026. It closed.\n", ["It ran on the bench in January 2026. It closed."]),
    ("1. It ran in January\n   2026. It closed.\n2. Next.\n", ["1. It ran in January 2026. It closed.", "2. Next."]),
    ("2026. A year on its own line.\n", ["2026. A year on its own line."]),
    ("Tested from 50\n- 200 kPa on the bench.\n", ["Tested from 50 - 200 kPa on the bench."]),
    ("- Tested from 50\n  - 200 kPa on the bench.\n", ["• Tested from 50 - 200 kPa on the bench."]),
    ("The block is 40 * 20 * 3 mm.\n", ["The block is 40 * 20 * 3 mm."]),
    ("The block is 40*20*3 mm.\n", ["The block is 40*20*3 mm."]),
    ("A footnote\\* and **5 * 3** mm.\n", ["A footnote* and 5 * 3 mm."]),
    ("- 50\n- 200\n", ["• 50", "• 200"]),
])
def test_facts_survive_line_wraps_and_signs(md, want):
    assert word_lines(md) == want


@pytest.mark.parametrize("md, want", [
    ("1. Open.\n   - wait 10 s\n2. Close.\n3. Check.\n", ["1. Open.", "• wait 10 s", "2. Close.", "3. Check."]),
    ("1. Open.\n\n2. Close.\n\n3. Check.\n", ["1. Open.", "2. Close.", "3. Check."]),
    ("1. Open.\n1. Close.\n1. Check.\n", ["1. Open.", "2. Close.", "3. Check."]),
    ("3. Third.\n4. Fourth.\n", ["3. Third.", "4. Fourth."]),
    ("1) Open.\n2) Close.\n", ["1. Open.", "2. Close."]),
    ("* one\n* two\n+ three\n", ["• one", "• two", "• three"]),
    ("Features:\n- one\n- two\n", ["Features:", "• one", "• two"]),
    ("Steps:\n1. one\n2. two\n", ["Steps:", "1. one", "2. two"]),
    ("First list:\n\n1. a\n2. b\n\nSecond list:\n\n1. c\n2. d\n",
     ["First list:", "1. a", "2. b", "Second list:", "1. c", "2. d"]),
])
def test_lists_keep_their_numbers(md, want):
    assert word_lines(md) == want


def test_deeper_headings_rules_and_escaped_table_bars():
    assert word_lines("### Seat\nText.\n\n---\n\nMore.\n") == ["Seat", "Text.", "More."]
    assert word_lines("| A | B |\n|:--|--:|\n| x \\| y | 2 |\n") == ["A", "B", "x | y", "2"]
    assert word_lines("|x| stays below 3.\n") == ["|x| stays below 3."]


def test_sub_bullets_are_indented_in_word():
    xml = zipfile.ZipFile(io.BytesIO(rd.build_docx(rd.parse_memo("- a\n  - b\n")))).read("word/document.xml").decode()
    lefts = [int(x) for x in re.findall(r'w:left="(\d+)" w:hanging', xml)]
    assert lefts[1] > lefts[0]


def test_control_characters_do_not_break_the_word_file():
    assert word_lines("Pasted\x0cfrom a\x00 PDF\x1f.\n") == ["Pasted from a PDF."]


def _words(text):
    return re.findall(r"[^\W_]+", text)


def test_every_word_and_number_of_the_sample_reaches_both_files():
    md = (ROOT / "tests/fixtures/sample_irrigation_valve_memo.md").read_text(encoding="utf-8")
    memo = _words(re.sub(r"^\|[-|\s:]+\|$", "", md, flags=re.M))
    assert _words("\n".join(word_lines(md))) == memo
    pdf_lines = " ".join(x["text"] for x in rd._layout_lines(rd.parse_memo(md)))
    assert _words(pdf_lines) == memo
