"""의사록을 글 게시일이 아니라 실제 회의(PDF 첫 쪽 회의일)로 분류하는지.

픽스처는 2026-11 금융위·증선위 백필에서 잘못 분류된 실제 사례다. PDF 원본 대신
첫 쪽 텍스트 앞 8줄과 원본 sha256만 담는다(fixtures/sanctions_misfiled/cases.json).
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import attach_sanction_minutes as asm  # noqa: E402

CASES = json.loads(
    (Path(__file__).parent / "fixtures" / "sanctions_misfiled" / "cases.json").read_text(encoding="utf-8")
)["cases"]
BY_ID = {case["id"]: case for case in CASES}
BOARD_PATH = {"금융위": "no020101", "증선위": "no020102"}


def _text(case: dict, name: str) -> str:
    return "\n".join(case["pdfs"][name]["first_page_lines"])


def _post_key(case: dict):
    return asm.decision_key(case["title"], case["posted"])


@pytest.mark.parametrize(
    ("case_id", "name"),
    [(case["id"], name) for case in CASES for name in case["expected"]],
)
def test_every_real_misfiled_minutes_resolves_to_its_meeting(case_id, name):
    case = BY_ID[case_id]
    bundle = asm.is_multi_year_bundle(_post_key(case), case["attachments"])
    key, source, evidence = asm.resolve_minutes_key(_post_key(case), name, _text(case, name), bundle=bundle)
    assert source == "pdf-text"
    assert asm.sanction_folder(key) == case["expected"][name]
    assert evidence[:4] == case["expected"][name][:4]
    if case["current_folder"]:
        assert asm.sanction_folder(_post_key(case)) == case["current_folder"]


def test_bundle_detection_on_real_posts():
    for case_id in ("bundle-2008-5", "cached-27593", "cached-27599"):
        case = BY_ID[case_id]
        assert asm.is_multi_year_bundle(_post_key(case), case["attachments"]), case_id
    for case_id in ("late-december-2016-24", "temporary-2016-1", "written-2009-1", "sfc-2017-1-is-temporary"):
        case = BY_ID[case_id]
        assert not asm.is_multi_year_bundle(_post_key(case), case["attachments"]), case_id


def test_undated_bundle_is_never_filed_under_the_post_date():
    case = BY_ID["bundle-2008-5"]
    key, source, evidence = asm.resolve_minutes_key(
        _post_key(case), "제5차 금융위원회 의사록.pdf", "", bundle=True
    )
    assert key is None
    assert source == "review"
    assert evidence == "undated-multi-year-bundle"


def test_undated_single_post_falls_back_to_the_post_and_says_so():
    case = BY_ID["late-december-2016-24"]
    key, source, evidence = asm.resolve_minutes_key(
        _post_key(case), "제24차 금융위원회 의사록.pdf", "", bundle=False, posted=date(2016, 6, 13)
    )
    assert key == (2016, "금융위", "정기", 24)
    assert (source, evidence) == ("post", "undated-post-fallback")
    # 게시일을 모르면(목록에 날짜 없음) 글 키로 두되 같은 표시를 남긴다.
    key, source, evidence = asm.resolve_minutes_key(_post_key(case), "제24차 금융위원회 의사록.pdf", "", bundle=False)
    assert (key, source, evidence) == ((2016, "금융위", "정기", 24), "post", "undated-post-fallback")


@pytest.mark.parametrize("case_id", ["late-december-2016-24", "late-december-2017-23", "temporary-2016-1"])
def test_undated_early_year_single_post_goes_to_review(case_id):
    # M1: 연초(90일 안) 글은 지난해 12월 회의일 수 있다. 회의일을 못 읽으면 글 연도로 두지 않는다.
    case = BY_ID[case_id]
    posted = date.fromisoformat(case["posted"])
    key, source, evidence = asm.resolve_minutes_key(
        _post_key(case), case["attachments"][0], "", bundle=False, posted=posted
    )
    assert (key, source, evidence) == (None, "review", "undated-early-year-post")


def test_early_year_window_edges():
    post = (2016, "금융위", "정기", 24)
    name = "제24차 금융위원회 의사록.pdf"
    assert asm.resolve_minutes_key(post, name, "", bundle=False, posted=date(2016, 3, 30))[0] is None
    assert asm.resolve_minutes_key(post, name, "", bundle=False, posted=date(2016, 3, 31))[0] == post
    # 회의일을 읽었으면 연초 글이어도 회의일이 정한다.
    text = _text(BY_ID["late-december-2016-24"], name)
    key, source, _ = asm.resolve_minutes_key(post, name, text, bundle=False, posted=date(2016, 1, 13))
    assert source == "pdf-text"
    assert asm.sanction_folder(key) == BY_ID["late-december-2016-24"]["expected"][name]


def test_filename_year_is_the_second_fallback():
    post = (2008, "금융위", "정기", 5)
    key, source, _ = asm.resolve_minutes_key(post, "2015-제5차 금융위 의사록(홈).pdf", "", bundle=True)
    assert (key, source) == ((2015, "금융위", "정기", 5), "filename")
    assert asm.minutes_key_from_filename("2010-제1차 임시 금융위 의사록(홈).hwp", (2008, "금융위", "임시", 1)) == (
        2010,
        "금융위",
        "임시",
        1,
    )
    assert asm.minutes_key_from_filename("제1차 임시금융위 의사록(홈).hwp", (2008, "금융위", "임시", 1)) is None


def test_text_date_beats_the_filename_year():
    text = _text(BY_ID["bundle-2008-5"], "제5차 금융위원회 의사록.pdf")
    key, source, _ = asm.resolve_minutes_key((2008, "금융위", "정기", 5), "2015-제5차 의사록.pdf", text, bundle=True)
    assert (key, source) == ((2016, "금융위", "정기", 5), "pdf-text")


def test_parenthetical_line_under_the_title_is_skipped():
    text = "제11차증권선물위원회의사록\n(의결안건 제148호 안건 관련 추가분)\n2018. 6. 7.\n증 권 선 물 위 원 회\n"
    assert asm.meeting_date_from_minutes_text(text) == "2018-06-07"
    identity = asm.minutes_identity_from_text(text)
    assert (identity["committee"], identity["kind"], identity["number"]) == ("증선위", "정기", 11)
    glued = "- 1 -\n제2차증권선물위원회임시회의의사록\n(의결안건제281호(2020년)~제283호(2020년)관련)\n2021. 2. 8.\n"
    identity = asm.minutes_identity_from_text(glued)
    assert (identity["date"], identity["kind"], identity["number"]) == ("2021-02-08", "임시", 2)


def test_missing_pdf_reader_stops_a_real_run(tmp_path, monkeypatch):
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda name, *a: None if name == "pypdf" else real(name, *a))
    with pytest.raises(RuntimeError):
        asm.run_backfill(
            lambda url: "<ul></ul>",
            lambda url, dest: None,
            tmp_path / "downloads",
            since=date(2008, 1, 1),
            until=date(2017, 12, 31),
        )


# --- 백필 통합: 목록·글·첨부를 픽스처로 흉내 낸다. 실제 요청은 하지 않는다. ---


def _payload(case: dict, name: str) -> bytes:
    # 같은 원본 PDF에서 온 파일은 같은 바이트가 되도록 원본 sha256을 쓴다.
    return b"%PDF-1.4 fixture " + case["pdfs"][name]["source_sha256"].encode()


class Site:
    def __init__(self, cases: list[dict], *, dated: bool = True, zips: dict[str, bytes] | None = None):
        self.cases = cases
        self.dated = dated
        self.zips = zips or {}
        self.urls: dict[str, tuple[dict, str]] = {}
        self.downloaded: list[str] = []
        self.texts: dict[bytes, str] = {}
        for case in cases:
            for name in case["pdfs"]:
                self.texts[_payload(case, name)] = _text(case, name) if dated else ""

    def fetch(self, url: str) -> str:
        for board, path in BOARD_PATH.items():
            if f"/{path}?" in url:
                if "curPage=1&" not in url and not url.endswith("curPage=1"):
                    return "<ul></ul>"
                rows = [
                    f'<li><div class="inner"><div class="subject"><a href="/{path}/{case["post_id"]}">'
                    f'{case["title"]}</a></div><div class="day">{case["posted"]}</div></div></li>'
                    for case in self.cases
                    if case["board"] == board
                ]
                return "<ul>" + "".join(rows) + "</ul>"
        for case in self.cases:
            if url.endswith(f"/{BOARD_PATH[case['board']]}/{case['post_id']}"):
                links = []
                for number, name in enumerate(case["attachments"], start=1):
                    href = f"/comm/getFile?srvcId=BBSTY1&upperNo={case['post_id']}&fileTy=ATTACH&fileNo={number}"
                    self.urls[asm.absolute_fsc_url(href)] = (case, name)
                    links.append(f'<a href="{href}">{name}</a>')
                return "\n".join(links)
        raise AssertionError(url)

    def download(self, url: str, dest: Path) -> None:
        self.downloaded.append(url)
        case, name = self.urls[url]
        if name in self.zips:
            dest.write_bytes(self.zips[name])
            return
        if name.lower().endswith(".pdf"):
            dest.write_bytes(_payload(case, name))
            return
        dest.write_bytes(f"ATTACH:{case['post_id']}:{name}".encode("utf-8"))

    def read_text(self, path: Path) -> str:
        return self.texts.get(path.read_bytes(), "")


def _run(site: Site, downloads: Path, **extra) -> dict:
    return asm.run_backfill(
        site.fetch,
        site.download,
        downloads,
        since=date(2008, 1, 1),
        until=date(2017, 12, 31),
        read_text=site.read_text,
        **extra,
    )


def _tree(downloads: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(downloads / "sanctions")): path.read_bytes()
        for path in sorted((downloads / "sanctions").rglob("*"))
        if path.is_file() and path.suffix == ".pdf"
    }


def _jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_backfill_files_every_real_case_under_its_real_meeting(tmp_path):
    downloads = tmp_path / "downloads"
    site = Site(CASES)
    # 이미 있는 올바른 폴더: 2017 증선위 임시 1차는 같은 파일을 갖고 있다.
    sfc = BY_ID["sfc-2017-1-is-temporary"]
    existing = downloads / "sanctions" / "2017-증선위-임시-1차" / "minutes.pdf"
    existing.parent.mkdir(parents=True)
    existing.write_bytes(_payload(sfc, sfc["attachments"][0]))

    summary = _run(site, downloads)
    tree = _tree(downloads)
    expected_folders = {folder for case in CASES for folder in case["expected"].values()}
    assert {path.split("/")[0] for path in tree} == expected_folders
    for case in CASES:
        if case["current_folder"]:
            assert not (downloads / "sanctions" / case["current_folder"]).exists(), case["id"]
    # 같은 회의의 같은 파일(28072와 27593의 _홈.pdf, 28986과 기존 임시 1차)은 한 벌만 둔다.
    assert any(line.startswith("duplicate 제1차 임시 금융위 의사록_홈.pdf") for line in summary["report"])
    assert any(line.startswith("duplicate 2017년 제1차 증권선물위원회 의사록.pdf") for line in summary["report"])
    assert not list((downloads / "sanctions").rglob("_staging/*"))

    pending_path = downloads / "sanctions" / "_pending-conversion.jsonl"
    assert not pending_path.exists() or pending_path.read_text(encoding="utf-8").strip() == ""
    # 연도가 붙은 HWP는 해당 회의 폴더에 받는다.
    assert (downloads / "sanctions" / "2009-금융위-5차" / "minutes.hwp").is_file()
    assert (downloads / "sanctions" / "2010-금융위-임시-1차" / "minutes.hwp").is_file()
    assert (downloads / "sanctions" / "2015-금융위-2차" / "minutes.hwp").is_file()
    # 연도 없는 묶음 HWP는 회의를 모르므로 검토로 보낸다.
    review_rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    review_names = [row["filename"] for row in review_rows]
    assert any("제1차 임시금융위 의사록" in name for name in review_names)
    assert all(row["reason"] == "undated-multi-year-bundle" for row in review_rows)
    assert summary["reviews"] == len(review_rows) == 6
    assert any("hwp" in site.urls[url][1].lower() for url in site.downloaded)

    state = json.loads((downloads / "sanctions" / "_backfill-state.json").read_text(encoding="utf-8"))
    assert {row["post_id"] for row in state["posts"]} == {case["post_id"] for case in CASES}

    again = _run(site, downloads)
    assert _tree(downloads) == tree
    assert again["reviews"] == 6


def test_undated_bundle_goes_to_the_review_queue(tmp_path):
    downloads = tmp_path / "downloads"
    case = BY_ID["bundle-2008-5"]
    site = Site([case], dated=False)
    summary = _run(site, downloads)
    assert summary["reviews"] == 1
    assert not (downloads / "sanctions" / "2008-금융위-5차").exists()
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert len(rows) == 1
    assert rows[0]["reason"] == "undated-multi-year-bundle"
    assert rows[0]["post_id"] == "27605"
    kept = downloads / "sanctions" / rows[0]["path"]
    assert kept.read_bytes() == _payload(case, "제5차 금융위원회 의사록.pdf")
    assert kept.parent.name == "27605"
    state = json.loads((downloads / "sanctions" / "_backfill-state.json").read_text(encoding="utf-8"))
    assert [row["post_id"] for row in state["posts"]] == ["27605"]


def test_undated_early_year_single_post_is_not_filed_under_the_post_year(tmp_path):
    # M1: 28073처럼 1월에 올라온 지난해 12월 회의. 회의일을 못 읽으면 2016 폴더에 두지 않는다.
    downloads = tmp_path / "downloads"
    case = BY_ID["late-december-2016-24"]
    site = Site([case], dated=False)
    summary = _run(site, downloads)
    assert summary["reviews"] == 1
    assert not (downloads / "sanctions" / "2016-금융위-24차").exists()
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert [(row["reason"], row["candidate_folder"], row["post_id"]) for row in rows] == [
        ("undated-early-year-post", "2016-금융위-24차", case["post_id"])
    ]
    assert (downloads / "sanctions" / rows[0]["path"]).read_bytes() == _payload(case, case["attachments"][0])
    assert not list((downloads / "sanctions").rglob("_staging/*"))


def test_undated_mid_year_single_post_falls_back_and_is_logged(tmp_path):
    downloads = tmp_path / "downloads"
    case = dict(BY_ID["late-december-2016-24"])
    case["posted"] = "2016-06-13"
    site = Site([case], dated=False)
    summary = _run(site, downloads)
    assert summary["reviews"] == 0
    assert (downloads / "sanctions" / "2016-금융위-24차" / "minutes.pdf").is_file()
    assert (
        f"undated-post-fallback 금융위 {case['post_id']} 제24차 금융위원회 의사록.pdf -> 2016-금융위-24차/minutes.pdf"
        in summary["report"]
    )
    assert not (downloads / "sanctions" / "_review-queue.jsonl").exists()


def test_different_file_already_in_the_real_folder_goes_to_review(tmp_path):
    downloads = tmp_path / "downloads"
    case = BY_ID["bundle-2008-5"]
    target = downloads / "sanctions" / "2016-금융위-5차" / "minutes.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"%PDF-1.4 other scan")
    site = Site([case])
    summary = _run(site, downloads)
    assert target.read_bytes() == b"%PDF-1.4 other scan"
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert [(row["reason"], row["candidate_folder"]) for row in rows] == [("collision", "2016-금융위-5차")]
    assert rows[0]["evidence"] == "pdf-text:2016-03-15"
    assert summary["reviews"] == 1
    assert not (downloads / "sanctions" / "2008-금융위-5차").exists()


def test_existing_correct_minutes_are_not_downloaded_again(tmp_path):
    downloads = tmp_path / "downloads"
    case = BY_ID["written-2009-1"]
    site = Site([case])
    _run(site, downloads)
    first = list(site.downloaded)
    assert first
    # 묶음이 아닌 글이고 파일명에 연도가 없으면 잠정 폴더는 글 키다. 그 폴더에 다른 회의 파일이 있으면 다시 받는다.
    wrong = downloads / "sanctions" / "2009-금융위-서면-1차" / "minutes.pdf"
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(_payload(case, case["attachments"][0]))
    site.downloaded.clear()
    _run(site, downloads)
    assert site.downloaded == first
    # 맞는 회의 파일이 잠정 폴더에 있으면 받지 않는다.
    good = BY_ID["temporary-2016-1"]
    folder = downloads / "sanctions" / "2016-금융위-임시-1차"
    folder.mkdir(parents=True)
    (folder / "minutes.pdf").write_bytes(b"%PDF-1.4 undated scan")
    site = Site([good])
    _run(site, downloads)
    assert site.downloaded == []


def test_several_undated_names_in_one_post_are_split_one_by_one(tmp_path):
    # 27599: 연도 없는 의사록 PDF 두 개. 하나는 회의일을 읽고, 하나는 못 읽는 경우.
    downloads = tmp_path / "downloads"
    case = BY_ID["cached-27599"]
    site = Site([case])
    unreadable = _payload(case, "제2차 금융위원회 의사록(홈).pdf")
    site.texts[unreadable] = ""
    summary = _run(site, downloads)
    assert (downloads / "sanctions" / "2016-금융위-2차" / "minutes.pdf").is_file()
    assert not (downloads / "sanctions" / "2017-금융위-2차").exists()
    assert not (downloads / "sanctions" / "2008-금융위-2차").exists()
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert {(row["filename"], row["reason"]) for row in rows} == {
        ("제2차 금융위원회 의사록(홈).pdf", "undated-multi-year-bundle"),
        ("제2차 금융위 의사록(홈).hwp", "undated-multi-year-bundle"),
        ("제2차 금융위원회 의사록_홈.hwp", "undated-multi-year-bundle"),
        ("제2차 금융위원회 의사록(홈).hwp", "undated-multi-year-bundle"),
    }
    assert summary["reviews"] == 4


def test_non_minutes_attachments_keep_the_year_mismatch_filter(tmp_path):
    # 계획 §3.3: 의사록이 아닌 첨부와 ZIP 안 파일은 회의 연도와 다르면 저장하지 않는다.
    downloads = tmp_path / "downloads"
    case = dict(BY_ID["late-december-2016-24"])
    case["attachments"] = case["attachments"] + ["의결367 2027년도 금융기관 선정안(공개용).pdf"]
    site = Site([case])
    summary = _run(site, downloads)
    assert any(line == "year-mismatch 의결367 2027년도 금융기관 선정안(공개용).pdf" for line in summary["report"])
    assert not list((downloads / "sanctions").rglob("*선정안*"))
    import io
    import zipfile

    from attach_sanction_minutes import _extract_kept

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("2016-제24차 의사록.hwp", b"x")
        archive.writestr("(공개용) 의결 1. 회계법인 감리결과.pdf", b"keep")
    kept, _, notes = _extract_kept(buffer.getvalue(), 2015)
    assert [name for _, name, _ in kept] == ["(공개용) 의결 1. 회계법인 감리결과.pdf"]
    assert any("2016-제24차" in note for note in notes)


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    return buffer.getvalue()


def test_zip_in_multi_year_bundle_is_quarantined_not_extracted(tmp_path):
    # M2: 여러 해 묶음 글의 ZIP은 어느 회의 것인지 모른다. 풀지 않고 _review/{글번호}/에 원본째 둔다.
    downloads = tmp_path / "downloads"
    case = dict(BY_ID["bundle-2008-5"])
    zip_name = "제5차 금융위 의안.zip"
    case["attachments"] = case["attachments"] + [zip_name]
    payload = _zip_bytes({"(공개용) 의결 1. 회계법인 감리결과.pdf": b"%PDF-1.4 agenda"})
    site = Site([case], zips={zip_name: payload})
    summary = _run(site, downloads)
    sanctions = downloads / "sanctions"
    # 의사록 PDF는 회의일대로 간다. ZIP 안 파일은 어느 회의 폴더에도 풀리지 않는다.
    assert {path.split("/")[0] for path in _tree(downloads)} == {"2016-금융위-5차"}
    assert not (sanctions / "2008-금융위-5차").exists()
    assert not list(sanctions.rglob("*감리결과*"))
    rows = _jsonl(sanctions / "_review-queue.jsonl")
    assert [(row["filename"], row["reason"], row["candidate_folder"]) for row in rows] == [
        (zip_name, "zip-in-multi-year-bundle", "")
    ]
    kept = sanctions / rows[0]["path"]
    assert kept.parent == sanctions / "_review" / case["post_id"]
    assert kept.read_bytes() == payload
    assert rows[0]["sha256"] == __import__("hashlib").sha256(payload).hexdigest()
    assert f"review 금융위 {case['post_id']} {zip_name}: zip-in-multi-year-bundle" in summary["report"]
    assert summary["reviews"] == 1
    assert not list(sanctions.glob("*.zip"))
    assert not list(sanctions.rglob("_staging/*"))


def test_zip_is_quarantined_when_the_single_post_minutes_went_to_review(tmp_path):
    downloads = tmp_path / "downloads"
    case = dict(BY_ID["late-december-2016-24"])
    zip_name = "제24차 의안.zip"
    case["attachments"] = case["attachments"] + [zip_name]
    payload = _zip_bytes({"(공개용) 의결 1. 회계법인 감리결과.pdf": b"%PDF-1.4 agenda"})
    site = Site([case], dated=False, zips={zip_name: payload})
    summary = _run(site, downloads)
    sanctions = downloads / "sanctions"
    assert not (sanctions / "2016-금융위-24차").exists()
    reasons = sorted(row["reason"] for row in _jsonl(sanctions / "_review-queue.jsonl"))
    assert reasons == ["undated-early-year-post", "zip-without-single-meeting"]
    assert summary["reviews"] == 2


def test_zip_in_single_dated_post_is_still_extracted_into_the_meeting(tmp_path):
    # 묶음이 아니고 의사록이 한 회의로 정해지면 ZIP은 예전처럼 그 회의 폴더에 푼다.
    downloads = tmp_path / "downloads"
    case = dict(BY_ID["late-december-2016-24"])
    zip_name = "제24차 의안.zip"
    case["attachments"] = case["attachments"] + [zip_name]
    payload = _zip_bytes({"(공개용) 의결 1. 회계법인 감리결과.pdf": b"%PDF-1.4 agenda"})
    site = Site([case], zips={zip_name: payload})
    summary = _run(site, downloads)
    real = case["expected"]["제24차 금융위원회 의사록.pdf"]
    assert any("감리결과" in path for path in _tree(downloads) if path.startswith(real + "/"))
    assert summary["reviews"] == 0
    assert not (downloads / "sanctions" / "_review").exists()


SINGLE_MEETING_CASES = [
    "late-december-2016-24",
    "temporary-2016-1",
    "late-december-2017-23",
    "written-2009-1",
    "sfc-2017-1-is-temporary",
]
BUNDLE_CASES = ["bundle-2008-5", "cached-27593", "cached-27599"]
AGENDA_MEMBER = "(공개용) 의결 1. 회계법인 감리결과.pdf"


def _rerun_with_zip(downloads: Path, case_id: str) -> tuple[dict, dict, Site]:
    # 1차: 의사록만 받아 회의 폴더에 둔다. 2차: 같은 글에 ZIP이 붙은 상태로 다시 돈다.
    base = BY_ID[case_id]
    _run(Site([base]), downloads)
    before = _tree(downloads)
    zip_name = "의안.zip"
    case = dict(base)
    case["attachments"] = base["attachments"] + [zip_name]
    site = Site([case], zips={zip_name: _zip_bytes({AGENDA_MEMBER: b"%PDF-1.4 agenda"})})
    return _run(site, downloads), before, site


@pytest.mark.parametrize("case_id", SINGLE_MEETING_CASES)
def test_rerun_with_minutes_already_placed_extracts_zip_into_that_meeting(tmp_path, case_id):
    # 같은 sha로 건너뛴(duplicate) 의사록도 placed_keys에 들어가므로 ZIP은 격리되지 않고 그 회의에 풀린다.
    downloads = tmp_path / "downloads"
    summary, before, _site = _rerun_with_zip(downloads, case_id)
    (real,) = set(BY_ID[case_id]["expected"].values())
    assert any(line.startswith("duplicate ") for line in summary["report"])
    tree = _tree(downloads)
    assert f"{real}/agenda/{AGENDA_MEMBER}" in tree
    assert {path: data for path, data in tree.items() if "/agenda/" not in path} == before
    assert summary["reviews"] == 0
    sanctions = downloads / "sanctions"
    assert not (sanctions / "_review").exists()
    assert _jsonl(sanctions / "_review-queue.jsonl") == []


@pytest.mark.parametrize("case_id", BUNDLE_CASES)
def test_rerun_of_bundle_with_minutes_already_placed_still_quarantines_zip(tmp_path, case_id):
    downloads = tmp_path / "downloads"
    summary, before, _site = _rerun_with_zip(downloads, case_id)
    assert _tree(downloads) == before
    sanctions = downloads / "sanctions"
    rows = _jsonl(sanctions / "_review-queue.jsonl")
    assert ("의안.zip", "zip-in-multi-year-bundle") in [
        (row["filename"], row["reason"]) for row in rows
    ]
    assert summary["reviews"] >= 1
    assert len(list((sanctions / "_review" / BY_ID[case_id]["post_id"]).glob("*.zip"))) == 1


def _file_snapshot(downloads: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(downloads)): path.read_bytes()
        for path in sorted(downloads.rglob("*"))
        if path.is_file()
    }


def test_dry_run_leaves_files_state_and_jsonl_untouched(tmp_path):
    # 빈 트리에서 파일을 만들지 않는 검사는 test_backfill_dry_run_does_not_download.
    # 여기에서는 이미 있는 파일·상태·jsonl을 쓰지 않는지 잠근다.
    downloads = tmp_path / "downloads"
    sanctions = downloads / "sanctions"
    (sanctions / "_backfill-state.json").parent.mkdir(parents=True)
    (sanctions / "_backfill-state.json").write_text('{"pages":{},"posts":[]}\n', encoding="utf-8")
    (sanctions / "_review-queue.jsonl").write_text('{"url":"keep"}\n', encoding="utf-8")
    (sanctions / "_failed-downloads.jsonl").write_text('{"url":"keep-fail"}\n', encoding="utf-8")
    minutes = sanctions / "2015-금융위-24차" / "minutes.pdf"
    minutes.parent.mkdir(parents=True)
    minutes.write_bytes(b"keep")
    before = _file_snapshot(downloads)
    site = Site([BY_ID["late-december-2016-24"]])
    summary = _run(site, downloads, dry_run=True)
    assert _file_snapshot(downloads) == before
    assert site.downloaded == []
    assert summary["folders"] == 1
    assert summary["files"] == 1
    assert summary["reviews"] == 0


def test_preexisting_staging_can_remain_and_the_next_run_finishes(tmp_path):
    # L4 후속. 받기 전에 있던 _staging은 실패 뒤 남을 수 있다. 프로덕션에 finally unlink를 넣지 않는다.
    downloads = tmp_path / "downloads"
    case = BY_ID["late-december-2016-24"]
    site = Site([case])
    list_url = asm._list_url(asm.BOARD_URLS["금융위"], 1, date(2008, 1, 1), date(2017, 12, 31))
    site.fetch(list_url)
    site.fetch(asm.absolute_fsc_url(f"/no020101/{case['post_id']}"))
    url = next(item for item, (_case, name) in site.urls.items() if name.endswith(".pdf"))
    digest = hashlib.sha256(url.encode()).hexdigest()[:16]
    staging = downloads / "sanctions" / "_staging" / f"{digest}.pdf"
    staging.parent.mkdir(parents=True)
    staging.write_bytes(b"PARTIAL")

    def fail_download(download_url, dest):
        raise asm.FetchFailed(download_url, 500, "boom", 1)

    failed = asm.run_backfill(
        site.fetch,
        fail_download,
        downloads,
        since=date(2008, 1, 1),
        until=date(2017, 12, 31),
        read_text=site.read_text,
    )
    assert failed["reviews"] == 0
    assert staging.read_bytes() == b"PARTIAL"
    assert not list((downloads / "sanctions").rglob("minutes.pdf"))

    again = Site([case])
    finished = _run(again, downloads)
    assert not staging.exists()
    assert finished["reviews"] == 0
    placed = downloads / "sanctions" / case["expected"][case["attachments"][0]] / "minutes.pdf"
    assert placed.read_bytes() == _payload(case, case["attachments"][0])


def test_undated_bundle_rerun_replaces_the_review_queue_row(tmp_path):
    # L3 후속. 날짜 없는 묶음은 재실행마다 다시 받는다.
    # 큐는 같은 url을 마지막 행으로 덮어써서 늘지 않는다. 건너뛰기·추가 중복 제거는 넣지 않는다.
    downloads = tmp_path / "downloads"
    case = BY_ID["bundle-2008-5"]
    first = _run(Site([case], dated=False), downloads)
    assert first["reviews"] == 1
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert len(rows) == 1
    assert rows[0]["reason"] == "undated-multi-year-bundle"
    kept = (downloads / "sanctions" / rows[0]["path"]).read_bytes()
    url = rows[0]["url"]

    again = Site([case], dated=False)
    second = _run(again, downloads)
    assert second["reviews"] == 1
    assert url in again.downloaded
    rows = _jsonl(downloads / "sanctions" / "_review-queue.jsonl")
    assert url in [row["url"] for row in rows]
    assert any(row["reason"] == "undated-multi-year-bundle" for row in rows)
    assert (downloads / "sanctions" / rows[0]["path"]).is_file()
    assert len(list((downloads / "sanctions" / "_review").rglob("*.pdf"))) >= 1


def test_minutes_year_2061_is_accepted_as_the_meeting_year():
    # L2 후속. 본문 연도 가드는 없다. 2061도 회의일로 채택한다.
    text = "제1차 금융위원회 의사록\n2061. 1. 1.\n"
    identity = asm.minutes_identity_from_text(text)
    assert identity["year"] == 2061
    assert identity["date"] == "2061-01-01"
    key, source, evidence = asm.resolve_minutes_key(
        (2016, "금융위", "정기", 1),
        "제1차 금융위원회 의사록.pdf",
        text,
        bundle=False,
        posted=date(2016, 6, 1),
    )
    assert (key, source, evidence) == ((2061, "금융위", "정기", 1), "pdf-text", "2061-01-01")
    assert asm.sanction_folder(key) == "2061-금융위-1차"


def test_review_path_sanitizes_the_filename_only(tmp_path):
    # L7 후속. post_id가 숫자인지는 검사하지 않는다. 파일명만 _safe_filename을 탄다.
    staging = tmp_path / "staging.pdf"
    staging.write_bytes(b"%PDF")
    sanctions = tmp_path / "sanctions"
    target = asm._queue_for_review(
        staging,
        sanctions,
        board="금융위",
        post_id="14a",
        page_url="https://fsc.go.kr/no020101/14a",
        url="https://fsc.go.kr/comm/getFile?fileNo=1",
        name="../의결:1.pdf",
        reason="undated-multi-year-bundle",
        evidence="",
        candidate="",
    )
    assert target.parent == sanctions / "_review" / "14a"
    assert target.name.endswith("-의결_1.pdf")
    assert target.is_file()
    assert not staging.exists()
    assert not (tmp_path / "의결_1.pdf").exists()
    rows = _jsonl(sanctions / "_review-queue.jsonl")
    assert [(row["post_id"], row["filename"]) for row in rows] == [("14a", "../의결:1.pdf")]
