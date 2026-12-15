"""Decide where disclosure files go, and clean their names.

Some hosted tools provide a folder for files meant for the user. Everywhere else
the files go to ``disclosure-output/`` in the current folder, with a ``.gitignore``
inside it so a confidential disclosure is not committed by accident.

Run this file directly to create the folder and print its full path.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HOSTED_OUTPUT_DIR = "/mnt/user-data/outputs"
LOCAL_OUTPUT_DIR_NAME = "disclosure-output"


def _is_posix() -> bool:
    return os.name == "posix"


def default_output_dir(hosted: str = HOSTED_OUTPUT_DIR) -> Path:
    """Return the folder for disclosure files, creating it if needed."""
    # On Windows the hosted path would mean a folder on the current drive, so skip it.
    if _is_posix() and Path(hosted).is_dir():
        return Path(hosted)
    out = Path.cwd() / LOCAL_OUTPUT_DIR_NAME
    out.mkdir(parents=True, exist_ok=True)
    ignore = out / ".gitignore"
    if not ignore.exists():
        ignore.write_bytes(b"*\n")
    return out


def slugify(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", title.strip().lower())
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "disclosure"


def read_text(path) -> str:
    """Read a text file as UTF-8, or as UTF-16 where Windows PowerShell saved it that way."""
    data = Path(path).read_bytes()
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        return data.decode(encoding).replace("\r\n", "\n")
    except UnicodeDecodeError:
        sys.exit(f"{path}: not readable as text. Save it as UTF-8 and run this again.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # the path may not fit the Windows code page
    print(default_output_dir())
