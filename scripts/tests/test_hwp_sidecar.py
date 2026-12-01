from pathlib import Path
import pytest
from convert_hwp_sidecars import collect_targets, main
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


def _stub_write_hwp_sidecar(monkeypatch):
    def fake(binary: Path, **kwargs):
        out = sidecar_path(binary)
        out.write_text("hello world " + ("x" * 80) + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr("convert_hwp_sidecars.write_hwp_sidecar", fake)


def test_collect_targets_from_directory(tmp_path):
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    hwp = nested / "doc.hwp"
    hwpx = tmp_path / "top.hwpx"
    hwp.write_bytes(b"OLE")
    hwpx.write_bytes(b"ZIP")
    (tmp_path / "skip.txt").write_text("n/a", encoding="utf-8")
    got = collect_targets([tmp_path], repo_root=tmp_path)
    assert got == sorted({hwp.resolve(), hwpx.resolve()})


def test_collect_targets_from_quarterly_md(tmp_path):
    downloads = tmp_path / "downloads"
    downloads.mkdir()
    (downloads / "ifrs.hwpx").write_bytes(b"HWPX")
    md = tmp_path / "2026-07-01_to_2026-09-30.md"
    md.write_text(
        "- [x](http://example)\n"
        "    <!-- source: hwp|downloads/ifrs.hwpx -->\n"
        "    <!-- source: pdf|downloads/ifrs.pdf -->\n",
        encoding="utf-8",
    )
    got = collect_targets([md], repo_root=tmp_path)
    assert got == [downloads.joinpath("ifrs.hwpx").resolve()]


def test_convert_hwp_sidecars_cli_ok(tmp_path, monkeypatch, capsys):
    src = tmp_path / "doc.hwp"
    src.write_bytes(b"OLE")
    _stub_write_hwp_sidecar(monkeypatch)
    code = main([str(src)])
    out = capsys.readouterr().out
    assert code == 0
    assert f"ok {src.resolve()}" in out
    assert sidecar_path(src).is_file()


def test_convert_hwp_sidecars_cli_failure(tmp_path, monkeypatch, capsys):
    src = tmp_path / "bad.hwp"
    src.write_bytes(b"OLE")

    def boom(binary, **kwargs):
        raise HwpConvertError("convert failed")

    monkeypatch.setattr("convert_hwp_sidecars.write_hwp_sidecar", boom)
    code = main([str(src)])
    out = capsys.readouterr().out
    assert code == 1
    assert f"fail {src.resolve()}: convert failed" in out