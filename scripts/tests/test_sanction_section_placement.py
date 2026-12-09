"""제재 의결 절 배치. 기준선 이상 분기만 검사한다."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validate_content import (
    load_sanction_section_cutoff,
    validate_sanction_section,
    validate_sanction_section_placement,
)

Q2_2022 = Path("docs/quality-updates/2022/2022-04-01_to_2022-06-30.md")
Q3_2022 = Path("docs/quality-updates/2022/2022-07-01_to_2022-09-30.md")
Q4_2022 = Path("docs/quality-updates/2022/2022-10-01_to_2022-12-31.md")
Q1_2023 = Path("docs/quality-updates/2023/2023-01-01_to_2023-03-31.md")
Q2_2023 = Path("docs/quality-updates/2023/2023-04-01_to_2023-06-30.md")
Q4_2023 = Path("docs/quality-updates/2023/2023-10-01_to_2023-12-31.md")
Q1_2024 = Path("docs/quality-updates/2024/2024-01-01_to_2024-03-31.md")
REPO = Path(__file__).resolve().parents[2]

PRESS_ITEM = (
    "- (23-12-26) [[보도참고] 사업보고서 등에 대한 조사·감리결과 조치]"
    "(https://fsc.go.kr/no010101/81325)"
)


def _press_quarter(*body: str) -> list[str]:
    return [
        "### 금융위원회",
        "",
        "#### 보도자료",
        "",
        *body,
        "",
        "#### 고시/공고/훈령",
    ]


def _sanction_quarter(*body: str) -> list[str]:
    return [
        "### 금융위원회",
        "",
        "#### 보도자료",
        "",
        "#### 제재 의결",
        "",
        *body,
        "",
        "#### 고시/공고/훈령",
    ]


def _boxes(discussion: str = "        - (의결) 원안 의결함") -> list[str]:
    return [
        PRESS_ITEM.replace("(23-12-26)", "(24-03-28)"),
        "",
        '    !!! info "안건 분석"',
        "",
        "        - (의결 59) 지적과 조치안",
        "",
        '    !!! note "위원 논의"',
        "",
        discussion,
    ]


def test_press_sanction_fails_when_cutoff_includes_the_quarter():
    errors = validate_sanction_section(_press_quarter(PRESS_ITEM), Q4_2023, (2023, 4))
    assert [error.code for error in errors] == ["SANCTION_IN_PRESS"]
    assert errors[0].line_no == 5


def test_press_sanction_passes_when_quarter_is_before_cutoff():
    assert validate_sanction_section(_press_quarter(PRESS_ITEM), Q4_2023, (2024, 1)) == []


def test_sanction_section_with_both_boxes_passes():
    errors = validate_sanction_section(_sanction_quarter(*_boxes()), Q1_2024, (2024, 1))
    assert errors == []


def test_missing_agenda_box_fails():
    lines = _sanction_quarter(
        PRESS_ITEM.replace("(23-12-26)", "(24-03-28)"),
        "",
        '    !!! note "위원 논의"',
        "",
        "        - 미공개",
    )
    errors = validate_sanction_section(lines, Q1_2024, (2024, 1))
    assert [error.code for error in errors] == ["SANCTION_BOX_MISSING"]


def test_unpublished_discussion_line_passes():
    errors = validate_sanction_section(
        _sanction_quarter(*_boxes("        - 미공개")),
        Q1_2024,
        (2024, 1),
    )
    assert errors == []


def test_unpublished_items_need_agenda_only():
    lines = _sanction_quarter(
        "- 분기중 미보도 항목",
        "",
        '    !!! info "안건 분석"',
        "",
        "        - (의결 49) 위탁감리",
    )
    assert validate_sanction_section(lines, Q1_2024, (2024, 1)) == []

    bare = _sanction_quarter("- 분기중 미보도 항목")
    errors = validate_sanction_section(bare, Q1_2024, (2024, 1))
    assert [error.code for error in errors] == ["SANCTION_BOX_MISSING"]


def test_internal_control_fine_stays_in_the_press_section():
    title = (
        "- (25-11-26) [내부회계관리제도 관련 법규 위반회사 등에 대한 조사·감리결과 조치]"
        "(https://www.fsc.go.kr/no020102/85754)"
    )
    assert validate_sanction_section(_press_quarter(title), Q1_2024, (2024, 1)) == []


def test_fss_press_with_the_same_title_passes():
    lines = [
        "### 금융감독원",
        "",
        "#### 보도자료",
        "",
        PRESS_ITEM,
        "",
        "### 금융위원회",
        "",
        "#### 보도자료",
    ]
    assert validate_sanction_section(lines, Q4_2023, (2023, 4)) == []


def test_appendix_copy_is_not_checked():
    lines = _press_quarter("해당사항 없음") + [
        "",
        "## Appendix A. Complete List of Retrieved Items (Unfiltered)",
        "",
        PRESS_ITEM,
    ]
    assert validate_sanction_section(lines, Q4_2023, (2023, 4)) == []


def test_repo_cutoff_is_2022_q3():
    assert load_sanction_section_cutoff(REPO / "data" / "qu-sanction-section-from.txt") == (2022, 3)


def test_cutoff_file_must_be_one_quarter_line(tmp_path: Path):
    missing = tmp_path / "missing.txt"
    with pytest.raises(ValueError):
        load_sanction_section_cutoff(missing)
    bad = tmp_path / "qu-sanction-section-from.txt"
    bad.write_text("2024-Q1\n2023-Q4\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_sanction_section_cutoff(bad)


def test_placement_uses_the_repo_cutoff():
    assert validate_sanction_section_placement(_press_quarter(PRESS_ITEM), Q3_2022)
    assert validate_sanction_section_placement(_press_quarter(PRESS_ITEM), Q2_2022) == []
