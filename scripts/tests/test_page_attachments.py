# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import editor.config as editor_config
import editor.page_attachments as page_attachments
import editor.source_fetch as source_fetch
from editor.page_attachments import (
    DiscoveredAttachment,
    SavedAttachment,
    _drop_saved_hwp_matching_pdf,
    prefer_pdf_over_hwp,
)


@pytest.fixture(autouse=True)
def stub_hwp_sidecar(monkeypatch):
    def fake_write(binary, **kwargs):
        path = Path(binary)
        out = Path(str(path) + ".md")
        out.write_text("x" * 80 + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr("editor.page_attachments.write_hwp_sidecar", fake_write)


def _item(name: str, title: str | None = None, url: str | None = None) -> DiscoveredAttachment:
    return DiscoveredAttachment(
        kind="http",
        url=url or f"https://www.fsc.go.kr/files/{name}",
        filename_hint=name,
        title=title if title is not None else name,
    )


def test_drop_saved_hwp_matching_pdf_never_unlinks(tmp_path):
    hwp = tmp_path / "notice.hwp"
    pdf = tmp_path / "notice.pdf"
    hwp.write_bytes(b"HWP")
    pdf.write_bytes(b"%PDF")
    saved = [
        SavedAttachment(source_type="pdf", ref="downloads/notice.pdf", name="notice.pdf", path=pdf),
        SavedAttachment(source_type="hwp", ref="downloads/notice.hwp", name="notice.hwp", path=hwp),
    ]
    kept, dropped = _drop_saved_hwp_matching_pdf(saved)
    assert len(kept) == 2
    assert dropped == ["notice.hwp"]
    assert hwp.is_file()
    assert pdf.is_file()


def test_prefer_pdf_over_hwp_keeps_every_attachment():
    kept, skipped = prefer_pdf_over_hwp([
        _item("보도자료.pdf"),
        _item("보도자료.hwp"),
        _item("보도자료.hwpx"),
    ])
    assert [item.filename_hint for item in kept] == [
        "보도자료.pdf",
        "보도자료.hwp",
        "보도자료.hwpx",
    ]
    assert skipped == []


def test_fetch_downloads_matching_hwp_and_pdf(monkeypatch, tmp_path):
    html = """\
<div class="content">
  <a href="https://www.fsc.go.kr/files/notice.pdf">notice.pdf</a>
  <a href="https://www.fsc.go.kr/files/notice.hwp">notice.hwp</a>
  <a href="https://www.fsc.go.kr/files/extra.hwpx">extra.hwpx</a>
</div>
"""
    calls = []

    def fake_fetch(url, **kwargs):
        calls.append(url)
        if url.endswith(".pdf"):
            return url, b"%PDF-1.4\n", "application/pdf", 'attachment; filename="notice.pdf"'
        if url.endswith(".hwpx"):
            return url, b"HWPX-BYTES", "application/octet-stream", 'attachment; filename="extra.hwpx"'
        if url.endswith(".hwp"):
            return url, b"HWP-BYTES", "application/octet-stream", 'attachment; filename="notice.hwp"'
        return url, html.encode("utf-8"), "text/html; charset=utf-8", None

    monkeypatch.setattr(source_fetch, "fetch_url", fake_fetch)
    root = tmp_path
    folder = root / "downloads"
    result = page_attachments.fetch_page_attachments(
        "https://www.fsc.go.kr/no010101/1",
        root=root,
        folder=folder,
    )
    assert result.ok is True
    names = [item.name for item in result.attached]
    assert names == ["notice.pdf", "notice.hwp", "extra.hwpx"]
    assert result.skipped_hwp == []
    assert any(call.endswith(".hwp") for call in calls)
    assert (folder / "notice.pdf").is_file()
    assert (folder / "notice.hwp").is_file()
    assert (folder / "extra.hwpx").is_file()
    assert (folder / "notice.hwp.md").is_file()
    assert (folder / "extra.hwpx.md").is_file()


def test_content_disposition_keeps_hwp_with_matching_pdf(monkeypatch, tmp_path):
    html = """\
<div class="bd-view">
  <a href="https://www.fss.or.kr/fss/bbs/download.do?fileSn=1">첨부</a>
  <a href="https://www.fss.or.kr/fss/bbs/download.do?fileSn=2">첨부</a>
</div>
"""

    def fake_fetch(url, **kwargs):
        if "fileSn=1" in url:
            return url, b"%PDF-1.4\n", "application/pdf", 'attachment; filename="같은문서.pdf"'
        if "fileSn=2" in url:
            return url, b"HWP-BYTES", "application/octet-stream", 'attachment; filename="같은문서.hwp"'
        return url, html.encode("utf-8"), "text/html", None

    monkeypatch.setattr(source_fetch, "fetch_url", fake_fetch)
    root = tmp_path
    folder = root / "downloads"
    result = page_attachments.fetch_page_attachments(
        "https://www.fss.or.kr/fss/bbs/B0000188/view.do?nttId=9",
        root=root,
        folder=folder,
    )
    assert [item.name for item in result.attached] == ["같은문서.pdf", "같은문서.hwp"]
    assert result.skipped_hwp == []
    assert (folder / "같은문서.pdf").is_file()
    assert (folder / "같은문서.hwp").is_file()


def test_download_page_attachments_route(monkeypatch, tmp_path):
    import editor.app as editor_app

    html = '<div class="content"><a href="https://www.fsc.go.kr/files/a.pdf">a.pdf</a><a href="https://www.fsc.go.kr/files/a.hwp">a.hwp</a></div>'

    def fake_fetch(url, **kwargs):
        if url.endswith(".hwp"):
            return url, b"HWP-BYTES", "application/octet-stream", 'attachment; filename="a.hwp"'
        if url.endswith(".pdf"):
            return url, b"%PDF-1.4\n", "application/pdf", 'attachment; filename="a.pdf"'
        return url, html.encode("utf-8"), "text/html", None

    monkeypatch.setattr(editor_config, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(editor_config, "load_config", lambda: {"downloads_folder": "downloads/"})
    monkeypatch.setattr(source_fetch, "fetch_url", fake_fetch)
    client = editor_app.app.test_client()
    resp = client.post("/api/source/download_page_attachments", json={"url": "https://www.fsc.go.kr/no010101/8"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["attached"] == [
        {"type": "pdf", "ref": "downloads/a.pdf", "name": "a.pdf"},
        {"type": "hwp", "ref": "downloads/a.hwp", "name": "a.hwp"},
    ]
    assert data["skipped_hwp"] == []
    assert (tmp_path / "downloads" / "a.pdf").is_file()
    assert (tmp_path / "downloads" / "a.hwp").is_file()


def test_hml_saved_without_hwp_sidecar(monkeypatch, tmp_path):
    sidecar_calls = []

    def track_write(binary, **kwargs):
        sidecar_calls.append(binary)
        raise AssertionError("write_hwp_sidecar must not run for .hml")

    monkeypatch.setattr("editor.page_attachments.write_hwp_sidecar", track_write)
    root = tmp_path
    folder = root / "downloads"
    saved = page_attachments._save_download(
        "https://example.com/doc.hml",
        b"HML-BYTES",
        "application/octet-stream",
        'attachment; filename="doc.hml"',
        root=root,
        folder=folder,
        filename_hint="doc.hml",
    )
    assert saved.source_type == "hwp"
    assert saved.name == "doc.hml"
    assert sidecar_calls == []
    assert (folder / "doc.hml").is_file()
    assert not (folder / "doc.hml.md").exists()
