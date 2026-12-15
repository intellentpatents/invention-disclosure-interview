"""Package the skill folder as a .skill file and an identical .zip.

Both hold one top-level folder, invention-disclosure-interview/, with SKILL.md at
its root. Some tools accept only one of the two file endings.
"""
from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "invention-disclosure-interview"
DIST_DIR = ROOT / "dist"

EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".git", "disclosure-output"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
EXCLUDE_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}


def build(skill_dir: Path = SKILL_DIR, dist_dir: Path = DIST_DIR) -> list[Path]:
    """Write <name>.skill and <name>.zip to dist_dir and return both paths."""
    skill_dir, dist_dir = Path(skill_dir), Path(dist_dir)
    dist_dir.mkdir(parents=True, exist_ok=True)
    skill = dist_dir / f"{skill_dir.name}.skill"
    with zipfile.ZipFile(skill, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(skill_dir.rglob("*")):
            rel = p.relative_to(skill_dir)
            if not p.is_file() or EXCLUDE_DIRS & set(rel.parts):
                continue
            if p.suffix in EXCLUDE_SUFFIXES or p.name in EXCLUDE_NAMES:
                continue
            z.write(p, (Path(skill_dir.name) / rel).as_posix())
        z.write(ROOT / "LICENSE", f"{skill_dir.name}/LICENSE")
    plain = skill.with_suffix(".zip")
    shutil.copyfile(skill, plain)
    return [skill, plain]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the .skill and .zip archives.")
    ap.add_argument("--dist-dir", default=str(DIST_DIR))
    for path in build(dist_dir=Path(ap.parse_args().dist_dir)):
        print(path)
