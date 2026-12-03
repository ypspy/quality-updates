"""Copy a finished quarter's notes and source files into a vault raw folder."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from hwp_sidecar import sidecar_path

LINK_RE = re.compile(
    r"^\s*- \((\d{2}-\d{2}-\d{2})\) \[(.+?)\]\((https?://[^\)]+)\)\s*$"
)
SOURCE_RE = re.compile(r"<!--\s*source:\s*([A-Za-z0-9_-]+)\|(.+?)\s*-->")
APPENDIX_RE = re.compile(r"(?m)^## Appendix\b")
SKIP_RE = re.compile(r"<!--\s*(?:skip|no_summary)\s*-->")
NOTE_RE = re.compile(r"!!!\s*note")
HEADING_RE = re.compile(r"^#{3,4}(?:\s|$)")
INVALID_FILENAME = re.compile(r'[\\/:*?"<>|]')
# Source marker kinds that resolve to files under downloads/ (or shot images there).
DOWNLOAD_KINDS = frozenset({"pdf", "shot", "hwp", "hwpx", "hml", "file"})


@dataclass
class ExportResult:
    exit_code: int
    copied: list[str]
    skipped: list[str]
    waiting: list[str]
    conflicts: list[str]
    orphans: list[str]


def record_from_item(link: str, body: str) -> str:
    """Keep the link line, source markers, and note body as written.

    A later ``###`` or ``####`` heading ends the item. Another indented
    ``!!! note`` in the same item stays in the record.
    """
    lines = [link.rstrip()]
    in_note = False
    for line in body.splitlines():
        if HEADING_RE.match(line):
            break
        if in_note:
            lines.append(line)
            continue
        if SOURCE_RE.search(line):
            lines.append(line)
            continue
        if NOTE_RE.search(line):
            in_note = True
            lines.append(line)
    return "\n".join(lines).rstrip() + "\n"


def _record_filename(date_text: str, title: str) -> str:
    slug = INVALID_FILENAME.sub("", title[:40])
    return f"{date_text}-{slug}.md"


def _default_repo_root() -> Path:
    """Parent of ``scripts/``, the directory that contains this module."""
    return Path(__file__).resolve().parent.parent


def _item_end(lines: list[str], start: int, next_link: int) -> int:
    for index in range(start + 1, next_link):
        if HEADING_RE.match(lines[index]):
            return index
    return next_link


def _items(text: str) -> list[tuple[str, str, str, str]]:
    body = APPENDIX_RE.split(text, maxsplit=1)[0]
    lines = body.splitlines()
    starts = [index for index, line in enumerate(lines) if LINK_RE.match(line)]
    items: list[tuple[str, str, str, str]] = []
    for position, start in enumerate(starts):
        next_link = starts[position + 1] if position + 1 < len(starts) else len(lines)
        end = _item_end(lines, start, next_link)
        link_line = lines[start]
        matched = LINK_RE.match(link_line)
        if matched is None:
            continue
        date_text, title, _url = matched.groups()
        item_body = "\n".join(lines[start + 1 : end])
        items.append((link_line, item_body, date_text, title))
    return items


def _download_file(downloads: Path, ref: str) -> Path:
    relative = ref.strip().replace("\\", "/")
    if relative.startswith("downloads/"):
        relative = relative[len("downloads/") :]
    return downloads / relative


def _clip_bytes(clips: Path, ref: str) -> tuple[str, bytes | None]:
    """Read editor clip JSON and return vault `{id}.txt` bytes.

    Markers may use `clip|{id}`, `clip|clips/{id}`, or the same paths with
    `.json`. The file on disk is always `{id}.json`; its `raw` string is the
    text copied into the vault. A missing file returns no bytes.
    """
    relative = ref.strip().replace("\\", "/")
    if relative.startswith("clips/"):
        relative = relative[len("clips/") :]
    clip_id = Path(relative).name
    if clip_id.endswith(".json"):
        clip_id = clip_id[: -len(".json")]
    dest_name = f"{clip_id}.txt"
    source = clips / f"{clip_id}.json"
    if not source.is_file():
        return dest_name, None
    try:
        record = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return dest_name, None
    if not isinstance(record, dict):
        return dest_name, None
    raw = record.get("raw")
    if not isinstance(raw, str):
        return dest_name, None
    return dest_name, raw.encode("utf-8")


def _copy_bytes(
    data: bytes,
    target: Path,
    today: date,
    copied: list[str],
    skipped: list[str],
    conflicts: list[str],
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(data)
        copied.append(str(target))
        return
    if target.read_bytes() == data:
        skipped.append(str(target))
        return
    snapshot = target.with_name(f"{target.stem}--{today.isoformat()}{target.suffix}")
    if snapshot.exists():
        if snapshot.read_bytes() == data:
            skipped.append(str(snapshot))
            return
        conflicts.append(str(snapshot))
        return
    snapshot.write_bytes(data)
    copied.append(str(snapshot))


def _source_markers(body: str) -> list[tuple[str, str]]:
    return [(kind.lower(), ref.strip()) for kind, ref in SOURCE_RE.findall(body)]


def _place_named(
    data: bytes,
    filename: str,
    folder_label: str,
    sources_dir: Path,
    today: date,
    copied: list[str],
    skipped: list[str],
    conflicts: list[str],
    seen: dict[str, bytes],
) -> None:
    """Copy ``filename``. A different file with the same basename in this run gets a folder prefix.

    A later run that changes one path still uses the dated snapshot in ``_copy_bytes``.
    """
    prior = seen.get(filename)
    if prior is None or prior == data:
        seen[filename] = data
        _copy_bytes(data, sources_dir / filename, today, copied, skipped, conflicts)
        return
    qualified = f"{folder_label}__{filename}"
    seen[qualified] = data
    _copy_bytes(data, sources_dir / qualified, today, copied, skipped, conflicts)


def _copy_item_files(
    body: str,
    downloads: Path,
    clips: Path,
    sources_dir: Path,
    today: date,
    copied: list[str],
    skipped: list[str],
    waiting: list[str],
    conflicts: list[str],
    seen: dict[str, bytes],
) -> bool:
    """Copy every source marker file for one item. Missing files go to ``waiting``."""
    markers = _source_markers(body)
    missing = False
    for kind, ref in markers:
        if kind in DOWNLOAD_KINDS:
            source = _download_file(downloads, ref)
            try:
                present = source.is_file()
            except OSError as exc:
                if exc.errno == 36:
                    waiting.append(Path(ref).name)
                    missing = True
                    continue
                raise
            if not present:
                waiting.append(Path(ref).name)
                missing = True
                continue
            _place_named(
                source.read_bytes(),
                source.name,
                source.parent.name,
                sources_dir,
                today,
                copied,
                skipped,
                conflicts,
                seen,
            )
            if kind in {"hwp", "hwpx"}:
                side = sidecar_path(source)
                if not side.is_file():
                    waiting.append(side.name)
                    missing = True
                else:
                    _place_named(
                        side.read_bytes(),
                        side.name,
                        side.parent.name,
                        sources_dir,
                        today,
                        copied,
                        skipped,
                        conflicts,
                        seen,
                    )
            continue
        if kind == "clip":
            dest_name, data = _clip_bytes(clips, ref)
            if data is None:
                waiting.append(dest_name)
                missing = True
                continue
            _place_named(
                data,
                dest_name,
                "clip",
                sources_dir,
                today,
                copied,
                skipped,
                conflicts,
                seen,
            )
    return missing


def _repo_record_bytes(repo_root: Path, stem: str, filename: str, fresh: bytes | None) -> bytes:
    """Return the saved record. Write ``fresh`` only when the repo file is absent."""
    path = repo_root / "data" / "quarterly-processed" / stem / filename
    if path.is_file():
        return path.read_bytes()
    if fresh is None:
        raise ValueError(f"missing quarterly record: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fresh)
    return fresh


def _normalize_download_ref(ref: str) -> str:
    relative = ref.strip().replace("\\", "/")
    if relative.startswith("downloads/"):
        relative = relative[len("downloads/") :]
    return relative


def _linked_session_dir(downloads: Path, ref: str) -> Path | None:
    """Return the D/E session folder for a download ref, or None for lane A paths."""
    relative = _normalize_download_ref(ref)
    parts = [part for part in relative.split("/") if part]
    if len(parts) < 2:
        return None
    if parts[0] == "sanctions":
        return downloads / "sanctions" / parts[1]
    if parts[0] == "kasb-meetings":
        return downloads / "kasb-meetings" / parts[1]
    return None


def _is_ignored_orphan_candidate(path: Path, session_dir: Path, marked: set[Path]) -> bool:
    """Return True when ``path`` is not an orphan attachment candidate (E3 ignore list)."""
    name = path.name
    if name.startswith(".") or name.startswith("_"):
        return True
    # record.md is the sanction/meeting ledger, same class as README tracking notes.
    if name.lower() in {"readme.md", "record.md"}:
        return True
    try:
        relative = path.relative_to(session_dir)
    except ValueError:
        return True
    if any(part.startswith("_") or part.startswith(".") for part in relative.parts[:-1]):
        return True
    if name.endswith(".md"):
        binary = Path(str(path)[: -len(".md")])
        if binary.suffix.lower() in {".hwp", ".hwpx"} and binary.resolve() in marked:
            return True
    return False


def _collect_marked_download_paths(
    text: str, downloads: Path
) -> tuple[set[Path], set[Path]]:
    """Marked download files and linked D/E session dirs for non-skipped body items."""
    marked: set[Path] = set()
    sessions: set[Path] = set()
    for _link_line, body, _date_text, _title in _items(text):
        if SKIP_RE.search(_link_line + "\n" + body):
            continue
        for kind, ref in _source_markers(body):
            if kind not in DOWNLOAD_KINDS:
                continue
            source = _download_file(downloads, ref)
            try:
                marked.add(source.resolve())
            except OSError:
                marked.add(source)
            if kind in {"hwp", "hwpx"}:
                side = sidecar_path(source)
                try:
                    marked.add(side.resolve())
                except OSError:
                    marked.add(side)
            session = _linked_session_dir(downloads, ref)
            if session is not None:
                sessions.add(session)
    return marked, sessions


def _scan_linked_orphans(
    downloads: Path, marked: set[Path], sessions: set[Path]
) -> list[str]:
    """Relative paths (under downloads/) for unmarked attachments in linked D/E folders."""
    orphans: list[str] = []
    for session in sorted(sessions, key=lambda path: str(path)):
        if not session.is_dir():
            continue
        for path in sorted(session.rglob("*")):
            if not path.is_file():
                continue
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if resolved in marked:
                continue
            if _is_ignored_orphan_candidate(path, session, marked):
                continue
            try:
                relative = path.relative_to(downloads).as_posix()
            except ValueError:
                relative = path.name
            orphans.append(relative)
    return orphans


def export_quarter(
    md_path: Path,
    downloads: Path,
    clips: Path,
    dest: Path,
    today: date,
    repo_root: Path | None = None,
) -> ExportResult:
    if not dest.parent.is_dir():
        return ExportResult(
            exit_code=2, copied=[], skipped=[], waiting=[], conflicts=[], orphans=[]
        )

    if repo_root is None:
        repo_root = _default_repo_root()
    else:
        repo_root = Path(repo_root)

    dest.mkdir(exist_ok=True)
    copied: list[str] = []
    skipped: list[str] = []
    waiting: list[str] = []
    conflicts: list[str] = []
    orphans: list[str] = []
    seen: dict[str, bytes] = {}
    missing = False

    quarter_bytes = Path(md_path).read_bytes()
    quarter_target = dest / f"quality-updates-{Path(md_path).stem}.md"
    _copy_bytes(quarter_bytes, quarter_target, today, copied, skipped, conflicts)

    text = quarter_bytes.decode("utf-8")
    stem = Path(md_path).stem
    sources_dir = dest / "quality-updates-sources" / stem
    records_dir = dest / "quality-updates-processed" / stem

    for link_line, body, date_text, title in _items(text):
        if SKIP_RE.search(link_line + "\n" + body):
            continue
        if _copy_item_files(
            body,
            downloads,
            clips,
            sources_dir,
            today,
            copied,
            skipped,
            waiting,
            conflicts,
            seen,
        ):
            missing = True
        filename = _record_filename(date_text, title)
        repo_path = repo_root / "data" / "quarterly-processed" / stem / filename
        fresh = None
        if not repo_path.is_file():
            fresh = record_from_item(link_line, body).encode("utf-8")
        data = _repo_record_bytes(repo_root, stem, filename, fresh)
        _copy_bytes(data, records_dir / filename, today, copied, skipped, conflicts)

    marked, sessions = _collect_marked_download_paths(text, downloads)
    for relative in _scan_linked_orphans(downloads, marked, sessions):
        orphans.append(relative)
        waiting.append(Path(relative).name)

    return ExportResult(
        exit_code=1 if missing or conflicts or waiting else 0,
        copied=copied,
        skipped=skipped,
        waiting=waiting,
        conflicts=conflicts,
        orphans=orphans,
    )
