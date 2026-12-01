# 분기 요약 → vault raw 핸드오프 (안 1 DoD)

**날짜**: 2026-11-30  
**상태**: 승인됨 (DoD `ok` · 스펙 머지 #211 · 구현 승인 2026-11-30)  
**선행**: #210 레인 A–E 첨부 전부 수신·완독·요약 (main)  
**관련**: [2026-11-05-sanction-resolution-wiki-handoff-design.md](2026-11-05-sanction-resolution-wiki-handoff-design.md) §3 볼트 raw 복사, [intake-archive.md](../../project/intake-archive.md) 옵션3, `scripts/export_quarterly_raw.py` · `scripts/quarterly_handoff.py`

---

## 목표

분기 요약이 소비한 **첨부 세트**와 처리기록을 vault `raw/`로 빠짐없이 핸드오프해, LLM wiki가 같은 원본을 다시 받지 않고 지식화할 수 있게 한다.

- **소유**: QU = 읽기·기록(A) + raw 핸드오프(B)
- **비소유**: `wiki/` 작성·인제스트 실행 = vault / Kale (안 2)

---

## DoD (완료 기준)

| ID | 완료 기준 |
|----|-----------|
| **D1** | 요약 대상 항목마다 `data/quarterly-processed/{stem}/` 처리기록이 있고, 그 항목의 `<!-- source: … -->` 마커 세트(전부)와 1:1로 연결된다. `skip`·Appendix·`no_summary` 제외. |
| **D2** | `export_quarterly_raw(분기.md)`가 처리기록 + 본문 source 마커가 가리키는 첨부 **전부**를 vault `raw/`에 복사한다. `hwp`/`hwpx` 마커는 **바이너리와** `{원본 경로}.md` **sidecar 둘 다** 복사 대상이다. 원본·sidecar 누락·해시 충돌은 `waiting`/`conflict`로 exit ≠ 0. |
| **D3** | 정규 분기 루틴 게이트에 export 검증이 들어간다 (dry-run 또는 실복사; 비0이면 루틴 중단). skip·Appendix 제외 유지. |
| **D4** | dest 기본값·`obsidian-valut` 오타 정리. Cloud / 로컬 / 박스 dest·주체·시기가 intake-archive 옵션3(또는 이 스펙 §dest)로 문서화된다. dest 없으면 복사 0 + 명확한 exit를 테스트로 고정. |
| **D5** | 읽을 수 없는 마커·파일 누락만 `waiting`. HWP/HWPX를 “변환 대기”로 취급하지 않는다. 살아 있는 스펙·운영 문서에 Grok / Whale / `pending_whale` 변환·C-011 PDF-only 문구를 두지 않는다. |
| **D6** | pytest(`export`·`record`) + 분기 1건 dry-run 로그(`copied`/`skipped`/`waiting`/`conflict`)가 PR 증거. 공개 repo에 바이너리·비밀값 없음. |

**전제(닫힘)**: #210 — 레인 A–E 모든 첨부 수신 → 끝까지 읽기 → 요약.

---

## Non-goal

- `wiki/` 자동 작성·인제스트 실행
- MCP 스키마 변경
- B/C 바이너리 일괄 vault 복사, D/E `export_*_raw` 통일 (안 3)
- 봇 재가동, Whale 상시 워커, HWP→PDF 변환 파이프라인
- `raw/sanctions/` 복사 실행 (2026-11-05 스펙의 배치만 유지; 이번 안 1 범위 밖)

---

## 현행 → 개정

| 주제 | 현행 (`quarterly_handoff` / 2026-11-05 §3) | 개정 (이 스펙) |
|------|---------------------------------------------|----------------|
| 복사 대상 | `pdf`·`shot`·`clip`만. 같은 항목에 PDF가 있으면 HWP 스킵 | 본문 source 마커 **전부** (`pdf`·`hwp`·`hwpx`·`file`·`shot`·`clip` 등 허용 타입) |
| HWP only | PDF 없으면 `waiting` + (구) 봇/변환 대기 문구 | 파일이 있으면 복사. 누락·못 읽을 때만 `waiting` |
| dest 기본값 | `C:\dev\obsidian-valut\raw` | `obsidian-vault` 철자 + 환경별 계약 (§dest) |
| 루틴 게이트 | 루틴 표 밖 한 줄 | D3: 정규 루틴에 export 검증 포함 |
| 살아 있는 문서 | Whale / Grok / C-011 PDF-only 잔존 가능 | D5: 살아 있는 운영·이 스펙에서 제거. 역사 `docs/superpowers` 본문은 개정 절·이 문서로 대체 |

2026-11-05 스펙 §3의 HWP/봇/PDF-only 문장은 **이 스펙이 승인·머지되면** 살아 있는 계약에서 이 문서를 우선한다. 제재 수집·의안 연결 본문은 2026-11-05를 유지한다.

---

## dest 계약 (D4)

| 환경 | dest 예 | 누가 |
|------|---------|------|
| **정본 (우선)** | Google Drive `quality-updates-raw/{YYYY-QN}/` | Cloud Agent / 사람 (Drive MCP 또는 동기화 미러) |
| 랩탑 | `C:\dev\obsidian-vault\raw` 또는 Drive 미러 | 사람 / 로컬 Agent |
| 봇 박스 | `/workspace/vault/raw` 또는 Drive 미러 | 공유 clone (Kale 등) |
| Cloud Agent | `--dest` 로컬 검증 후 Drive `quality-updates-raw/` 업로드; `wiki/` 금지 | QU 검증 + 클라우드 스테이징 |

`--dest`로 덮을 수 있다. 스크립트 기본값은 당분간 랩탑 경로(철자 수정)를 유지하고, **운영 정본 dest는 Drive**다. 살아 있는 표: [intake-archive §4.1](../../project/intake-archive.md). 프롬프트: [raw-cloud-handoff-prompt.md](../../project/raw-cloud-handoff-prompt.md).

---

## 복사 경로 (유지)

| 원본 | 목적지 |
|------|--------|
| 분기 `.md` | `raw/quality-updates-{stem}.md` |
| `data/quarterly-processed/{stem}/*.md` | `raw/quality-updates-processed/{stem}/` |
| 본문 source 마커 파일 | `raw/quality-updates-sources/{stem}/` |

이미 있는 파일은 덮어쓰지 않는다. 바이트가 같으면 skip, 다르면 `--YYYY-MM-DD` 접미. stdout에 `copied` / `skipped` / `waiting` / `conflict`.

---

## 구현 범위 (승인 후)

1. `quarterly_handoff._copy_item_files`: 마커 세트 전부 복사; HWP “PDF 있으면 스킵 / 없으면 waiting” 제거.
2. `export_quarterly_raw.DEFAULT_DEST` 철자·테스트 갱신.
3. `test_export_quarterly_raw`: HWP/HWPX도 복사되는 기대; 누락만 waiting.
4. 살아 있는 운영: `quarterly-operations-guide` 게이트·명령에 export 검증; intake-archive 옵션3 dest 표.
5. 2026-11-05 스펙 §3에 “후속: 2026-11-30 핸드오프 스펙 우선” 한 줄(또는 해당 문단 strike 대체).

코드 착수는 **이 스펙 사용자 승인** 후.

---

## 테스트·증거

```bash
cd scripts && python -m pytest tests/test_export_quarterly_raw.py tests/test_write_quarterly_record.py -q
python scripts/export_quarterly_raw.py docs/quality-updates/YYYY/YYYY-MM-DD_to_YYYY-MM-DD.md --dest /tmp/vault-raw-dry
```

PR 본문에 dry-run 로그·변경 범위·비밀값 없음. CI: pytest / validate / lint:md / mkdocs `--strict`.

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-01 | dest: Google Drive `quality-updates-raw/` 정본; Cloud 검증 dest + Drive 업로드. D2 sidecar 필수 ([HWP sidecar](2026-12-01-hwp-markdown-sidecar-design.md) M2). |
| 2026-11-30 | 초판. 안 1 DoD(D1–D6). #210 전제. 변환/Whale/봇 Non-goal. |
