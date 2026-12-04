# 입수 아카이브 (B–E) — 문서 SSOT

**상태**: As-Is 고정 (2026-11-27). 코드·gitignore 변경 없음.  
**관련**: [quarterly-operations-guide.md](quarterly-operations-guide.md) §3.3, 스펙 [intake-archive-ssot-design](../superpowers/specs/2026-11-27-intake-archive-ssot-design.md).

분기마다 “그 분기 DB”를 새로 만들지 않는다. 정규 루틴 1b–1e는 **누적 저장소에 키가 있으면 skip**, 없으면(또는 실패 재시도면) 추가한다.  
공개 노출은 아카이브 전체가 아니라 **분기 md·corpus**다. 파이프라인은 **볼트에 직접 쓰지 않는다** (`export_*_raw`는 별도 복사).

**첨부 완성 요건 (B–E):** 페이지·회차의 첨부 파일을 **모두** 받고, 본문을 **끝까지** 읽는다. `.hwp`/`.hwpx`는 저장 직후 마크다운 sidecar(`{원본}.md`)가 있어야 하며, 생성 실패 시 해당 건·런을 실패로 둔다. 완독·export는 sidecar 본문(바이너리는 gitignore·볼트에 sidecar 복사). 요약이 필요한 항목은 그 내용으로 요약한다. 계약: [HWP sidecar](../superpowers/specs/2026-12-01-hwp-markdown-sidecar-design.md).

---

## 1. 레인 요약

| 레인 | 누적 경로 | 키 | state / manifest | git | skip / 증분 | 볼트 |
|------|-----------|-----|------------------|-----|-------------|------|
| **B** 금감원 질의회신 | `data/fss-replies/{board}/{nttId}/` | `board`+`nttId` | 루트 `manifest.jsonl` | `item.md`·manifest 커밋. 첨부 HWP 바이너리·sidecar는 `data/fss-replies/.gitignore` | 완료 건 skipped | `export_fss_replies_raw.py` → `raw/fss-replies/…` (`{nttId}.md` + 폴더 내 `*.hwp.md`/`*.hwpx.md`) |
| **C** 회계기준원 질의회신 | `data/kasb-replies/{seq}/` | `seq` | `manifest.jsonl` | `item.md`·첨부·sidecar 커밋 | 있으면 재수집 안 함 | `export_kasb_replies_raw.py` → `raw/kasb-replies/{seq}.md` + `{seq}/` 아래 HWP sidecar |
| **D** 제재 안건·의사록 | `downloads/sanctions/{회차}/` | 회차 폴더명 | `_backfill-state.json`, `_failed-downloads.jsonl`, `_review-queue.jsonl`, `_review/` | `downloads/*` ignore. **예외:** `downloads/sanctions/README.md`만 추적 | 회차·연결 누적; 미공개→다음 루틴 1d′; 의사록·감리 첨부는 형식 전부 수신 | 전용 `export_*_raw` 없음. 사이트는 `docs/quality-updates/` |
| **E** 회의록 | `downloads/kasb-meetings/…` | seq / 회 폴더 | `_state.json` (`done`/`failed`) | `downloads/` ignore (README carve-out 없음) | 끝난 seq 재수집 안 함 | 전용 export 없음. 실수집은 승인·`--live` 원칙 |

---

## 2. 원칙

1. **SSOT는 레인별 누적 경로**다. 분기 md는 공개 선택·요약본이다.
2. **git 경계는 레인마다 다르다** (C 첨부 커밋 vs B/D/E 바이너리 ignore). 이번 문서는 As-Is만 적는다. 통일은 후속(옵션 2).
3. **볼트는 복사본**이다. 분기 공개는 `export_quarterly_raw` (§4.1). B/C는 `export_*_raw`(md). D/E 바이너리 전용 export는 후속.
4. **D 박스 정본**이 따로 있을 수 있다 (예: 저장소 밖 `qu-collect/downloads/sanctions/`). 저장소 `downloads/sanctions/`는 작업 사본·gitignore.
5. 상세 형식·폴더 명명·CLI는 아래 문서로 보낸다. 여기 장문 재서술 금지.

---

## 3. 상세 문서

| 레인 | 문서 |
|------|------|
| B | [fss-reply-archive-design](../superpowers/specs/2026-11-11-fss-reply-archive-design.md), `scripts/crawl_fss_replies.py`, `scripts/export_fss_replies_raw.py` |
| C | [kasb-reply-archive-design](../superpowers/specs/2026-11-04-kasb-reply-archive-design.md), `scripts/crawl_kasb_replies.py`, `scripts/export_kasb_replies_raw.py` |
| D | [sanctions-downloads-readme.md](sanctions-downloads-readme.md) (= `downloads/sanctions/README.md` 원본), `docs-dev/sanctions-format.md` |
| E | [kasb-meetings-collector.md](kasb-meetings-collector.md), `scripts/crawler/kasb_meetings.py` |
| 분기 공개 | [quarterly-operations-guide.md](quarterly-operations-guide.md), `scripts/export_quarterly_raw.py` (분기 md→볼트) |

---

## 4. 후속 / dest

| 옵션 | 내용 | 상태 |
|------|------|------|
| **2** | gitignore/README 정합 (E README carve-out, FSS 스펙·nested ignore 문구 일치 등) | 후속 |
| **3** | D/E 바이너리·박스 정본 이관 (`raw/sanctions/` 등) | 후속 (안 3) |

### 4.1 분기 raw dest 계약 (옵션 3 중 분기 핸드오프 — [스펙](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md))

**안정축:** Drive 폴더 트리가 정본이고, `export_quarterly_raw`는 그 트리를 가리키는 **파일시스템 dest**에 쓴다 (`scripts/raw_dest.py`).

| 우선 | 설정 | 실제 쓰기 경로 |
|------|------|----------------|
| 1 | `--dest PATH` | `PATH` (그대로) |
| 2 | 환경변수 `QU_RAW_DEST` = `…/quality-updates-raw` 루트 (이름만 `.env.example`) | `$QU_RAW_DEST/{YYYY-QN}/` |
| 3 | 둘 다 없음 | 레거시 `C:\dev\obsidian-vault\raw` (랩탑 호환) |

| 환경 | 권장 | 누가 |
|------|------|------|
| **정본** | Google Drive `quality-updates-raw/{YYYY-QN}/` | 운영자가 Drive에서 폴더 유지 |
| **Cloud / Automation (기본)** | `QU_RAW_DEST` 미설정 → `--dest` Pass 후 `--pack-zip` → Drive에 `{YYYY-QN}-raw.zip` + `MANIFEST.md` 스테이징 | Agent. PC Drive sync 불필요. `wiki/` 금지 |
| 랩탑 / 봇 (미러 있을 때만) | Drive Desktop·미러 → `QU_RAW_DEST` (Cloud에서는 비선호) | 사람 / Agent — export 한 번으로 sync |

분기 본문 source 마커 첨부 **전부**를 `quality-updates-sources/{stem}/`에 복사한다. `hwp`/`hwpx`는 바이너리 + `{원본}.md` sidecar. 범위는 레인 **A + 연결된 D·E**. Linked D/E 회차·세션 폴더 orphan → `waiting` → exit ≠ 0. `waiting`/`conflict` → exit ≠ 0.

**Drive 정본 패키지 (완료 SSOT):** 끝난 분기의 Drive 정본은 `quality-updates-raw/{YYYY-QN}/` 아래 **비어 있지 않은** `{YYYY-QN}-raw.zip`(export dest **풀 트리**) + `MANIFEST.md`다. CLI: `export_quarterly_raw.py … --dest … --pack-zip <out-dir>`. **export/`--pack-zip` Pass만으로는 분기·백필 done이 아니다** — Drive 스테이징·검증까지 끝나야 한다. 스펙: [2026-12-02 ADE Drive handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md).

**대용량 zip 스테이징:** Drive MCP ~750KiB를 넘는 `{YYYY-QN}-raw.zip`은 **rclone**으로 올린다. Cursor Secrets 이름만 `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON`(값·JSON 본문 금지; temp 파일 0600). 작은 `MANIFEST.md`는 Drive MCP 허용. 대용량 zip에 multipart MCP 비선호. SA가 `storageQuotaExceeded`로 생성을 거부하면 Drive MCP로 사용자 소유 stub을 만든 뒤 rclone `copyto`로 덮어쓴다(알려진 우회). 상세 패턴: [raw-cloud-handoff-prompt.md](raw-cloud-handoff-prompt.md).

**rclone 경로 (중첩 금지):** Drive 정본 루트 id는 `1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`(이름 `quality-updates-raw`). rclone `root_folder_id`를 이 id로 두면 원격은 이미 그 폴더 **안**이다. 스테이징은 `gdrive:{YYYY-QN}/`만 쓰고, `gdrive:quality-updates-raw/…`를 **쓰지 않는다**(→ `quality-updates-raw/quality-updates-raw` 중첩). 같은 이름의 하위 폴더를 새로 만들지 않는다.

**Drive 완결 검증 (에이전트 필수):** 스테이징 후 `rclone lsl gdrive:{YYYY-QN}/`(또는 Drive MCP list) → `python scripts/verify_drive_raw_quarter.py {YYYY-QN} --listing <file>`. zip·MANIFEST 누락/empty면 **draft PR을 열지 않거나 Fail**(조용한 empty Drive 분기 금지).

**이행기 선례 (2026-Q3 sidecar-only):** HWP sidecar 51건 → `2026-Q3-hwp-sidecars.zip` + `MANIFEST.md` (<https://drive.google.com/drive/folders/1aZNsGYFvKVYiko5d62L1XhQGjt3gYKQN>). ADE 착륙 후 2025-Q4…2026-Q3는 full-tree로 **재스테이징**; 구 sidecar zip은 MANIFEST에 superseded. Automation 기본은 Cloud-first full-tree다.

프롬프트: [raw-cloud-handoff-prompt.md](raw-cloud-handoff-prompt.md), [quarterly-automation-prompt.md](quarterly-automation-prompt.md).

---

## 5. 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-03 | T24/M5: Whale→PDF 운영 폐기. B 레인 상세 스펙 개정 포인터([fss-reply-archive](../superpowers/specs/2026-11-11-fss-reply-archive-design.md)) |
| 2026-12-03 | §4.1 Drive 완결 SSOT·`verify_drive_raw_quarter`; export Pass ≠ done; `storageQuotaExceeded` → MCP stub + `copyto` |
| 2026-12-03 | §4.1 rclone `root_folder_id`가 정본 id일 때 `gdrive:{YYYY-QN}/`만; `quality-updates-raw` 중첩 금지 |
| 2026-12-02 | §4.1 대용량 zip → rclone + secret 이름 `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON`; MANIFEST는 Drive MCP 허용 |
| 2026-12-02 | §4.1 full-tree `{YYYY-QN}-raw.zip` + orphan waiting; Q3 sidecar zip은 이행기/superseded |
| 2026-12-02 | §4.1 Automation 기본을 Cloud-first(`--dest` + zip/MANIFEST)로; `QU_RAW_DEST`는 미러 있을 때만 |
| 2026-12-01 | §4.1 안정축: Drive `quality-updates-raw/` 정본 + `QU_RAW_DEST`→`/{YYYY-QN}/` + Q3 sidecar 스테이징 |
| 2026-11-30 | §4.1 분기 raw dest 계약 (안 1 DoD / handoff 스펙) |
| 2026-11-27 | 초판. 가이드 §3.3 As-Is를 교차 레인 SSOT로 승격 (스펙 intake-archive-ssot, 범위 1) |
