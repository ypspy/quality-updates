# -*- coding: utf-8 -*-
"""Verify Drive SSOT completeness for one quality-updates-raw quarter.

Finished-quarter SSOT under ``quality-updates-raw/{YYYY-QN}/`` must contain:
  - ``{YYYY-QN}-raw.zip`` (full-tree pack, size > 0)
  - ``MANIFEST.md`` (size > 0)

Export Pass / local ``--pack-zip`` alone is **not** enough for backfill or
quarterly "done". Agents must stage to Drive, then run this check (or the
documented rclone/Drive listing equivalent) before opening a draft PR.

This script does **not** call Drive or rclone itself (no secrets, no network).
Feed it a listing from:

  rclone lsl gdrive:{YYYY-QN}/
  # remote root_folder_id must be 1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL
  # → path is gdrive:{YYYY-QN}/ only; never nest quality-updates-raw/

or Drive MCP ``list_folder`` saved as name/size lines / rclone ``lsjson``.

See ``docs/project/raw-cloud-handoff-prompt.md`` and intake-archive §4.1.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Public folder id (not a secret). Name: quality-updates-raw.
DRIVE_RAW_ROOT_FOLDER_ID = "1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL"

_QUARTER_RE = re.compile(r"^(?P<y>\d{4})-Q(?P<q>[1-4])$")
# rclone lsl: "  18993410 2024-01-02 12:00:00.000000000 2025-Q4-raw.zip"
_RCLONE_LSL_RE = re.compile(
    r"^\s*(?P<size>\d+)\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?\s+(?P<name>.+?)\s*$"
)
# Simple "size name" or "name size" or "name\tsize"
_SIZE_NAME_RE = re.compile(r"^\s*(?P<size>\d+)\s+(?P<name>\S.+?)\s*$")
_NAME_SIZE_RE = re.compile(r"^\s*(?P<name>.+?)\s+(?P<size>\d+)\s*$")


@dataclass(frozen=True)
class ListingEntry:
    name: str
    size: int


@dataclass(frozen=True)
class DriveCompletenessResult:
    quarter: str
    zip_name: str
    zip_size: int | None
    manifest_size: int | None
    ok: bool
    failures: tuple[str, ...]


def parse_quarter_label(label: str) -> str:
    text = label.strip()
    if not _QUARTER_RE.match(text):
        raise ValueError(f"expected YYYY-QN (Q1–Q4), got {label!r}")
    return text


def expected_names(quarter: str) -> tuple[str, str]:
    q = parse_quarter_label(quarter)
    return f"{q}-raw.zip", "MANIFEST.md"


def parse_listing_text(text: str) -> list[ListingEntry]:
    """Parse rclone lsl, simple size/name lines, or rclone lsjson array."""
    stripped = text.strip()
    if not stripped:
        return []

    if stripped.startswith("["):
        return _parse_lsjson(stripped)

    entries: list[ListingEntry] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("{"):
            # single JSON object per line
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            name = str(obj.get("Name") or obj.get("name") or "").strip()
            if not name or obj.get("IsDir") is True:
                continue
            size = int(obj.get("Size") if obj.get("Size") is not None else obj.get("size") or 0)
            entries.append(ListingEntry(name=Path(name).name, size=size))
            continue
        m = _RCLONE_LSL_RE.match(line)
        if m:
            entries.append(
                ListingEntry(name=Path(m.group("name")).name, size=int(m.group("size")))
            )
            continue
        # Prefer size-first ("123 name.zip") over name-last when the first token is digits.
        m = _SIZE_NAME_RE.match(line)
        if m:
            entries.append(
                ListingEntry(name=Path(m.group("name")).name, size=int(m.group("size")))
            )
            continue
        m = _NAME_SIZE_RE.match(line)
        if m:
            entries.append(
                ListingEntry(name=Path(m.group("name")).name, size=int(m.group("size")))
            )
            continue
    return entries


def _parse_lsjson(text: str) -> list[ListingEntry]:
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("lsjson root must be a JSON array")
    out: list[ListingEntry] = []
    for obj in data:
        if not isinstance(obj, dict):
            continue
        if obj.get("IsDir") is True:
            continue
        name = str(obj.get("Name") or obj.get("name") or "").strip()
        if not name:
            continue
        size = int(obj.get("Size") if obj.get("Size") is not None else obj.get("size") or 0)
        out.append(ListingEntry(name=Path(name).name, size=size))
    return out


def evaluate_completeness(
    quarter: str, entries: list[ListingEntry]
) -> DriveCompletenessResult:
    zip_name, manifest_name = expected_names(quarter)
    by_name: dict[str, int] = {}
    for entry in entries:
        # Keep largest size if duplicate names appear in a listing.
        prev = by_name.get(entry.name)
        if prev is None or entry.size > prev:
            by_name[entry.name] = entry.size

    failures: list[str] = []
    zip_size = by_name.get(zip_name)
    manifest_size = by_name.get(manifest_name)

    if zip_size is None:
        failures.append(f"missing {zip_name}")
    elif zip_size <= 0:
        failures.append(f"empty {zip_name} (size={zip_size})")

    if manifest_size is None:
        failures.append(f"missing {manifest_name}")
    elif manifest_size <= 0:
        failures.append(f"empty {manifest_name} (size={manifest_size})")

    return DriveCompletenessResult(
        quarter=parse_quarter_label(quarter),
        zip_name=zip_name,
        zip_size=zip_size,
        manifest_size=manifest_size,
        ok=not failures,
        failures=tuple(failures),
    )


def evaluate_local_dir(quarter: str, directory: Path) -> DriveCompletenessResult:
    zip_name, manifest_name = expected_names(quarter)
    entries: list[ListingEntry] = []
    for name in (zip_name, manifest_name):
        path = directory / name
        if path.is_file():
            entries.append(ListingEntry(name=name, size=path.stat().st_size))
    return evaluate_completeness(quarter, entries)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Verify Drive quality-updates-raw/{YYYY-QN}/ has non-empty "
            "{YYYY-QN}-raw.zip + MANIFEST.md. Does not contact Drive; "
            "pass --listing from rclone lsl / lsjson or Drive MCP."
        )
    )
    parser.add_argument("quarter", help="YYYY-QN (e.g. 2026-Q3)")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument(
        "--listing",
        type=Path,
        help="Path to rclone lsl / lsjson / name-size listing of the quarter folder",
    )
    src.add_argument(
        "--listing-stdin",
        action="store_true",
        help="Read the same listing formats from stdin",
    )
    src.add_argument(
        "--local-dir",
        type=Path,
        help="Check a local folder that mirrors the Drive quarter staging (tests/ops)",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    quarter = parse_quarter_label(args.quarter)

    if args.local_dir is not None:
        result = evaluate_local_dir(quarter, args.local_dir)
    else:
        if args.listing_stdin:
            text = sys.stdin.read()
        else:
            text = args.listing.read_text(encoding="utf-8")
        result = evaluate_completeness(quarter, parse_listing_text(text))

    if result.ok:
        print(
            f"drive_raw_ok {result.quarter} "
            f"{result.zip_name}={result.zip_size} "
            f"MANIFEST.md={result.manifest_size} "
            f"root_folder_id={DRIVE_RAW_ROOT_FOLDER_ID}"
        )
        return 0

    print(
        f"drive_raw_fail {result.quarter}: " + "; ".join(result.failures),
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
