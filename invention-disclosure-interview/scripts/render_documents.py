"""Render the disclosure memo Markdown into a neutral .docx and a .pdf.

Parses the memo once, then builds a dependency-free .docx and a PDF. The PDF is
the .docx rendered through LibreOffice/Word when a converter is present (exact
match), else a dependency-free stdlib fallback. The renderers add no content of
their own beyond the memo's text and neutral styling.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from outputs import default_output_dir, read_text, slugify

# Emphasis marks must touch the text inside them, so "40 * 20 * 3 mm" keeps its signs.
_RUN_RE = re.compile(
    r"(?<!\\)\*\*(?=[^\s*])(?P<bold>.+?)(?<=[^\s\\])\*\*(?!\*)"
    r"|(?<![\\*\w])\*(?=[^\s*])(?P<ital>.+?)(?<=[^\s*\\])\*(?![*\w])"
)
_ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|<>~])")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
_RULE_RE = re.compile(r"^([-*_])(\s*\1){2,}$")
_BULLET_RE = re.compile(r"^[-*+]\s+(.*)$")
_NUMBER_RE = re.compile(r"^(\d{1,3})[.)]\s+(.*)$")  # a longer number is a year or a quantity
_CONTROL_RE = re.compile("[\x00-\x08\x0e-\x1f\x7f\ud800-\udfff￾￿]")


def parse_runs(text: str, italic: bool = False) -> list[dict]:
    """Split inline text into bold/italic runs."""
    def plain(s: str) -> dict:
        return {"text": _ESCAPE_RE.sub(r"\1", s), "bold": False, "italic": italic}

    runs: list[dict] = []
    pos = 0
    for m in _RUN_RE.finditer(text):
        if m.start() > pos:
            runs.append(plain(text[pos:m.start()]))
        if m.group("bold") is not None:
            runs += [dict(r, bold=True) for r in parse_runs(m.group("bold"), italic)]
        else:
            runs += parse_runs(m.group("ital"), True)
        pos = m.end()
    if pos < len(text):
        runs.append(plain(text[pos:]))
    return runs or [plain("")]


def _table_cells(line: str) -> list[str]:
    line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def parse_memo(md_text: str) -> list[dict]:
    """Parse the memo Markdown subset into a flat list of block dicts.

    Where a line could be either text or markup, it is kept as text: a wrapped
    line starting "2026." or "- 200 kPa" must not turn into a list item.
    """
    md_text = re.sub("[\x0b\x0c]", " ", md_text.replace("\r\n", "\n").replace("\r", "\n"))
    lines = _CONTROL_RE.sub("", md_text).split("\n")
    blocks: list[dict] = []
    para: list[str] = []
    levels: list[dict] = []       # open list levels: {"indent": columns, "last": last number used}
    item: dict | None = None      # the list item being read
    after_blank = True

    def flush() -> None:
        """Finish the paragraph or list item being read."""
        nonlocal item
        if item is not None:
            block = blocks[-1]
            block["items"].append(parse_runs(item["text"]))
            block["levels"].append(item["level"])
            if "labels" in block:
                block["labels"].append(item["label"])
            item = None
        text = " ".join(x.strip() for x in para).strip()
        para.clear()
        if text:
            runs = parse_runs(text)
            italic = len(runs) == 1 and runs[0]["italic"] and not runs[0]["bold"]
            if italic:
                runs = [dict(runs[0], italic=False)]
            blocks.append({"type": "paragraph", "italic": italic, "runs": runs})

    def add(block: dict) -> None:
        flush()
        levels.clear()
        blocks.append(block)

    def start_item(indent: int, number: int | None, text: str) -> None:
        nonlocal item
        flush()
        continuing = bool(levels)
        while len(levels) > 1 and levels[-1]["indent"] > indent + 1:
            levels.pop()
        if not levels or indent > levels[-1]["indent"] + 1:
            levels.append({"indent": indent, "last": 0})
        level = levels[-1]
        if number is None:
            level["last"] = 0
        elif number == 1 and level["last"]:
            level["last"] += 1    # Markdown allows "1." on every line
        else:
            level["last"] = number
        kind = "bullet_list" if number is None else "numbered_list"
        if not (continuing and blocks[-1]["type"] == kind):
            blocks.append({"type": kind, "items": [], "levels": []})
            if number is not None:
                blocks[-1]["labels"] = []
        item = {"text": text, "level": len(levels) - 1, "label": f"{level['last']}."}

    def is_bullet(i: int, indent: int, text: str) -> bool:
        if after_blank or not (para or item) or not text[:1].isdigit():
            return True
        if para:    # "from 50" / "- 200 kPa" is a wrapped range unless more bullets follow
            following = lines[i + 1].strip() if i + 1 < len(lines) else ""
            return para[-1].rstrip().endswith(":") or bool(_BULLET_RE.match(following))
        return indent <= levels[-1]["indent"] + 1 or not item["text"][-1:].isdigit()

    def is_numbered(number: int) -> bool:
        if after_blank or not (para or item) or number == 1:
            return True
        return bool(item) and any(v["last"] and number == v["last"] + 1 for v in levels)

    i = 0
    while i < len(lines):
        raw = lines[i].expandtabs(4)
        s = raw.strip()
        indent = len(raw) - len(raw.lstrip())
        heading, bullet, numbered = _HEADING_RE.match(s), _BULLET_RE.match(s), _NUMBER_RE.match(s)
        if s == "":
            flush()
        elif _RULE_RE.match(s):
            flush()
            levels.clear()
        elif heading:
            depth = len(heading.group(1))
            runs = parse_runs(heading.group(2))
            add({"type": "title", "runs": runs} if depth == 1
                else {"type": "heading", "level": depth, "runs": runs})
        elif len(s) > 1 and s[0] == "|" and s[-1] == "|" and s[-2] != "\\":
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = _table_cells(lines[i].strip())
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append([parse_runs(c) for c in cells])
                i += 1
            if rows:
                add({"type": "table", "rows": rows})
            after_blank = True
            continue
        elif bullet and is_bullet(i, indent, bullet.group(1)):
            start_item(indent, None, bullet.group(1))
        elif numbered and is_numbered(int(numbered.group(1))):
            start_item(indent, int(numbered.group(1)), numbered.group(2))
        elif item is not None:
            item["text"] += " " + s
        else:
            if levels and indent == 0:
                levels.clear()
            para.append(s)
        after_blank = s == "" or bool(heading)
        i += 1
    flush()
    return blocks


import io
import zipfile
from xml.sax.saxutils import escape as _xml_escape

_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
    '</Types>'
)
_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>'
)
_DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '</Relationships>'
)
_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>'
    '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/>'
    '<w:pPr><w:spacing w:after="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>'
    '<w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/>'
    '<w:pPr><w:spacing w:before="160" w:after="80"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>'
    '</w:styles>'
)
_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _run_xml(run: dict, force_italic: bool = False) -> str:
    props = ""
    if run.get("bold"):
        props += "<w:b/>"
    if run.get("italic") or force_italic:
        props += "<w:i/>"
    rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{_xml_escape(run.get("text", ""))}</w:t></w:r>'


def _para_xml(runs, style=None, italic=False, indent=0) -> str:
    inner = ""
    if style:
        inner += f'<w:pStyle w:val="{style}"/>'
    if indent:
        inner += f'<w:ind w:left="{360 * indent}" w:hanging="360"/>'
    ppr = f"<w:pPr>{inner}</w:pPr>" if inner else ""
    body = "".join(_run_xml(r, force_italic=italic) for r in runs)
    return f"<w:p>{ppr}{body}</w:p>"


def _table_xml(rows):
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '</w:tblBorders>'
    )
    col_w = 9360 // ncols
    grid = "<w:tblGrid>" + ('<w:gridCol w:w="%d"/>' % col_w) * ncols + "</w:tblGrid>"
    trs = []
    for ri, row in enumerate(rows):
        tcs = []
        for ci in range(ncols):
            runs = row[ci] if ci < len(row) else [{"text": "", "bold": False, "italic": False}]
            if ri == 0:
                runs = [dict(r, bold=True) for r in runs]
            body = "".join(_run_xml(r) for r in runs)
            tcs.append('<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr><w:p>%s</w:p></w:tc>' % body)
        trs.append("<w:tr>" + "".join(tcs) + "</w:tr>")
    return '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>' + borders + '</w:tblPr>' + grid + "".join(trs) + "</w:tbl>"


def _list_items(block):
    """Yield (mark, level, runs) for each item, with the number the memo gives."""
    marks = block.get("labels") or ["•"] * len(block["items"])
    return zip(marks, block["levels"], block["items"])


def _blocks_to_docx_body(blocks) -> str:
    out = []
    for b in blocks:
        t = b["type"]
        if t == "title":
            out.append(_para_xml(b["runs"], style="Title"))
        elif t == "heading":
            out.append(_para_xml(b["runs"], style="Heading1" if b["level"] == 2 else "Heading2"))
        elif t == "paragraph":
            out.append(_para_xml(b["runs"], italic=b.get("italic", False)))
        elif t in ("bullet_list", "numbered_list"):
            for mark, level, item in _list_items(b):
                out.append(_para_xml([{"text": mark + " ", "bold": False, "italic": False}] + item,
                                     indent=level + 1))
        elif t == "table":
            out.append(_table_xml(b["rows"]))
        else:
            raise ValueError(f"unknown block type: {t}")
    return "".join(out)


def _document_xml(blocks) -> str:
    body = _blocks_to_docx_body(blocks)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{_W_NS}"><w:body>{body}<w:p/>'
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
        '</w:body></w:document>'
    )


def build_docx(blocks) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("word/_rels/document.xml.rels", _DOC_RELS)
        z.writestr("word/styles.xml", _STYLES)
        z.writestr("word/document.xml", _document_xml(blocks))
    return buf.getvalue()


from _helvetica_metrics import HELV_WIDTHS, DEFAULT_WIDTH

_PAGE_W, _PAGE_H = 612.0, 792.0
_ML, _MT, _MB = 72.0, 72.0, 72.0
_TEXT_W = _PAGE_W - 2 * _ML
_BULLET_INDENT = 18.0


def _text_width(text: str, size: float) -> float:
    return sum(HELV_WIDTHS.get(ord(c), DEFAULT_WIDTH) for c in text) * size / 1000.0


def _wrap(text: str, size: float, max_w: float) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for w in words[1:]:
        if _text_width(cur + " " + w, size) <= max_w:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# The built-in font covers Western European text only (cp1252). Spell out the
# symbols engineers use most; anything else is reported by pdf_missing_characters().
_PDF_SPELLINGS = str.maketrans({
    "≤": "<=", "≥": ">=", "≠": "!=", "≈": "~", "−": "-", "→": "->", "←": "<-",
    "Ω": "ohm", "\u2126": "ohm", "μ": "µ", "∅": "dia. ", "⌀": "dia. ", "√": "sqrt",
    "∞": "infinity", "Δ": "delta ", "\u2011": "-", "\u2009": " ", "\u202f": " ", "″": '"', "′": "'",
})


def pdf_missing_characters(blocks) -> str:
    """Characters in the memo that the built-in PDF would show as '?'."""
    seen: dict[str, None] = {}
    for line in _layout_lines(blocks):
        for c in line["text"]:
            try:
                c.encode("cp1252")
            except UnicodeEncodeError:
                seen[c] = None
    return "".join(seen)


def _runs_text(runs) -> str:
    return "".join(r.get("text", "") for r in runs).translate(_PDF_SPELLINGS)


def _layout_lines(blocks) -> list[dict]:
    """Flatten blocks into wrapped lines: {font,size,x,text,gap}. Inline emphasis flattened."""
    out: list[dict] = []

    def emit(text, font, size, x, max_w, gap):
        wrapped = _wrap(text, size, max_w)
        for k, ln in enumerate(wrapped):
            out.append({"font": font, "size": size, "x": x, "text": ln,
                        "gap": gap if k == len(wrapped) - 1 else 0.0})

    for b in blocks:
        t = b["type"]
        if t == "title":
            emit(_runs_text(b["runs"]), "F2", 18.0, _ML, _TEXT_W, 12.0)
        elif t == "heading":
            emit(_runs_text(b["runs"]), "F2", 13.0, _ML, _TEXT_W, 6.0)
        elif t == "paragraph":
            font = "F3" if b.get("italic") else "F1"
            emit(_runs_text(b["runs"]), font, 11.0, _ML, _TEXT_W, 8.0)
        elif t in ("bullet_list", "numbered_list"):
            for mark, level, item in _list_items(b):
                inset = _BULLET_INDENT * (level + 1)
                emit(f"{mark} {_runs_text(item)}", "F1", 11.0, _ML + inset, _TEXT_W - inset, 2.0)
        elif t == "table":
            for ri, row in enumerate(b["rows"]):
                line = "  |  ".join(_runs_text(c) for c in row)
                emit(line, "F2" if ri == 0 else "F1", 10.0, _ML, _TEXT_W, 2.0)
        else:
            raise ValueError(f"unknown block type: {t}")
    return out


def _paginate(lines) -> list[list]:
    pages, cur, y = [], [], _PAGE_H - _MT
    for L in lines:
        leading = L["size"] * 1.25
        if y - leading < _MB and cur:
            pages.append(cur)
            cur, y = [], _PAGE_H - _MT
        cur.append((L["font"], L["size"], L["x"], y, L["text"]))
        y -= leading + L["gap"]
    pages.append(cur)
    return pages


def _content_stream(page) -> bytes:
    out = bytearray()
    for font, size, x, y, text in page:
        esc = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        out += f"BT /{font} {size:.1f} Tf {x:.1f} {y:.1f} Td ".encode("latin-1")
        out += b"(" + esc.encode("cp1252", "replace") + b") Tj ET\n"
    return bytes(out)


def _assemble_pdf(objects: dict) -> bytes:
    body = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for num in sorted(objects):
        offsets[num] = len(body)
        body += f"{num} 0 obj\n".encode("latin-1") + objects[num] + b"\nendobj\n"
    xref_pos = len(body)
    size = max(objects) + 1
    body += f"xref\n0 {size}\n".encode("latin-1")
    body += b"0000000000 65535 f \n"
    for num in range(1, size):
        body += f"{offsets.get(num, 0):010d} 00000 n \n".encode("latin-1")
    body += b"trailer\n" + f"<< /Size {size} /Root 1 0 R >>\n".encode("latin-1")
    body += b"startxref\n" + f"{xref_pos}\n".encode("latin-1") + b"%%EOF\n"
    return bytes(body)


def build_pdf_fallback(blocks) -> bytes:
    pages = _paginate(_layout_lines(blocks))
    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>",
    }
    kids, num = [], 6
    for page in pages:
        content = _content_stream(page)
        cnum, pnum = num, num + 1
        num += 2
        objects[cnum] = b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"endstream"
        objects[pnum] = (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            b"/Contents " + str(cnum).encode() + b" 0 R >>"
        )
        kids.append(f"{pnum} 0 R")
    objects[2] = ("<< /Type /Pages /Kids [" + " ".join(kids) + "] /Count " + str(len(pages)) + " >>").encode("latin-1")
    return _assemble_pdf(objects)


def _find_soffice():
    for name in ("soffice", "libreoffice", "soffice.exe"):
        found = shutil.which(name)
        if found:
            return found
    for cand in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice",
                 "/usr/bin/soffice", "/usr/bin/libreoffice"):
        if os.path.exists(cand):
            return cand
    return None


def _soffice_convert(soffice, docx_path, pdf_path, timeout):
    outdir = str(Path(pdf_path).parent)
    produced = Path(outdir) / (Path(docx_path).stem + ".pdf")
    try:
        produced.unlink()  # avoid a stale prior PDF reading as success
    except OSError:
        pass
    with tempfile.TemporaryDirectory() as prof:
        prof_uri = "file:///" + prof.replace(os.sep, "/").lstrip("/")
        cmd = [soffice, "--headless", "--nologo", "--nofirststartwizard",
               f"-env:UserInstallation={prof_uri}",
               "--convert-to", "pdf", "--outdir", outdir, str(docx_path)]
        subprocess.run(cmd, timeout=timeout, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if produced.exists():
        if str(produced) != str(pdf_path):
            produced.replace(pdf_path)
        return True
    return False


def _word_powershell_script(docx_path, pdf_path):
    d = docx_path.replace("'", "''")  # PowerShell single-quote escaping
    p = pdf_path.replace("'", "''")
    return (
        "$ErrorActionPreference='Stop'\n"
        "$w=New-Object -ComObject Word.Application\n"
        "$w.Visible=$false\n"
        "try{\n"
        f"  $d=$w.Documents.Open('{d}',$false,$true)\n"
        f"  $d.ExportAsFixedFormat('{p}',17)\n"
        "  $d.Close($false)\n"
        "} finally { $w.Quit() }\n"
    )


def _word_available():
    return sys.platform.startswith("win") and shutil.which("powershell") is not None


def _word_convert(docx_path, pdf_path, timeout):
    # Known limitation: if `timeout` fires, Python kills the powershell host, so the
    # script's `finally { $w.Quit() }` may not run and an invisible WINWORD.exe can be
    # orphaned. We do NOT taskkill Word here (it would close the user's other documents);
    # converting a short memo is well within the timeout, and any failure falls back to
    # the stdlib PDF.
    target = Path(pdf_path).resolve()
    try:
        target.unlink()  # avoid a stale prior PDF reading as success
    except OSError:
        pass
    script = _word_powershell_script(str(Path(docx_path).resolve()), str(target))
    tmp = tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False,
                                      encoding="utf-8-sig")  # Windows PowerShell needs the mark
    try:
        tmp.write(script)
        tmp.close()
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", tmp.name],
                       timeout=timeout, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
    return target.exists()


def convert_docx_to_pdf(docx_path, pdf_path, timeout=45):
    """Render docx -> pdf via LibreOffice, then Word. Return True iff a PDF was produced."""
    soffice = _find_soffice()
    if soffice:
        try:
            if _soffice_convert(soffice, docx_path, pdf_path, timeout):
                return True
        except (subprocess.SubprocessError, OSError):
            pass
    if _word_available():
        try:
            if _word_convert(docx_path, pdf_path, timeout):
                return True
        except (subprocess.SubprocessError, OSError):
            pass
    return False


def render(memo_markdown, output_dir=None, slug="disclosure", timeout=45, convert=True):
    """Write disclosure_<slug>.docx and .pdf; return their paths and the pdf_mode.

    pdf_missing_characters lists anything the built-in PDF could not show.
    """
    blocks = parse_memo(memo_markdown)
    slug = slugify(slug)
    out = Path(output_dir) if output_dir else default_output_dir()
    out.mkdir(parents=True, exist_ok=True)
    docx_path = out / f"disclosure_{slug}.docx"
    pdf_path = out / f"disclosure_{slug}.pdf"
    # Clear old copies first: a file open in Word fails here, not as a stale PDF later.
    docx_path.unlink(missing_ok=True)
    pdf_path.unlink(missing_ok=True)
    docx_path.write_bytes(build_docx(blocks))
    if convert and convert_docx_to_pdf(str(docx_path), str(pdf_path), timeout):
        pdf_mode, missing = "converted", ""
    else:
        pdf_path.write_bytes(build_pdf_fallback(blocks))
        pdf_mode, missing = "fallback", pdf_missing_characters(blocks)
    return {"docx_path": str(docx_path), "pdf_path": str(pdf_path), "pdf_mode": pdf_mode,
            "pdf_missing_characters": missing}


if __name__ == "__main__":
    import argparse
    import json as _json

    ap = argparse.ArgumentParser(description="Render the memo Markdown to .docx + .pdf.")
    ap.add_argument("memo_md", help="Path to the authored memo markdown file")
    ap.add_argument("--output-dir", default=None,
                    help="folder for the files (default: chosen by outputs.py)")
    ap.add_argument("--slug", default="disclosure")
    ap.add_argument("--no-convert", action="store_true",
                    help="skip the Word/LibreOffice converter; always use the built-in PDF")
    args = ap.parse_args()
    try:
        result = render(read_text(args.memo_md), output_dir=args.output_dir, slug=args.slug,
                        convert=not args.no_convert)
    except OSError as e:
        sys.exit(f"Cannot write {e.filename}: {e.strerror}. If it is open in another program, "
                 "close it and run this again.")
    print(_json.dumps(result, indent=2))
