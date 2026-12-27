# -*- coding: utf-8 -*-
"""Parse quality-updates markdown into corpus items (extended beyond editor.parser)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from corpus.schema import (
    SCHEMA_VERSION,
    CorpusItem,
    NoteBlock,
    make_id,
    state_to_summary_status,
)
from skip_removal import remove_skip_pairs

LINK_RE = re.compile(
    r"^\s*- \((\d{2}-\d{2}-\d{2})\) \[(.+?)\]\((https?://[^\)]+)\)"
)
SECTION_RE = re.compile(r"^(#{1,4})\s+(.+)")
APPENDIX_RE = re.compile(r"^## Appendix")
SKIP_RE = re.compile(r"^<!-- skip -->")
NO_SUMMARY_RE = re.compile(r"^<!-- no_summary -->")
PDF_RE = re.compile(r"^\s*<!-- pdf: (.+?) -->")
SOURCE_RE = re.compile(r"^\s*<!-- source:\s*([a-zA-Z0-9_-]+)\|(.+?)\s*-->")
NOTE_START_RE = re.compile(r"^(\s+)([!?]{3})\s+(?:note|info)(?:\s+\"(.+?)\")?\s*$")
TABLE_ROW_RE = re.compile(r"^\s+\|(.+)\|\s*$")

# Corpus `source` historically emitted only these types. Every marker is kept in `sources`.
ALLOWED_SOURCE_TYPES = {"pdf", "web", "clip", "url", "shot"}
_SOURCE_TYPE_ALIASES = {"url": "web"}

AGENCY_KEYWORDS = {
    "금융감독원": "금융감독원",
    "금융위원회": "금융위원회",
    "한국공인회계사회": "한국공인회계사회",
    "한국회계기준원": "한국회계기준원",
}


def _detect_agency(header: str) -> str | None:
    for key, name in AGENCY_KEYWORDS.items():
        if key in header:
            return name
    return None


def split_front_matter(content: str) -> tuple[dict[str, Any], str]:
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].lstrip("\n")
    return meta, body


def _parse_note_block(lines: list[str], start: int, base_indent: int) -> tuple[NoteBlock | None, int]:
    m = NOTE_START_RE.match(lines[start])
    if not m:
        return None, start
    admonition = m.group(2)
    title = m.group(3) or "주요 내용"
    bullets: list[str] = []
    tables: list[list[str]] = []
    paragraphs: list[str] = []
    i = start + 1
    current_table: list[str] | None = None

    while i < len(lines):
        line = lines[i]
        if line.strip() == "":
            i += 1
            continue
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if indent < base_indent and stripped:
            break
        if LINK_RE.match(line) or SECTION_RE.match(line):
            break
        # A sibling admonition belongs to the same item as a following note.
        if indent == base_indent - 4 and NOTE_START_RE.match(line):
            break

        if TABLE_ROW_RE.match(line):
            row = "|" + TABLE_ROW_RE.match(line).group(1) + "|"
            if current_table is None:
                current_table = []
            current_table.append(row.strip())
            i += 1
            continue

        if current_table:
            tables.append(current_table)
            current_table = None

        if stripped.startswith("- "):
            bullets.append(stripped[2:].strip())
            i += 1
            continue

        if indent >= base_indent and stripped:
            paragraphs.append(stripped)
            i += 1
            continue
        break

    if current_table:
        tables.append(current_table)

    note = NoteBlock(
        admonition=admonition,
        title=title,
        bullets=bullets,
        tables=tables,
        paragraphs=paragraphs,
    )
    return note, i


def _append_following_notes(
    lines: list[str], index: int, notes: list[NoteBlock]
) -> tuple[list[NoteBlock], int]:
    """Append consecutive sibling note/info blocks after the first note."""
    k = index
    while True:
        look = k
        while look < len(lines) and lines[look].strip() == "":
            look += 1
        if look >= len(lines):
            return notes, k
        note_m = NOTE_START_RE.match(lines[look])
        if not note_m:
            return notes, k
        note, k = _parse_note_block(lines, look, len(note_m.group(1)) + 4)
        if not note:
            return notes, look
        notes.append(note)


def _normalize_source(src_type: str, src_ref: str) -> dict[str, str] | None:
    src_type = _SOURCE_TYPE_ALIASES.get(src_type.strip(), src_type.strip())
    src_ref = src_ref.strip()
    if not src_type or not src_ref:
        return None
    return {"type": src_type, "ref": src_ref}


def _legacy_source(sources: list[dict[str, str]]) -> dict[str, str] | None:
    """Keep `source` as a single allowed `{type, ref}` object for existing MCP clients."""
    for src in sources:
        if src.get("type") in ALLOWED_SOURCE_TYPES:
            return src
    return None


def _is_ignorable_comment(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith("<!--") or stripped in {"<!-- skip -->", "<!-- no_summary -->"}:
        return False
    if SOURCE_RE.match(line) or PDF_RE.match(line) or SKIP_RE.match(stripped) or NO_SUMMARY_RE.match(stripped):
        return False
    return True


def _skip_blanks_and_comments(lines: list[str], index: int) -> int:
    while index < len(lines) and (lines[index].strip() == "" or _is_ignorable_comment(lines[index])):
        index += 1
    return index


def _collect_source_markers(lines: list[str], start: int) -> tuple[list[dict[str, str]], int]:
    """Read consecutive source / legacy pdf markers, allowing blank lines between them."""
    sources: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    index = start
    while index < len(lines):
        if lines[index].strip() == "":
            look = index + 1
            while look < len(lines) and lines[look].strip() == "":
                look += 1
            if look < len(lines) and (SOURCE_RE.match(lines[look]) or PDF_RE.match(lines[look])):
                index = look
                continue
            break
        src_match = SOURCE_RE.match(lines[index])
        if src_match:
            one = _normalize_source(src_match.group(1), src_match.group(2))
            index += 1
            if one:
                key = (one["type"], one["ref"])
                if key not in seen:
                    seen.add(key)
                    sources.append(one)
            continue
        pdf_match = PDF_RE.match(lines[index])
        if pdf_match:
            one = _normalize_source("pdf", pdf_match.group(1))
            index += 1
            if one:
                key = (one["type"], one["ref"])
                if key not in seen:
                    seen.add(key)
                    sources.append(one)
            continue
        break
    return sources, index


def _parse_link_state(
    lines: list[str], i: int
) -> tuple[str, dict | None, list[dict[str, str]], list[NoteBlock], int]:
    """Return (state, source, sources, notes, next_index)."""
    state = "undecided"
    source: dict | None = None
    sources: list[dict[str, str]] = []
    notes: list[NoteBlock] = []
    j = i + 1

    while j < len(lines) and lines[j].strip() == "":
        j += 1

    if j >= len(lines):
        return state, source, sources, notes, j

    next_line = lines[j]
    if SKIP_RE.match(next_line.strip()):
        return "skip", None, sources, notes, j + 1
    if NO_SUMMARY_RE.match(next_line.strip()):
        return "no_summary", None, sources, notes, j + 1

    # Agenda labels and similar comments may sit between the link and its sources.
    scan = _skip_blanks_and_comments(lines, j)
    if scan < len(lines) and SKIP_RE.match(lines[scan].strip()):
        return "skip", None, sources, notes, scan + 1
    if scan < len(lines) and NO_SUMMARY_RE.match(lines[scan].strip()):
        return "no_summary", None, sources, notes, scan + 1

    if scan < len(lines) and (SOURCE_RE.match(lines[scan]) or PDF_RE.match(lines[scan])):
        sources, after = _collect_source_markers(lines, scan)
        source = _legacy_source(sources)
        if sources:
            state = "needs_summary"
        k = _skip_blanks_and_comments(lines, after)
        if k < len(lines):
            note_m = NOTE_START_RE.match(lines[k])
            if note_m:
                note, k = _parse_note_block(lines, k, len(note_m.group(1)) + 4)
                if note:
                    notes.append(note)
                    notes, k = _append_following_notes(lines, k, notes)
                    state = "done"
                return state, source, sources, notes, k
        return state, source, sources, notes, after

    note_m = NOTE_START_RE.match(next_line)
    if note_m:
        note, k = _parse_note_block(lines, j, len(note_m.group(1)) + 4)
        if note:
            notes.append(note)
            notes, k = _append_following_notes(lines, k, notes)
        return "done", source, sources, notes, k

    # Note may follow a leading comment with no source marker.
    if scan < len(lines):
        note_m = NOTE_START_RE.match(lines[scan])
        if note_m:
            note, k = _parse_note_block(lines, scan, len(note_m.group(1)) + 4)
            if note:
                notes.append(note)
                notes, k = _append_following_notes(lines, k, notes)
            return "done", source, sources, notes, k

    return state, source, sources, notes, j


def infer_period_from_filename(filename: str) -> tuple[str, dict[str, str]]:
    """Derive period_label and period from ``YYYY-MM-DD_to_YYYY-MM-DD.md``."""
    m = re.match(r"(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})\.md", filename)
    if not m:
        return "", {}
    start, end = m.group(1), m.group(2)
    end_month = int(end[5:7])
    quarter = (end_month - 1) // 3 + 1
    period_label = f"{end[:4]}-Q{quarter}"
    return period_label, {"start": start, "end": end}


def parse_corpus_items(
    content: str,
    source_doc: str,
    public_page: str = "",
    *,
    fallback_period_label: str = "",
    fallback_period: dict[str, str] | None = None,
) -> tuple[dict[str, Any], list[CorpusItem]]:
    meta, body = split_front_matter(content)
    filtered = remove_skip_pairs(body)
    lines = filtered.splitlines()

    period_label = str(meta.get("period_label") or fallback_period_label or "")
    period = meta.get("period") or fallback_period or {}
    if not isinstance(period, dict):
        period = {}
    if not period and fallback_period:
        period = dict(fallback_period)

    items: list[CorpusItem] = []
    current_agency = ""
    current_subsection = ""

    i = 0
    while i < len(lines):
        line = lines[i]
        if APPENDIX_RE.match(line):
            break

        section_match = SECTION_RE.match(line)
        if section_match:
            level = len(section_match.group(1))
            header = section_match.group(2).strip()
            agency = _detect_agency(header)
            if agency and level <= 3:
                current_agency = agency
            if level == 4:
                current_subsection = header
            i += 1
            continue

        link_match = LINK_RE.match(line)
        if not link_match:
            i += 1
            continue

        date, title, url = link_match.groups()
        state, source, sources, notes, next_i = _parse_link_state(lines, i)
        i = next_i

        if state == "skip":
            continue

        summary_status = state_to_summary_status(state)
        agency = current_agency or "unknown"
        item_id = make_id(period_label, agency, date, url)

        note_dicts = [
            {
                "admonition": n.admonition,
                "title": n.title,
                "bullets": n.bullets,
                **({"tables": n.tables} if n.tables else {}),
                **({"paragraphs": n.paragraphs} if n.paragraphs else {}),
            }
            for n in notes
        ]

        items.append(
            CorpusItem(
                id=item_id,
                schema_version=SCHEMA_VERSION,
                period_label=period_label,
                period={"start": str(period.get("start", "")), "end": str(period.get("end", ""))},
                agency=agency,
                subsection=current_subsection,
                date=date,
                title=title,
                url=url,
                summary_status=summary_status,
                source=source,
                sources=sources,
                notes=note_dicts,
                source_doc=source_doc,
                public_page=public_page,
            )
        )

    return meta, items


_QUARTER_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}_to_\d{4}-\d{2}-\d{2}\.md$")


def discover_quarter_files(root: Path) -> list[Path]:
    """Standard quarter files only: ``YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md``."""
    files: list[Path] = []
    for year_dir in sorted(path for path in root.glob("*") if path.is_dir()):
        if not re.fullmatch(r"\d{4}", year_dir.name):
            continue
        for md in sorted(year_dir.glob("*.md")):
            if _QUARTER_NAME.match(md.name):
                files.append(md)
    return files
