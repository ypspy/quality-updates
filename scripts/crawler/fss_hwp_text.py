# -*- coding: utf-8 -*-
"""오프라인 HWP/HWPX 본문 추출.

.hwp 는 pyhwp 의 ``hwp5html --html`` 만 쓴다. ``hwp5txt`` 는 쓰지 않는다.
.hwpx 는 ZIP 의 ``Contents/section*.xml`` 에서 문단과 표를 읽는다.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import zipfile
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

# XML 1.0 Char, excluding the C0 controls that pyhwp may copy into attributes.
_XML10_ILLEGAL_RE = re.compile(
    "[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]"
)


class HwpConvertError(RuntimeError):
    """hwp5html 이 실패했거나 HWPX 에서 글을 읽지 못했다."""


def hwp5html_command(hwp_path: Path, output: Path) -> list[str]:
    """``hwp5html --html --output`` 인자. ``hwp5txt`` 는 포함하지 않는다."""
    tail = ["--html", "--output", str(output), str(hwp_path)]
    script = shutil.which("hwp5html")
    if script:
        return [script, *tail]
    return [
        sys.executable,
        "-c",
        "import sys; from hwp5.hwp5html import main; sys.argv = ['hwp5html', *sys.argv[1:]]; main()",
        *tail,
    ]


def strip_xml10_illegal_chars(text: str) -> str:
    """Drop characters that XML 1.0 cannot carry in text or attributes."""
    return _XML10_ILLEGAL_RE.sub("", text or "")


def _hwp5html_xml_control_char_error(detail: str) -> bool:
    if "XMLSyntaxError" not in detail:
        return False
    return "invalid character" in detail or "PCDATA invalid Char value" in detail


def sanitized_xml_fallback_command(hwp_path: Path, output: Path) -> list[str]:
    """Child process that dumps pyhwp XML, strips illegal chars, and writes HTML."""
    return [
        sys.executable,
        "-c",
        (
            "import sys\n"
            "from pathlib import Path\n"
            "from crawler.fss_hwp_text import _hwp_sanitized_xml_to_html_inprocess\n"
            "Path(sys.argv[2]).write_text("
            "_hwp_sanitized_xml_to_html_inprocess(Path(sys.argv[1])), encoding='utf-8')\n"
        ),
        str(hwp_path),
        str(output),
    ]


def _hwp_sanitized_xml_to_html_inprocess(path: Path) -> str:
    """Dump pyhwp XML, strip illegal XML chars, then apply the hwp5html XSLT."""
    import tempfile

    try:
        from hwp5.hwp5html import HTMLTransform
        from hwp5.xmlmodel import Hwp5File
    except ImportError as exc:
        raise HwpConvertError(str(exc)) from exc

    source = Path(path).resolve()
    with tempfile.TemporaryDirectory(prefix="fss-hwp-xml-") as tmp:
        xml_path = Path(tmp) / "hwp5.xml"
        html_path = Path(tmp) / "out.html"
        try:
            with closing(Hwp5File(str(source))) as hwp5file:
                with xml_path.open("wb") as handle:
                    hwp5file.xmlevents().dump(handle)
            cleaned = strip_xml10_illegal_chars(
                xml_path.read_text(encoding="utf-8", errors="replace")
            )
            xml_path.write_text(cleaned, encoding="utf-8")
            transform = HTMLTransform()
            with html_path.open("wb") as handle:
                transform.transform_xhwp5_to_xhtml(str(xml_path), handle)
        except HwpConvertError:
            raise
        except Exception as exc:
            raise HwpConvertError(str(exc) or type(exc).__name__) from exc
        if not html_path.is_file() or html_path.stat().st_size == 0:
            raise HwpConvertError("sanitized hwp5 xml produced no html")
        return html_path.read_text(encoding="utf-8", errors="replace")


def hwp_file_to_html_from_sanitized_xml(path: Path, timeout: float = 90) -> str:
    """Run the sanitized-XML fallback in a child process with ``timeout``.

    ``hwp5html`` fails when a style name, attribute, or body text contains a
    C0 control such as U+0001. The document body is still in the dump.
    """
    import tempfile

    source = Path(path).resolve()
    scripts_dir = Path(__file__).resolve().parent.parent
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        str(scripts_dir) if not existing else str(scripts_dir) + os.pathsep + existing
    )
    with tempfile.TemporaryDirectory(prefix="fss-hwp-xml-") as tmp:
        out = Path(tmp) / "out.html"
        completed = subprocess.run(
            sanitized_xml_fallback_command(source, out),
            cwd=str(scripts_dir),
            timeout=timeout,
            check=False,
            capture_output=True,
            env=env,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or b"").decode(
                "utf-8", "replace"
            ).strip()
            raise HwpConvertError(
                detail or f"sanitized hwp5 xml exit {completed.returncode}"
            )
        if not out.is_file() or out.stat().st_size == 0:
            raise HwpConvertError("sanitized hwp5 xml produced no html")
        return out.read_text(encoding="utf-8", errors="replace")


def hwp_file_to_html(path: Path, timeout: float = 90) -> str:
    """임시 디렉터리에서 hwp5html --html 을 실행하고 HTML 문자열을 돌려준다.

    변환 파일은 임시 디렉터리와 함께 지운다. 아카이브 폴더에는 남기지 않는다.
    hwp5html 이 XML 제어문자 때문에 실패하면 같은 pyhwp 덤프를 정제한 뒤
    hwp5html XSLT 로 다시 HTML 을 만든다. 우회 경로도 같은 timeout 을 쓰고
    별도 프로세스에서 실행한다. 그래도 실패하면 변환 실패다.
    """
    import tempfile

    source = Path(path).resolve()
    with tempfile.TemporaryDirectory(prefix="fss-hwp-") as tmp:
        out = Path(tmp) / "out.html"
        completed = subprocess.run(
            hwp5html_command(source, out),
            cwd=tmp,
            timeout=timeout,
            check=False,
            capture_output=True,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or b"").decode("utf-8", "replace").strip()
            if _hwp5html_xml_control_char_error(detail):
                return hwp_file_to_html_from_sanitized_xml(source, timeout=timeout)
            raise HwpConvertError(detail or f"hwp5html exit {completed.returncode}")
        if not out.is_file():
            raise HwpConvertError("hwp5html produced no html")
        return out.read_text(encoding="utf-8", errors="replace")


def html_to_markdown(html: str) -> str:
    """문단은 문단으로, 표는 마크다운 표로 남긴다. head, style, script 는 버린다."""
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup.find_all(["head", "style", "script"]):
        tag.decompose()
    root = soup.body or soup
    blocks = [block for block in _html_blocks(root) if block.strip()]
    return "\n\n".join(blocks).strip()


def _html_blocks(node) -> list[str]:
    blocks: list[str] = []
    for child in list(getattr(node, "children", []) or []):
        name = getattr(child, "name", None)
        if name is None:
            text = str(child).strip()
            if text:
                blocks.append(text)
            continue
        if name in {"head", "style", "script"}:
            continue
        if name == "table":
            table = _html_table(child)
            if table:
                blocks.append(table)
            continue
        if name in {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"}:
            if child.find("table"):
                blocks.extend(_html_blocks(child))
            else:
                text = " ".join(child.get_text(" ", strip=True).split())
                if text:
                    blocks.append(text)
            continue
        blocks.extend(_html_blocks(child))
    return blocks


def _html_table(table) -> str:
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [_cell_text(cell) for cell in tr.find_all(["th", "td"], recursive=False)]
        if not cells:
            cells = [_cell_text(cell) for cell in tr.find_all(["th", "td"])]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]
    lines = [
        "| " + " | ".join(padded[0]) + " |",
        "| " + " | ".join("---" for _ in padded[0]) + " |",
    ]
    for row in padded[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _cell_text(cell) -> str:
    return " ".join(cell.get_text(" ", strip=True).split()).replace("|", "\\|")


def hwpx_to_text(data: bytes) -> str:
    """HWPX ZIP 의 section XML 에서 ``hp:t`` 와 표 행·셀을 읽는다."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise HwpConvertError(str(exc)) from exc
    blocks: list[str] = []
    with archive:
        for name in _section_names(archive.namelist()):
            try:
                root = ET.fromstring(archive.read(name))
            except ET.ParseError as exc:
                raise HwpConvertError(f"{name}: {exc}") from exc
            blocks.extend(_hwpx_container(root))
    return "\n\n".join(block for block in blocks if block.strip()).strip()


def _section_names(names: list[str]) -> list[str]:
    picked = []
    for name in names:
        parts = name.replace("\\", "/").split("/")
        if len(parts) != 2 or parts[0].lower() != "contents":
            continue
        leaf = parts[1].lower()
        if leaf.startswith("section") and leaf.endswith(".xml"):
            picked.append(name)
    return sorted(picked)


def _local(tag: str) -> str:
    if isinstance(tag, str) and tag.startswith("{") and "}" in tag:
        return tag.split("}", 1)[1]
    return str(tag)


def _hwpx_container(elem) -> list[str]:
    blocks: list[str] = []
    for child in list(elem):
        name = _local(child.tag)
        if name == "p":
            blocks.extend(_hwpx_paragraph(child))
        elif name == "tbl":
            table = _hwpx_table(child)
            if table:
                blocks.append(table)
        else:
            blocks.extend(_hwpx_container(child))
    return blocks


def _hwpx_paragraph(paragraph) -> list[str]:
    blocks: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        text = "".join(buf).strip()
        buf.clear()
        if text:
            blocks.append(text)

    def consume(node) -> None:
        for child in list(node):
            name = _local(child.tag)
            if name == "tbl":
                flush()
                table = _hwpx_table(child)
                if table:
                    blocks.append(table)
                if child.tail:
                    buf.append(child.tail)
                continue
            if name == "t":
                if child.text:
                    buf.append(child.text)
                consume(child)
                if child.tail:
                    buf.append(child.tail)
                continue
            consume(child)
            if child.tail:
                buf.append(child.tail)

    consume(paragraph)
    flush()
    return blocks


def _hwpx_rows(table) -> list:
    rows = []
    for child in list(table):
        name = _local(child.tag)
        if name == "tr":
            rows.append(child)
        elif name != "tbl":
            rows.extend(grand for grand in list(child) if _local(grand.tag) == "tr")
    return rows


def _hwpx_table(table) -> str:
    rows: list[list[str]] = []
    for tr in _hwpx_rows(table):
        cells = []
        for tc in list(tr):
            if _local(tc.tag) != "tc":
                continue
            parts = _hwpx_container(tc)
            text = " ".join(part.replace("\n", " ") for part in parts)
            cells.append(" ".join(text.split()).replace("|", "\\|"))
        if cells:
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]
    lines = [
        "| " + " | ".join(padded[0]) + " |",
        "| " + " | ".join("---" for _ in padded[0]) + " |",
    ]
    for row in padded[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)
