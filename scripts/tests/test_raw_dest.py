# -*- coding: utf-8 -*-
from pathlib import Path

import pytest

from raw_dest import (
    LEGACY_DEFAULT_DEST,
    QU_RAW_DEST_ENV,
    quarter_label_from_stem,
    resolve_raw_dest,
)


def test_quarter_label_from_stem_q3():
    assert quarter_label_from_stem("2026-07-01_to_2026-09-30") == "2026-Q3"


def test_quarter_label_from_stem_q1():
    assert quarter_label_from_stem("2025-01-01_to_2025-03-31") == "2025-Q1"


def test_quarter_label_rejects_bad_stem():
    with pytest.raises(ValueError):
        quarter_label_from_stem("not-a-quarter")


def test_resolve_prefers_cli_dest(tmp_path: Path):
    md = tmp_path / "2026-07-01_to_2026-09-30.md"
    md.write_text("x", encoding="utf-8")
    cli = tmp_path / "verify-raw"
    got = resolve_raw_dest(md, cli_dest=cli, env={QU_RAW_DEST_ENV: str(tmp_path / "drive")})
    assert got == cli


def test_resolve_uses_qu_raw_dest_plus_quarter(tmp_path: Path):
    md = tmp_path / "2026-07-01_to_2026-09-30.md"
    md.write_text("x", encoding="utf-8")
    root = tmp_path / "quality-updates-raw"
    got = resolve_raw_dest(md, cli_dest=None, env={QU_RAW_DEST_ENV: str(root)})
    assert got == root / "2026-Q3"


def test_resolve_falls_back_to_legacy_when_env_empty(tmp_path: Path):
    md = tmp_path / "2026-07-01_to_2026-09-30.md"
    md.write_text("x", encoding="utf-8")
    got = resolve_raw_dest(md, cli_dest=None, env={QU_RAW_DEST_ENV: "  "})
    assert got == LEGACY_DEFAULT_DEST


def test_legacy_default_spelling():
    assert "obsidian-vault" in str(LEGACY_DEFAULT_DEST)
    assert "obsidian-valut" not in str(LEGACY_DEFAULT_DEST)
