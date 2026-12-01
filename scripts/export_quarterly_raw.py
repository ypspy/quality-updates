# -*- coding: utf-8 -*-
"""Copy one quarter markdown, its notes, and source files into the vault raw folder."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quarterly_handoff import export_quarter
from raw_dest import LEGACY_DEFAULT_DEST, QU_RAW_DEST_ENV, resolve_raw_dest

# Back-compat alias for tests / importers.
DEFAULT_DEST = LEGACY_DEFAULT_DEST
_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
_DEFAULT_DOWNLOADS = _REPO_ROOT / "downloads"
_DEFAULT_CLIPS = _HERE / "editor" / "clips"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Copy quarter sources into raw dest. "
            f"Prefer {QU_RAW_DEST_ENV}=…/quality-updates-raw (Drive sync root); "
            "or pass --dest for an exact folder (Cloud verify path)."
        )
    )
    parser.add_argument("markdown", type=Path)
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help=(
            "Exact output folder for this run. "
            f"If omitted, use ${QU_RAW_DEST_ENV}/{{YYYY-QN}} or legacy laptop raw."
        ),
    )
    parser.add_argument("--downloads", type=Path, default=_DEFAULT_DOWNLOADS)
    parser.add_argument("--clips", type=Path, default=_DEFAULT_CLIPS)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        dest = resolve_raw_dest(args.markdown, cli_dest=args.dest)
    except ValueError as exc:
        print(f"dest-error {exc}", file=sys.stderr)
        return 2

    print(f"dest {dest}")
    result = export_quarter(
        args.markdown,
        args.downloads,
        args.clips,
        dest,
        date.today(),
        repo_root=_REPO_ROOT,
    )
    for path in result.copied:
        print(f"copied {path}")
    for path in result.skipped:
        print(f"skipped {path}")
    for name in result.waiting:
        print(f"waiting {name}")
    for path in result.conflicts:
        print(f"conflict {path}")
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
