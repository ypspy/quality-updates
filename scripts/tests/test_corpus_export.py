# -*- coding: utf-8 -*-
"""Corpus export tests."""

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

SEOUL = ZoneInfo("Asia/Seoul")
NOV_20 = datetime(2026, 11, 20, 12, 0, tzinfo=SEOUL)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from corpus.parse import parse_corpus_items
from export_corpus import export_corpus

SAMPLE_MD = """---
title: Test Q
period_label: 2025-Q4
period:
  start: 2025-10-01
  end: 2025-12-31
---

### 금융감독원

#### 보도자료

- (25-12-24) [내부회계 유의](https://fss.or.kr/icfr)
<!-- skip -->

- (25-12-22) [결산 유의](https://fss.or.kr/closing)

    !!! note "주요 내용"

        - (시사점) 외부감사인 유의사항
        | 회사 | 위반 |
        |------|------|
        | A社 | test |

- (25-12-20) [제목만](https://fss.or.kr/nosum)
<!-- no_summary -->

## Appendix A

- (25-12-01) [Appendix](https://fss.or.kr/x)
"""


def test_parse_skips_and_notes():
    _, items = parse_corpus_items(SAMPLE_MD, "docs/quality-updates/2025/test.md")
    assert len(items) == 2
    titles = {i.title for i in items}
    assert "내부회계 유의" not in titles
    assert "Appendix" not in titles
    done = next(i for i in items if i.title == "결산 유의")
    assert done.summary_status == "done"
    assert done.notes[0]["bullets"][0].startswith("(시사점)")
    assert done.notes[0]["tables"]
    nosum = next(i for i in items if i.title == "제목만")
    assert nosum.summary_status == "no_summary"


MULTI_SOURCE_MD = """---
title: Test Q
period_label: 2025-Q3
period:
  start: 2025-07-01
  end: 2025-09-30
---

### 금융감독원

#### 보도자료

- (25-07-10) [복수 첨부](https://fss.or.kr/multi)

    <!-- source: hwp|downloads/multi.hwp -->
    <!-- source: pdf|downloads/multi.pdf -->

    !!! note "주요 내용"

        - (개요) 첨부 두 건을 읽고 요약함

- (25-07-11) [단일 첨부](https://fss.or.kr/single)

    <!-- source: pdf|downloads/single.pdf -->

    !!! note "주요 내용"

        - (개요) 첨부 한 건

- (25-07-12) [요약 대기](https://fss.or.kr/pending)

    <!-- source: pdf|downloads/a.pdf -->
    <!-- source: pdf|downloads/b.pdf -->
"""


def test_parse_reads_every_source_marker_before_note():
    _, items = parse_corpus_items(MULTI_SOURCE_MD, "docs/quality-updates/2025/multi.md")
    multi = next(i for i in items if i.title == "복수 첨부")
    assert multi.summary_status == "done"
    assert multi.notes[0]["bullets"][0].startswith("(개요)")
    assert multi.sources == [
        {"type": "hwp", "ref": "downloads/multi.hwp"},
        {"type": "pdf", "ref": "downloads/multi.pdf"},
    ]
    # Legacy `source` stays a single allowed object; first allowed marker is the PDF.
    assert multi.source == {"type": "pdf", "ref": "downloads/multi.pdf"}

    single = next(i for i in items if i.title == "단일 첨부")
    assert single.summary_status == "done"
    assert single.source == {"type": "pdf", "ref": "downloads/single.pdf"}
    assert single.sources == [{"type": "pdf", "ref": "downloads/single.pdf"}]

    pending = next(i for i in items if i.title == "요약 대기")
    assert pending.summary_status == "undecided"
    assert pending.notes == []
    assert pending.sources == [
        {"type": "pdf", "ref": "downloads/a.pdf"},
        {"type": "pdf", "ref": "downloads/b.pdf"},
    ]
    assert pending.source == {"type": "pdf", "ref": "downloads/a.pdf"}
    dumped = multi.to_dict()
    assert dumped["source"] == multi.source
    assert dumped["sources"] == multi.sources


AGENDA_MULTI_SOURCE_MD = """---
title: Test Q
period_label: 2012-Q1
period:
  start: 2012-01-01
  end: 2012-03-31
---

### 금융위원회

- (12-01-06) [조사 조치](https://fsc.go.kr/agenda)

    <!-- 의안: 증권선물위원회 증선위-1차 의결 제1호 -->
    <!-- source: web|https://www.fsc.go.kr/no010101/70196 -->
    <!-- source: local|downloads/sanctions/minutes.pdf -->

    !!! note "주요 내용"

        - (의결) 원안 의결함
"""


def test_parse_agenda_comment_then_multiple_sources():
    _, items = parse_corpus_items(
        AGENDA_MULTI_SOURCE_MD, "docs/quality-updates/2012/agenda.md"
    )
    item = items[0]
    assert item.summary_status == "done"
    assert item.notes[0]["bullets"] == ["(의결) 원안 의결함"]
    assert item.sources == [
        {"type": "web", "ref": "https://www.fsc.go.kr/no010101/70196"},
        {"type": "local", "ref": "downloads/sanctions/minutes.pdf"},
    ]
    assert item.source == {"type": "web", "ref": "https://www.fsc.go.kr/no010101/70196"}


FOLLOWING_NOTES_MD = """---
title: Test Q
period_label: 2025-Q4
period:
  start: 2025-10-01
  end: 2025-12-31
---

### 금융위원회

#### 제재 의결

- (25-10-01) [조사·감리결과 조치](https://fsc.go.kr/sanction)

    <!-- source: pdf|downloads/sanctions/minutes.pdf -->

    !!! note "조사·감리결과 최종 과징금 부과"

        | 회사명 | 과징금 |
        |------|------|
        | A社 | 10백만원 |

    !!! info "안건 분석"

        - (출처) 의결서 제1호
        - (의결 1) 원안 의결함

    !!! note "위원 논의"

        - (출처) 의사록 제1호
        - (의결) 질의 없이 원안 의결함

- (25-10-02) [다음 항목](https://fsc.go.kr/next)

    !!! note "주요 내용"

        - (개요) 다음 항목의 첫 노트만 이 항목에 속함
"""


def test_parse_keeps_following_notes_in_document_order():
    _, items = parse_corpus_items(
        FOLLOWING_NOTES_MD, "docs/quality-updates/2025/following.md"
    )
    item = next(i for i in items if i.title == "조사·감리결과 조치")
    assert item.summary_status == "done"
    assert [n["title"] for n in item.notes] == [
        "조사·감리결과 최종 과징금 부과",
        "안건 분석",
        "위원 논의",
    ]
    first = item.notes[0]
    assert first["admonition"] == "!!!"
    assert first["bullets"] == []
    assert first["tables"]
    assert item.notes[1]["admonition"] == "!!!"
    assert item.notes[1]["bullets"][0].startswith("(출처)")
    assert item.notes[2]["bullets"][1].startswith("(의결)")
    nxt = next(i for i in items if i.title == "다음 항목")
    assert len(nxt.notes) == 1
    assert nxt.notes[0]["title"] == "주요 내용"
    dumped = item.to_dict()
    assert dumped["notes"][0]["title"] == first["title"]
    assert dumped["notes"][0]["bullets"] == first["bullets"]
    assert dumped["notes"][0]["tables"] == first["tables"]


PARAGRAPH_NOTE_MD = """---
title: Test Q
period_label: 2023-Q1
period:
  start: 2023-01-01
  end: 2023-03-31
---

### 금융감독원

#### 보도자료

- (23-03-12) [심사 감리 결과](https://fss.or.kr/paragraph)

    <!-- source: pdf|downloads/review.pdf -->

    !!! note "주요 내용"

        금융감독원은 상장회사 147사 실적을 공개함. 지적률 56.5%.

        ??? info "참고 심사·감리 지적사례(요지)"

            (검색경로) 금융감독원 심사·감리 지적사례

            1. 사모펀드 이용 자금 횡령
"""


def test_parse_captures_paragraph_only_note_text():
    _, items = parse_corpus_items(
        PARAGRAPH_NOTE_MD, "docs/quality-updates/2023/paragraph.md"
    )
    item = items[0]
    assert item.summary_status == "done"
    assert len(item.notes) == 1
    note = item.notes[0]
    assert note["title"] == "주요 내용"
    assert note["bullets"] == []
    assert not note.get("tables")
    paragraphs = note.get("paragraphs") or []
    assert paragraphs
    assert any("상장회사 147사" in p for p in paragraphs)
    assert any("사모펀드 이용 자금 횡령" in p for p in paragraphs)
    dumped = item.to_dict()
    assert dumped["notes"][0]["bullets"] == []
    assert dumped["notes"][0]["paragraphs"] == paragraphs


def test_export_dry_run(tmp_path):
    root = Path(__file__).resolve().parent.parent.parent
    stats = export_corpus(dry_run=True)
    assert stats["item_count"] >= 100
    assert stats["done"] >= 1


def test_export_rejects_nonstandard_quarter_markdown(tmp_path):
    qu = tmp_path / "docs" / "quality-updates"
    year = qu / "2026"
    year.mkdir(parents=True)
    (qu / "index.md").write_text("# 개요\n", encoding="utf-8")
    (year / "2026Q4.md").write_text("# 4분기\n", encoding="utf-8")
    nested = year / "q4"
    nested.mkdir()
    (nested / "2026-10-01_to_2026-12-31.md").write_text("# nested\n", encoding="utf-8")
    (qu / "2026-10-01_to_2026-12-31.md").write_text("# bare\n", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        export_corpus(dry_run=True, root=tmp_path)
    message = str(exc.value)
    assert "2026/2026Q4.md" in message
    assert "2026/q4/2026-10-01_to_2026-12-31.md" in message
    assert "docs/quality-updates/2026-10-01_to_2026-12-31.md" in message
    assert "index.md" not in message


def _sentinel_corpus(out: Path) -> tuple[bytes, bytes]:
    out.mkdir()
    jsonl = out / "corpus.jsonl"
    manifest = out / "manifest.json"
    jsonl.write_bytes(b"KEEP-JSONL\n")
    manifest.write_bytes(b"KEEP-MANIFEST\n")
    return jsonl.read_bytes(), manifest.read_bytes()


@pytest.mark.parametrize("dry_run", [False, True])
def test_export_refuses_early_standard_file_without_rewriting_corpus(tmp_path, dry_run):
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    (quarter / "2026-07-01_to_2026-09-30.md").write_text(
        "---\nperiod:\n  start: 2026-10-01\n  end: 2026-12-31\n---\n",
        encoding="utf-8",
    )
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match="2026-07-01_to_2026-09-30"):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
def test_export_refuses_reversed_period_without_rewriting_corpus(tmp_path, dry_run):
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    (quarter / "2026-03-31_to_2026-01-01.md").write_text(
        "---\nperiod:\n  start: 2026-03-31\n  end: 2026-01-01\n---\n",
        encoding="utf-8",
    )
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match="2026-03-31_to_2026-01-01"):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


def _early_quarter_repo(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    (quarter / "2026-10-01_to_2026-12-31.md").write_text(
        "---\nperiod:\n  start: 2026-10-01\n  end: 2026-12-31\n---\n",
        encoding="utf-8",
    )
    return root, quarter


def test_export_allows_exact_allow_list_path(tmp_path):
    root, _quarter = _early_quarter_repo(tmp_path)
    data = root / "data"
    data.mkdir()
    (data / "qu-early-allow.txt").write_text(
        "# 윤석님 본인의 명시 승인\n"
        "docs/quality-updates/2026/2026-10-01_to_2026-12-31.md\n",
        encoding="utf-8",
    )
    stats = export_corpus(dry_run=True, strict=False, root=root, now=NOV_20)
    assert stats["item_count"] == 0


def test_export_refuses_early_file_when_allow_list_is_absent(tmp_path):
    root, _quarter = _early_quarter_repo(tmp_path)
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)
    with pytest.raises(SystemExit, match="2026-10-01_to_2026-12-31"):
        export_corpus(dry_run=False, strict=False, output_dir=out, root=root, now=NOV_20)
    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


def test_export_refuses_allow_list_path_variants(tmp_path):
    root, _quarter = _early_quarter_repo(tmp_path)
    data = root / "data"
    data.mkdir()
    (data / "qu-early-allow.txt").write_text(
        "docs/quality-updates/2026/q4/2026-10-01_to_2026-12-31.md\n"
        "docs/quality-updates/2026/2026-10-01_to_2026-12-31.md.bak\n"
        "docs/quality-updates/2026/2026-10-01–to–2026-12-31.md\n",
        encoding="utf-8",
    )
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)
    with pytest.raises(SystemExit, match="2026-10-01_to_2026-12-31"):
        export_corpus(dry_run=False, strict=False, output_dir=out, root=root, now=NOV_20)
    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(
    "body",
    [
        pytest.param("---\nperiod: '2026-10-01 to 2026-12-31'\n---\n", id="string-period"),
        pytest.param(
            "---\nperiod:\n  start: 2026-07-01\n  end: 2026-02-31\n---\n",
            id="invalid-date-token",
        ),
        pytest.param(
            "---\nperiod:\n  from: 2026-10-01\n  to: 2026-12-31\n---\n",
            id="from-to-keys",
        ),
        pytest.param(
            "---\nperiod.start: 2026-10-01\nperiod.end: 2026-12-31\n---\n",
            id="toplevel-period-keys",
        ),
        pytest.param(
            "\ufeff---\nperiod:\n  start: 2026-10-01\n  end: 2026-12-31\n---\n",
            id="bom-early-period",
        ),
    ],
)
def test_export_refuses_bad_period_before_writing_jsonl(tmp_path, dry_run, body):
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    (quarter / "2026-07-01_to_2026-09-30.md").write_text(body, encoding="utf-8")
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match="2026-07-01_to_2026-09-30"):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
def test_export_allow_list_does_not_hide_invalid_period(tmp_path, dry_run):
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    name = "2026-10-01_to_2026-12-31.md"
    (quarter / name).write_text("---\nperiod: 'not-a-mapping'\n---\n", encoding="utf-8")
    data = root / "data"
    data.mkdir()
    (data / "qu-early-allow.txt").write_text(
        "# 윤석님 본인의 명시 승인\n"
        f"docs/quality-updates/2026/{name}\n",
        encoding="utf-8",
    )
    out = tmp_path / "corpus"
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match=name):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


def _ready_named_quarter(tmp_path: Path, body: str, *, allow: bool) -> tuple[Path, Path, str]:
    root = tmp_path / "repo"
    quarter = root / "docs" / "quality-updates" / "2026"
    quarter.mkdir(parents=True)
    name = "2026-07-01_to_2026-09-30.md"
    (quarter / name).write_text(body, encoding="utf-8")
    if allow:
        data = root / "data"
        data.mkdir()
        (data / "qu-early-allow.txt").write_text(
            "# 윤석님 본인의 명시 승인\n"
            f"docs/quality-updates/2026/{name}\n",
            encoding="utf-8",
        )
    return root, tmp_path / "corpus", name


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(
    "body",
    [
        pytest.param(
            "---\nPeriod: {start: 2026-10-01, end: 2026-12-31}\n---\n",
            id="capital-period",
        ),
        pytest.param(
            "---\nperiod_start: 2026-10-01\nperiod_end: 2026-12-31\n---\n",
            id="period-start-end-keys",
        ),
        pytest.param(
            "---\nperiod: {start: 2026-07-01, to: 2026-12-31}\n---\n",
            id="start-and-to",
        ),
        pytest.param(
            "---\nperiod:\n  start: 2026-07-01\n---\n",
            id="start-without-end",
        ),
    ],
)
def test_export_refuses_misspelled_period_shapes(tmp_path, dry_run, body):
    root, out, name = _ready_named_quarter(tmp_path, body, allow=True)
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match=name):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
def test_export_refuses_blank_line_bom_early_period(tmp_path, dry_run):
    root, out, name = _ready_named_quarter(
        tmp_path,
        "\n\ufeff---\nperiod:\n  start: 2026-10-01\n  end: 2026-12-31\n---\n",
        allow=False,
    )
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match=name):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
def test_export_refuses_period_closed_with_dots(tmp_path, dry_run):
    root, out, name = _ready_named_quarter(
        tmp_path,
        "---\nperiod:\n  start: 2026-10-01\n  end: 2026-12-31\n...\n",
        allow=False,
    )
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match=name):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(
    "key",
    ["peri\u043ed", "per\u200biod", "peri\u03bfd"],
)
def test_export_refuses_confusable_period_key(tmp_path, dry_run, key):
    root, out, name = _ready_named_quarter(
        tmp_path,
        f"---\n{key}:\n  start: 2026-10-01\n  end: 2026-12-31\n---\n",
        allow=True,
    )
    before_jsonl, before_manifest = _sentinel_corpus(out)

    with pytest.raises(SystemExit, match=name):
        export_corpus(dry_run=dry_run, strict=False, output_dir=out, root=root, now=NOV_20)

    assert (out / "corpus.jsonl").read_bytes() == before_jsonl
    assert (out / "manifest.json").read_bytes() == before_manifest


def test_export_accepts_ready_period_and_front_matterless_quarters(tmp_path):
    root = tmp_path / "repo"
    q3 = root / "docs" / "quality-updates" / "2026"
    q3.mkdir(parents=True)
    (q3 / "2026-07-01_to_2026-09-30.md").write_text(
        "---\nperiod_label: 2026-Q3\nperiod:\n  start: 2026-07-01\n  end: 2026-09-30\n---\n",
        encoding="utf-8",
    )
    older = root / "docs" / "quality-updates" / "2024"
    older.mkdir()
    for name in (
        "2024-01-01_to_2024-03-31.md",
        "2024-04-01_to_2024-06-30.md",
        "2024-07-01_to_2024-09-30.md",
    ):
        (older / name).write_text("### 금융감독원\n", encoding="utf-8")
    stats = export_corpus(dry_run=True, strict=False, root=root, now=NOV_20)
    assert stats["item_count"] == 0


def test_export_writes_jsonl(tmp_path):
    out = tmp_path / "corpus"
    stats = export_corpus(dry_run=False, output_dir=out)
    assert (out / "corpus.jsonl").exists()
    assert (out / "manifest.json").exists()
    lines = (out / "corpus.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == stats["item_count"]
    first = json.loads(lines[0])
    assert first["schema_version"] == "1.0.0"
    assert "id" in first
    skip_ids = [json.loads(l) for l in lines if "skip" in l]
    assert not skip_ids
