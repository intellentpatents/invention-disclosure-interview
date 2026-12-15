"""Assemble invention-disclosure outputs.

Validates captured interview data against the disclosure JSON Schema, then writes
two files to the output directory:
  disclosure_<slug>.json  (schema-valid structured data)
  disclosure_<slug>.md     (the model-authored memo, written verbatim)

The memo is authored by the model, not templated here. This module only validates
the data and writes files with consistent naming.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from outputs import default_output_dir, read_text, slugify
from schema_check import DisclosureDataError, check

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "references" / "output-schema.json"


def load_schema(schema_path: Path = SCHEMA_PATH) -> dict[str, Any]:
    return json.loads(Path(schema_path).read_text(encoding="utf-8"))


def validate(data: dict[str, Any], schema_path: Path = SCHEMA_PATH) -> None:
    """Raise DisclosureDataError if data does not conform to the schema."""
    check(data, load_schema(schema_path))


def assemble(
    data: dict[str, Any],
    memo_markdown: str,
    output_dir: str | None = None,
    slug: str | None = None,
    schema_path: Path = SCHEMA_PATH,
) -> dict[str, str]:
    """Validate data, write JSON + memo files, and return their paths."""
    validate(data, schema_path)
    meta = data.get("meta", {})
    if slug is None:
        slug = meta.get("slug") or slugify(meta.get("title", ""))
    slug = slugify(slug)
    out = Path(output_dir) if output_dir else default_output_dir()
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / f"disclosure_{slug}.json"
    memo_path = out / f"disclosure_{slug}.md"
    json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    memo_path.write_text(memo_markdown, encoding="utf-8")
    return {"json_path": str(json_path), "memo_path": str(memo_path), "slug": slug}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Assemble disclosure outputs.")
    ap.add_argument("data_json", help="Path to captured data JSON file")
    ap.add_argument("memo_md", help="Path to model-authored memo markdown file")
    ap.add_argument("--output-dir", default=None,
                    help="folder for the files (default: chosen by outputs.py)")
    ap.add_argument("--slug", default=None)
    args = ap.parse_args()
    try:
        _memo = read_text(args.memo_md)
        _data = json.loads(read_text(args.data_json))
        result = assemble(_data, _memo, output_dir=args.output_dir, slug=args.slug)
    except json.JSONDecodeError as e:
        sys.exit(f"{args.data_json}: not valid JSON: {e}")
    except DisclosureDataError as e:
        sys.exit(f"{args.data_json}: {e}")
    except OSError as e:
        sys.exit(f"Cannot use {e.filename}: {e.strerror}. If it is open in another program, "
                 "close it and run this again.")
    print(json.dumps(result, indent=2))
