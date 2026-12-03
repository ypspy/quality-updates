# -*- coding: utf-8 -*-
from pathlib import Path

import pytest

from verify_drive_raw_quarter import (
    DRIVE_RAW_ROOT_FOLDER_ID,
    evaluate_completeness,
    evaluate_local_dir,
    main,
    parse_listing_text,
    parse_quarter_label,
)


def test_parse_quarter_label_ok():
    assert parse_quarter_label("2026-Q3") == "2026-Q3"


def test_parse_quarter_label_rejects_bad():
    with pytest.raises(ValueError):
        parse_quarter_label("2026-Q5")


def test_parse_rclone_lsl():
    text = """\
  18993410 2024-01-02 12:00:00.000000000 2025-Q4-raw.zip
         351 2024-01-02 12:00:01.000000000 MANIFEST.md
      346213 2024-01-02 12:00:02.000000000 2025-Q4-hwp-sidecars.zip
"""
    entries = parse_listing_text(text)
    by_name = {e.name: e.size for e in entries}
    assert by_name["2025-Q4-raw.zip"] == 18993410
    assert by_name["MANIFEST.md"] == 351


def test_parse_lsjson_array():
    text = """[
  {"Path": "2026-Q3-raw.zip", "Name": "2026-Q3-raw.zip", "Size": 100, "IsDir": false},
  {"Path": "MANIFEST.md", "Name": "MANIFEST.md", "Size": 20, "IsDir": false},
  {"Path": "sidecars", "Name": "sidecars", "Size": 0, "IsDir": true}
]"""
    entries = parse_listing_text(text)
    assert {(e.name, e.size) for e in entries} == {
        ("2026-Q3-raw.zip", 100),
        ("MANIFEST.md", 20),
    }


def test_evaluate_pass():
    entries = parse_listing_text("100 2026-Q2-raw.zip\n10 MANIFEST.md\n")
    result = evaluate_completeness("2026-Q2", entries)
    assert result.ok
    assert result.failures == ()


def test_evaluate_fail_missing_and_empty():
    entries = parse_listing_text("0 2026-Q1-raw.zip\n")
    result = evaluate_completeness("2026-Q1", entries)
    assert not result.ok
    assert "empty 2026-Q1-raw.zip" in result.failures[0]
    assert any("missing MANIFEST.md" == f for f in result.failures)


def test_evaluate_local_dir(tmp_path: Path):
    q = "2025-Q4"
    (tmp_path / f"{q}-raw.zip").write_bytes(b"PK\x03\x04fake")
    (tmp_path / "MANIFEST.md").write_text("# ok\n", encoding="utf-8")
    result = evaluate_local_dir(q, tmp_path)
    assert result.ok


def test_main_listing_pass(tmp_path: Path, capsys):
    listing = tmp_path / "lsl.txt"
    listing.write_text(
        "  50 2024-01-01 00:00:00.000000000 2026-Q3-raw.zip\n"
        "  12 2024-01-01 00:00:00.000000000 MANIFEST.md\n",
        encoding="utf-8",
    )
    assert main(["2026-Q3", "--listing", str(listing)]) == 0
    out = capsys.readouterr().out
    assert "drive_raw_ok 2026-Q3" in out
    assert DRIVE_RAW_ROOT_FOLDER_ID in out


def test_main_listing_fail_empty_quarter(tmp_path: Path):
    listing = tmp_path / "empty.txt"
    listing.write_text("", encoding="utf-8")
    assert main(["2025-Q2", "--listing", str(listing)]) == 1


def test_root_folder_id_constant():
    assert DRIVE_RAW_ROOT_FOLDER_ID == "1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL"
