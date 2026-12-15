import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invention-disclosure-interview" / "scripts"))
import render_documents as rd  # noqa: E402


def test_parse_runs_bold_and_italic():
    runs = rd.parse_runs("plain **bold** and *italic* end")
    assert runs == [
        {"text": "plain ", "bold": False, "italic": False},
        {"text": "bold", "bold": True, "italic": False},
        {"text": " and ", "bold": False, "italic": False},
        {"text": "italic", "bold": False, "italic": True},
        {"text": " end", "bold": False, "italic": False},
    ]


def test_parse_memo_block_types():
    md = (
        "# Title Here\n\n"
        "## Section One\n\n"
        "A paragraph of text.\n\n"
        "- first bullet\n- second bullet\n\n"
        "1. step one\n2. step two\n"
    )
    blocks = rd.parse_memo(md)
    types = [b["type"] for b in blocks]
    assert types == ["title", "heading", "paragraph", "bullet_list", "numbered_list"]
    assert blocks[0]["runs"][0]["text"] == "Title Here"
    assert blocks[1]["level"] == 2
    assert len(blocks[3]["items"]) == 2
    assert blocks[3]["items"][1][0]["text"] == "second bullet"
    assert len(blocks[4]["items"]) == 2


def test_parse_memo_italic_disclaimer_paragraph():
    blocks = rd.parse_memo("*This whole line is the disclaimer.*\n")
    assert blocks[0]["type"] == "paragraph"
    assert blocks[0]["italic"] is True
    assert blocks[0]["runs"][0]["text"] == "This whole line is the disclaimer."


def test_parse_memo_multiline_paragraph_joins():
    blocks = rd.parse_memo("line one\nline two\n\n")
    assert blocks == [{"type": "paragraph", "italic": False,
                       "runs": [{"text": "line one line two", "bold": False, "italic": False}]}]


def test_parse_runs_star_wrapped_with_inner_bold_is_not_corrupted():
    # A single-* wrapped span containing an inner ** must not drop text or steal a star.
    runs = rd.parse_runs("*Note: **do not** file.*")
    joined = "".join(r["text"] for r in runs)
    assert "Note:" in joined and "do not" in joined and "file." in joined


import io
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n: z.read(n) for n in z.namelist()}


def test_build_docx_is_valid_ooxml():
    blocks = rd.parse_memo("# T\n\n## H\n\nBody text.\n\n- one\n- two\n")
    parts = _docx_parts(rd.build_docx(blocks))
    for required in ("[Content_Types].xml", "_rels/.rels",
                     "word/document.xml", "word/styles.xml"):
        assert required in parts
    root = ET.fromstring(parts["word/document.xml"])  # must be well-formed
    texts = [t.text for t in root.iter(f"{W}t")]
    assert "T" in texts and "H" in texts and "Body text." in texts
    assert any("one" in (x or "") for x in texts)


def test_build_docx_heading_uses_style():
    blocks = rd.parse_memo("## A Heading\n")
    xml = _docx_parts(rd.build_docx(blocks))["word/document.xml"].decode("utf-8")
    assert 'w:pStyle w:val="Heading1"' in xml


def test_build_docx_escapes_xml():
    blocks = rd.parse_memo("Tom & Jerry <x>\n")
    xml = _docx_parts(rd.build_docx(blocks))["word/document.xml"].decode("utf-8")
    assert "Tom &amp; Jerry &lt;x&gt;" in xml


def test_build_pdf_fallback_is_valid_pdf():
    blocks = rd.parse_memo("# Title\n\n## Section\n\nA body paragraph.\n\n- bullet one\n")
    data = rd.build_pdf_fallback(blocks)
    assert data[:5] == b"%PDF-"
    assert b"%%EOF" in data[-10:]
    assert b"/Type /Catalog" in data and b"/Type /Pages" in data
    # memo text present in a content stream
    assert b"(Title)" in data or b"Title" in data
    assert b"Section" in data


def test_build_pdf_fallback_paginates_long_memo():
    long_md = "# T\n\n" + "\n\n".join(f"Paragraph number {i} with several words to fill the line." for i in range(120))
    data = rd.build_pdf_fallback(rd.parse_memo(long_md))
    assert data.count(b"/Type /Page ") >= 2  # more than one page object


def test_build_pdf_fallback_escapes_parens():
    data = rd.build_pdf_fallback(rd.parse_memo("A (paren) and a backslash \\\\ here.\n"))
    assert b"\\(paren\\)" in data


def test_word_powershell_script_shape():
    s = rd._word_powershell_script(r"C:\a\in.docx", r"C:\a\out.pdf")
    assert "Word.Application" in s
    assert "ExportAsFixedFormat" in s
    assert "17" in s  # wdExportFormatPDF
    assert "in.docx" in s and "out.pdf" in s


def test_find_soffice_returns_str_or_none():
    assert rd._find_soffice() is None or isinstance(rd._find_soffice(), str)


def test_convert_docx_to_pdf_when_soffice_present(tmp_path):
    if rd._find_soffice() is None:
        import pytest
        pytest.skip("no LibreOffice/soffice available")
    docx = tmp_path / "d.docx"
    docx.write_bytes(rd.build_docx(rd.parse_memo("# T\n\nBody.\n")))
    pdf = tmp_path / "d.pdf"
    assert rd.convert_docx_to_pdf(str(docx), str(pdf)) is True
    assert pdf.exists() and pdf.read_bytes()[:5] == b"%PDF-"


def test_word_powershell_script_escapes_single_quotes():
    s = rd._word_powershell_script(r"C:\O'Brien\in.docx", r"C:\O'Brien\out.pdf")
    assert "O''Brien" in s  # single quote doubled for PowerShell


import json


def test_render_falls_back_when_no_converter(tmp_path, monkeypatch):
    monkeypatch.setattr(rd, "convert_docx_to_pdf", lambda *a, **k: False)
    res = rd.render("# T\n\n## H\n\nBody.\n", output_dir=str(tmp_path), slug="demo")
    assert res["pdf_mode"] == "fallback"
    assert Path(res["docx_path"]).name == "disclosure_demo.docx"
    assert Path(res["pdf_path"]).name == "disclosure_demo.pdf"
    assert Path(res["docx_path"]).exists() and Path(res["pdf_path"]).exists()
    assert Path(res["pdf_path"]).read_bytes()[:5] == b"%PDF-"


def test_render_reports_converted_when_converter_succeeds(tmp_path, monkeypatch):
    def fake_convert(docx_path, pdf_path, timeout=120):
        Path(pdf_path).write_bytes(b"%PDF-1.4\n%%EOF\n")
        return True
    monkeypatch.setattr(rd, "convert_docx_to_pdf", fake_convert)
    res = rd.render("# T\n\nBody.\n", output_dir=str(tmp_path), slug="demo")
    assert res["pdf_mode"] == "converted"
    assert Path(res["pdf_path"]).exists()
    assert Path(res["docx_path"]).exists()


def test_cli_writes_both_files(tmp_path):
    memo = tmp_path / "memo.md"
    memo.write_text("# T\n\nBody.\n", encoding="utf-8")
    import subprocess as sp
    script = ROOT / "invention-disclosure-interview" / "scripts" / "render_documents.py"
    out = sp.run([sys.executable, str(script), str(memo), "--output-dir", str(tmp_path),
                  "--slug", "cli", "--no-convert"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout)
    assert result["pdf_mode"] == "fallback"
    assert (tmp_path / "disclosure_cli.docx").exists()
    assert (tmp_path / "disclosure_cli.pdf").exists()


FIXTURE_MEMO = ROOT / "tests" / "fixtures" / "sample_irrigation_valve_memo.md"
_BANNED = ["patentab", "infring", "grace period", "statutory bar",
           "you should file", "novel over", "obvious over"]


def test_e2e_render_sample_memo_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(rd, "convert_docx_to_pdf", lambda *a, **k: False)
    memo = FIXTURE_MEMO.read_text(encoding="utf-8")
    res = rd.render(memo, output_dir=str(tmp_path), slug="sample")
    docx = _docx_parts(Path(res["docx_path"]).read_bytes())["word/document.xml"].decode("utf-8")
    pdf = Path(res["pdf_path"]).read_bytes()
    # both valid + non-trivial
    assert res["pdf_mode"] == "fallback"
    assert pdf[:5] == b"%PDF-" and b"%%EOF" in pdf[-16:]
    # faithful: a distinctive memo phrase reaches the docx
    assert "diaphragm" in docx.lower()
    # guardrail: no injected opinion language in the rendered docx text
    for term in _BANNED:
        assert term not in docx.lower(), f"docx contains banned phrase: {term}"
    assert "|---" not in docx        # separator row not leaked as literal text
    assert "<w:tbl>" in docx         # the Background inventor table renders as a Word table


def test_parse_memo_folds_wrapped_bullet():
    blocks = rd.parse_memo("- first item that continues\n  onto a second line\n- second item\n")
    assert blocks[0]["type"] == "bullet_list"
    assert len(blocks[0]["items"]) == 2
    assert "continues onto a second line" in "".join(r["text"] for r in blocks[0]["items"][0])


def test_parse_memo_table_drops_separator():
    blocks = rd.parse_memo("| Name | Email |\n|---|---|\n| Jordan | j@x |\n")
    assert blocks[0]["type"] == "table"
    assert len(blocks[0]["rows"]) == 2  # header + 1 data row; separator dropped
    assert "".join(r["text"] for r in blocks[0]["rows"][0][0]) == "Name"


def test_build_docx_renders_table():
    xml = _docx_parts(rd.build_docx(rd.parse_memo("| A | B |\n|---|---|\n| 1 | 2 |\n")))["word/document.xml"].decode("utf-8")
    assert "<w:tbl>" in xml and "<w:tr>" in xml
