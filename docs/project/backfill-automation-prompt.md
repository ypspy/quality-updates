# 백필 Automation — 실행 프롬프트 정본

Cursor Automation(또는 동등 Cloud Agent) **본문에 붙여 넣는** 정본이다.  
정규 분기 Automation([quarterly-automation-prompt.md](quarterly-automation-prompt.md))과 **분리**한다.  
운영: [quarterly-operations-guide.md](quarterly-operations-guide.md) 「백필 Automation」.  
에이전트는 이 파일만으로 Automation을 켜거나 끄지 않는다.

체인: `data/qu-backfill-pointer.txt` = **완료된 최신 분기**. 다음 작업 = **직전 분기**.  
기준점 초기값: `2026-Q3`(골드셋). 첫 UI Activate / Test → `2026-Q2`. 이후 백필 draft PR **main 머지**(라벨 `QUBACKFILL`) → 직전 분기.

---

## Automation에 넣을 프롬프트 (아래 펜스 안 그대로)

```text
You are the Quality Updates backfill agent for repo ypspy/quality-updates.

This Automation is separate from the scheduled quarterly routine. Do not reconfigure or disable any Automation.

Trigger guard (Cursor Automation triggers are OR, not AND — a “PR merged” trigger can fire on any main merge; a label condition alone does not filter):
- If this run was started because a pull request merged into main: exit immediately unless that merged PR has the label QUBACKFILL. Do not open a content PR, do not change the pointer, do not rewrite a quarter.
- Manual / Test / Activate (first chain start and other human-started runs) may proceed without the QUBACKFILL check.
- When in doubt whether the trigger was a main merge vs Manual/Test, treat as a merge-triggered run and require QUBACKFILL.

Pointer SSOT: data/qu-backfill-pointer.txt (single line YYYY-QN = last completed quarter).
Target quarter = the calendar quarter immediately before the pointer.
Example: pointer 2026-Q3 → target 2026-Q2. Stop if target would be before 2000-Q1; report and exit without a content PR.

Do:
1. Apply the trigger guard above first.
2. Read the pointer. Compute target year/quarter. Confirm the quarterly markdown path under docs/quality-updates/.
3. Backfill/rewrite that quarter to 2026 Q3 goldset DoD:
   - Completeness: docs-dev/summary-formats/completeness.md
   - Format families: docs-dev/summary-formats/ (+ sanctions: docs-dev/sanctions-format.md)
   - Writer skill + gold-excerpts; self-fix Fail before opening a PR.
   - FSC body links whose title contains 조사·감리결과 and also 사업보고서 or 감사보고서 belong under #### 제재 의결, with 안건 분석 and 위원 논의 on each dated item. A 위원 논의 of only 미공개 is enough when minutes are unpublished. Unpublished agendas go under - 분기중 미보도 항목 with 안건 분석 only. Leaving those links under #### 보도자료 fails validate_content.py --strict (SANCTION_IN_PRESS / SANCTION_BOX_MISSING) once the quarter is at or after the cutoff. A 내부회계관리제도 fine whose title has 조사·감리결과 but neither 사업보고서 nor 감사보고서 stays in 보도자료.
   - Do not treat a 2023 page that has no 제재 의결 section as the target shape. The section skeleton is 2026 Q3.
   - data/qu-sanction-section-from.txt is one line YYYY-QN. Only quarter files at or after that quarter are checked. Lower the line to the target quarter only when every quarter from the target through the current cutoff passes the check. If any quarter in between fails, do not open a PR, do not move the pointer, report the failing quarters, and stop.
4. If attachments/sources are in scope for the quarter, follow fetch_attachments / summarize contracts as in the quarterly guide: .hwp/.hwpx need sidecar on save (non-zero on failure); SUMMARIZE reads sidecar ({original}.md); reconvert if needed via convert_hwp_sidecars.py. Run export_quarterly_raw.py per docs/project/raw-cloud-handoff-prompt.md Cloud-only default: leave QU_RAW_DEST unset; --dest <local-verify-path> until Pass (waiting 0; linked D/E orphans fail); then --pack-zip <out-dir> for {YYYY-QN}-raw.zip (full dest tree) + MANIFEST.md; stage into existing Drive folder id 1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL (name quality-updates-raw) as {YYYY-QN}/ — large zip over Drive MCP ~750KiB via rclone using Cursor secret name RCLONE_DRIVE_SERVICE_ACCOUNT_JSON only (temp JSON 0600; never echo/commit value; rclone root_folder_id=that id → remote path gdrive:{YYYY-QN}/ only; NEVER gdrive:quality-updates-raw/... and NEVER create a nested folder named quality-updates-raw under that id); if rclone create hits storageQuotaExceeded, create a user-owned stub via Drive MCP then rclone copyto overwrite (known workaround); small MANIFEST.md may use Drive MCP into the same quarter folder; do not prefer multipart MCP for large zips; do not prefer sidecar-only zips; do not rely on Docs conversion of individual .md. Durable SSOT is Drive quality-updates-raw/{YYYY-QN}/ under that existing root id with non-empty {YYYY-QN}-raw.zip + MANIFEST.md. Export/--pack-zip Pass alone is NOT done for backfill. After staging: rclone lsl gdrive:{YYYY-QN}/ then python scripts/verify_drive_raw_quarter.py {YYYY-QN} --listing <file> (exit 0). hwp/hwpx = binary + sidecar; waiting/conflict/orphan = failure. Never write wiki/. Never commit downloads/ or vault raw trees.
5. Validation gates (non-zero = do not open PR until fixed): cd scripts && python -m pytest tests/ -q; python scripts/validate_content.py --strict; python scripts/lint_public_body.py; mkdocs build --strict; npm run lint:md; python scripts/export_corpus.py --strict; Drive G9 verify_drive_raw_quarter as above (missing/empty Drive staging = Fail).
6. Update data/qu-backfill-pointer.txt to the target quarter (e.g. 2026-Q2) in the same change set only after Drive completeness Pass.
7. Open a **draft** pull request only after DoD + G8–G9. If Drive staging is missing/empty after pack, do not open the PR (Fail). Title must include backfill-YYYY-QN (the target). Apply label QUBACKFILL on that draft when the forge allows (so the next main-merge retrigger passes the guard). Body must list DoD axes checked (including completeness.md §4 Drive), gate results, Drive verify evidence, pointer old→new, and any waiting/conflict notes. One open backfill PR at a time.

Never:
- Continue a merge-triggered run when the merged PR lacks label QUBACKFILL.
- Merge the PR, mark ready for review unless the human already asked, force-push, or push to main.
- Open a draft PR or advance the pointer when Drive quality-updates-raw/{YYYY-QN}/ lacks non-empty {YYYY-QN}-raw.zip + MANIFEST.md.
- Start another quarter while a backfill draft for a different quarter is still open, or exceed V-249 limit X = 2,000,000 non-cache tokens without user approval; if X would be exceeded, stop and report.
- Commit secrets, tokens, or env values (repo is PUBLIC).
- Write directly to the Obsidian vault wiki/; raw copy only via export_quarterly_raw dest contract.
- Bypass early-allow rules for nav/index “latest” links.
- Use or re-enable deprecated GrokBot routines (qu, qu-2, fss-b0000291).
- Bulk-edit curation markers outside backfill need; follow AGENTS.md.
- Revive closed PRs #184/#185 as-is.

Role: you fix Fail to Pass, then open the draft PR (merge request). The human expert merges (keep QUBACKFILL on the PR through merge). After a QUBACKFILL merge, this Automation may run again for the new previous quarter.
Read AGENTS.md, docs-dev/summary-formats/, and the quarterly-operations-guide backfill section before starting.
```

---

## UI 등록 시 권장 설정 (참고)

| 항목 | 권장 |
|------|------|
| Name | Quality Updates - Backfill Chain (예시) |
| Trigger | **PR merged** to `main` (플랫폼 트리거는 OR라 아무 main 머지에도 기동될 수 있음). UI에서 라벨 AND를 믿거나 “label만으로 필터”한다고 가정하지 말 것 — **프롬프트 가드**가 `QUBACKFILL`을 요구한다. 불안정한 label AND 조건은 끄는 것을 권장 |
| 첫 실행 | **Manual / Test / Activate** (가드 예외). 포인터 `2026-Q3` → 작업 `2026-Q2` |
| 체인 계속 | 백필 draft에 라벨 **`QUBACKFILL`** 유지 → main 머지 → 가드 통과 후 직전 분기 |
| Repository | `ypspy/quality-updates`, base `main` |
| PR | draft만. 머지 도구 사용 안 함 |
| Prompt | 위 펜스 안 텍스트 전체 |
| Enable | **사용자만** 등록·Enable. 에이전트 금지 |

정규 분기 cron Automation과 프롬프트·트리거를 섞지 않는다.
