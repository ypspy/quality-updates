# 분기 운영 작업지시서

**대상**: Quality Updates 정규 분기 운영 (Cursor 유일 실행안)
**버전**: 2026-11
**관련 문서**: [README.md](../../README.md), [CONTRIBUTING.md](../../CONTRIBUTING.md),
[editor-curation-workflow.md](editor-curation-workflow.md),
[quality-updates-writer 스킬](../../.claude/skills/quality-updates-writer/SKILL.md),
[sanctions-format.md](../../docs-dev/sanctions-format.md),
[kasb-meetings-collector.md](kasb-meetings-collector.md),
스펙 [cursor-quarterly-routine-design](../superpowers/specs/2026-11-26-cursor-quarterly-routine-design.md)

---

## 1. 목적

금융당국(FSS, FSC, KICPA, KASB) 보도·공지·질의회신·제재·회의록 공개분을 분기 단위로 입수·선별·요약한 뒤 공개 사이트에 반영한다.

본 문서는 **Cursor Agent가 실행**하고 **전문가가 최종 머지만 승인**하는 정규 분기 루틴의 정본이다. GrokBot(`qu` 등)은 **deprecated**이며 사용하지 않는다.

---

## 2. 역할

| 역할 | 담당 | 책임 |
|------|------|------|
| **Agent** | Cursor | 수집·**큐레이션**·요약·nav 초안·배포 전처리·**draft PR** |
| **전문가** | 사용자 | **최종 배포 전 `main` 머지 결정만** |
| **시스템** | 스크립트·CI | 게이트 (validate, lint_public_body, pytest, mkdocs, lint:md, corpus) |

**원칙**

- Agent는 원문에서 확인된 내용만 요약한다 (스킬 RIGID). 추정·보완 금지.
- 전문가에게 단계별 큐레이션·요약 사실 검증을 필수 칸으로 두지 않는다. 필수 칸은 **머지 결정**뿐이다.
- 파이프라인은 볼트에 직접 쓰지 않는다.
- 제재·요약·회의록·편집기 마커 **형식**은 이 가이드에 장문으로 두지 않는다. 위 관련 문서·스킬을 본다.

---

## 3. 정규 분기 루틴 — Cursor

시점: **분기 다음 달 5일 09:00 KST 이후**. 그 전 `crawl.py`는 해당 분기를 종료 코드 2로 거절한다. nav/index 최신 링크도 그 전 금지. 예외는 `data/qu-early-allow.txt` 표준 경로만.

### 3.1 당일 체크리스트

각 행: 단계 · 레인 · 담당 · 핵심 · 완료 신호.

| # | 단계 | 레인 | 담당 | 핵심 | 완료 신호 |
|---|------|------|------|------|-----------|
| 0 | 시점·대상 분기 | A | Agent | 달력으로 `--year`/`--quarter` 확정 | 대상 분기 확정 |
| 1 | 보도·공지 수집 | A | Agent | `crawl.py --dry-run` 권장 후 `--year/--quarter` | 표준 경로 md |
| 1b | 금감원 질의회신 | B | Agent | `crawl_fss_replies.py --limit 1` → 전량 | `data/fss-replies/` |
| 1c | 회계기준원 질의회신 | C | Agent | `crawl_kasb_replies.py` (증분·실패 재시도는 기존 CLI) | `data/kasb-replies/` |
| 1d | 제재 안건·의사록 (공개분) | D | Agent | 당일까지 공개된 금융위·증선위 안건·의결서·의사록 입수·연결 (`downloads/sanctions`, `attach_sanction_minutes` 등). **미공개 의사록은 당일 강제하지 않음** | 회차 폴더·분기 md 반영 |
| 1d′ | 직전 분기 D 미공개분 보완 | D | Agent | **이번 루틴에서** 직전 분기 문서의 미공개였던 의사록·안건을 재조회해 보완 | 직전 분기 md/첨부 갱신 |
| 1e | 회의록 (공개분) | E | Agent | 당일까지 공개된 회계기준위·자문위 등 회의록 입수 (`kasb_meetings` 등). 상세는 [kasb-meetings-collector.md](kasb-meetings-collector.md) | 수집물·draft PR |
| 2 | 큐레이션·첨부 | A | Agent | 스킵·출처. 요약 대상은 `fetch_attachments.py`(또는 편집기)로 **페이지 첨부 전부** 수신·source 마커. `.hwp`/`.hwpx`는 저장 직후 **마크다운 sidecar**(`{원본}.md`)까지 쓴다 — 변환 실패(exit ≠ 0)면 **루틴 중단** | 마커·downloads·`*.hwp.md` |
| 3 | 요약 | A | Agent | `quality-updates-writer` SUMMARIZE: 첨부 **완독** 후 요약. `hwp`/`hwpx` 마커는 sidecar 본문으로 완독 (당일 반영된 D·E 공개분 포함) | note 블록 |
| 4 | nav/index | A | Agent | 갱신일 이후 초안, 자동 머지 없음 | draft PR에 포함 |
| 5 | 배포 전처리 | A | Agent | `prepare_deploy`, `export_corpus --strict`, 게이트 | CI + corpus · **draft PR** |
| 5a | 볼트/클라우드 raw 핸드오프 | A | Agent | `export_quarterly_raw.py` (`raw_dest`: `QU_RAW_DEST`→`/{YYYY-QN}/` 또는 `--dest`; [intake-archive §4.1](intake-archive.md), [raw-cloud-handoff-prompt.md](raw-cloud-handoff-prompt.md)). 마커 첨부 전부(A+linked D/E). `hwp`/`hwpx` = 바이너리+sidecar. Pass 후 `--pack-zip` → Drive `{YYYY-QN}-raw.zip`+`MANIFEST.md`(비empty). 대용량 zip(Drive MCP ~750KiB 초과)은 rclone + Cursor secret 이름 `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON`(값 금지); `storageQuotaExceeded`면 MCP stub 후 rclone `copyto`. 작은 MANIFEST는 Drive MCP 허용. Linked D/E orphan·`waiting`/`conflict` → 중단. **export Pass ≠ done** — Drive 검증(G9)까지 | stdout `dest`/`copied`/… |
| 5b | 머지·배포 | — | 전문가 | **최종 배포 전 PR 머지 결정만** | Render |

루틴 표 밖(한 줄·링크만): B0000291 **주간**.

**첨부 완성 요건 (레인 A–E):** 모든 첨부 수신 → 끝까지 읽기 → 요약. `.hwp`/`.hwpx`는 수신 직후 `fss_hwp_text` 기반 sidecar(`…/name.hwp.md` 등)가 있어야 하며, sidecar 생성 실패(exit ≠ 0)면 요약·export로 넘기지 않는다. 완독은 sidecar 본문(마커 경로 + `.md`). Whale HWP→PDF·`pending_whale` PDF 대기는 **운영 폐기**(T24/M5). 일부만 받거나 일부만 읽고 요약하지 않는다. 계약: [HWP 마크다운 sidecar](../superpowers/specs/2026-12-01-hwp-markdown-sidecar-design.md).

### 3.2 D·E 타이밍

- **D:** 당일 = 그 시점까지 공개된 제재 자료 입수. 늦게 공개되는 의사록 등은 **다음 분기 루틴의 1d′**에서 직전 분기를 보완한다.
- **E:** 당일까지 **공개분**만 입수. 미공개분은 이후 루틴에서 같은 방식으로 이어서 받는다.
- E: `scripts/crawler/kasb_meetings.py`는 인자가 없으면 안내 후 끝난다. 실수집은 승인 전이다. 연속 HTTP 간격은 `--delay`(기본 0.3초)이고 `--dry-run`에는 적용하지 않는다. 상세: [kasb-meetings-collector.md](kasb-meetings-collector.md).

### 3.3 과거분·누적 아카이브

분기마다 “그 분기 DB”를 새로 만들지 않는다. 1b–1e는 **누적 저장소에 키가 있으면 skip**, 없으면(또는 실패 재시도면) 추가한다.

**정본:** [intake-archive.md](intake-archive.md) (레인 B–E 경로·키·git·볼트·상세 링크).

| 레인 | 누적 위치 | git | skip/증분 |
|------|-----------|-----|-----------|
| B | `data/fss-replies/{board}/{nttId}/` + `manifest.jsonl` | `item.md`·manifest만. 첨부 HWP 바이너리·sidecar는 ignore | 완료 건 skipped. HWP/HWPX 저장 직후 sidecar 필수(실패 시 failed) |
| C | `data/kasb-replies/{seq}/` | item·첨부 커밋(hwp/hwpx 바이너리·sidecar) | 있으면 재수집 안 함. HWP/HWPX 저장 직후 sidecar 필수 |
| D | `downloads/sanctions/{회차}/` | `downloads/` ignore. 사이트는 `docs/quality-updates/` | 회차 폴더·연결 상태 누적; 첨부 전부 수신·sidecar; 미공개→다음 분기 보완 |
| E | `downloads/kasb-meetings/…` + `_state.json` | `downloads/` ignore | 끝난 seq 재수집 안 함. HWP/HWPX 저장 직후 sidecar 필수 |

공개 노출은 아카이브 전체가 아니라 분기 md·corpus 쪽이다. 볼트 `export_*_raw`는 복사본이다.

**후속:** gitignore 정합(옵션 2), 볼트·박스 이관 계약(옵션 3) — [intake-archive.md](intake-archive.md) §4.

---

## 4. 시점·경로 규칙

- 표준 경로: `docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md`
- 분기 문서와 nav·「최신」 링크는 그 분기 다음 달 5일 09:00 KST 이후에만 만든다.
- `crawl.py`는 `--year`와 `--quarter`를 명시한다. 인자 없는 `crawl.py`는 갱신일이 지난 마지막 분기를 고른다. 명시 기간이 갱신일 전인 달력 분기면 종료 코드 2로 거부한다.
- 조기 예외는 윤석님 본인의 명시 승인만 인정한다. 승인은 `data/qu-early-allow.txt`의 정확한 표준 경로로만 기록한다.
- 본문 dated list는 과거→현재. Appendix A는 크롤 수집 순(최신→과거) 유지.
- 기존 큐레이션본이 있으면 crawl이 덮지 않는다.

---

## 5. 품질 게이트

| # | 게이트 | 비고 |
|---|--------|------|
| G1 | draft PR (Agent) | 자동 머지 없음 |
| G2 | `python scripts/validate_content.py --strict` | |
| G3 | `python scripts/lint_public_body.py` | |
| G4 | `cd scripts && python -m pytest tests/ -q` | |
| G5 | `mkdocs build --strict` | |
| G6 | `npm run lint:md` | `docs/` 변경 시 |
| G7 | `python scripts/export_corpus.py --strict` | corpus diff를 PR에 포함 |
| G8 | `python scripts/export_quarterly_raw.py <분기.md>` (+ Pass 시 `--pack-zip`) | dest 있으면 실복사; 없으면 `--dest`로 검증. Linked D/E orphan·waiting → 중단. 로컬 pack만으로는 done이 아님. Drive 정본 = full-tree `{YYYY-QN}-raw.zip`+MANIFEST ([ADE handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md)). 대용량 zip → rclone(`RCLONE_DRIVE_SERVICE_ACCOUNT_JSON` 이름만; 중첩 금지·`storageQuotaExceeded` 우회는 [raw-cloud-handoff-prompt.md](raw-cloud-handoff-prompt.md)) |
| G9 | Drive 완결: `rclone lsl gdrive:{YYYY-QN}/` → `python scripts/verify_drive_raw_quarter.py {YYYY-QN} --listing <file>` | **필수.** `{YYYY-QN}-raw.zip`(size>0) + `MANIFEST.md`(size>0)가 Drive `quality-updates-raw/{YYYY-QN}/`(루트 id `1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`)에 있어야 한다. 누락·empty → draft PR 금지/Fail. export Pass alone ≠ done ([completeness §6](../../docs-dev/summary-formats/completeness.md)) |
| G10 | 전문가 머지 승인 → Render | 필수 칸 = 머지 결정만 |

Python 문서·로컬: 3.11–3.12. CI: 3.11.

---

## 6. 명령 빠른 참조

```bash
# A — 보도·공지
python scripts/crawl.py --year YYYY --quarter N
python scripts/editor.py
# 또는 제안만: python scripts/auto_curate.py …
python scripts/fetch_attachments.py docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md
# HWP/HWPX: fetch·B/C/D/E 수집 직후 sidecar. 재변환: python scripts/convert_hwp_sidecars.py <분기.md|경로|레인 루트>
# 요약: quality-updates-writer 스킬 SUMMARIZE (첨부 전부·완독; hwp/hwpx = sidecar 본문)
python scripts/prepare_deploy.py
python scripts/export_corpus.py --strict
# 볼트/클라우드 raw 핸드오프 (dest 계약: intake-archive §4.1). Cloud는 --dest 검증 후 --pack-zip
python scripts/export_quarterly_raw.py docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md --dest /tmp/qu-raw-YYYY-QN
python scripts/export_quarterly_raw.py docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md --dest /tmp/qu-raw-YYYY-QN --pack-zip /tmp/qu-pack-YYYY-QN
# Drive 스테이징 후 완결 검증 (G9; root_folder_id=1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL → gdrive:{YYYY-QN}/)
# rclone lsl gdrive:YYYY-QN/ > /tmp/qu-drive-YYYY-QN.lsl
# python scripts/verify_drive_raw_quarter.py YYYY-QN --listing /tmp/qu-drive-YYYY-QN.lsl

# B — 금감원 질의회신
python scripts/crawl_fss_replies.py --limit 1
python scripts/crawl_fss_replies.py

# C — 회계기준원 질의회신
python scripts/crawl_kasb_replies.py

# D — 제재 안건·의사록 (공개분)
python scripts/attach_sanction_minutes.py <분기.md>
# 형식: docs-dev/sanctions-format.md

# E — 회의록 (공개분; 실수집은 기존 승인)
cd scripts && python -m crawler.kasb_meetings --dry-run --limit 3
# 승인 후: --live --limit N
```

형식·마커 상세: [quality-updates-writer](../../.claude/skills/quality-updates-writer/SKILL.md),
[editor-curation-workflow.md](editor-curation-workflow.md),
[sanctions-format.md](../../docs-dev/sanctions-format.md),
[kasb-meetings-collector.md](kasb-meetings-collector.md).

### 6.1 제재 출처 계약 (요약)

장문 형식은 [sanctions-format.md](../../docs-dev/sanctions-format.md)·writer 스킬을 본다. 가이드에 남기는 계약만:

- 안건 분석 첫 불릿은 `attach_sanction_minutes.decision_source_bullet` 의결서 출처다. fileNo는 2로 고정하지 않는다. 2026년 1분기부터 이 줄이 없으면 `validate_content.py --strict`가 오류다.
- 위원 논의 의사록 출처는 `attach_sanction_minutes.minutes_source_bullet`가 만든다. fileNo를 하드코딩하지 않는다. PDF가 없고 HWP·HWPX 의사록만 있으면 그 파일을 고른다. 첨부가 없으면 `미공개`. 2026년 1분기부터 출처 줄이 있으면 getFile 주소와 「의사록」 표시 이름이 필요하다.

---

## 7. Automation 적용 방법 (문서 정본 · **등록됨·활성**)

**상태:** 저장소에 프롬프트 정본이 있다. Cursor UI Automation은 **V-249 파일럿 전에 사용자가 이미 등록·Enable**했다 (2026-11-27 확인).  
**V-249는 2026-11-27 전체 해제됨**(한도 X=2,000,000 비캐시 Tokens — AGENTS.md §0).  
에이전트는 Automation을 생성·비활성·재설정하지 않는다. 변경은 사용자가 [cursor.com/automations](https://cursor.com/automations)에서 한다.

| 항목 | 내용 |
|------|------|
| 수단 | Cursor Automation (또는 동등 예약 Cloud Agent) |
| 프롬프트 정본 | [quarterly-automation-prompt.md](quarterly-automation-prompt.md) (본문은 가이드 §3 체크리스트를 따른다) |
| 트리거 | cron `0 0 5 1,4,7,10 *` (UTC) ≈ 1/5·4/5·7/5·10/5 09:00 KST. 첫 대상 예: 2027-01-05 |
| 산출 | **draft PR만**. 커밋·PR 본문에 레인·단계·검증 결과 |
| 금지 | 머지, force-push, 비밀값, 볼트 직접 쓰기, early-allow 없는 조기 nav |
| 전문가 | Automation이 연 draft PR에 대해 **머지 여부만** 결정 |
| UI 상태 | **등록됨·Enable**(파일럿 전). T16 done |

### 7.1 사용자 UI 등록 체크리스트 (재등록·점검용)

이미 Enable된 경우 아래는 재설정·프롬프트 갱신 때만 쓴다.

1. V-249·한도 X가 AGENTS.md §0과 맞는지 확인한다.
2. [cursor.com/automations](https://cursor.com/automations)에서 해당 Automation을 연다 (신규면 `/new`).
3. Trigger = Scheduled, cron `0 0 5 1,4,7,10 *` (UTC).
4. Repository = `ypspy/quality-updates`, base branch `main`.
5. Prompt = [quarterly-automation-prompt.md](quarterly-automation-prompt.md) 펜스 안 텍스트 전체.
6. Pull request 생성 유지. draft만. 머지 도구 사용 안 함.
7. Enable 유지. 프롬프트를 바꿨으면 저장소 정본과 UI 본문이 같은지 확인한다.

---

## 7.2 백필 Automation (정규 분기와 분리 · **UI 등록은 사용자**)

과거 분기를 2026-Q3 골드셋 DoD로 맞추는 **체인**이다. 정규 분기 cron Automation과 프롬프트·트리거를 공유하지 않는다.

| 항목 | 내용 |
|------|------|
| 포인터 SSOT | [`data/qu-backfill-pointer.txt`](../../data/qu-backfill-pointer.txt) — 한 줄 `YYYY-QN` = **완료된 최신 분기**. 다음 작업 = **직전 분기** |
| 기준점 | 초기 `2026-Q3`(골드셋). 첫 **Activate/Test** → `2026-Q2` |
| 트리거 | UI **PR merged → main**은 플랫폼상 OR라 **아무 main 머지**에도 기동될 수 있다. 실질 필터는 프롬프트 가드: 머지 기동 시 해당 PR에 라벨 **`QUBACKFILL`** 없으면 즉시 종료. 첫 체인은 Manual/Test/Activate(가드 예외). UI label AND는 신뢰하지 말고 끄는 것을 권장 |
| 프롬프트 정본 | [backfill-automation-prompt.md](backfill-automation-prompt.md) |
| 산출 | Format·완결성 DoD(+ Drive §6) Pass · 원문 완독 재작성 Pass · G8–G9 후 **draft PR만** (제목 `backfill-YYYY-QN`, 라벨 `QUBACKFILL`). Drive empty면 PR 금지. 동시 백필 PR **1건** |
| 완독 | 대상 분기 본문 요약 대상(기존 `!!! note` 포함, `no_summary`·`skip` 제외)은 **이번 런**에서 마커 첨부를 끝까지 읽고 노트를 다시 쓴다. HWP/HWPX 완독 = sidecar 본문. 정규 분기 프롬프트의 「read every marked attachment fully」와 같은 강도. 기존 노트를 원문 재독 없이 유지하면 **Fail**. 스킬 상태표 「완료 → 유지·보강」은 백필 대상 분기에 적용하지 않는다. 처리 기록 재사용은 **같은 첨부 집합을 이미 완독**한 기록일 때만. 기존 노트만 옮긴 기록은 완독 증거가 아니다. SUMMARIZE 슬림은 골드 컨텍스트 절감이며 원문 완독을 면제하지 않는다. PR 본문에 「다시 읽지 못해 기존 노트 유지」나 미독 목록이 있으면 draft PR·포인터 이동 금지 |
| 접근 불가·sidecar (S3) | `<!-- 원문 접근 불가 -->`는 라이브 재수집, `convert_hwp_sidecars.py` 재변환, 게시판의 다른 조회 경로(빈 GET이면 POST 등)를 시도한 뒤에만 쓴다. 시도한 경로를 본문에 남긴다. 빈 게시판 응답은 sidecar 실패와 구분한다. 재시도 뒤에도 요약 대상 sidecar/원문이 없으면 그 항목을 미완으로 적고, **사용자가 해당 항목을 예외로 허용하기 전에는 draft PR과 포인터를 옮기지 않는다**. 예외는 사용자 말로만. 기존 노트를 유지한 채 PR을 여는 관행은 쓰지 않는다 |
| 코멘트 | 사용자 코멘트가 특정 기관·절·항목을 적어도, 그 분기 본문 요약 대상 **전체**를 다시 본다. 지목 범위만 고치고 나머지를 유지하지 않는다 |
| 제재 절 기준선 | [`data/qu-sanction-section-from.txt`](../../data/qu-sanction-section-from.txt) 한 줄 `YYYY-QN`. 그 분기 이상의 금융위 제목 중 `조사·감리결과`와 `사업보고서` 또는 `감사보고서`가 함께 있으면 `제재 의결`에 두고 안건 분석·위원 논의를 채운다. 내부회계 과태료처럼 그 단어가 없는 보도는 보도자료에 둔다. 2023년 페이지처럼 그 절이 없는 형태는 목표가 아니다. 기준선은 대상 분기부터 현재 기준선까지 통과할 때만 대상 분기로 내린다. 사이에 실패 분기가 있으면 PR을 열지 않고 포인터를 옮기지 않으며, 실패 분기를 보고하고 끝낸다 |
| 한도 | V-249 **X = 2,000,000** 비캐시 Tokens. 소진 시 중단·사용자 보고. 한도를 올리거나 무시하지 않는다. 한도 절감을 이유로 기존 노트를 유지한 채 PR을 열지 않는다 |
| 금지 | 머지, force-push, 비밀값, vault `wiki/` 직접 쓰기, GrokBot, #184·#185 부활, 완독 Fail인데 draft PR·포인터 진행 |
| 머지 전 확인 | 작성 세션과 분리된 **독립 점검 세션**이 대상 분기 원문 재작성·미독 0·접근 불가 시도 기록을 **Pass/Fail만** 기록한다. 코드·본문 수정, 푸시, PR 댓글 없음 (AGENTS.md §6.3). 세부는 7.2.2 |
| 전문가 | draft PR 머지 여부만 결정 → **`QUBACKFILL` 유지 머지**가 다음 분기 트리거. 가이드 §2의 필수 칸은 머지 결정만 유지 |

### 7.2.1 사용자 UI 등록 체크리스트 (백필)

1. [cursor.com/automations](https://cursor.com/automations)에서 **새** Automation을 만든다 (분기 Routine과 별개).
2. Repository = `ypspy/quality-updates`, base `main`.
3. Trigger = PR merged to `main` (아무 머지에도 불릴 수 있음). 불안정한 **label AND는 UI에서 끄고**, 필터는 프롬프트 `QUBACKFILL` 가드에 맡긴다. 첫 기동은 **Manual/Test/Activate**.
4. Prompt = [backfill-automation-prompt.md](backfill-automation-prompt.md) 펜스 안 텍스트 전체.
5. Pull request = draft만. 머지 도구 없음. 백필 draft·머지 PR에 라벨 **`QUBACKFILL`**을 붙인다.
6. **Enable은 사용자만.** 에이전트는 생성·Enable·재설정하지 않는다.
7. 문서 머지 후 **Test/Activate 1회**로 `2026-Q2` draft PR을 받는다. 이미 Enable된 Automation은 정본 펜스가 바뀌면 사용자가 UI 프롬프트를 펜스 전체로 다시 붙이고 저장한다. Enable 유지. 에이전트는 이 단계를 하지 않는다. 정규 분기 Automation UI는 이 백필 정본과 섞지 않는다.

### 7.2.2 머지 전 독립 점검 (백필)

백필 draft를 머지하기 전, 작성 세션과 분리된 독립 점검 세션이 대상 분기를 확인한다. 가이드 §2와 G10의 필수 칸은 전문가의 머지 결정만이다. 이 점검은 그 칸을 전문가에게 올리지 않는다.

확인:

1. 대상 분기에서 요약 대상 노트가 이번 변경으로 원문 기준으로 다시 쓰였는지. 기존 `!!! note` 포함, `no_summary`·`skip` 제외.
2. PR 본문의 이번 런 재독 목록. 「기존 노트 유지」나 미독 목록이 있으면 **Fail**.
3. 남아 있는 `<!-- 원문 접근 불가 -->`마다 라이브 재수집, sidecar 재변환, 게시판의 다른 조회 경로 시도가 본문에 적혀 있는지.
4. S3: 재시도 뒤에도 요약 대상 sidecar/원문이 없으면, 사용자 예외 허용이 있기 전에는 draft PR·포인터 이동이 없어야 한다. 허용이 없으면 **Fail**.

기록은 Pass 또는 Fail만 남긴다. 점검 세션은 코드를 고치지 않고, 푸시하지 않으며, PR에 댓글을 달지 않는다. Fail이면 사용자가 다음을 정한다. 에이전트는 머지하지 않는다.

이 기준은 정본이 `main`에 들어가고 사용자가 UI 프롬프트를 다시 붙인 뒤의 백필 런에 적용한다. 이미 열린 백필 draft(#265 등)는 UI 재부착 전이면 사용자 코멘트로 그 PR만 고친다. 이미 머지된 얇은 분기의 소급 재작성은 이 문서 변경의 범위가 아니다.

Q3 위키·핸드오버: 볼트 raw 복사는 루틴 5a·G8·[handoff 스펙](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md). 백필 런도 동일 게이트를 쓴다. `wiki/` 작성은 vault/Kale 비범위.

---

## 8. 관련 문서·개정 이력

| 문서·경로 | 용도 |
|-----------|------|
| [AGENTS.md](../../AGENTS.md) | Agent 허브·분기 라우팅 |
| [editor-curation-workflow.md](editor-curation-workflow.md) | 마커·skip·prepare_deploy |
| [curation-rules.md](curation-rules.md) | 큐레이션 규칙 제안 |
| `scripts/crawl.py` 등 | 레인 A–E 수집 CLI |
| [pipeline-contract-sync](../superpowers/specs/2026-11-26-pipeline-contract-sync-design.md) | 게이트·exit·Python 계약 |
| [quarterly-automation-prompt.md](quarterly-automation-prompt.md) | 정규 분기 Automation 프롬프트 정본 |
| [backfill-automation-prompt.md](backfill-automation-prompt.md) | 백필 체인 Automation 프롬프트 정본 |
| [intake-archive.md](intake-archive.md) | 입수 아카이브 B–E SSOT |
| [quarterly-automation-docs](../superpowers/specs/2026-11-27-quarterly-automation-docs-design.md) | Automation 문서·V-249 전체 해제 목표 |
| [quarterly-raw-handoff](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md) | 볼트 raw 핸드오프 DoD (D1–D6) |
| [ade-drive-handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md) | A+D+E Drive full-tree zip · orphan waiting (E1–E8) |
| [hwp-markdown-sidecar](../superpowers/specs/2026-12-01-hwp-markdown-sidecar-design.md) | HWP/HWPX sidecar 완독·export 계약 (M1–M5). Whale→PDF 운영 경로 **폐기**(T24) |

| 날짜 | 변경 |
|------|------|
| 2026-12-16 | 백필: 원문 재작성·기존 노트 유지는 Fail = draft PR·포인터 금지. 코멘트는 분기 전체 재독. sidecar S3. 머지 전 독립 점검 Pass/Fail. UI 재부착은 사용자. 밀도 검증기는 넣지 않음 |
| 2026-12-07 | 백필 제재 절 기준선 `data/qu-sanction-section-from.txt`(초기 `2024-Q1`). 금융위 `조사·감리결과`는 `제재 의결` + 안건 분석·위원 논의. 사이에 실패 분기가 있으면 기준선·포인터를 내리지 않음 |
| 2026-12-03 | T24/M5: Whale→PDF·`pending_whale` HWP→PDF 운영 경로 폐기. 완독·export는 sidecar만. 역사 `docs/project/records/*` 보존 |
| 2026-12-03 | G9 Drive 완결(`verify_drive_raw_quarter`); 전문가 머지 G10. export Pass ≠ done; `storageQuotaExceeded` 우회 문서화 |
| 2026-12-02 | 5a·G8: 대용량 Drive zip → rclone + Cursor secret 이름 `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON` ([raw-cloud-handoff-prompt](raw-cloud-handoff-prompt.md)) |
| 2026-12-02 | 5a·G8: full-tree `{YYYY-QN}-raw.zip` + linked D/E orphan waiting ([ADE handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md)) |
| 2026-12-01 | 백필 Automation: 트리거 OR 전제 → 프롬프트 `QUBACKFILL` 가드. UI label AND 비권장. 첫 실행 Test/Activate |
| 2026-12-01 | HWP/HWPX: 수신 직후 sidecar·완독=sidecar·export 원본+sidecar. `convert_hwp_sidecars.py` |
| 2026-11-30 | 백필 Automation 체인(A+1): 포인터·§7.2·별도 프롬프트. Q3 기준점 → Activate로 Q2 |
| 2026-11-30 | 볼트 raw 핸드오프를 루틴 5a·G8로 승격 ([handoff 스펙](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md)) |
| 2026-11-29 | 레인 A–E 첨부: 전부 수신·완독·요약. `fetch_attachments`를 체크리스트·명령에 명시 |
| 2026-11-27 | Automation UI **등록됨·활성**(파일럿 전 Enable)으로 상태 정정. V-249 전체 해제(X=2M). 입수 아카이브 SSOT 링크 |
| 2026-11-26 | Cursor 유일 실행안으로 재작성 (스펙 cursor-quarterly-routine). 과거 그록 운영·Phase 장문 삭제. Automation은 적용 방법만 |
