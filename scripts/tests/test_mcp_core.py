# -*- coding: utf-8 -*-
"""MCP core search/get tests (no transport)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from export_corpus import export_corpus
from mcp_server.core import (
    CorpusStore,
    get_regulatory_update,
    list_quarterly_periods,
    load_corpus,
    search_regulatory_updates,
)


def test_mcp_core_search(tmp_path):
    out = tmp_path / "corpus"
    export_corpus(dry_run=False, output_dir=out)
    store = load_corpus(out)

    periods = list_quarterly_periods(store)
    assert periods["item_count"] >= 10
    assert periods["periods"]

    hits = search_regulatory_updates(store, query="내부회계", limit=5)
    assert hits
    assert all("id" in h and "url" in h for h in hits)

    item = get_regulatory_update(store, id=hits[0]["id"])
    assert item is not None
    assert item["url"] == hits[0]["url"]

    by_url = get_regulatory_update(store, url=item["url"])
    assert by_url["id"] == item["id"]

    done_only = search_regulatory_updates(store, has_summary=True, limit=3)
    assert all(h["summary_status"] == "done" for h in done_only)


def _store_with(item: dict) -> CorpusStore:
    return CorpusStore(
        manifest={"schema_version": "1.0.0", "item_count": 1, "periods": ["2025-Q4"]},
        items=[item],
        by_id={item["id"]: item},
        by_url={item["url"]: item},
    )


def test_mcp_search_reads_following_note_bullets_and_keeps_first_note_fields():
    item = {
        "id": "2025-Q4|금융위원회|25-10-01|abcd1234",
        "schema_version": "1.0.0",
        "period_label": "2025-Q4",
        "agency": "금융위원회",
        "date": "25-10-01",
        "title": "조사·감리결과 조치",
        "url": "https://fsc.go.kr/sanction",
        "summary_status": "done",
        "notes": [
            {
                "admonition": "!!!",
                "title": "조사·감리결과 최종 과징금 부과",
                "bullets": ["감사인지정 등 그 밖의 조치"],
                "tables": [["| 회사명 | 과징금 |"]],
            },
            {
                "admonition": "!!!",
                "title": "안건 분석",
                "bullets": ["(의결 1) 원안 의결함"],
            },
            {
                "admonition": "!!!",
                "title": "위원 논의",
                "bullets": ["(질의) 위원이 감경 사유를 물음"],
            },
        ],
    }
    store = _store_with(item)
    hits = search_regulatory_updates(store, query="감경 사유", limit=5)
    assert hits and hits[0]["id"] == item["id"]
    fetched = get_regulatory_update(store, id=item["id"])
    assert fetched is not None
    first = fetched["notes"][0]
    assert first["title"] == "조사·감리결과 최종 과징금 부과"
    assert first["bullets"] == ["감사인지정 등 그 밖의 조치"]
    assert first["tables"] == [["| 회사명 | 과징금 |"]]
    assert [n["title"] for n in fetched["notes"]] == [
        "조사·감리결과 최종 과징금 부과",
        "안건 분석",
        "위원 논의",
    ]


def test_mcp_search_reads_paragraph_only_notes():
    item = {
        "id": "2023-Q1|금융감독원|23-03-12|abcd1234",
        "schema_version": "1.0.0",
        "period_label": "2023-Q1",
        "agency": "금융감독원",
        "date": "23-03-12",
        "title": "심사 감리 결과",
        "url": "https://fss.or.kr/paragraph",
        "summary_status": "done",
        "notes": [
            {
                "admonition": "!!!",
                "title": "주요 내용",
                "bullets": [],
                "paragraphs": ["금융감독원은 상장회사 147사 실적을 공개함."],
            }
        ],
    }
    store = _store_with(item)
    hits = search_regulatory_updates(store, query="상장회사 147사", limit=5)
    assert hits and hits[0]["id"] == item["id"]
    fetched = get_regulatory_update(store, url=item["url"])
    assert fetched is not None
    note = fetched["notes"][0]
    assert note["title"] == "주요 내용"
    assert note["bullets"] == []
    assert note["paragraphs"] == ["금융감독원은 상장회사 147사 실적을 공개함."]
