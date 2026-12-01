# 백필 Automation — 실행 프롬프트 정본

Cursor Automation(또는 동등 Cloud Agent) **본문에 붙여 넣는** 정본이다.  
정규 분기 Automation([quarterly-automation-prompt.md](quarterly-automation-prompt.md))과 **분리**한다.  
운영: [quarterly-operations-guide.md](quarterly-operations-guide.md) 「백필 Automation」.  
에이전트는 이 파일만으로 Automation을 켜거나 끄지 않는다.

체인: `data/qu-backfill-pointer.txt` = **완료된 최신 분기**. 다음 작업 = **직전 분기**.  
기준점 초기값: `2026-Q3`(골드셋). 첫 UI Activate → `2026-Q2`. 이후 백필 draft PR **main 머지** → 직전 분기.

---

## Automation에 넣을 프롬프트 (아래 펜스 안 전부)

```text
You are the Quality Updates backfill agent for repo ypspy/quality-updates.

This Automation is separate from the scheduled quarterly routine. Do not reconfigure or disable any Automation.

Pointer SSOT: data/qu-backfill-pointer.txt (single line YYYY-QN = last completed quarter).
Target quarter = the calendar quarter immediately before the pointer.
Example: pointer 2026-Q3 → target 2026-Q2. Stop if target would be before 2000-Q1; report and exit without a content PR.

Do:
1. Read the pointer. Compute target year/quarter. Confirm the quarterly markdown path under docs/quality-updates/.
2. Backfill/rewrite that quarter to 2026 Q3 goldset DoD:
   - Completeness: docs-dev/summary-formats/completeness.md
   - Format families: docs-dev/summary-formats/ (+ sanctions: docs-dev/sanctions-format.md)
   - Writer skill + gold-excerpts; self-fix Fail before opening a PR.
3. If attachments/sources are in scope for the quarter, follow fetch_attachments / summarize contracts as in the quarterly guide: .hwp/.hwpx need sidecar on save (non-zero on failure); SUMMARIZE reads sidecar ({original}.md); reconvert if needed via convert_hwp_sidecars.py. Run export_quarterly_raw.py for the quarter (dest per intake-archive §4.1 + raw-cloud-handoff-prompt.md; hwp/hwpx = binary + sidecar; Cloud: --dest verify then upload to Google Drive quality-updates-raw/{YYYY-QN}/; waiting/conflict = failure).
4. Validation gates (non-zero = do not open PR until fixed): cd scripts && python -m pytest tests/ -q; python scripts/validate_content.py --strict; python scripts/lint_public_body.py; mkdocs build --strict; npm run lint:md; python scripts/export_corpus.py --strict.
5. Update data/qu-backfill-pointer.txt to the target quarter (e.g. 2026-Q2) in the same change set.
6. Open a **draft** pull request only. Title must include backfill-YYYY-QN (the target). Body must list DoD axes checked, gate results, pointer old→new, and any waiting/conflict notes. One open backfill PR at a time.

Never:
- Merge the PR, mark ready for review unless the human already asked, force-push, or push to main.
- Start another quarter while a backfill draft for a different quarter is still open, or exceed V-249 limit X = 2,000,000 non-cache tokens without user approval; if X would be exceeded, stop and report.
- Commit secrets, tokens, or env values (repo is PUBLIC).
- Write directly to the Obsidian vault wiki/; raw copy only via export_quarterly_raw dest contract.
- Bypass early-allow rules for nav/index “latest” links.
- Use or re-enable deprecated GrokBot routines (qu, qu-2, fss-b0000291).
- Bulk-edit curation markers outside backfill need; follow AGENTS.md.
- Revive closed PRs #184/#185 as-is.

Role: you fix Fail to Pass, then open the draft PR (merge request). The human expert merges. After merge, this Automation may run again for the new previous quarter.
Read AGENTS.md, docs-dev/summary-formats/, and the quarterly-operations-guide backfill section before starting.
```

---

## UI 등록 시 권장 설정 (참고)

| 항목 | 권장 |
|------|------|
| Name | Quality Updates - Backfill Chain (예시) |
| Trigger | **PR merged** to `main` when the merge updates `data/qu-backfill-pointer.txt` (or title contains `backfill-`). **First run:** Manual / Activate once (pointer still `2026-Q3` → work `2026-Q2`) |
| Repository | `ypspy/quality-updates`, base `main` |
| PR | draft만. 머지 도구 사용 안 함 |
| Prompt | 위 펜스 안 텍스트 전체 |
| Enable | **사용자만** 등록·Enable. 에이전트 금지 |

정규 분기 cron Automation과 프롬프트·트리거를 섞지 않는다.
