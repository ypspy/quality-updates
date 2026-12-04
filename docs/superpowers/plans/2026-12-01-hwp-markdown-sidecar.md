# HWP/HWPX Markdown Sidecar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 레인 A–E에서 수신한 `.hwp`/`.hwpx`마다 `fss_hwp_text`로 `{path}.md` sidecar를 쓰고, 요약 완독·vault export가 이를 필수로 쓰며, 실패 시 하드 중단한다.

**Architecture:** 공유 코어 `scripts/hwp_sidecar.py`가 `crawler.fss_hwp_text`만 호출해 sidecar를 원자적으로 쓴다. 각 수집기·`fetch_attachments`·export가 코어를 호출한다. `extract_hwp.py`/`pyhwpx`는 이 파이프라인에서 사용하지 않는다. PDF는 sidecar 대상이 아니다.

**Tech Stack:** Python 3.11–3.12, `pyhwp` (`hwp5html`), BeautifulSoup, pytest, 기존 `scripts/crawler/fss_hwp_text.py`.

## Global Constraints

- Spec SSOT: `docs/superpowers/specs/2026-12-01-hwp-markdown-sidecar-design.md`
- Sidecar 이름: `name.hwp` → `name.hwp.md`, `name.hwpx` → `name.hwpx.md`
- 최소 길이: trim 후 **80자** 미만 = 실패
- 실패 = exit ≠ 0 / 예외 전파. `pending_extract`로 넘기지 않음(신규 하드 게이트 경로)
- Non-goals: COM 워커, SaaS, `source: md` 마커, wiki 자동 작성, PDF→md, `extract_hwp.py` 승격
- `docs/` 변경 후 `npm run lint:md`. 비밀값·대량 바이너리 커밋 금지
- 기존 `_drop_saved_hwp_matching_pdf`(PDF 있으면 HWP 삭제)는 **sidecar 정책과 충돌** → Task 2에서 HWP를 삭제한 뒤에도 변환 기회를 잃지 않도록 동작을 스펙에 맞게 조정(삭제 전에 sidecar 생성, 또는 동일 stem PDF가 있어도 HWP+sidecar 유지—스펙은 원본 HWP 유지이므로 **유지 쪽을 기본**으로 하고 테스트로 고정)

### File map

| File | Role |
|------|------|
| Create `scripts/hwp_sidecar.py` | `write_hwp_sidecar`, `sidecar_path`, `ensure_sidecars_for_sources` |
| Create `scripts/convert_hwp_sidecars.py` | CLI 재변환 |
| Create `scripts/tests/test_hwp_sidecar.py` | 코어·CLI 계약 |
| Modify `scripts/editor/page_attachments.py` | 저장 직후 sidecar; HWP drop 정책 |
| Modify `scripts/fetch_attachments.py` | 실패 시 non-zero |
| Modify `scripts/quarterly_handoff.py` | export 시 sidecar 복사·누락 실패 |
| Modify `scripts/tests/test_export_quarterly_raw.py` | sidecar 기대 |
| Modify `scripts/crawler/fss_replies.py` | 첨부 저장 시 sidecar; hard fail |
| Modify `scripts/crawler/kasb_replies.py` | 동상 |
| Modify D/E 수집 저장 지점 | sanctions / `kasb_meetings` write 직후 |
| Docs | 가이드, Automation 프롬프트, intake-archive, raw handoff, AGENTS/writer 한 줄 |

---

### Task 1: 공유 코어 `hwp_sidecar`

**Files:**

- Create: `scripts/hwp_sidecar.py`
- Create: `scripts/tests/test_hwp_sidecar.py`
- Read-only: `scripts/crawler/fss_hwp_text.py`

**Interfaces:**

- Produces:
  - `sidecar_path(binary: Path) -> Path` — `binary` with suffix extended by `.md` (e.g. `a.hwp` → `a.hwp.md`)
  - `write_hwp_sidecar(binary: Path, *, timeout: float = 90, min_chars: int = 80) -> Path` — writes UTF-8 markdown; raises `fss_hwp_text.HwpConvertError` (or subclass) on failure/empty
  - Does **not** import `extract_hwp`

- [ ] **Step 1: Write failing tests**

```python
# scripts/tests/test_hwp_sidecar.py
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
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
cd /agent/repos/quality-updates && source .venv/bin/activate
cd scripts && python -m pytest tests/test_hwp_sidecar.py -v
```

Expected: FAIL (`ModuleNotFoundError` or import error).

- [ ] **Step 3: Implement `scripts/hwp_sidecar.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
cd scripts && python -m pytest tests/test_hwp_sidecar.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/hwp_sidecar.py scripts/tests/test_hwp_sidecar.py
git commit -m "feat: add hwp_sidecar core using fss_hwp_text"
```

---

### Task 2: 레인 A — `page_attachments` / `fetch_attachments`

**Files:**

- Modify: `scripts/editor/page_attachments.py` (`_store_body` 호출 후 또는 `SavedAttachment` 반환 직전; `_drop_saved_hwp_matching_pdf`)
- Modify: `scripts/fetch_attachments.py` (`run`/`main` exit code)
- Test: `scripts/tests/test_fetch_attachments.py` (기존 HWP 테스트 확장) 및/또는 `test_hwp_sidecar` 통합

**Interfaces:**

- Consumes: `hwp_sidecar.write_hwp_sidecar`
- Produces: HWP/HWPX 저장 시 sidecar 존재; 변환 실패 시 `AttachmentFetchError` 또는 fetch 종료 코드 1
- **HWP drop:** PDF와 stem이 같아도 **HWP 파일을 삭제하지 않는다**(스펙: 원본 유지). `_drop_saved_hwp_matching_pdf`를 no-op이거나 “drop list만 보고, unlink 안 함”으로 바꾸고 테스트를 갱신한다.

- [ ] **Step 1: Failing test — saved hwp gets sidecar; drop no longer unlinks**

기존 `test_fetch_attachments.py`의 HWP 저장 테스트에 assert 추가:

```python
assert (folder / "notice.hwp.md").is_file()
assert (folder / "notice.hwp").is_file()  # not deleted when pdf present
```

(정확한 fixture 이름·폴더는 기존 테스트에 맞출 것.)

- [ ] **Step 2: Run — expect FAIL** (sidecar missing and/or hwp unlinked)

- [ ] **Step 3: Implement**
  - `_store_body` 직후 또는 SavedAttachment 생성 후: `source_type in {"hwp"}` 또는 suffix hwp/hwpx면 `write_hwp_sidecar(path)`
  - `_drop_saved_hwp_matching_pdf`: unlink 제거(또는 함수 deprecated). 마커 병합 로직만 필요하면 PDF 우선 표시는 유지 가능하나 **파일 삭제는 금지**
  - `fetch_attachments.main`: sidecar/`write` 예외 시 return 1

- [ ] **Step 4: pytest 해당 파일 PASS**

- [ ] **Step 5: Commit**

```bash
git add scripts/editor/page_attachments.py scripts/fetch_attachments.py scripts/tests/test_fetch_attachments.py
git commit -m "feat: write HWP sidecars on attachment fetch; keep HWP binaries"
```

---

### Task 3: Export — `quarterly_handoff` copies sidecar

**Files:**

- Modify: `scripts/quarterly_handoff.py` (`_copy_item_files`)
- Modify: `scripts/tests/test_export_quarterly_raw.py`
- Optional helper on `hwp_sidecar`: `require_sidecar(binary: Path) -> Path` raises if missing/short

**Interfaces:**

- For each `hwp`/`hwpx` marker: copy binary (existing) **and** `sidecar_path(binary)`; if sidecar missing → append to `waiting` **and** treat as failure (exit 1). Prefer raising/`missing=True` with message `sidecar missing: …` so dry-run logs show waiting lines for the `.md` name.

- [ ] **Step 1: Extend test** — existing `test_hwp_only_marker_copies_when_file_exists`: also create/write sidecar in setup OR expect export to fail without sidecar; preferred contract: fixture writes sidecar, assert both copied.

```python
(downloads / "only.hwp.md").write_text("x" * 80 + "\n", encoding="utf-8")
# ... export ...
assert (sources / "only.hwp.md").is_file()
```

Add test: hwp present, sidecar absent → `exit_code == 1` and waiting contains `only.hwp.md`.

- [ ] **Step 2: Run — FAIL**

- [ ] **Step 3: Implement copy of sidecar next to binary copy in `_copy_item_files`**

- [ ] **Step 4: PASS**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat: export_quarterly_raw copies HWP markdown sidecars"
```

---

### Task 4: CLI `convert_hwp_sidecars`

**Files:**

- Create: `scripts/convert_hwp_sidecars.py`
- Modify: `scripts/tests/test_hwp_sidecar.py` (CLI smoke with tmp tree)

**Interfaces:**

- CLI: `python scripts/convert_hwp_sidecars.py PATH…` where PATH is file, directory (recursive `*.hwp`/`*.hwpx`), or quarterly `.md` (scan `source` markers)
- Exit 0 only if all conversions succeed; print `ok path` / `fail path: reason`

- [ ] **Step 1–4: TDD CLI** (argparse, call `write_hwp_sidecar`)
- [ ] **Step 5: Commit** `feat: add convert_hwp_sidecars CLI`

---

### Task 5: 레인 B — `fss_replies`

**Files:**

- Modify: `scripts/crawler/fss_replies.py` (`extract_saved` / 첨부 저장 루프 / `extract_local`)
- Modify: related tests under `scripts/tests/test_fss_replies.py`

**Interfaces:**

- After writing attachment bytes to disk, call `write_hwp_sidecar`. On failure: status **failed** (not soft `pending_extract` for new hard-gate path). Align `extract_local` the same way.
- Persist sidecar next to ignored attachments; do not commit `.hwp.md` if gitignore already covers attachments (confirm `.gitignore` / `data/fss-replies/.gitignore` — if only `*.hwp` ignored, add `*.hwp.md` / `*.hwpx.md` or keep ignored via directory rules).
- `export_fss_replies_raw`: copy sidecar alongside when exporting archive files (extend `copy_archive_markdown` or sibling copy).

- [ ] **Step 1: Failing test** — after extract mock success, `path.with_name(path.name + ".md")` or `Path(str(path)+".md")` exists; failure of convert → failed status / non-zero extract_local count
- [ ] **Step 2–4: Implement + PASS**
- [ ] **Step 5: Commit** `feat: FSS replies write HWP sidecars with hard fail`

---

### Task 6: 레인 C — `kasb_replies`

**Files:**

- Modify: `scripts/crawler/kasb_replies.py` (extract paths mirroring B)
- Modify: `scripts/tests/test_kasb_replies.py`
- Modify: `scripts/export_kasb_replies_raw.py` if it only copies `item.md`

Same pattern as Task 5. Sidecar may be **committed** with C attachments (lane C commits binaries)—acceptable per As-Is git boundary; keep sidecars next to attachments.

- [ ] TDD + commit `feat: KASB replies write HWP sidecars with hard fail`

---

### Task 7: 레인 D·E — sanctions / kasb_meetings 저장 훅

**Files:**

- Modify: sanctions download/save path (search `write_bytes` under `scripts/crawler/` / FSC sanctions helpers used by backfill)
- Modify: `scripts/crawler/kasb_meetings.py` (~line where `(folder / item.role / item.saved_name).write_bytes`)
- Add focused tests with tmp_path + monkeypatched `write_hwp_sidecar`

- [ ] After each successful write of `.hwp`/`.hwpx`, call `write_hwp_sidecar`; failure aborts that item/run per collector’s exit contract (non-zero).
- [ ] Commit `feat: D/E collectors write HWP sidecars on save`

---

### Task 8: Docs + 분기 게이트 문구

**Files:**

- Modify: `docs/project/quarterly-operations-guide.md` (첨부 완독 = sidecar; fetch 후 convert 실패 시 중단)
- Modify: `docs/project/quarterly-automation-prompt.md`, `docs/project/backfill-automation-prompt.md`
- Modify: `docs/project/intake-archive.md` (B/C export sidecar)
- Modify: `docs/superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md` (D2 note: hwp/hwpx sidecars required)
- Modify: `AGENTS.md` and/or writer skill one-liner (완독: hwp→sidecar)
- Modify: `TASKS.md` — add T24 (or similar) optional tracking if queue style requires

- [ ] **Step 1: Edit docs** (no TBD)
- [ ] **Step 2:** `npm run lint:md`
- [ ] **Step 3: Commit** `docs: HWP markdown sidecar read/export contracts`

---

### Task 9: 통합 검증

- [ ] `cd scripts && python -m pytest tests/test_hwp_sidecar.py tests/test_fetch_attachments.py tests/test_export_quarterly_raw.py tests/test_fss_replies.py tests/test_kasb_replies.py -q`
- [ ] Broader: `cd scripts && python -m pytest tests/ -q` (fix unrelated failures separately)
- [ ] `npm run lint:md`
- [ ] PR body: scope, gate results, no secrets; note Whale/`pending_whale` deferred to M5 sample review

---

## Spec coverage check

| Spec item | Task |
|-----------|------|
| M1 A–E sidecar hard gate | 2, 5, 6, 7 |
| M2 export original+sidecar | 3, 5–6 export bits |
| M3 docs/skill 완독 | 8 |
| M4 pytest | 1–7, 9 |
| M5 Whale 폐기 | **done** T24 (2026-12-03): live docs/code; records preserved |
| CLI reconvert | 4 |
| No extract_hwp / no COM | 1 Global Constraints |
| Keep HWP binary | 2 drop-policy |
| PDF no sidecar | Global Constraints |

## Placeholder scan

None intended. Implementers must bind exact existing test function names when editing `test_fetch_attachments.py` / sanctions module paths during Task 2/7 (discover with `rg`).
