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


def test_convert_hwp_sidecars_cli_timeout_continues_to_next_file(
    tmp_path, monkeypatch, capsys
):
    import subprocess

    first = tmp_path / "slow.hwp"
    second = tmp_path / "next.hwp"
    first.write_bytes(b"OLE")
    second.write_bytes(b"OLE")

    def convert_or_timeout(binary, **kwargs):
        path = Path(binary)
        if path.name == "slow.hwp":
            raise subprocess.TimeoutExpired(cmd="hwp5html", timeout=5)
        out = sidecar_path(path)
        out.write_text("hello world " + ("x" * 80) + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr("convert_hwp_sidecars.write_hwp_sidecar", convert_or_timeout)
    code = main([str(first), str(second)])
    out = capsys.readouterr().out
    assert code == 1
    assert f"fail {first.resolve()}:" in out
    assert "TimeoutExpired" in out or "timed out" in out
    assert f"ok {second.resolve()}" in out
    assert sidecar_path(second.resolve()).is_file()
    assert not sidecar_path(first.resolve()).is_file()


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


_ATTRIBUTE_CONTROL_ERROR = (
    "lxml.etree.XMLSyntaxError: invalid character in attribute value, "
    "line 2, column 503848"
)
_PCDATA_CONTROL_ERROR = (
    "lxml.etree.XMLSyntaxError: PCDATA invalid Char value 1, line 2, column 10"
)


def test_xml_control_char_error_matches_attribute_and_pcdata():
    from crawler.fss_hwp_text import _hwp5html_xml_control_char_error

    assert _hwp5html_xml_control_char_error(_ATTRIBUTE_CONTROL_ERROR)
    assert _hwp5html_xml_control_char_error(_PCDATA_CONTROL_ERROR)
    assert not _hwp5html_xml_control_char_error(
        "lxml.etree.XMLSyntaxError: Opening and ending tag mismatch"
    )
    assert not _hwp5html_xml_control_char_error("PCDATA invalid Char value 1")
    assert not _hwp5html_xml_control_char_error("hwp5html exit 1")


def test_hwp_file_to_html_pcdata_error_uses_sanitized_fallback(tmp_path, monkeypatch):
    from crawler import fss_hwp_text

    src = tmp_path / "note.hwp"
    src.write_bytes(b"OLE")
    seen = {}

    def fail_run(command, cwd, timeout, check, capture_output):
        assert "--html" in command
        assert "hwp5txt" not in " ".join(command)

        class Result:
            returncode = 1
            stderr = _PCDATA_CONTROL_ERROR.encode("utf-8")
            stdout = b""

        return Result()

    def fake_fallback(path, timeout=90):
        seen["path"] = Path(path)
        seen["timeout"] = timeout
        return "<html><body><p>본문 제어문자</p></body></html>"

    monkeypatch.setattr(fss_hwp_text.subprocess, "run", fail_run)
    monkeypatch.setattr(
        fss_hwp_text, "hwp_file_to_html_from_sanitized_xml", fake_fallback
    )
    html = fss_hwp_text.hwp_file_to_html(src, timeout=12)
    assert "본문 제어문자" in html
    assert seen["path"] == src.resolve()
    assert seen["timeout"] == 12


def test_hwp_file_to_html_attribute_error_passes_timeout_to_fallback(
    tmp_path, monkeypatch
):
    from crawler import fss_hwp_text

    src = tmp_path / "note.hwp"
    src.write_bytes(b"OLE")
    seen = {}

    def fail_run(command, cwd, timeout, check, capture_output):
        class Result:
            returncode = 1
            stderr = _ATTRIBUTE_CONTROL_ERROR.encode("utf-8")
            stdout = b""

        return Result()

    def fake_fallback(path, timeout=90):
        seen["timeout"] = timeout
        return "<html><body><p>속성 제어문자</p></body></html>"

    monkeypatch.setattr(fss_hwp_text.subprocess, "run", fail_run)
    monkeypatch.setattr(
        fss_hwp_text, "hwp_file_to_html_from_sanitized_xml", fake_fallback
    )
    html = fss_hwp_text.hwp_file_to_html(src, timeout=45)
    assert "속성 제어문자" in html
    assert seen["timeout"] == 45


def test_hwp_file_to_html_unrelated_xml_error_skips_fallback(tmp_path, monkeypatch):
    from crawler import fss_hwp_text

    src = tmp_path / "note.hwp"
    src.write_bytes(b"OLE")

    def fail_run(command, cwd, timeout, check, capture_output):
        class Result:
            returncode = 1
            stderr = b"lxml.etree.XMLSyntaxError: Opening and ending tag mismatch"
            stdout = b""

        return Result()

    def boom(*_args, **_kwargs):
        raise AssertionError("sanitized fallback must not run")

    monkeypatch.setattr(fss_hwp_text.subprocess, "run", fail_run)
    monkeypatch.setattr(fss_hwp_text, "hwp_file_to_html_from_sanitized_xml", boom)
    with pytest.raises(HwpConvertError, match="Opening and ending tag mismatch"):
        fss_hwp_text.hwp_file_to_html(src, timeout=30)


def test_sanitized_xml_fallback_runs_out_of_process_with_timeout(
    tmp_path, monkeypatch
):
    from crawler import fss_hwp_text

    src = tmp_path / "note.hwp"
    src.write_bytes(b"OLE")
    calls = []

    def tracking_run(
        command, cwd=None, timeout=None, check=False, capture_output=False, **kwargs
    ):
        calls.append(
            {
                "command": list(command),
                "timeout": timeout,
                "cwd": cwd,
            }
        )
        if "--html" in command:
            class Result:
                returncode = 1
                stderr = _PCDATA_CONTROL_ERROR.encode("utf-8")
                stdout = b""

            return Result()
        out = Path(command[-1])
        out.write_text("<html><body><p>우회 변환</p></body></html>", encoding="utf-8")

        class Result:
            returncode = 0
            stderr = b""
            stdout = b""

        return Result()

    monkeypatch.setattr(fss_hwp_text.subprocess, "run", tracking_run)
    html = fss_hwp_text.hwp_file_to_html(src, timeout=33)
    assert "우회 변환" in html
    assert len(calls) == 2
    assert calls[0]["timeout"] == 33
    assert "--html" in calls[0]["command"]
    assert "hwp5txt" not in " ".join(str(part) for part in calls[0]["command"])
    assert calls[1]["timeout"] == 33
    assert "--html" not in calls[1]["command"]
    assert "hwp5txt" not in " ".join(str(part) for part in calls[1]["command"])


def test_sanitized_xml_fallback_timeout_stops_hung_child(tmp_path, monkeypatch):
    import subprocess
    import sys
    import time

    from crawler import fss_hwp_text

    src = tmp_path / "note.hwp"
    src.write_bytes(b"OLE")

    def hang_command(hwp_path, output):
        return [sys.executable, "-c", "import time; time.sleep(30)"]

    monkeypatch.setattr(fss_hwp_text, "sanitized_xml_fallback_command", hang_command)
    started = time.monotonic()
    with pytest.raises((HwpConvertError, subprocess.TimeoutExpired)):
        fss_hwp_text.hwp_file_to_html_from_sanitized_xml(src, timeout=0.4)
    assert time.monotonic() - started < 8
