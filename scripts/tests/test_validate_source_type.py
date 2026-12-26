from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_content import validate_source_type_extension

QUARTER = Path("docs/quality-updates/2025/2025-01-01_to_2025-03-31.md")


def test_rejects_pdf_marker_on_hwp_path():
    lines = [
        "- (25-02-27) [기업회계기준 전문 개정](https://example.com/a)",
        "    <!-- source: pdf|downloads/[붙임1]기업회계기준전문개정.hwp -->",
    ]
    errs = validate_source_type_extension(lines, QUARTER)
    assert any(e.code == "SOURCE_TYPE_EXT" and e.line_no == 2 for e in errs)


def test_rejects_pdf_marker_on_hwpx_path():
    lines = ["    <!-- source: pdf|downloads/note.hwpx -->"]
    errs = validate_source_type_extension(lines, QUARTER)
    assert any(e.code == "SOURCE_TYPE_EXT" for e in errs)


def test_allows_hwp_marker_on_hwp_and_hwpx():
    lines = [
        "    <!-- source: hwp|downloads/a.hwp -->",
        "    <!-- source: hwp|downloads/b.hwpx -->",
        "    <!-- source: hwpx|downloads/c.hwpx -->",
    ]
    assert validate_source_type_extension(lines, QUARTER) == []


def test_allows_pdf_marker_on_hwp_pdf_filename():
    lines = ["    <!-- source: pdf|downloads/제11차 증선위 보도자료_FN.hwp.pdf -->"]
    assert validate_source_type_extension(lines, QUARTER) == []


def test_rejects_hwp_marker_on_pdf_path():
    lines = ["    <!-- source: hwp|downloads/a.pdf -->"]
    errs = validate_source_type_extension(lines, QUARTER)
    assert any(e.code == "SOURCE_TYPE_EXT" for e in errs)


def test_skips_pending_and_index():
    lines = ["    <!-- source: pdf|pending -->"]
    assert validate_source_type_extension(lines, QUARTER) == []
    bad = ["    <!-- source: pdf|downloads/a.hwp -->"]
    assert validate_source_type_extension(bad, Path("docs/quality-updates/index.md")) == []
