# -*- coding: utf-8 -*-
"""Resolve the filesystem dest for quarterly raw handoff.

Stable contract: durable copy lives in Google Drive folder tree
``quality-updates-raw/{YYYY-QN}/``. Agents write through a *filesystem*
path that is that tree (Drive Desktop sync, bot-box mirror, or Cloud
``--dest`` verify path). See ``docs/project/intake-archive.md`` §4.1.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

# Env name only — never commit values (PUBLIC repo).
QU_RAW_DEST_ENV = "QU_RAW_DEST"

# Legacy laptop default when neither --dest nor QU_RAW_DEST is set.
LEGACY_DEFAULT_DEST = Path(r"C:\dev\obsidian-vault\raw")

_STEM_RE = re.compile(
    r"^(?P<y>\d{4})-(?P<m>\d{2})-\d{2}_to_\d{4}-\d{2}-\d{2}$"
)


def quarter_label_from_stem(stem: str) -> str:
    """Map ``2026-07-01_to_2026-09-30`` → ``2026-Q3`` (start-month quarter)."""
    match = _STEM_RE.match(stem.strip())
    if not match:
        raise ValueError(f"cannot derive YYYY-QN from stem: {stem!r}")
    year = int(match.group("y"))
    month = int(match.group("m"))
    quarter = (month - 1) // 3 + 1
    return f"{year}-Q{quarter}"


def resolve_raw_dest(
    markdown: Path,
    *,
    cli_dest: Path | None = None,
    env: dict[str, str] | None = None,
    legacy_default: Path = LEGACY_DEFAULT_DEST,
) -> Path:
    """Return the directory ``export_quarter`` should write into.

    Priority:
    1. ``cli_dest`` (``--dest``) — exact folder for this run
    2. ``QU_RAW_DEST`` env — Drive sync / mirror *root*; append ``/{YYYY-QN}/``
    3. ``legacy_default`` — laptop Obsidian ``raw`` path (exact)
    """
    if cli_dest is not None:
        return Path(cli_dest)

    environ = env if env is not None else os.environ
    root = (environ.get(QU_RAW_DEST_ENV) or "").strip()
    if root:
        label = quarter_label_from_stem(Path(markdown).stem)
        return Path(root) / label

    return Path(legacy_default)
