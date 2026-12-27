import hashlib
from pathlib import Path
import pytest
from convert_hwp_sidecars import collect_targets, main
from hwp_sidecar import sidecar_path, write_hwp_sidecar
from crawler.fss_hwp_text import HwpConvertError

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Live KASB files that dump a style name containing U+0001. pyhwp writes that
# control character into an XML attribute, and lxml then rejects the dump.
_KASB_XML_CONTROL_HWPS = (
    (
        "kasb_2019_accounting_policy_review.hwp",
        "2dd469bbfc12d13929c97a15de2d218ca2302ee59e5e1d066990794e147f6d71",
        ("회계정책 공시", "검토보고서", "2019. 11"),
    ),
    (
        "kasb_2019_accounting_policy_draft.hwp",
        "6902052360229a5e83b8424fb45983369aca8af6bfc0c6940c416dd193c8e0b5",
        ("회계정책 공시", "검토보고서", "2019. 9. 20."),
    ),
)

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


@pytest.mark.parametrize("filename,sha256,needles", _KASB_XML_CONTROL_HWPS)
def test_kasb_hwp_with_xml_control_char_writes_body_sidecar(
    tmp_path, filename, sha256, needles
):
    pytest.importorskip("hwp5")
    src = tmp_path / filename
    data = (FIXTURES / filename).read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha256
    src.write_bytes(data)
    out = write_hwp_sidecar(src)
    text = out.read_text(encoding="utf-8")
    assert out == sidecar_path(src)
    assert len(text.strip()) >= 80
    for needle in needles:
        assert needle in text


def test_hwp_file_to_html_still_fails_non_ole(tmp_path):
    from crawler.fss_hwp_text import hwp_file_to_html

    src = tmp_path / "bad.hwp"
    src.write_bytes(b"not-a-real-hwp")
    with pytest.raises(HwpConvertError):
        hwp_file_to_html(src, timeout=30)