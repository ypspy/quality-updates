# HWP/HWPX → 마크다운 sidecar (레인 A–E)

**날짜**: 2026-12-01  
**상태**: 초안 (브레인스토밍 합의 · 사용자 §1–§4 승인 2026-12-01)  
**관련**: [quarterly-raw-handoff](2026-11-30-quarterly-raw-handoff-design.md) D2/D5, [intake-archive](../../project/intake-archive.md), `scripts/crawler/fss_hwp_text.py`, 분기 가이드 첨부 완독

---

## 목표

HWP/HWPX 첨부 원본(바이너리)은 유지한 채, **같은 경로의 마크다운 sidecar**를 만들어:

1. 요약 Agent가 첨부를 **sidecar로 완독**하고  
2. vault `raw/` 핸드오프가 **원본 + sidecar**를 함께 넘겨  

위키/요약이 Whale HWP→PDF 변환에 의존하지 않게 한다. PDF 변환은 sidecar 품질 검증 후 **단계적으로 폐기**한다.

---

## 합의 요약

| 항목 | 선택 |
|------|------|
| 목적 | 요약 완독 + vault 인제스트 (둘 다) |
| Whale→PDF | **폐기**(T24/M5, 사용자 승인 2026-12-03). 완독·export는 sidecar만 |
| 범위 | 레인 **A–E** 전부 (수신 직후) |
| 엔진 | **`fss_hwp_text`만** (`hwp5html`→MD / HWPX XML→MD) |
| 제외 엔진 | `extract_hwp.py`, `pyhwpx`/한/글 COM, 별도 변환 워커, 유료 SaaS |
| 산출 위치 | 원본 옆 sidecar + export 시 vault 복사 |
| 실패 | **하드 실패** (exit ≠ 0). 부분 진행 금지 |
| 마커 | 기존 hwp/hwpx `source` HTML 주석 유지. md용 source 신설 없음 |

---

## Sidecar 관례

| 원본 | sidecar |
|------|---------|
| `…/name.hwp` | `…/name.hwp.md` |
| `…/name.hwpx` | `…/name.hwpx.md` |

예시:

```text
downloads/
  붙임_토지공시지가.hwp
  붙임_토지공시지가.hwp.md
```

분기 md:

```markdown
    <!-- source: hwp|downloads/붙임_토지공시지가.hwp -->
```

완독·검증은 마커 경로에 `.md`를 붙인 파일을 요구한다.

**최소 길이:** sidecar 본문을 trim한 뒤 **80자 이상**이어야 성공으로 친다. 미만은 empty와 동일하게 실패.

---

## 레인별

| 레인 | 바이너리 위치 | 변환 훅 | vault |
|------|---------------|---------|--------|
| **A** | `downloads/…` + 분기 `source` | `fetch_attachments` 저장 직후 | `export_quarterly_raw`: 원본+sidecar |
| **B** | `data/fss-replies/…/` (첨부 ignore) | crawl/extract 직후 | `export_fss_replies_raw`에 sidecar 포함으로 확장 |
| **C** | `data/kasb-replies/{seq}/` | crawl/`extract_local` 직후 | `export_kasb_replies_raw`에 sidecar 포함 |
| **D** | `downloads/sanctions/{회차}/` | 제재 첨부 수신·배치 직후 | 전용 export 없음. 회차 폴더 로컬 하드 게이트; 분기 source면 A export |
| **E** | `downloads/kasb-meetings/…` | 회의록 수집 직후 | 전용 export 없음. 로컬 하드 게이트; 분기 연결 시 A export |

분기 루틴: 요약 전·`export_quarterly_raw` 전에 해당 분기 md의 모든 hwp/hwpx `source`에 sidecar가 있는지 검사한다.

---

## 모듈·흐름

**공유 코어** (thin 래퍼; 엔진 교체 없음)

- 입력: `.hwp` / `.hwpx` 경로  
- 처리: `scripts/crawler/fss_hwp_text.py`만  
- 출력: `{원본경로}.md`  
- 실패: `HwpConvertError`, timeout, 최소 길이 미달 → 호출측 비0  

**호출부:** `fetch_attachments`; B/C crawl·extract; D/E 수집기; 재변환 CLI (가칭 `convert_hwp_sidecars`) — 경로·분기 md·레인 루트.

**읽기 계약:** Writer 완독 = sidecar. export = 원본+sidecar; sidecar 없으면 실패(waiting으로 넘기지 않음).

```text
수신(바이너리 저장)
  → fss_hwp_text → sidecar.md
  → (실패면 stop)
  → 요약은 sidecar 완독
  → export: 바이너리 + sidecar → vault raw/
```

로그: 파일명·레인·실패 사유만. 비밀값·원문 전문 금지. 이 파이프라인은 `extract_hwp.py`를 import하지 않는다.

---

## Whale / pending_whale — **폐기** (M5 / T24)

1. sidecar 하드 게이트는 A–E에 도입됨 (M1–M4).  
2. 신규·운영 경로의 HWP/HWPX 추출 대기는 `pending_extract`(+sidecar). 구 아카이브의 `pending_whale`은 **읽기 alias**만 (`pending_extract`와 동일 취급).  
3. 사용자(Yoon Seok Seong) 2026-12-03: Whale disposal OK → 살아 있는 운영 문서·코드에서 Whale HWP→PDF / `pending_whale` PDF 대기 루틴 **제거**.  
4. 역사 기록(`docs/project/records/*`)은 보존한다. 정규 분기·백필은 Whale 브라우저·박스 `/workspace/whale/`를 호출하지 않는다.

---

## Non-goal

- `wiki/` 자동 작성·인제스트 실행 (Kale)  
- 한/글 COM 변환 워커, SaaS  
- 원본 HWP 삭제 또는 PDF를 MD로 “교체” 강제  
- `<!-- source: md|… -->` 대량 마커  
- `extract_hwp.py`를 정본 엔진으로 승격  

---

## 테스트

- 래퍼: 성공 시 sidecar 생성; 실패·empty·timeout → 비0 (fixture / mock `hwp5html`)  
- `fetch_attachments` 및 B/C/D/E 훅이 저장 직후 sidecar를 쓰는지  
- `export_quarterly_raw`: sidecar 없으면 실패; 있으면 원본+md 복사  
- 기존 `fss_hwp_text`·fss/kasb replies 회귀  
- CI: pytest; 공개 트리에 비밀값·대량 바이너리 없음  

---

## 문서 갱신 (구현 시)

- 분기 가이드: 첨부 완독 = sidecar  
- Automation·backfill 프롬프트  
- intake-archive: B/C export에 sidecar  
- raw 핸드오프: D2에 sidecar  
- AGENTS / writer: 완독 한 줄  

---

## 롤아웃

1. 코어 래퍼 + CLI + pytest  
2. A (`fetch_attachments` + export) 하드 게이트  
3. B·C 수집/export  
4. D·E 수집 훅  
5. ~~표본 리뷰 후 Whale/`pending_whale` 축소·폐기 문서화~~ → **완료**(T24, 2026-12-03)

---

## 완료 기준 (DoD)

| ID | 기준 |
|----|------|
| **M1** | A–E에서 신규 HWP/HWPX 수신 시 sidecar 필수; 실패 시 중단 |
| **M2** | 분기 export가 hwp/hwpx source의 원본+sidecar를 vault로 복사; 누락 시 비0 |
| **M3** | 요약 완독 계약이 sidecar를 가리키도록 가이드·스킬·프롬프트에 반영 |
| **M4** | pytest + 표본 dry-run 로그; 비밀값 없음 |
| **M5** | Whale→PDF 운영 경로 폐기 문서화·살아 있는 문서/코드 정리 (**done** T24, 2026-12-03) |

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-03 | M5: Whale→PDF / `pending_whale` PDF 대기 운영 폐기(T24). 사용자 승인. records 보존. |
| 2026-12-01 | 초판. 브레인스토밍: 목적 C, 범위 A–E, 엔진 fss_hwp_text, sidecar+export, 하드 실패, COM 워커 제외. |
