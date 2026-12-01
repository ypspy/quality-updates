# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import auto_curate
import editor.source_fetch as source_fetch
import fetch_attachments
from crawler.fss_hwp_text import HwpConvertError
from fetch_attachments import needs_attachment_fetch


HTML = """\
<div class="content">
  <a href="https://www.fsc.go.kr/files/notice.pdf">notice.pdf</a>
  <a href="https://www.fsc.go.kr/files/notice.hwp">notice.hwp</a>
  <a href="https://www.fsc.go.kr/files/extra.hwpx">extra.hwpx</a>
</div>
"""

QUARTER = """\
### 금융위원회

#### 보도자료

- (26-03-01) [보도](https://www.fsc.go.kr/no010101/1)
<!-- source: pdf|pending -->

- (26-03-02) [건너뜀](https://www.fsc.go.kr/no010101/2)
<!-- skip -->

- (26-03-03) [링크만](https://www.fsc.go.kr/no010101/3)
<!-- no_summary -->

- (26-03-04) [외부감사 제도 개정](https://www.fsc.go.kr/no010101/4)
"""


def _fake_fetch(calls):
    def fake_fetch(url, **kwargs):
        calls.append(url)
        if url.endswith(".pdf"):
            return url, b"%PDF-1.4\n", "application/pdf", 'attachment; filename="notice.pdf"'
        if url.endswith(".hwpx"):
            return url, b"HWPX-BYTES", "application/octet-stream", 'attachment; filename="extra.hwpx"'
        if url.endswith(".hwp"):
            return url, b"HWP-BYTES", "application/octet-stream", 'attachment; filename="notice.hwp"'
        return url, HTML.encode("utf-8"), "text/html; charset=utf-8", None

    return fake_fetch


def _fake_write_hwp_sidecar(binary, **kwargs):
    path = Path(binary)
    out = Path(str(path) + ".md")
    out.write_text("x" * 80 + "\n", encoding="utf-8")
    return out


def test_needs_attachment_fetch_respects_skip_and_link_only():
    decision = auto_curate.Decision(
        state="needs_summary",
        rule_id="t",
        reason="",
        confidence=1,
        source_type="pdf",
        source_ref="pending",
    )
    assert needs_attachment_fetch({"state": "skip"}, decision) is False
    assert needs_attachment_fetch({"state": "no_summary"}, decision) is False
    assert needs_attachment_fetch({"state": "done"}, decision) is False
    assert needs_attachment_fetch({"state": "needs_summary"}, None) is True
    assert needs_attachment_fetch({"state": "undecided"}, decision) is True
    assert needs_attachment_fetch({"state": "undecided"}, None) is False


def test_run_writes_markers_for_every_attachment(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(source_fetch, "fetch_url", _fake_fetch(calls))
    monkeypatch.setattr("editor.page_attachments.write_hwp_sidecar", _fake_write_hwp_sidecar)
    md_path = tmp_path / "quarter.md"
    md_path.write_text(QUARTER, encoding="utf-8")
    root = tmp_path
    folder = root / "downloads"
    report_path = folder / "fetch-attachments-report.md"

    summary = fetch_attachments.run(md_path, report_path=report_path, root=root, folder=folder)
    body = md_path.read_text(encoding="utf-8")
    assert "<!-- source: pdf|pending -->" not in body
    assert "<!-- source: pdf|downloads/notice.pdf -->" in body
    assert "<!-- source: hwp|downloads/extra.hwpx -->" in body
    assert "<!-- source: hwp|downloads/notice.hwp -->" in body
    assert "<!-- skip -->" in body
    assert "<!-- no_summary -->" in body
    assert "https://www.fsc.go.kr/no010101/2" not in "\n".join(calls)
    assert "https://www.fsc.go.kr/no010101/3" not in "\n".join(calls)
    assert any(url.endswith(".hwp") for url in calls)

    report = report_path.read_text(encoding="utf-8")
    assert "downloads/notice.pdf" in report
    assert "downloads/extra.hwpx" in report
    assert "downloads/notice.hwp" in report
    assert "수동 변환 필요" not in report
    assert "건너뛴 HWP" not in report
    assert "PDF와 같아" not in report
    assert summary.updated == 2

    calls.clear()
    again = fetch_attachments.run(md_path, report_path=report_path, root=root, folder=folder)
    assert again.updated == 0
    assert list(folder.glob("notice*.pdf")) == [folder / "notice.pdf"]
    assert (folder / "notice.hwp").is_file()
    assert (folder / "notice.hwp.md").is_file()
    assert (folder / "extra.hwpx.md").is_file()


def test_main_returns_nonzero_when_sidecar_write_fails(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(source_fetch, "fetch_url", _fake_fetch(calls))

    def fail_sidecar(binary, **kwargs):
        raise HwpConvertError("sidecar too short")

    monkeypatch.setattr("editor.page_attachments.write_hwp_sidecar", fail_sidecar)

    real_run = fetch_attachments.run

    def run_under_tmp(md_path, *, report_path, root, folder):
        folder = tmp_path / "downloads"
        folder.mkdir(parents=True, exist_ok=True)
        return real_run(md_path, report_path=report_path, root=tmp_path, folder=folder)

    monkeypatch.setattr(fetch_attachments, "run", run_under_tmp)
    md_path = tmp_path / "quarter.md"
    md_path.write_text(
        "- (26-03-01) [보도](https://www.fsc.go.kr/no010101/1)\n<!-- source: pdf|pending -->\n",
        encoding="utf-8",
    )
    report_path = tmp_path / "downloads" / "fetch-attachments-report.md"
    code = fetch_attachments.main([
        str(md_path),
        "--report",
        str(report_path),
    ])
    assert code == 1
    assert "sidecar" in report_path.read_text(encoding="utf-8").lower()


def test_page_failure_is_reported_and_does_not_invent_markers(monkeypatch, tmp_path):
    def fake_fetch(url, **kwargs):
        raise ValueError("remote HTTP 500")

    monkeypatch.setattr(source_fetch, "fetch_url", fake_fetch)
    md_path = tmp_path / "quarter.md"
    original = "- (26-03-01) [보도](https://www.fsc.go.kr/no010101/1)\n<!-- source: pdf|pending -->\n"
    md_path.write_text(original, encoding="utf-8")
    report_path = tmp_path / "downloads" / "report.md"
    summary = fetch_attachments.run(
        md_path,
        report_path=report_path,
        root=tmp_path,
        folder=tmp_path / "downloads",
    )
    assert md_path.read_text(encoding="utf-8") == original
    assert summary.updated == 0
    assert "remote HTTP 500" in report_path.read_text(encoding="utf-8")
