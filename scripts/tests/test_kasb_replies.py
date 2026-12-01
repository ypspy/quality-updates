# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from crawler import kasb_replies

LIST_HTML = """
<table>
<tbody>
<tr>
  <td>공지</td><td></td>
  <td><a onclick="javascript:fn_Detail('40533','016009');">비교표</a></td>
  <td><a onclick="javascript:fileDownload('-49990797','1'); return false;">compare.xlsx</a></td>
  <td></td><td></td>
</tr>
<tr>
  <td>2193</td><td>정착지원TF</td>
  <td><a onclick="javascript:fn_Detail('40689','016008');">제1118호 정착지원 TF 논의 내용(5차)</a></td>
  <td><a onclick="javascript:fileDownload('-49993299','1'); return false;">261016_note.hwpx</a></td>
  <td>2026-10-16</td><td></td>
</tr>
<tr>
  <td>1</td><td>없음</td><td><span>링크 없음</span></td><td></td><td></td><td></td>
</tr>
</tbody>
</table>
<div class="paging_wrap">
  <li class="pag_last"><a href="javascript:G_MovePage(220);">Last</a></li>
</div>
"""


def test_parse_list_page_reads_notice_and_item():
    rows = kasb_replies.parse_list_page(LIST_HTML)
    assert len(rows) == 2
    notice, item = rows
    assert notice.seq == "40533"
    assert notice.ctg_cd == "016009"
    assert notice.number == "공지"
    assert notice.reply_date is None
    assert notice.attachments[0].file_no == "-49990797"
    assert notice.attachments[0].name == "compare.xlsx"
    assert item.seq == "40689"
    assert item.ctg_cd == "016008"
    assert item.number == "2193"
    assert item.category == "정착지원TF"
    assert item.title == "제1118호 정착지원 TF 논의 내용(5차)"
    assert item.reply_date == "2026-10-16"
    assert item.published_date is None
    assert item.attachments[0].file_seq == "1"


def test_last_page_number_and_default():
    assert kasb_replies.last_page_number(LIST_HTML) == 220
    assert kasb_replies.last_page_number("<table></table>") == 1


def test_dedupe_rows_keeps_first_seq():
    rows = kasb_replies.parse_list_page(LIST_HTML)
    merged = kasb_replies.dedupe_rows(rows + rows)
    assert [row.seq for row in merged] == ["40533", "40689"]


DETAIL_HTML = """
<nav>주메뉴로 가기</nav>
<div class="board_view_wrap">
  <table>
    <tr><th>분류</th><td class="left">정착지원TF</td></tr>
    <tr>
      <th>관련기준서</th>
      <td>
        <table>
          <tr><th>기준서 구분</th><td>제1118호 재무제표 표시와 공시</td></tr>
          <tr><th>기준서 명</th><td></td></tr>
        </table>
      </td>
    </tr>
    <tr><th>등록일</th><td><p class="board_date">2026-10-16</p></td></tr>
    <tr>
      <th>첨부파일</th>
      <td>
        <a onclick="javascript:fileDownload('-49993299','1'); return false;"><span>261016_note.hwpx</span></a>
        <a onclick="javascript:fn_fileViewer('abc');">미리보기</a>
      </td>
    </tr>
  </table>
  <div class="board_view_cont"><p>※ 본 자료는 참고 목적으로 정리한 것입니다.</p></div>
</div>
"""


def test_parse_detail_page_reads_standards_and_notice():
    detail = kasb_replies.parse_detail_page(DETAIL_HTML)
    assert detail.category == "정착지원TF"
    assert detail.standards == ("제1118호 재무제표 표시와 공시",)
    assert detail.registered_date == "2026-10-16"
    assert detail.notice == "※ 본 자료는 참고 목적으로 정리한 것입니다."
    assert "주메뉴로 가기" not in detail.notice
    assert len(detail.attachments) == 1
    assert detail.attachments[0].name == "261016_note.hwpx"
    assert detail.attachments[0].file_no == "-49993299"


def test_parse_detail_page_joins_standard_code_and_name():
    html = """
    <div class="board_view_wrap">
      <table>
        <tr>
          <th>관련기준서</th>
          <td>
            <table>
              <tr><th>기준서 구분</th><td>제1118호</td></tr>
              <tr><th>기준서 명</th><td>재무제표 표시와 공시</td></tr>
            </table>
          </td>
        </tr>
      </table>
    </div>
    """
    detail = kasb_replies.parse_detail_page(html)
    assert detail.standards == ("제1118호 재무제표 표시와 공시",)


def test_parse_detail_page_standards_direct_text_without_inner_table():
    html = """
    <div class="board_view_wrap">
      <table>
        <tr><th>관련기준서</th><td>제1001호 재무제표 표시</td></tr>
      </table>
    </div>
    """
    detail = kasb_replies.parse_detail_page(html)
    assert detail.standards == ("제1001호 재무제표 표시",)


def test_parse_detail_page_multiple_standards_from_separate_rows():
    html = """
    <div class="board_view_wrap">
      <table>
        <tr>
          <th>관련기준서</th>
          <td>
            <table>
              <tr><th>기준서 구분</th><td>제1118호</td></tr>
              <tr><th>기준서 명</th><td></td></tr>
              <tr><th>기준서 구분</th><td>제1001호</td></tr>
              <tr><th>기준서 명</th><td></td></tr>
            </table>
          </td>
        </tr>
      </table>
    </div>
    """
    detail = kasb_replies.parse_detail_page(html)
    assert detail.standards == ("제1118호", "제1001호")


import io
import struct
import zipfile

import pytest


@pytest.fixture(autouse=True)
def _kasb_sidecar_for_short_fixtures(monkeypatch):
    """Crawl tests use short HWPX stubs; pad sidecar output to meet min_chars."""

    from hwp_sidecar import sidecar_path

    def padded_write(binary, **kwargs):
        path = Path(binary)
        suffix = path.suffix.lower()
        timeout = kwargs.get("timeout", 90)
        if suffix == ".hwpx":
            text = kasb_replies.fss_hwp_text.hwpx_to_text(path.read_bytes())
        elif suffix == ".hwp":
            text = kasb_replies.fss_hwp_text.html_to_markdown(
                kasb_replies.fss_hwp_text.hwp_file_to_html(path, timeout)
            )
        else:
            raise kasb_replies.fss_hwp_text.HwpConvertError(f"unsupported suffix: {suffix}")
        cleaned = (text or "").strip()
        if len(cleaned) < 80:
            cleaned = cleaned + " " + ("x" * (80 - len(cleaned)))
        out = sidecar_path(path)
        out.write_text(cleaned + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr(kasb_replies, "write_hwp_sidecar", padded_write)


def _hello_pdf() -> bytes:
    return b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 144]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length 55>>stream
BT /F1 12 Tf 20 100 Td (Hello Reply) Tj ET
endstream
endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000052 00000 n 
0000000101 00000 n 
0000000208 00000 n 
0000000313 00000 n 
trailer<</Size 6/Root 1 0 R>>
startxref
382
%%EOF
"""


def _empty_pdf() -> bytes:
    return b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 144]/Contents 4 0 R>>endobj
4 0 obj<</Length 0>>stream
endstream
endobj
trailer<</Size 5/Root 1 0 R>>
startxref
230
%%EOF
"""


def _hwpx(inner: str) -> bytes:
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<hp:sec xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">'
        f"<hp:p><hp:run><hp:t>{inner}</hp:t></hp:run></hp:p></hp:sec>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("Contents/header.xml", "<hp:t>헤더</hp:t>")
        zf.writestr("Contents/section0.xml", xml)
    return buf.getvalue()


def _xlsx() -> bytes:
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.title = "비교"
    sheet.append(["항목", "값"])
    sheet.append(["면제", "a|b"])
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def _empty_xlsx() -> bytes:
    from openpyxl import Workbook

    book = Workbook()
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def _ole_dir(name: str, typ: int, child: int, start: int, size: int) -> bytes:
    raw = name.encode("utf-16-le")
    buf = bytearray(128)
    buf[0 : len(raw)] = raw
    struct.pack_into("<H", buf, 0x40, len(raw) + 2)
    buf[0x42] = typ
    buf[0x43] = 1
    struct.pack_into("<III", buf, 0x44, 0xFFFFFFFF, 0xFFFFFFFF, child)
    struct.pack_into("<I", buf, 0x74, start)
    struct.pack_into("<I", buf, 0x78, size)
    return bytes(buf)


def _ole_with_stream(stream_name: str, data: bytes) -> bytes:
    if len(data) > 64:
        raise ValueError("fixture stream must fit in one mini sector")
    directory = _ole_dir("Root Entry", 5, 1, 3, 64) + _ole_dir(
        stream_name, 2, 0xFFFFFFFF, 0, len(data)
    )
    directory += bytes(256)
    fat = struct.pack("<IIII", 0xFFFFFFFD, 0xFFFFFFFE, 0xFFFFFFFE, 0xFFFFFFFE) + (b"\xff" * 4) * 124
    minifat = struct.pack("<I", 0xFFFFFFFE) + (b"\xff" * 4) * 127
    header = bytearray(512)
    header[0:8] = bytes.fromhex("D0CF11E0A1B11AE1")
    struct.pack_into("<H", header, 0x18, 0x003E)
    struct.pack_into("<H", header, 0x1A, 3)
    struct.pack_into("<H", header, 0x1C, 0xFFFE)
    struct.pack_into("<H", header, 0x1E, 9)
    struct.pack_into("<H", header, 0x20, 6)
    struct.pack_into("<I", header, 0x2C, 1)
    struct.pack_into("<I", header, 0x30, 1)
    struct.pack_into("<I", header, 0x38, 0x1000)
    struct.pack_into("<I", header, 0x3C, 2)
    struct.pack_into("<I", header, 0x40, 1)
    struct.pack_into("<I", header, 0x44, 0xFFFFFFFE)
    struct.pack_into("<I", header, 0x48, 0)
    struct.pack_into("<I", header, 0x4C, 0)
    mini = data + b"\x00" * (512 - len(data))
    return bytes(header) + fat + directory + minifat + mini


def _ole_with_prvtext(text: str) -> bytes:
    data = text.encode("utf-16-le")
    return _ole_with_stream("PrvText", data)


def test_extract_pdf_hwpx_and_xlsx():
    text, status = kasb_replies.extract_bytes("a.pdf", _hello_pdf())
    assert status == "ok"
    assert "Hello Reply" in text
    text, status = kasb_replies.extract_bytes("empty.pdf", _empty_pdf())
    assert status == "empty"
    text, status = kasb_replies.extract_bytes("a.hwpx", _hwpx("회신 문장"))
    assert status == "hwpx_parsed"
    assert "회신 문장" in text
    assert "헤더" not in text
    text, status = kasb_replies.extract_bytes("a.xlsx", _xlsx())
    assert status == "ok"
    assert "### 비교" in text
    assert "a\\|b" in text
    text, status = kasb_replies.extract_bytes("empty.xlsx", _empty_xlsx())
    assert status == "empty"


def test_extract_hwp_preview_and_garbage():
    text, status = kasb_replies.extract_bytes("a.hwp", _ole_with_prvtext("회신결론"))
    assert status == "partial"
    assert "회신결론" in text
    assert "오류:" in text
    assert "/tmp/" not in text
    text, status = kasb_replies.extract_bytes("a.hwp", b"not-ole")
    assert status == "failed"
    assert "/tmp/" not in text
    text, status = kasb_replies.extract_bytes("a.zip", b"PK")
    assert status == "failed"


def test_extract_hwp_fails_without_prvtext_stream():
    _, status = kasb_replies.extract_bytes(
        "a.hwp", _ole_with_stream("OtherStream", b"\xff\xfe")
    )
    assert status == "failed"


def test_extract_hwp_fails_on_invalid_utf16_prvtext():
    _, status = kasb_replies.extract_bytes("a.hwp", _ole_with_stream("PrvText", b"\xff"))
    assert status == "failed"


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ([], "empty"),
        (["ok", "ok"], "ok"),
        (["partial", "ok"], "partial"),
        (["failed", "ok"], "failed"),
        (["empty", "empty"], "empty"),
        (["ok", "empty"], "partial"),
        (["ok", "hwp_parsed"], "ok"),
        (["hwpx_parsed"], "ok"),
        (["hwp_parsed", "hwpx_parsed", "ok"], "ok"),
        (["hwp_parsed", "empty"], "partial"),
        (["hwp_parsed", "failed"], "failed"),
        (["partial", "hwp_parsed"], "partial"),
    ],
)
def test_aggregate_status(statuses, expected):
    assert kasb_replies.aggregate_status(statuses) == expected


import json

import yaml


def _sample_row():
    return kasb_replies.ListRow(
        seq="40689",
        ctg_cd="016008",
        number="2193",
        category="",
        title="제목",
        reply_date=None,
        published_date=None,
        attachments=(),
    )


def _sample_detail():
    return kasb_replies.DetailPage(
        category="정착지원TF",
        standards=("제1118호 재무제표 표시와 공시",),
        registered_date="2026-10-16",
        notice="",
        attachments=(kasb_replies.AttachmentRef("note.hwpx", "-49993299", "1"),),
    )


def test_attachment_filename_strips_directories_and_dedupes():
    used = set()
    assert kasb_replies.attachment_filename(r"..\a\note.hwpx", "1", used) == "note.hwpx"
    assert kasb_replies.attachment_filename("note.hwpx", "2", used) == "note-2.hwpx"


def test_compose_item_uses_detail_category_and_registered_date():
    text = kasb_replies.compose_item(
        _sample_row(),
        _sample_detail(),
        [("note.hwpx", "본문", "ok")],
        "2026-11-04T07:00:00+09:00",
    )
    meta, body = text.split("---", 2)[1:]
    loaded = yaml.safe_load(meta)
    assert loaded["seq"] == "40689"
    assert loaded["category"] == "정착지원TF"
    assert loaded["reply_date"] == "2026-10-16"
    assert loaded["published_date"] is None
    assert loaded["standards"] == ["제1118호 재무제표 표시와 공시"]
    assert loaded["extract_status"] == "ok"
    assert loaded["attachments"][0]["file_no"] == "-49993299"
    assert loaded["attachments"][0]["extract_status"] == "ok"
    assert "## 상세 안내" in body
    assert "(없음)" in body
    assert "## 첨부: note.hwpx" in body
    assert "본문" in body


def test_compose_item_writes_failed_attachment_line():
    text = kasb_replies.compose_item(
        _sample_row(),
        _sample_detail(),
        [("note.hwpx", "PrvText missing", "failed")],
        "2026-11-04T07:00:00+09:00",
    )
    assert "failed: PrvText missing" in text
    assert yaml.safe_load(text.split("---", 2)[1])["extract_status"] == "failed"


def test_should_attempt_and_manifest(tmp_path):
    directory = tmp_path / "40689"
    directory.mkdir()
    assert kasb_replies.should_attempt(directory, retry_failed=False) is True
    (directory / "note.hwpx").write_bytes(b"x")
    item = kasb_replies.compose_item(
        _sample_row(),
        _sample_detail(),
        [("note.hwpx", "본문", "ok")],
        "2026-11-04T07:00:00+09:00",
    )
    (directory / "item.md").write_text(item, encoding="utf-8")
    assert kasb_replies.should_attempt(directory, retry_failed=True) is False
    (directory / "note.hwpx").unlink()
    assert kasb_replies.should_attempt(directory, retry_failed=False) is True
    partial = kasb_replies.compose_item(
        _sample_row(),
        _sample_detail(),
        [("note.hwpx", "미리보기", "partial")],
        "2026-11-04T07:00:00+09:00",
    )
    (directory / "item.md").write_text(partial, encoding="utf-8")
    (directory / "note.hwpx").write_bytes(b"x")
    assert kasb_replies.should_attempt(directory, retry_failed=False) is False
    assert kasb_replies.should_attempt(directory, retry_failed=True) is True
    manifest = tmp_path / "manifest.jsonl"
    kasb_replies.append_manifest(
        manifest,
        {
            "seq": "40689",
            "ctg_cd": "016008",
            "number": "2193",
            "category": "정착지원TF",
            "title": "제목",
            "reply_date": "2026-10-16",
            "published_date": None,
            "extract_status": "ok",
            "path": "40689/item.md",
            "error": None,
        },
    )
    record = json.loads(manifest.read_text(encoding="utf-8").splitlines()[-1])
    assert record["path"] == "40689/item.md"
    assert record["error"] is None


from datetime import datetime, timedelta, timezone


def _crawl_pages():
    page1 = """
    <table><tbody>
    <tr>
      <td>공지</td><td></td>
      <td><a onclick="javascript:fn_Detail('40533','016009');">비교표</a></td>
      <td><a onclick="fileDownload('-1','1'); return false;">compare.xlsx</a></td>
      <td></td><td></td>
    </tr>
    <tr>
      <td>2193</td><td>정착지원TF</td>
      <td><a onclick="javascript:fn_Detail('40689','016008');">제목</a></td>
      <td><a onclick="fileDownload('-49993299','1'); return false;">note.hwpx</a></td>
      <td>2026-10-16</td><td></td>
    </tr>
    </tbody></table>
    <li class="pag_last"><a href="javascript:G_MovePage(2);">Last</a></li>
    """
    page2 = """
    <table><tbody>
    <tr>
      <td>공지</td><td></td>
      <td><a onclick="javascript:fn_Detail('40533','016009');">비교표</a></td>
      <td><a onclick="fileDownload('-1','1'); return false;">compare.xlsx</a></td>
      <td></td><td></td>
    </tr>
    <tr>
      <td>2192</td><td>정착지원TF</td>
      <td><a onclick="javascript:fn_Detail('40690','016008');">다음</a></td>
      <td><a onclick="fileDownload('-2','1'); return false;">next.hwpx</a></td>
      <td>2026-08-18</td><td>2026-09-30</td>
    </tr>
    </tbody></table>
    <li class="pag_last"><a href="javascript:G_MovePage(2);">Last</a></li>
    """
    return {1: page1, 2: page2}


def test_crawl_archive_saves_once_and_skips_complete(tmp_path):
    pages = _crawl_pages()
    details = []
    slept = []

    def fetch_list(page):
        return pages[page]

    def fetch_detail(seq, ctg_cd):
        details.append(seq)
        return DETAIL_HTML.replace("40689", seq)

    def fetch_file(file_no, file_seq):
        return _hwpx("본문")

    def sleep(seconds):
        slept.append(seconds)

    moment = datetime(2026, 11, 4, 7, 0, tzinfo=timezone(timedelta(hours=9)))
    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=fetch_list,
        fetch_detail=fetch_detail,
        fetch_file=fetch_file,
        delay=0.2,
        sleep=sleep,
        now=lambda: moment,
    )
    assert result == {"saved": 3, "skipped": 0, "failed": 0}
    assert details == ["40533", "40689", "40690"]
    item = (tmp_path / "40689" / "item.md").read_text(encoding="utf-8")
    assert "fetched_at: '2026-11-04T07:00:00+09:00'" in item or "2026-11-04T07:00:00+09:00" in item
    assert (tmp_path / "40689" / "261016_note.hwpx").is_file()
    saved_next = yaml.safe_load((tmp_path / "40690" / "item.md").read_text(encoding="utf-8").split("---", 2)[1])
    assert saved_next["published_date"] == "2026-09-30"
    again = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=fetch_list,
        fetch_detail=fetch_detail,
        fetch_file=fetch_file,
        delay=0,
        sleep=lambda seconds: None,
        now=lambda: moment,
    )
    assert again["skipped"] == 3
    assert again["saved"] == 0
    assert len(slept) == 7


def _meta(text: str) -> dict:
    return yaml.safe_load(text.split("---", 2)[1])


def test_crawl_writes_hwp_sidecar_after_save(tmp_path, monkeypatch):
    from hwp_sidecar import sidecar_path

    def fake_write(binary, **kwargs):
        path = Path(binary)
        out = sidecar_path(path)
        out.write_text("x" * 80 + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr(kasb_replies, "write_hwp_sidecar", fake_write)

    def fetch_file(file_no, file_seq):
        return _hwpx("본문")

    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=lambda page: _one_item_page(),
        fetch_detail=lambda seq, ctg_cd: DETAIL_HTML.replace("40689", seq),
        fetch_file=fetch_file,
        delay=0,
        sleep=lambda seconds: None,
    )
    folder = tmp_path / "40689"
    assert result["saved"] == 1
    assert (folder / "261016_note.hwpx").is_file()
    assert (folder / "261016_note.hwpx.md").is_file()
    meta = _meta((folder / "item.md").read_text(encoding="utf-8"))
    assert meta["extract_status"] == "ok"
    assert meta["attachments"][0]["extract_status"] == "hwpx_parsed"


def test_crawl_hwp_sidecar_failure_marks_failed(tmp_path, monkeypatch):
    from crawler.fss_hwp_text import HwpConvertError

    def fail_write(binary, **kwargs):
        raise HwpConvertError("sidecar too short")

    monkeypatch.setattr(kasb_replies, "write_hwp_sidecar", fail_write)

    def fetch_file(file_no, file_seq):
        return _hwpx("본문")

    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=lambda page: _one_item_page(),
        fetch_detail=lambda seq, ctg_cd: DETAIL_HTML.replace("40689", seq),
        fetch_file=fetch_file,
        delay=0,
        sleep=lambda seconds: None,
    )
    folder = tmp_path / "40689"
    assert result["saved"] == 1
    meta = _meta((folder / "item.md").read_text(encoding="utf-8"))
    assert meta["extract_status"] == "failed"
    assert not (folder / "261016_note.hwpx.md").exists()


def _one_item_page() -> str:
    return """
    <table><tbody>
    <tr>
      <td>2193</td><td>정착지원TF</td>
      <td><a onclick="javascript:fn_Detail('40689','016008');">제목</a></td>
      <td><a onclick="fileDownload('-49993299','1'); return false;">note.hwpx</a></td>
      <td>2026-10-16</td><td></td>
    </tr>
    </tbody></table>
    <li class="pag_last"><a href="javascript:G_MovePage(1);">Last</a></li>
    """


def _partial_item(names: list[str]) -> str:
    lines = ["---", "seq: '40689'", "extract_status: partial", "attachments:"]
    for name in names:
        lines.extend(
            [
                f"- name: {name}",
                "  file_no: '-1'",
                "  file_seq: '1'",
                "  extract_status: partial",
            ]
        )
    lines.append("---")
    return "\n".join(lines) + "\n"


def test_retry_failed_reextracts_existing_file_without_download(tmp_path):
    directory = tmp_path / "40689"
    directory.mkdir()
    payload = _hwpx("다시 추출")
    (directory / "261016_note.hwpx").write_bytes(payload)
    (directory / "item.md").write_text(_partial_item(["261016_note.hwpx"]), encoding="utf-8")
    downloads = []

    def fetch_file(file_no, file_seq):
        downloads.append((file_no, file_seq))
        return b"new"

    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=lambda page: _one_item_page(),
        fetch_detail=lambda seq, ctg_cd: DETAIL_HTML,
        fetch_file=fetch_file,
        delay=0,
        retry_failed=True,
        sleep=lambda seconds: None,
    )
    text = (directory / "item.md").read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert result["saved"] == 1
    assert downloads == []
    assert (directory / "261016_note.hwpx").read_bytes() == payload
    assert meta["extract_status"] == "ok"
    assert "다시 추출" in text


def test_retry_failed_keeps_archive_when_a_later_download_fails(tmp_path):
    directory = tmp_path / "40689"
    directory.mkdir()
    original = _hwpx("기존")
    (directory / "a.hwpx").write_bytes(original)
    (directory / "item.md").write_text(_partial_item(["a.hwpx", "b.hwpx"]), encoding="utf-8")
    detail = """
    <div class="board_view_wrap">
      <table>
        <tr><th>분류</th><td class="left">정착지원TF</td></tr>
        <tr><th>첨부파일</th><td>
          <a onclick="javascript:fileDownload('-11','1'); return false;"><span>a.hwpx</span></a>
          <a onclick="javascript:fileDownload('-22','1'); return false;"><span>b.hwpx</span></a>
        </td></tr>
      </table>
      <div class="board_view_cont"><p>안내</p></div>
    </div>
    """

    def fetch_file(file_no, file_seq):
        if file_no == "-22":
            raise RuntimeError("second down")
        return b"replacement"

    before = (directory / "item.md").read_text(encoding="utf-8")
    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=lambda page: _one_item_page(),
        fetch_detail=lambda seq, ctg_cd: detail,
        fetch_file=fetch_file,
        delay=0,
        retry_failed=True,
        sleep=lambda seconds: None,
    )
    assert result["failed"] == 1
    assert result["saved"] == 0
    assert (directory / "a.hwpx").read_bytes() == original
    assert not (directory / "b.hwpx").exists()
    assert (directory / "item.md").read_text(encoding="utf-8") == before


def test_crawl_archive_limit_and_download_failure(tmp_path):
    pages = _crawl_pages()

    def fetch_list(page):
        return pages[page]

    def fetch_detail(seq, ctg_cd):
        if seq == "40689":
            raise RuntimeError("detail down")
        return DETAIL_HTML

    def fetch_file(file_no, file_seq):
        return _hwpx("본문")

    result = kasb_replies.crawl_archive(
        tmp_path,
        fetch_list=fetch_list,
        fetch_detail=fetch_detail,
        fetch_file=fetch_file,
        delay=0,
        limit=2,
        sleep=lambda seconds: None,
    )
    assert result["saved"] == 1
    assert result["failed"] == 1
    assert not (tmp_path / "40689" / "item.md").exists()
    assert (tmp_path / "40690").exists() is False
    lines = (tmp_path / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
    assert any(json.loads(line)["error"] == "detail down" for line in lines)


import crawl_kasb_replies
import export_kasb_replies_raw


class _Resp:
    def __init__(self, text="", content=b"", status=200):
        self.text = text
        self.content = content
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")


def test_http_helpers_post_the_spec_forms():
    calls = []

    class Session:
        def post(self, url, data, timeout):
            calls.append((url, data, timeout))
            return _Resp(text="ok", content=b"file")

    session = Session()
    assert kasb_replies.http_fetch_list(session, 3) == "ok"
    assert kasb_replies.http_fetch_detail(session, "40689", "016008") == "ok"
    assert kasb_replies.http_fetch_file(session, "-12", "1") == b"file"
    assert calls[0][0] == kasb_replies.LIST_URL
    assert calls[0][1]["siteCd"] == "002000000000000"
    assert calls[0][1]["searchfield"] == "ALL"
    assert calls[0][1]["searchword"] == ""
    assert calls[0][1]["page"] == 3
    assert calls[1][0] == "https://www.kasb.or.kr/front/board/View016008.do"
    assert calls[1][1] == {"seq": "40689", "ctgCd": "016008"}
    assert calls[2][0] == kasb_replies.DOWNLOAD_URL
    assert calls[2][1] == {"fileNo": "-12", "fileSeq": "1"}


def test_make_session_gets_list_once(monkeypatch):
    calls = []

    class Session:
        def __init__(self):
            self.headers = {}

        def get(self, url, timeout):
            calls.append(url)

    monkeypatch.setattr(kasb_replies.requests, "Session", Session)
    kasb_replies.make_session()
    assert calls == [kasb_replies.LIST_URL]


def test_copy_archive_markdown_skips_existing(tmp_path):
    archive = tmp_path / "archive"
    item = archive / "40689"
    item.mkdir(parents=True)
    (item / "item.md").write_text("hello", encoding="utf-8")
    (item / "note.hwpx").write_bytes(b"bin")
    (item / "note.hwpx.md").write_text("sidecar 본문\n", encoding="utf-8")
    dest = tmp_path / "raw"
    copied, skipped = kasb_replies.copy_archive_markdown(archive, dest)
    assert (copied, skipped) == (1, 0)
    assert (dest / "40689.md").read_text(encoding="utf-8") == "hello"
    assert not (dest / "note.hwpx").exists()
    assert (dest / "40689" / "note.hwpx.md").read_text(encoding="utf-8") == "sidecar 본문\n"
    copied, skipped = kasb_replies.copy_archive_markdown(archive, dest)
    assert (copied, skipped) == (0, 1)
    assert (dest / "40689.md").read_text(encoding="utf-8") == "hello"


def test_cli_defaults():
    crawl_args = crawl_kasb_replies.parse_args([])
    assert crawl_args.delay == 0.2
    assert crawl_args.limit is None
    assert crawl_args.retry_failed is False
    assert crawl_args.archive == kasb_replies.default_archive()
    export_args = export_kasb_replies_raw.parse_args([])
    assert export_args.dest == kasb_replies.default_raw_dest()
    assert str(export_args.dest).endswith(r"raw\kasb-replies") or str(export_args.dest).endswith("raw/kasb-replies")


def test_site_index_does_not_promise_reply_pages():
    index = Path(__file__).resolve().parents[2] / "docs" / "index.md"
    text = index.read_text(encoding="utf-8")
    assert "질의회신 원문은 이 사이트에 게시하지 않는다" in text
    assert "질의회신 정리" not in text


import subprocess


_TABLE_HTML = """<html><body>
<p>본문</p>
<table><tr><th>구분</th><th>값</th></tr><tr><td>가</td><td>나</td></tr></table>
</body></html>"""


def _hwpx_table() -> bytes:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<hp:sec xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">
  <hp:p><hp:run><hp:t>앞문단</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:tbl>
    <hp:tr>
      <hp:tc><hp:p><hp:run><hp:t>구분</hp:t></hp:run></hp:p></hp:tc>
      <hp:tc><hp:p><hp:run><hp:t>값</hp:t></hp:run></hp:p></hp:tc>
    </hp:tr>
    <hp:tr>
      <hp:tc><hp:p><hp:run><hp:t>가</hp:t></hp:run></hp:p></hp:tc>
      <hp:tc><hp:p><hp:run><hp:t>나</hp:t></hp:run></hp:p></hp:tc>
    </hp:tr>
  </hp:tbl></hp:run></hp:p>
</hp:sec>"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("Contents/section0.xml", xml)
    return buf.getvalue()


def _init_git(repo: Path) -> str:
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
    (repo / "README").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "README"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
    completed = subprocess.run(
        ["git", "rev-parse", "--short=8", "HEAD"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _saved_item(archive: Path, seq: str, sections: list[tuple[str, str, str]]) -> Path:
    row = kasb_replies.ListRow(
        seq=seq,
        ctg_cd="016008",
        number="1",
        category="분류",
        title="제목",
        reply_date="2026-10-16",
        published_date=None,
        attachments=tuple(
            kasb_replies.AttachmentRef(name, "-9", str(index + 1))
            for index, (name, _text, _status) in enumerate(sections)
        ),
    )
    detail = kasb_replies.DetailPage(
        category="분류",
        standards=(),
        registered_date="2026-10-16",
        notice="안내 문장",
        attachments=row.attachments,
    )
    directory = archive / seq
    directory.mkdir(parents=True, exist_ok=True)
    text = kasb_replies.compose_item(row, detail, sections, "2026-11-04T00:00:00+00:00")
    (directory / "item.md").write_text(text, encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    kasb_replies.append_manifest(
        archive / "manifest.jsonl",
        {
            "seq": seq,
            "ctg_cd": "016008",
            "number": "1",
            "category": "분류",
            "title": "제목",
            "reply_date": "2026-10-16",
            "published_date": None,
            "extract_status": meta["extract_status"],
            "path": f"{seq}/item.md",
            "error": None,
        },
    )
    return directory


def test_extract_hwp_mock_success_writes_table_and_deletes_temp(monkeypatch):
    seen = {}

    def fake(path, timeout=90):
        seen["path"] = Path(path)
        assert timeout == 90
        assert Path(path).is_file()
        return _TABLE_HTML

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", fake)
    text, status = kasb_replies.extract_bytes("a.hwp", _ole_with_prvtext("잘린미리보기"))
    assert status == "hwp_parsed"
    assert "| 구분 |" in text
    assert "| 가 | 나 |" in text
    assert "잘린미리보기" not in text
    assert not seen["path"].exists()


def test_extract_hwp_mock_failure_falls_back_to_partial_without_temp_path(monkeypatch):
    seen = {}

    def fake(path, timeout=90):
        seen["path"] = Path(path)
        raise kasb_replies.fss_hwp_text.HwpConvertError(
            "Traceback (most recent call last):\n"
            f'  File "{path}", line 1, in transform\n'
            f"OSError: boom {path}\n"
        )

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", fake)
    text, status = kasb_replies.extract_bytes("a.hwp", _ole_with_prvtext("회신결론"))
    assert status == "partial"
    assert text.startswith("회신결론")
    assert "오류:" in text
    assert "OSError: boom" in text
    assert "/tmp/" not in text
    assert "kasb-hwp-" not in text
    assert str(seen["path"]) not in text
    assert "Traceback" not in text
    assert not seen["path"].exists()


def test_extract_hwp_timeout_fallback_omits_command_path(monkeypatch):
    def fake(path, timeout=90):
        raise subprocess.TimeoutExpired(cmd=["hwp5html", str(path)], timeout=timeout)

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", fake)
    text, status = kasb_replies.extract_bytes("a.hwp", _ole_with_prvtext("미리보기"))
    assert status == "partial"
    assert "미리보기" in text
    assert "TimeoutExpired: timed out" in text
    assert "/tmp/" not in text
    assert "hwp5html" not in text


def test_extract_hwp_zero_byte_and_non_ole_skip_parser(monkeypatch):
    def boom(path, timeout=90):
        raise AssertionError("parser should not run")

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", boom)
    text, status = kasb_replies.extract_bytes("a.hwp", b"")
    assert (text, status) == ("empty file", "failed")
    text, status = kasb_replies.extract_bytes("a.hwp", b"not-ole")
    assert status == "failed"
    assert text == "not an OLE file"
    assert "/tmp/" not in text


def test_extract_hwpx_table_and_empty():
    text, status = kasb_replies.extract_bytes("a.hwpx", _hwpx_table())
    assert status == "hwpx_parsed"
    assert "앞문단" in text
    assert "| 구분 | 값 |" in text
    assert "| 가 | 나 |" in text
    text, status = kasb_replies.extract_bytes("empty.hwpx", _hwpx(""))
    assert status == "failed"
    text, status = kasb_replies.extract_bytes("bad.hwpx", b"not-a-zip")
    assert status == "failed"
    assert "/tmp/" not in text


def test_real_hwp_fixture_parses_markdown_table():
    pytest.importorskip("hwp5")
    data = Path(__file__).resolve().parent.joinpath("fixtures", "kasb_table.hwp").read_bytes()
    text, status = kasb_replies.extract_bytes("table.hwp", data)
    assert status == "hwp_parsed"
    assert "| 구분 |" in text
    assert "| --- |" in text
    assert "/tmp/" not in text


def test_compose_item_mixed_pdf_and_hwp_is_ok():
    row = kasb_replies.ListRow(
        seq="40689",
        ctg_cd="016008",
        number="1",
        category="분류",
        title="제목",
        reply_date="2026-10-16",
        published_date=None,
        attachments=(
            kasb_replies.AttachmentRef("note.pdf", "-1", "1"),
            kasb_replies.AttachmentRef("note.hwp", "-1", "2"),
        ),
    )
    detail = kasb_replies.DetailPage(
        category="분류",
        standards=(),
        registered_date="2026-10-16",
        notice="안내",
        attachments=row.attachments,
    )
    text = kasb_replies.compose_item(
        row,
        detail,
        [("note.pdf", "PDF본문", "ok"), ("note.hwp", "| 구분 | 값 |\n| --- | --- |", "hwp_parsed")],
        "2026-11-04T00:00:00+00:00",
    )
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert meta["extract_status"] == "ok"
    assert [item["extract_status"] for item in meta["attachments"]] == ["ok", "hwp_parsed"]
    assert "PDF본문" in text
    assert "| 구분 | 값 |" in text


def test_extract_local_upgrades_partial_hwp_and_is_idempotent(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    mixed = _saved_item(
        archive,
        "40689",
        [("note.pdf", "PDF본문", "ok"), ("note.hwp", "잘린미리보기", "partial")],
    )
    (mixed / "note.pdf").write_bytes(b"PDF")
    hwp_bytes = _ole_with_prvtext("잘린미리보기")
    (mixed / "note.hwp").write_bytes(hwp_bytes)
    done = _saved_item(archive, "40000", [("keep.hwp", "이미 파싱한 본문", "hwp_parsed")])
    (done / "keep.hwp").write_bytes(b"KEEP")
    untouched = _saved_item(archive, "30000", [("sheet.xlsx", "표", "ok")])
    (untouched / "sheet.xlsx").write_bytes(b"XLSX")
    before_done = (done / "item.md").read_bytes()
    before_sheet = (untouched / "item.md").read_bytes()
    manifest = archive / "manifest.jsonl"
    historical = json.dumps({"seq": "40689", "extract_status": "failed", "path": "40689/item.md"}, ensure_ascii=False)
    manifest.write_text(historical + "\n" + manifest.read_text(encoding="utf-8"), encoding="utf-8")
    calls = []

    def fake_write(binary, **kwargs):
        from hwp_sidecar import sidecar_path

        path = Path(binary)
        calls.append(path)
        assert path.suffix == ".hwp"
        md = kasb_replies.fss_hwp_text.html_to_markdown(_TABLE_HTML)
        if len(md.strip()) < 80:
            md = md + ("x" * (80 - len(md.strip())))
        sidecar_path(path).write_text(md + "\n", encoding="utf-8")
        return sidecar_path(path)

    monkeypatch.setattr(kasb_replies, "write_hwp_sidecar", fake_write)

    def network(*_args, **_kwargs):
        raise AssertionError("network")

    monkeypatch.setattr(kasb_replies, "make_session", network)
    monkeypatch.setattr(kasb_replies, "http_fetch_list", network)
    monkeypatch.setattr(kasb_replies, "http_fetch_detail", network)
    monkeypatch.setattr(kasb_replies, "http_fetch_file", network)
    monkeypatch.setattr(kasb_replies.requests, "Session", network)
    code = crawl_kasb_replies.main(["--extract-local", "--archive", str(archive)])
    assert code == 0
    assert len(calls) == 1
    assert calls[0].name == "note.hwp"
    assert (mixed / "note.hwp.md").is_file()
    text = (mixed / "item.md").read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert meta["extract_status"] == "ok"
    assert meta["fetched_at"] == "2026-11-04T00:00:00+00:00"
    assert [item["extract_status"] for item in meta["attachments"]] == ["ok", "hwp_parsed"]
    assert "PDF본문" in text
    assert "안내 문장" in text
    assert "| 구분 | 값 |" in text
    assert "잘린미리보기" not in text
    assert (mixed / "note.hwp").read_bytes() == hwp_bytes
    assert (mixed / "note.pdf").read_bytes() == b"PDF"
    assert (done / "item.md").read_bytes() == before_done
    assert (untouched / "item.md").read_bytes() == before_sheet
    lines = manifest.read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[0])["extract_status"] == "failed"
    assert json.loads(lines[1])["extract_status"] == "ok"
    snapshot = {path.relative_to(archive).as_posix(): path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    again = crawl_kasb_replies.main(["--extract-local", "--archive", str(archive)])
    assert again == 0
    assert len(calls) == 1
    after = {path.relative_to(archive).as_posix(): path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    assert after == snapshot


def test_extract_local_sidecar_failure_is_idempotent(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    directory = _saved_item(archive, "8", [("note.hwp", "잘린미리보기", "partial")])
    (directory / "note.hwp").write_bytes(_ole_with_prvtext("회신결론"))
    calls = {"n": 0}

    def fake(path, timeout=90):
        calls["n"] += 1
        raise kasb_replies.fss_hwp_text.HwpConvertError(f"boom /tmp/kasb-hwp-{calls['n']}.hwp")

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", fake)
    kasb_replies.extract_local(archive, hwp_to_html=fake)
    once = {path.relative_to(archive).as_posix(): path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    kasb_replies.extract_local(archive, hwp_to_html=fake)
    twice = {path.relative_to(archive).as_posix(): path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    assert calls["n"] == 2
    assert twice == once
    text = (directory / "item.md").read_text(encoding="utf-8")
    assert yaml.safe_load(text.split("---", 2)[1])["extract_status"] == "failed"
    assert "failed:" in text
    assert "/tmp/" not in text
    assert "kasb-hwp-" not in text


def test_extract_local_reextracts_ok_hwpx_only_when_asked(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    directory = _saved_item(archive, "40689", [("note.hwpx", "글만 이어붙인 본문", "ok")])
    payload = _hwpx_table()
    (directory / "note.hwpx").write_bytes(payload)
    before = (directory / "item.md").read_bytes()

    def boom(path, timeout=90):
        raise AssertionError("hwp parser should not run")

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", boom)
    kasb_replies.extract_local(archive)
    assert (directory / "item.md").read_bytes() == before
    kasb_replies.extract_local(archive, reextract_hwpx=True)
    text = (directory / "item.md").read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert meta["extract_status"] == "ok"
    assert meta["attachments"][0]["extract_status"] == "hwpx_parsed"
    assert "| 구분 | 값 |" in text
    assert "글만 이어붙인 본문" not in text
    assert (directory / "note.hwpx").read_bytes() == payload
    snapshot = (directory / "item.md").read_bytes()
    kasb_replies.extract_local(archive, reextract_hwpx=True)
    assert (directory / "item.md").read_bytes() == snapshot


def test_extract_local_leaves_failed_pdf_and_missing_hwp(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    pdf = _saved_item(archive, "1", [("note.pdf", "bad pdf", "failed")])
    (pdf / "note.pdf").write_bytes(b"PDF")
    missing = _saved_item(archive, "2", [("gone.hwp", "없음", "partial")])
    before_pdf = (pdf / "item.md").read_bytes()

    def refuse_parser(path, timeout=90):
        raise AssertionError("parser")

    monkeypatch.setattr(kasb_replies.fss_hwp_text, "hwp_file_to_html", refuse_parser)
    kasb_replies.extract_local(archive)
    assert (pdf / "item.md").read_bytes() == before_pdf
    text = (missing / "item.md").read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert meta["attachments"][0]["extract_status"] == "failed"
    assert "missing file" in text
    once = (missing / "item.md").read_bytes()
    kasb_replies.extract_local(archive)
    assert (missing / "item.md").read_bytes() == once


def test_retry_failed_help_mentions_pre_parser_partial(capsys):
    with pytest.raises(SystemExit) as caught:
        crawl_kasb_replies.parse_args(["--help"])
    assert caught.value.code == 0
    assert "파서 이전" in capsys.readouterr().out


def test_kasb_sibling_rev_keeps_raw_and_is_idempotent(tmp_path, capsys):
    archive = tmp_path / "archive"
    item = archive / "40689"
    item.mkdir(parents=True)
    (item / "item.md").write_text("원문\n", encoding="utf-8")
    (item / "note.hwp").write_bytes(b"bin")
    (archive / "manifest.jsonl").write_text('{"seq": "40689"}\n', encoding="utf-8")
    dest = tmp_path / "raw"
    dest.mkdir()
    (dest / "40689.md").write_text("기존 raw\n", encoding="utf-8")
    (dest / "manifest.jsonl").write_text("기존 manifest\n", encoding="utf-8")
    args = ["--archive", str(archive), "--dest", str(dest), "--sibling-rev", "abc1234"]
    assert export_kasb_replies_raw.main(args) == 0
    assert capsys.readouterr().out.strip() == "copied=2 updated=0 skipped=0"
    assert (dest / "40689.md").read_text(encoding="utf-8") == "기존 raw\n"
    assert (dest / "manifest.jsonl").read_text(encoding="utf-8") == "기존 manifest\n"
    assert (dest / "40689.abc1234.md").read_text(encoding="utf-8") == "원문\n"
    assert (dest / "manifest-abc1234.jsonl").read_text(encoding="utf-8") == '{"seq": "40689"}\n'
    assert not (dest / "note.hwp").exists()
    assert export_kasb_replies_raw.main(args) == 0
    assert capsys.readouterr().out.strip() == "copied=0 updated=0 skipped=2"
    (item / "item.md").write_text("새 원문\n", encoding="utf-8")
    assert export_kasb_replies_raw.main(args) == 0
    assert capsys.readouterr().out.strip() == "copied=0 updated=1 skipped=1"
    assert (dest / "40689.abc1234.md").read_text(encoding="utf-8") == "새 원문\n"
    assert (dest / "40689.md").read_text(encoding="utf-8") == "기존 raw\n"
    assert (dest / "manifest.jsonl").read_text(encoding="utf-8") == "기존 manifest\n"


def test_kasb_sibling_rev_rejects_invalid_and_uses_git_head(tmp_path, capsys):
    with pytest.raises(SystemExit) as caught:
        export_kasb_replies_raw.parse_args(["--sibling-rev", "bad rev"])
    assert caught.value.code != 0
    with pytest.raises(SystemExit) as caught:
        export_kasb_replies_raw.parse_args(["--sibling-rev", "a/b"])
    assert caught.value.code != 0
    repo = tmp_path / "repo"
    repo.mkdir()
    sha = _init_git(repo)
    archive = repo / "data"
    folder = archive / "40689"
    folder.mkdir(parents=True)
    (folder / "item.md").write_text("git 원문\n", encoding="utf-8")
    (archive / "manifest.jsonl").write_text("{}\n", encoding="utf-8")
    dest = tmp_path / "raw"
    assert export_kasb_replies_raw.main(
        ["--archive", str(archive), "--dest", str(dest), "--sibling-rev"]
    ) == 0
    assert (dest / f"40689.{sha}.md").read_text(encoding="utf-8") == "git 원문\n"
    assert (dest / f"manifest-{sha}.jsonl").is_file()
    assert not (dest / "40689.md").exists()
    capsys.readouterr()
    missing = tmp_path / "no-git"
    missing.mkdir()
    (missing / "1").mkdir()
    (missing / "1" / "item.md").write_text("x\n", encoding="utf-8")
    outside = tmp_path / "outside"
    assert export_kasb_replies_raw.main(
        ["--archive", str(missing), "--dest", str(outside), "--sibling-rev"]
    ) == 1
    assert capsys.readouterr().err.strip()
    assert not outside.exists() or not list(outside.rglob("*"))
