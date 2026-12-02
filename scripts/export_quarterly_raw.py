# -*- coding: utf-8 -*-
"""Copy one quarter markdown, its notes, and source files into the vault raw folder."""

from __future__ import annotations

import argparse
import sys
import zipfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quarterly_handoff import ExportResult, export_quarter
from raw_dest import LEGACY_DEFAULT_DEST, QU_RAW_DEST_ENV, quarter_label_from_stem, resolve_raw_dest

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
            "or pass --dest for an exact folder (Cloud verify path). "
            "Optional --pack-zip writes {YYYY-QN}-raw.zip + MANIFEST.md of the dest tree."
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
    parser.add_argument(
        "--pack-zip",
        type=Path,
        default=None,
        metavar="OUT_DIR",
        help=(
            "After a successful export (waiting 0), write "
            "{YYYY-QN}-raw.zip and MANIFEST.md under OUT_DIR."
        ),
    )
    return parser.parse_args(argv)


def _iter_dest_files(dest: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(dest.rglob("*")):
        if path.is_file():
            files.append(path)
    return files


def write_pack_zip(
    dest: Path,
    out_dir: Path,
    *,
    quarter_label: str,
    result: ExportResult,
) -> tuple[Path, Path]:
    """Write full-tree zip + MANIFEST for a successful dest export (E1/E5)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{quarter_label}-raw.zip"
    manifest_path = out_dir / "MANIFEST.md"
    members = _iter_dest_files(dest)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in members:
            zf.write(path, arcname=path.relative_to(dest).as_posix())

    processed = sum(
        1 for path in members if "quality-updates-processed" in path.parts
    )
    sources = sum(1 for path in members if "quality-updates-sources" in path.parts)
    quarter_mds = sum(
        1
        for path in members
        if path.parent == dest and path.name.startswith("quality-updates-")
    )
    lines = [
        f"# {quarter_label} raw handoff",
        "",
        f"- quarter: `{quarter_label}`",
        f"- zip: `{zip_path.name}`",
        f"- dest files: {len(members)}",
        f"- quarter markdown: {quarter_mds}",
        f"- processed records: {processed}",
        f"- source files: {sources}",
        f"- copied: {len(result.copied)}",
        f"- skipped: {len(result.skipped)}",
        f"- waiting: {len(result.waiting)}",
        f"- orphans: {len(result.orphans)}",
        f"- conflicts: {len(result.conflicts)}",
        "",
        "Layout matches `export_quarterly_raw --dest` (full tree).",
        "Supersedes any prior `{YYYY-QN}-hwp-sidecars.zip` in this Drive folder.",
        "",
    ]
    if result.orphans:
        lines.append("## Orphans")
        lines.extend(f"- `{path}`" for path in result.orphans)
        lines.append("")
    manifest_path.write_text("\n".join(lines), encoding="utf-8")
    return zip_path, manifest_path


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
    for path in result.orphans:
        print(f"orphan {path}")
    for path in result.conflicts:
        print(f"conflict {path}")

    if result.exit_code != 0:
        return result.exit_code

    if args.pack_zip is not None:
        try:
            label = quarter_label_from_stem(Path(args.markdown).stem)
        except ValueError as exc:
            print(f"pack-error {exc}", file=sys.stderr)
            return 2
        zip_path, manifest_path = write_pack_zip(
            dest, args.pack_zip, quarter_label=label, result=result
        )
        print(f"pack-zip {zip_path}")
        print(f"manifest {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
