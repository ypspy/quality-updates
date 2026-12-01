"""Write markdown sidecars for HWP/HWPX using fss_hwp_text only."""
from __future__ import annotations

from pathlib import Path

from crawler.fss_hwp_text import (
    HwpConvertError,
    html_to_markdown,
    hwp_file_to_html,
    hwpx_to_text,
)

MIN_CHARS = 80
_HWP_SUFFIXES = {".hwp", ".hwpx"}


def sidecar_path(binary: Path) -> Path:
    return Path(str(binary) + ".md")


def write_hwp_sidecar(
    binary: Path, *, timeout: float = 90, min_chars: int = MIN_CHARS
) -> Path:
    path = Path(binary)
    if not path.is_file():
        raise HwpConvertError(f"missing file: {path}")
    suffix = path.suffix.lower()
    if suffix not in _HWP_SUFFIXES:
        raise HwpConvertError(f"unsupported suffix: {suffix}")
    if suffix == ".hwpx":
        text = hwpx_to_text(path.read_bytes())
    else:
        text = html_to_markdown(hwp_file_to_html(path, timeout=timeout))
    cleaned = (text or "").strip()
    if len(cleaned) < min_chars:
        raise HwpConvertError(f"sidecar too short ({len(cleaned)} < {min_chars}): {path.name}")
    out = sidecar_path(path)
    out.write_text(cleaned + "\n", encoding="utf-8")
    return out