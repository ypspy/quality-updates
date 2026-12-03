# A+D+E Drive 핸드오프 확장 (full-tree zip · Approach 1)

**날짜**: 2026-12-02  
**상태**: 승인됨 (Approach 1 · B/C 제외 · Drive full-tree · 마커 범위 + D/E orphan waiting · 2025-Q4…2026-Q3 재스테이징)  
**선행**: [2026-11-30 quarterly-raw-handoff](2026-11-30-quarterly-raw-handoff-design.md) D1–D6, [2026-12-01 HWP sidecar](2026-12-01-hwp-markdown-sidecar-design.md), Cloud-only Drive 스테이징 (`raw-cloud-handoff-prompt.md`)  
**관련**: [intake-archive §4.1](../../project/intake-archive.md), 분기 가이드 5a·G8, `scripts/export_quarterly_raw.py` · `scripts/quarterly_handoff.py`  
**As-Is 감사**: Project store `docs/lane-raw-handoff-audit.md` (QUSF-8)

---

## 목표

분기·백필 Automation이 Drive `quality-updates-raw/{YYYY-QN}/`에 올리는 산출물을 **HWP sidecar 부분 zip**에서, `export_quarterly_raw` dest와 동일한 **풀 트리 한 개 zip + MANIFEST**로 바꾼다. 범위는 레인 **A + (요약에 연결된) D·E**이며, 분기 md의 `<!-- source: … -->`가 가리키는 첨부·sidecar가 전부 들어가게 한다.

- **소유 (QU)**: export 게이트(G8/5a) · Drive 스테이징 계약 · orphan 보고  
- **비소유**: vault `wiki/` 인제스트 · B/C 전량 raw · `raw/sanctions/` 볼트 배치 실행

---

## 잠긴 결정

| 항목 | 선택 |
|------|------|
| 레인 | **A+D+E**만. **B/C는 이 스펙 밖** (`export_*_replies_raw`·전량 아카이브 Drive 이관 없음) |
| Drive 레이아웃 | `quality-updates-raw/{YYYY-QN}/` 아래 **풀 트리 zip 1개 + `MANIFEST.md`** |
| 핸드오프 범위 | 분기 md **source 마커** 집합 (DoD: 요약 대상 항목의 첨부는 마커에 모두 있음) |
| D/E orphan | 마커로 **연결된** 회차·세션 폴더 안, 마커에 없는 첨부 → **`waiting` + 보고** (조용히 넣거나 무시하지 않음) |
| 구현 접근 | **Approach 1**: `export_quarterly_raw`(+`quarterly_handoff`)·G8·Automation/raw 프롬프트를 확장. **별도 staging 스크립트 신설 금지** |
| 이미 올린 분기 | 기능 착륙 후 **2025-Q4 … 2026-Q3** Drive를 full-tree로 **재스테이징** |

---

## 현행 → 개정

| 주제 | 현행 | 개정 (이 스펙) |
|------|------|----------------|
| Drive zip | `{YYYY-QN}-hwp-sidecars.zip` (+ MANIFEST). sidecar 위주 | `{YYYY-QN}-raw.zip` = export dest **전체 트리** (+ MANIFEST) |
| dest 복사 | 이미 마커 전부 + hwp/hwpx sidecar (D2) | **유지**. 이 스펙은 Drive 패키징·orphan 게이트를 맞춤 |
| D/E 회차 폴더 | 마커된 파일만 sources에 들어감. 폴더 잔여분 미검사 | 연결 폴더 orphan → `waiting`/`report` → exit ≠ 0 |
| G8 / 프롬프트 | “prefer one zip of sidecars” | “one full-tree zip of dest + MANIFEST”; sidecar-only 선호 문구 폐기 |
| B/C | 분기 Drive에 없음 | **그대로 없음** (후속 스펙) |
| `raw/sanctions/` 볼트 레이아웃 | 2026-11-05 배치만, export 미실행 | **이번에도 미실행**. Drive full-tree ≠ 볼트 `raw/sanctions/` 일괄 복사 |

---

## DoD (완료 기준)

| ID | 완료 기준 |
|----|-----------|
| **E1** | Cloud/Automation 스테이징 산출물은 `quality-updates-raw/{YYYY-QN}/{YYYY-QN}-raw.zip` + `MANIFEST.md`다. zip 루트(또는 단일 최상위 폴더)는 `export_quarterly_raw --dest`가 쓴 트리와 동일하다: 분기 md, `quality-updates-processed/{stem}/`, `quality-updates-sources/{stem}/` (바이너리·sidecar·clip·shot·pdf 등 마커 산출물 전부). |
| **E2** | 복사·포함 범위는 분기 본문(Appendix·`skip`·`no_summary` 제외)의 source 마커와 D2와 같다. hwp/hwpx = 바이너리 + `{path}.md` sidecar. 마커 밖 B/C 아카이브·미연결 D/E 회차 전량은 넣지 않는다. |
| **E3** | 마커 경로가 `downloads/sanctions/…` 또는 `downloads/kasb-meetings/…`(및 동일 계약의 세션 루트) 아래이면, 그 **회차·세션 폴더**를 연결 폴더로 본다. 폴더 안 첨부 후보 중 마커(및 그 hwp/hwpx sidecar)에 없는 것은 orphan → stdout `waiting`(+ orphan 보고 줄) → **exit ≠ 0**. |
| **E4** | orphan·누락·conflict가 있으면 G8/5a와 같이 루틴·Automation을 중단한다. orphan만 “경고 후 zip”하지 않는다. |
| **E5** | zip/MANIFEST 생성은 **`export_quarterly_raw` CLI 옵션**(또는 동일 모듈의 호출)으로 한다. `stage_*_drive.py` 등 **별도 스테이징 엔트리포인트는 추가하지 않는다**. Drive MCP 업로드는 프롬프트가 그 zip·MANIFEST를 올리는 절차로 남긴다. |
| **E6** | 살아 있는 운영 문서·프롬프트에서 sidecar-only zip 선호를 full-tree로 교체한다: `raw-cloud-handoff-prompt.md`, `quarterly-automation-prompt.md`, `backfill-automation-prompt.md`, `intake-archive.md` §4.1, 분기 가이드 5a·G8 한 줄. |
| **E7** | 기능 머지 후 운영 재스테이징: **2025-Q4, 2026-Q1, 2026-Q2, 2026-Q3**. 각 폴더에 `{YYYY-QN}-raw.zip` + 갱신 `MANIFEST.md`. 구 `{YYYY-QN}-hwp-sidecars.zip`은 MANIFEST에 superseded로 적고 제거하거나 보관명으로 남긴다(한 분기 폴더에 “정본 zip”은 full-tree 하나만). |
| **E8** | pytest로 (a) 연결 D/E 폴더 orphan → waiting/비0 (b) orphan 없음 → exit 0 (c) `--pack-zip`(가칭)이 dest 트리를 빠짐없이 묶는지 고정. PR에 dry-run 로그·비밀값 없음. 공개 repo에 바이너리 대량 커밋 없음. |
| **E9** | **Drive 완결:** export/`--pack-zip` Pass만으로 분기·백필 done이 아니다. Drive `quality-updates-raw/{YYYY-QN}/`(루트 id `1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`)에 **비empty** `{YYYY-QN}-raw.zip` + `MANIFEST.md`가 있어야 한다. 에이전트는 `rclone lsl` / Drive list 후 `scripts/verify_drive_raw_quarter.py`로 확인한다(G9). 누락·empty → draft PR 금지/Fail. SA `storageQuotaExceeded` → Drive MCP stub + rclone `copyto`(중첩 경로 금지). |

**전제 (유지)**: #210 첨부 전부 수신·완독·요약; D1–D6; sidecar 하드 게이트.

---

## Non-goal

- 레인 **B/C** Drive·전량 vault 바이너리 핸드오프  
- 전용 `export_sanctions_raw` / `export_meetings_raw` 신설, 또는 **Approach 2** 별도 staging 스크립트  
- `wiki/` 작성·인제스트 (vault Automation)  
- 미연결 D/E 회차·박스 정본 일괄 이관, `raw/sanctions/` 볼트 배치 실행  
- 큐레이션 마커 대량 자동 삽입(orphan을 “고쳐 넣는” 자동 패치). orphan은 **실패·보고**만; 마커 보완은 사람·요약 루틴  
- Grok Bot / Whale HWP→PDF 재도입  

---

## Orphan 계약 (E3)

### 연결 폴더

분기 본문(제외 규칙 동일)에서 source ref를 해석했을 때:

| 레인 | ref가 이 접두 아래 | 연결 폴더 |
|------|-------------------|-----------|
| **D** | `downloads/sanctions/{회차}/…` | `downloads/sanctions/{회차}/` |
| **E** | `downloads/kasb-meetings/…/{세션}/…` | 해당 세션 디렉터리 (수집기 관례의 회차·위원회 폴더) |

같은 폴더를 가리키는 마커가 하나라도 있으면 그 폴더는 **한 번** 스캔한다. 레인 A 일반 `downloads/`(보도 첨부) 트리는 orphan 스캔 대상이 **아니다**.

### 첨부 후보 vs 무시

**후보(orphan 가능):** 폴더 트리의 일반 첨부 파일(확장자·이름 관례상 원문: pdf, hwp, hwpx, hml, zip에서 푼 안건·의결, 기타 `file`형).

**무시(orphan 아님):**

- `_`로 시작하는 상태·큐 파일(`_state.json`, `_backfill-state.json`, `_failed-downloads.jsonl`, `_review-queue.jsonl` 등)과 `_review/` 트리  
- `README.md` 등 추적 안내용 md  
- 이미 마커된 바이너리의 **필수 sidecar** `{원본}.hwp.md` / `{원본}.hwpx.md`  
- 숨김·OS 잡파일(`.DS_Store` 등)

마커에 있는 경로(및 그 sidecar)는 orphan이 아니다. 후보가 마커 집합 밖이면 `waiting <상대경로또는파일명>` 및 보고 줄(예: `orphan sanctions/…/foo.pdf`).

### DoD와의 관계

요약 DoD는 “항목 첨부를 모두 마커·요약에 반영”이다. orphan waiting은 그 DoD 위반을 **핸드오프 게이트에서 드러내는** 장치다. 해결은 마커 추가·불필요 파일 정리·또는 명시적 제외 정책(후속 스펙)이지, zip에 조용히 넣는 것이 아니다.

---

## dest · zip · MANIFEST

### dest (변경 없음)

[2026-11-30 §dest](2026-11-30-quarterly-raw-handoff-design.md) · [intake-archive §4.1](../../project/intake-archive.md) · `raw_dest.py`:

`--dest` > `QU_RAW_DEST/{YYYY-QN}` > 레거시 랩탑 `raw`.

| 원본 | dest |
|------|------|
| 분기 `.md` | `quality-updates-{stem}.md` |
| `data/quarterly-processed/{stem}/` | `quality-updates-processed/{stem}/` |
| source 마커 파일(+ sidecar) | `quality-updates-sources/{stem}/` |

### Drive 정본 (개정)

```text
quality-updates-raw/{YYYY-QN}/
  {YYYY-QN}-raw.zip          # dest 풀 트리
  MANIFEST.md                # 목록·건수·D2/E3 결과·구 sidecar zip superseded 메모
```

Cloud Automation 기본: `QU_RAW_DEST` 미설정 → `--dest <local-verify>`로 E2–E4 Pass(waiting 0) → 동일 CLI로 zip·MANIFEST 생성 → Drive MCP로 위 두 파일 업로드. 개별 md Docs 변환·`wiki/` 금지.

### CLI (Approach 1)

가칭(구현 plan에서 이름 확정 가능, 의미 고정):

```bash
python scripts/export_quarterly_raw.py <분기.md> --dest <path>
# Pass 후 같은 엔트리로 패키징:
python scripts/export_quarterly_raw.py <분기.md> --dest <path> --pack-zip <out-dir>
```

`--pack-zip`은 `<out-dir>/{YYYY-QN}-raw.zip`과 `MANIFEST.md`를 쓴다. zip 내용 = dest 트리. orphan/waiting이 있으면 pack 전에 이미 비0이므로 zip을 “부분 성공”으로 올리지 않는다.

---

## 문서·게이트 갱신 (E6)

| 문서 | 변경 |
|------|------|
| `docs/project/raw-cloud-handoff-prompt.md` | sidecar zip 선호 → full-tree `{YYYY-QN}-raw.zip` + MANIFEST; E3 orphan = failure |
| `quarterly-automation-prompt.md` / `backfill-automation-prompt.md` | 동일 |
| `intake-archive.md` §4.1 | Q3 sidecar 선례를 “이행기”로 두고 full-tree를 정본으로 |
| `quarterly-operations-guide.md` 5a·G8 | full-tree·orphan waiting 한 줄 |
| 이 스펙 / 2026-11-30 | 핸드오프 Drive 절은 이 문서 우선; D1–D6 dest 복사는 유지 |

---

## 재스테이징 (E7)

기능이 main에 착륙한 뒤, 이미 sidecar zip만 있는 분기:

`2025-Q4`, `2026-Q1`, `2026-Q2`, `2026-Q3`

각 분기: downloads 재구성(필요 시) → `export_quarterly_raw --dest` Pass → `--pack-zip` → Drive 폴더에 `{YYYY-QN}-raw.zip` + `MANIFEST.md` 업로드. 코드 PR과 **같은 PR에 바이너리 zip을 넣지 않는다**. 재스테이징은 운영 런(또는 전용 follow-up)이며 이 스펙 DoD의 운영 항목이다.

---

## 구현 범위 (승인 후 · 코드는 후속 PR)

1. `quarterly_handoff`: 연결 D/E 폴더 orphan 스캔 → `waiting` + 보고.  
2. `export_quarterly_raw`: `--pack-zip`(가칭)으로 full-tree zip + MANIFEST.  
3. 테스트 E8.  
4. E6 문서·프롬프트.  
5. E7 재스테이징 런(별도 운영, 공개 repo에 zip 커밋 없음).

코드 착수는 **구현 plan 승인·별도 구현 PR** 이후. 이 스펙 PR은 문서만.

계획 초안 경로: [`docs/superpowers/plans/2026-12-02-ade-drive-handoff.md`](../plans/2026-12-02-ade-drive-handoff.md).

---

## 테스트·증거

```bash
cd scripts && python -m pytest tests/test_export_quarterly_raw.py -q
python scripts/export_quarterly_raw.py docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md \
  --dest /tmp/qu-raw-YYYY-QN --pack-zip /tmp/qu-pack-YYYY-QN
```

PR 본문: 변경 범위(문서±코드), pytest, waiting/orphan 시나리오, 비밀값 없음. CI: pytest / validate / lint:md / mkdocs `--strict`.

---

## 자기검토 (플레이스홀더·모순)

- B/C·별도 staging 스크립트·`raw/sanctions/` 볼트 실행·wiki를 Non-goal에 명시해 2026-11-30 Non-goal·감사 As-Is와 충돌 없음.  
- “풀 트리” = **export dest 트리**이지 downloads 전체나 D/E 미연결 회차 전량이 아님 (E2).  
- orphan은 zip에 자동 포함하지 않음 (E3–E4) — “첨부 전부” DoD는 **마커 완성**으로 달성.  
- sidecar-only 선례(Q1–Q3)는 E7으로 대체; 문서에 이행기/superseded만 남김.  
- CLI 플래그 이름은 가칭이나 의미(E5)는 고정; 구현 plan에서 식별자만 확정.

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-03 | E9 Drive 완결 게이트(`verify_drive_raw_quarter`); export Pass ≠ done; `storageQuotaExceeded` 우회 |
| 2026-12-02 | 초판. Approach 1 · A+D+E · full-tree zip · orphan waiting · 2025-Q4…2026-Q3 재스테이징. |
