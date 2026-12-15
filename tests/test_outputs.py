import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invention-disclosure-interview" / "scripts"))
import outputs  # noqa: E402
import render_documents as rd  # noqa: E402


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    d = tmp_path / "work"
    d.mkdir()
    monkeypatch.chdir(d)
    return d


def test_hosted_folder_is_used_when_the_tool_provides_one(tmp_path, workdir, monkeypatch):
    hosted = tmp_path / "hosted"
    hosted.mkdir()
    monkeypatch.setattr(outputs, "_is_posix", lambda: True)
    assert outputs.default_output_dir(str(hosted)) == hosted
    assert not (hosted / ".gitignore").exists()
    assert not (workdir / "disclosure-output").exists()


def test_windows_ignores_a_leftover_hosted_style_folder(tmp_path, workdir, monkeypatch):
    hosted = tmp_path / "hosted"
    hosted.mkdir()
    monkeypatch.setattr(outputs, "_is_posix", lambda: False)
    assert outputs.default_output_dir(str(hosted)) == workdir / "disclosure-output"


def test_local_folder_is_created_and_hidden_from_git(tmp_path, workdir):
    out = outputs.default_output_dir(str(tmp_path / "absent"))
    assert out == workdir / "disclosure-output" and out.is_dir()
    assert (out / ".gitignore").read_text(encoding="utf-8") == "*\n"


def test_existing_gitignore_is_left_alone(tmp_path, workdir):
    (workdir / "disclosure-output").mkdir()
    gi = workdir / "disclosure-output" / ".gitignore"
    gi.write_text("# mine\n", encoding="utf-8")
    outputs.default_output_dir(str(tmp_path / "absent"))
    assert gi.read_text(encoding="utf-8") == "# mine\n"


def test_render_uses_the_default_folder_and_cleans_the_slug(workdir):
    res = rd.render("# T\n\nBody.\n", slug="../evil name", convert=False)
    assert Path(res["docx_path"]) == workdir / "disclosure-output" / "disclosure_evil_name.docx"
    assert Path(res["docx_path"]).exists()


def test_builtin_pdf_spells_out_common_engineering_symbols(workdir):
    res = rd.render("# T\n\nGap ≤ 5 mm, coil 10 Ω, about ≈ 3 μm, −4 °C, A → B.\n", convert=False)
    pdf = Path(res["pdf_path"]).read_bytes()
    assert res["pdf_missing_characters"] == ""
    for want in ("<= 5 mm", "10 ohm", "~ 3 µm", "-4 °C", "A -> B"):
        assert want.encode("cp1252") in pdf, want
    # the Word file keeps the original symbols
    import zipfile
    xml = zipfile.ZipFile(res["docx_path"]).read("word/document.xml").decode("utf-8")
    assert "≤ 5 mm" in xml and "10 Ω" in xml


def test_builtin_pdf_reports_characters_it_cannot_show(workdir):
    res = rd.render("# 灌水\n\nBody.\n", convert=False)
    assert set(res["pdf_missing_characters"]) == {"灌", "水"}


def test_converted_pdf_reports_nothing_missing(workdir, monkeypatch):
    def fake(docx_path, pdf_path, timeout=120):
        Path(pdf_path).write_bytes(b"%PDF-1.4\n%%EOF\n")
        return True
    monkeypatch.setattr(rd, "convert_docx_to_pdf", fake)
    assert rd.render("# 灌水\n")["pdf_missing_characters"] == ""


def test_running_the_module_prints_the_folder(workdir):
    import subprocess
    script = ROOT / "invention-disclosure-interview" / "scripts" / "outputs.py"
    r = subprocess.run([sys.executable, "-B", str(script)], capture_output=True, text=True, cwd=workdir)
    assert r.returncode == 0, r.stderr
    assert Path(r.stdout.strip()).is_dir() and os.path.isabs(r.stdout.strip())


def _run(script, *args, cwd):
    import subprocess
    path = ROOT / "invention-disclosure-interview" / "scripts" / script
    # bytes, with no encoding hints, as a tool capturing output on Windows would see it
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    return subprocess.run([sys.executable, "-B", str(path), *map(str, args)], capture_output=True, cwd=cwd, env=env)


def test_folder_with_a_non_latin_name(tmp_path):
    d = tmp_path / "灌水"
    d.mkdir()
    r = _run("outputs.py", cwd=d)
    assert r.returncode == 0, r.stderr
    assert Path(r.stdout.decode("utf-8").strip()) == d / "disclosure-output"


def test_gitignore_is_written_without_newer_python_features():
    # write_text(newline=...) needs Python 3.10 and once left the folder unprotected on 3.9
    src = (ROOT / "invention-disclosure-interview" / "scripts" / "outputs.py").read_text(encoding="utf-8")
    assert "newline=" not in src


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_memo_is_read_whatever_windows_saved_it_as(tmp_path, encoding):
    memo = tmp_path / "m.md"
    memo.write_text("# T\n\nCoil 10 Ω.\n", encoding=encoding)
    assert outputs.read_text(memo) == "# T\n\nCoil 10 Ω.\n"


def test_unreadable_memo_gives_one_line(tmp_path):
    memo = tmp_path / "m.md"
    memo.write_bytes(b"# T\n\n\xb5m\n")
    r = _run("render_documents.py", memo, "--no-convert", cwd=tmp_path)
    assert r.returncode == 1 and b"Traceback" not in r.stderr and b"UTF-8" in r.stderr


def test_a_file_open_in_word_gives_one_clear_line(tmp_path):
    memo = tmp_path / "m.md"
    memo.write_text("# T\n", encoding="utf-8")
    # a folder in the file's place refuses the write the way a locked file does
    (tmp_path / "disclosure-output" / "disclosure_t.docx").mkdir(parents=True)
    r = _run("render_documents.py", memo, "--slug", "t", "--no-convert", cwd=tmp_path)
    assert r.returncode == 1 and b"Traceback" not in r.stderr
    assert b"close it" in r.stderr.lower() and b"disclosure_t.docx" in r.stderr


def test_word_script_is_readable_by_windows_powershell(tmp_path, monkeypatch):
    seen = {}

    def fake_run(cmd, **k):
        seen["bytes"] = Path(cmd[-1]).read_bytes()
    monkeypatch.setattr(rd.subprocess, "run", fake_run)
    rd._word_convert(str(tmp_path / "José.docx"), str(tmp_path / "José.pdf"), 5)
    assert seen["bytes"].startswith(b"\xef\xbb\xbf") and "José".encode() in seen["bytes"]


def test_converters_finish_inside_a_two_minute_command_limit():
    import inspect
    assert inspect.signature(rd.render).parameters["timeout"].default * 2 <= 100


def test_libreoffice_is_found_on_a_mac(monkeypatch):
    mac = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    monkeypatch.setattr(rd.shutil, "which", lambda n: None)
    monkeypatch.setattr(rd.os.path, "exists", lambda p: p == mac)
    assert rd._find_soffice() == mac
