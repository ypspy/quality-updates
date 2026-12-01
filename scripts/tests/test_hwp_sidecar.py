from pathlib import Path
import pytest
from hwp_sidecar import sidecar_path, write_hwp_sidecar
from crawler.fss_hwp_text import HwpConvertError

def test_sidecar_path_appends_md():
    assert sidecar_path(Path("downloads/a.hwp")) == Path("downloads/a.hwp.md")
    assert sidecar_path(Path("x/y.hwpx")) == Path("x/y.hwpx.md")

def test_write_hwp_sidecar_writes_md(tmp_path, monkeypatch):
    src = tmp_path / "doc.hwp"
    src.write_bytes(b"OLE")
    def fake_html(path, timeout=90):
        return "<html><body><p>hello world " + ("x" * 80) + "</p></body></html>"
    monkeypatch.setattr("hwp_sidecar.hwp_file_to_html", fake_html)
    monkeypatch.setattr(
        "hwp_sidecar.html_to_markdown",
        lambda html: "hello world " + ("x" * 80),
    )
    out = write_hwp_sidecar(src)
    assert out == tmp_path / "doc.hwp.md"
    assert out.read_text(encoding="utf-8").strip().__len__() >= 80

def test_write_hwp_sidecar_rejects_short(tmp_path, monkeypatch):
    src = tmp_path / "doc.hwp"
    src.write_bytes(b"OLE")
    monkeypatch.setattr("hwp_sidecar.hwp_file_to_html", lambda *a, **k: "<p>x</p>")
    monkeypatch.setattr("hwp_sidecar.html_to_markdown", lambda html: "short")
    with pytest.raises(HwpConvertError):
        write_hwp_sidecar(src)