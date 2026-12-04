# TASKS — Quality Updates 작업 큐

상태: `ready` · `blocked` · `paused` · `done` · `optional`
근거는 DECISIONS ID, 사용자 답, PR, HANDOVER를 적는다.
에이전트는 `blocked`/`paused`를 스스로 풀지 않는다.

장기 목표·V-249·머지 규칙은 [AGENTS.md](AGENTS.md)가 원본이다.

---

## 지금 진행 가능

| ID | 목표 | 완료 기준 | 상태 | 근거 |
|----|------|-----------|------|------|
| T10 | 백필 체인(포인터): 2026-Q3 기준 → 직전 분기부터 2000-Q1 | **분기 한 건씩** draft PR(동시 1). 포인터 [`data/qu-backfill-pointer.txt`](data/qu-backfill-pointer.txt) 읽기 → target=직전 분기 → Format·[완결성](docs-dev/summary-formats/completeness.md) Fail **자체 수정** → 포인터를 target으로 갱신 → draft(`backfill-YYYY-QN`). 사용자 머지 → Automation이 다음 분기. X=2M 비캐시 안. **2000-Q1까지 미완** | **ready** | 2026-12-03: main 포인터 `2024-Q4`; [#236](https://github.com/ypspy/quality-updates/pull/236) 머지; 다음 대상 `2024-Q3`; [Backfill Automation](https://cursor.com/automations/43fb5769-ed9a-11f1-a83f-1254d1a6b4db) 런 **RUNNING**. DoD #201–#204. 옛 #184·#185 **폐기** |
| T11 | 정규 분기 루틴 **첫 실행 검증** | Cursor Automation **Activate** 스케줄에 따라 기동 → 가이드 §3(레인 A–E)·draft PR. 첫 대상은 갱신일 지난 분기(예: 2027-01-05 09:00 KST 이후 2026-Q4). 프롬프트·Enable·Slack·이관은 T13·T15·T16·T20 | **ready** | 사용자 2026-11-27: blocked 아님. Automation Activate가 실행. V-031·V-222(시점)는 실행 조건이지 큐 차단 아님 |
| T5 | 린트·형식 잔여 (`trailing_dot_host` 등) | 추가 경고 정리. 본문 대량 재작성은 백필 분기 PR(T10) | optional | #197 도구 개선 완료 |
| T24 | HWP sidecar **M5**: Whale→PDF 운영 폐기 | 소유자 표본 통과 후 살아 있는 문서에서 Whale/`pending_whale` HWP→PDF 루틴 제거. 역사 `docs/project/records/*` 보존 | **optional**(후속) | [sidecar design](docs/superpowers/specs/2026-12-01-hwp-markdown-sidecar-design.md) M5·M1–M4 구현 후. Whale 폐기 **실행은 지금 하지 않음** |

---

## done (최근)

| ID | 목표 | 상태 | 근거 |
|----|------|------|------|
| T23 | 백필 Automation UI 등록·Activate | **done** | 2026-12-03: [Backfill Automation](https://cursor.com/automations/43fb5769-ed9a-11f1-a83f-1254d1a6b4db) Activate 후 체인 생산(#225…#236). T21·T22 done(#213) |
| T21 | 백필 Automation 문서·포인터 | **done** | [#213](https://github.com/ypspy/quality-updates/pull/213) 머지 2026-11-30. 포인터·프롬프트·가이드 §7.2 |
| T22 | Q3 핸드오버 갭 해소 | **done** | 같은 #213. HANDOVER M2/§6/§12 · 분기 체인·DoD·Fail→draft→머지 정합 |
| T1–T4 | gitignore·AGENTS·TASKS·HANDOVER 이관 | done | #191·#190 등 |
| T5 도구 | `lint_public_body` trailing_dot 요약 | done | #197 |
| T6 | pytest 1실패 mock 격리 | done | 스펙 pipeline-contract-sync |
| T15 | 분기 Automation 프롬프트·§7 문서 | done | #195. 정본 [quarterly-automation-prompt.md](docs/project/quarterly-automation-prompt.md) |
| T16 | Automation UI 등록·enable | **done** | 파일럿 **전** Enable. 사용자 확인 2026-11-27. UI: [Quality Updates - Quarterly Routine](https://cursor.com/automations/a821548c-e9f8-11f1-a83f-1254d1a6b4db) |
| T17 | V-249 파일럿 1 (문서 정합) | done | #196 |
| T18 | 입수 아카이브 문서 SSOT (범위 1) | done | #198 |
| T8 | V-249 **전체** 해제 | **done** | 파일럿 #196–#198 + X=2M Tokens + 사용자 `ok` 2026-11-27 |
| T19 | 2026 Q3 요약 형식·완결성 DoD | **done** | #201 스펙 · #202 family DoD·excerpts · #203 Format Fail 반영 · #204 완결성 DoD. **본문 재작성은 T10** (감사만 함) |
| T20 | QU 분기 Automation Slack 알림 | **done** | 사용자 붙임 2026-11-27 (에이전트 bc-01a20b0b). Automation `a821548c-e9f8-11f1-a83f-1254d1a6b4db` Enable 유지. 에이전트는 Automation 재설정하지 않음(AGENTS §0) |
| T13 | Grok Bot deprecated · Cursor Automation 이관 | **done** | 사용자 2026-11-27: GrokBot **deprecated**, 앞으로 사용 안 함. 후속 T15·T16·T20만. `qu`/`qu-2`/`fss-b0000291` 사용·재가동 금지(AGENTS §0·§7) |
| T9 | #184·#185 처분 | **done** | 사용자 승인 2026-11-27: **폐기**(닫기). #184·#185 closed. 머지 안 함. 2011·2010은 T10에서 DoD로 신규 |

---

## blocked / paused

| ID | 목표 | 완료 기준 | 상태 | 근거 |
|----|------|-----------|------|------|
| T7 | `FSS Inspection_Grokbot_MINT/` 처분 | 용량·에이전트 읽기 필요성 보고 후 사용자 결정 → 유지/이전/gitignore | **blocked** | 사용자 답 1. 용량 112M·364파일. 일상 경로 스크립트는 이 폴더를 읽지 않음 |
| T12 | 장기 목표 1 완료 | 무인 파이프라인 4회 + 2025→2000 백필 + 2026Q3 골드셋 **형태 적용** | **blocked**(장기) | V-205. 형태 **기준**(DoD)은 T19 done. 적용·백필·무인 4회는 미완 |
| T14 | 품질관리감리 자동 파이프라인·백필 | — | **blocked**(비대상) | 장기 목표 「지금 하지 않는 것」 |

---

## 참고 (비큐)

- 랩탑 `C:\dev\quality-updates`: `fix/sanction-kale-handoff-format` @ `4cfc3561`. untracked `summary_bench/` HTML 4개(각 ~660–680KB). 저장소 테스트는 `fixtures/fss_reply_*.html`만 사용.
- 제재 969 정본: 박스 `/workspace/qu-collect/downloads/sanctions/` (저장소 밖).
- `summary_bench/`: 이 clone에는 없음. 테스트 의존 없음 → `.gitignore`에 추가(실수 커밋 방지).
- V-249 1파 한도: **X = 2,000,000 비캐시 Tokens** (AGENTS.md §0).
- DoD 감사(콘텐츠 미수정): Format Fail ~269 / 완결성 Fail ~1354 (2012–2026 Q3). 해소는 T10 **분기** 체인 PR.
- 백필 기준점(골드셋): `2026-Q3`. 라이브 포인터 main=`2024-Q4`(다음 `2024-Q3`). 정규 분기 Automation(`a821548c-…`)과 백필 Automation(`43fb5769-…`, T23 **done**)은 분리.
- 2026-Q3 골드셋: Format Pass. Completeness 큐레이션 잔차 9는 본문 편입·요약으로 해소(브랜치 `cursor/q3-2026-rewrite-5155`). Raw 핸드오프 D1–D6: 스펙·게이트·pytest Pass. Cloud에서 첨부 재수신·HWP 사이드카·마커 정정 후 `export_quarterly_raw` **D2 waiting=0**(2026-12-01).
- 작성 Fail → 머지 검토 전 Agent 자체 수정. 독립 리뷰는 Pass/Fail 기록만(AGENTS §6.3).
