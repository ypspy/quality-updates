#!/usr/bin/env python3
"""Reconvert HWP/HWPX binaries to markdown sidecars."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crawler.fss_hwp_text import HwpConvertError
from hwp_sidecar import write_hwp_sidecar

SOURCE_RE = re.compile(r"<!--\s*source:\s*([A-Za-z0-9_-]+)\|(.+?)\s*-->")
_HWP_MARKER_KINDS = frozenset({"hwp", "hwpx", "hml"})
_HWP_SUFFIXES = {".hwp", ".hwpx"}
_REPO_ROOT = Path(__file__).resolve().parent.parent


def _resolve_ref(ref: str, repo_root: Path) -> Path:
    cleaned = ref.strip().replace("\\", "/")
    candidate = Path(cleaned)
    if not candidate.is_absolute():
        candidate = repo_root / candidate
    return candidate.resolve()


def _targets_from_md(md: Path, repo_root: Path) -> list[Path]:
    text = md.read_text(encoding="utf-8")
    found: list[Path] = []
    seen: set[Path] = set()
    for kind, ref in SOURCE_RE.findall(text):
        if kind.lower() not in _HWP_MARKER_KINDS:
            continue
        path = _resolve_ref(ref, repo_root)
        if path.suffix.lower() not in _HWP_SUFFIXES:
            continue
        if path not in seen:
            seen.add(path)
            found.append(path)
    return found


def _targets_from_dir(directory: Path) -> list[Path]:
    seen: set[Path] = set()
    for pattern in ("**/*.hwp", "**/*.hwpx"):
        for path in sorted(directory.glob(pattern)):
            resolved = path.resolve()
            seen.add(resolved)
    return sorted(seen)


def _targets_from_file(path: Path, repo_root: Path) -> list[Path]:
    suffix = path.suffix.lower()
    if suffix == ".md":
        return _targets_from_md(path, repo_root)
    if suffix in _HWP_SUFFIXES:
        return [path.resolve()]
    raise ValueError(f"unsupported file type: {path.name}")


def collect_targets(paths: list[Path], *, repo_root: Path = _REPO_ROOT) -> list[Path]:
    """Expand CLI path arguments into unique HWP/HWPX binaries to convert."""
    ordered: list[Path] = []
    seen: set[Path] = set()
    for raw in paths:
        path = raw.resolve()
        if not path.exists():
            raise FileNotFoundError(str(path))
        if path.is_dir():
            candidates = _targets_from_dir(path)
        elif path.is_file():
            candidates = _targets_from_file(path, repo_root)
        else:
            raise FileNotFoundError(str(path))
        for candidate in candidates:
            if candidate not in seen:
                seen.add(candidate)
                ordered.append(candidate)
    return ordered


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Reconvert HWP/HWPX files to markdown sidecars via fss_hwp_text.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="HWP/HWPX file, directory (recursive), or quarterly markdown",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=_REPO_ROOT,
        help="Root used to resolve downloads/ paths from quarterly markdown",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = args.repo_root.resolve()
    all_ok = True
    binaries: list[Path] = []
    seen: set[Path] = set()

    for raw in args.paths:
        path = raw.resolve()
        if not path.exists():
            print(f"fail {path}: missing path")
            all_ok = False
            continue
        try:
            batch = collect_targets([raw], repo_root=repo_root)
        except ValueError as exc:
            print(f"fail {path}: {exc}")
            all_ok = False
            continue
        for binary in batch:
            if binary not in seen:
                seen.add(binary)
                binaries.append(binary)

    for binary in binaries:
        try:
            write_hwp_sidecar(binary)
            print(f"ok {binary}")
        except HwpConvertError as exc:
            print(f"fail {binary}: {exc}")
            all_ok = False
        except OSError as exc:
            print(f"fail {binary}: {exc}")
            all_ok = False

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())