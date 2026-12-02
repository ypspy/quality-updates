# A+D+E Drive Full-Tree Handoff Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend `export_quarterly_raw` so quarterly/backfill Drive handoff stages one full dest-tree zip + MANIFEST, and fails on unmarked orphans in linked D/E session folders.

**Architecture:** Keep marker-scoped copy in `quarterly_handoff.export_quarter`. Add a post-copy orphan scan over linked `downloads/sanctions/{회차}/` and `downloads/kasb-meetings/…` session dirs. Add `--pack-zip` on the same CLI to write `{YYYY-QN}-raw.zip` + `MANIFEST.md`. Update G8/Automation prompts; no new staging script. Retrofit Drive folders 2025-Q4…2026-Q3 in a separate ops run (no zip commits).

**Tech Stack:** Python 3.11–3.12, pytest, zipfile/stdlib, existing `export_quarterly_raw` / `quarterly_handoff` / `raw_dest`.

**Spec SSOT:** `docs/superpowers/specs/2026-12-02-ade-drive-handoff-design.md` (E1–E8)

## Global Constraints

- B/C out of scope; no `stage_*_drive.py`; no `wiki/`; no bulk `raw/sanctions/` vault copy
- Orphans → `waiting` + report → exit ≠ 0 (never silent include)
- Zip name: `{YYYY-QN}-raw.zip`; supersedes `{YYYY-QN}-hwp-sidecars.zip`
- `docs/` edits → `npm run lint:md`; no secrets; no large binaries in git

### File map

| File | Role |
|------|------|
| Modify `scripts/quarterly_handoff.py` | Linked D/E orphan scan |
| Modify `scripts/export_quarterly_raw.py` | `--pack-zip`; MANIFEST writer |
| Modify `scripts/tests/test_export_quarterly_raw.py` | Orphan + pack-zip contracts |
| Modify `docs/project/raw-cloud-handoff-prompt.md` | Full-tree contract |
| Modify `docs/project/quarterly-automation-prompt.md` | Same |
| Modify `docs/project/backfill-automation-prompt.md` | Same |
| Modify `docs/project/intake-archive.md` | §4.1 full-tree SSOT |
| Modify `docs/project/quarterly-operations-guide.md` | 5a·G8 one-liners |

---

### Task 1: Orphan scan in `quarterly_handoff`

**Files:**

- Modify: `scripts/quarterly_handoff.py`
- Modify: `scripts/tests/test_export_quarterly_raw.py`

- [ ] **Step 1: Write failing tests**

```python
def test_linked_sanctions_folder_orphan_is_waiting(tmp_path):
    # quarter md marks only agenda.pdf under downloads/sanctions/2026-증선위-1차/
    # place orphan decision.pdf in same folder → waiting, exit_code != 0

def test_no_orphan_when_all_session_attachments_marked(tmp_path):
    # every candidate file marked (or is required sidecar / _state) → exit 0
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
cd /agent/repos/quality-updates && source .venv/bin/activate
cd scripts && python -m pytest tests/test_export_quarterly_raw.py -k orphan -v
```

- [ ] **Step 3: Implement orphan scan per spec E3** (ignore `_` state files, README, required sidecars; scan linked D/E folders only)

- [ ] **Step 4: Run tests — expect PASS**

```bash
cd scripts && python -m pytest tests/test_export_quarterly_raw.py -k orphan -v
```

---

### Task 2: `--pack-zip` + MANIFEST on same CLI

**Files:**

- Modify: `scripts/export_quarterly_raw.py`
- Modify: `scripts/tests/test_export_quarterly_raw.py`

- [ ] **Step 1: Write failing tests** for `--pack-zip` writing `{YYYY-QN}-raw.zip` whose members match dest tree, plus `MANIFEST.md` listing counts; refuse pack when waiting ≠ 0

- [ ] **Step 2: pytest — expect FAIL**

- [ ] **Step 3: Implement `--pack-zip <out-dir>`** (no new top-level staging module)

- [ ] **Step 4: pytest — expect PASS**

```bash
cd scripts && python -m pytest tests/test_export_quarterly_raw.py -q
```

---

### Task 3: Living docs / G8 prompts (E6)

**Files:** raw-cloud-handoff, quarterly + backfill automation prompts, intake-archive §4.1, quarterly-operations-guide 5a·G8

- [ ] **Step 1: Replace “prefer one zip of sidecars” with full-tree `{YYYY-QN}-raw.zip` + MANIFEST; document orphan = failure**

- [ ] **Step 2: `npm run lint:md` until clean**

```bash
cd /agent/repos/quality-updates && npm run lint:md
```

---

### Task 4: Verification gate (before claim complete)

- [ ] **Step 1: Full script tests + validate + mkdocs**

```bash
cd /agent/repos/quality-updates && source .venv/bin/activate
cd scripts && python -m pytest tests/test_export_quarterly_raw.py -q
cd .. && python scripts/validate_content.py --strict
mkdocs build --strict
npm run lint:md
```

- [ ] **Step 2: PR body** — scope, commands, no secrets, note E7 retrofit is ops follow-up (not this code PR)

---

### Task 5: Ops retrofit (E7) — after code merges

Not part of the implementation code PR. Separate Cloud/ops run per quarter `2025-Q4` … `2026-Q3`: export Pass → pack-zip → Drive upload; MANIFEST marks old `*-hwp-sidecars.zip` superseded.

- [ ] **Step 1: Checklist per quarter** (Q4, Q1, Q2, Q3) with Drive folder link in run notes only

---

## Revision

| Date | Change |
|------|--------|
| 2026-12-02 | Initial plan paired with ade-drive-handoff design spec. |
