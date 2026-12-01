---
name: quality-updates-writer
description: 한국 금융 규제 당국(FSS, FSC, KICPA, KASB)의 분기별 규제 업데이트 문서를 작성하거나 갱신할 때 사용. 보도자료 요약, 분기 정리, 보일러플레이트 생성, 배포 전 스킵 제거 작업을 포함.
---

> **RIGID SKILL** — 이 스킬의 모든 규칙은 엄격히 따른다. 포맷·표 스키마·들여쓰기 규칙을 임의로 변형하지 않는다.

> **SUMMARIZE 기준 (Excerpt-only):** 기본 `.claude/skills/quality-updates-writer/reference/gold-excerpts.md` (세션 1회). 전문 gold 읽기 의무 없음(선택 참고). **재주입 금지.**
> **전문 gold (선택 참고):** `docs/quality-updates/2026/2026-07-01_to_2026-09-30.md`, `docs/quality-updates/2025/2025-10-01_to_2025-12-31.md`, `docs/quality-updates/2023/2023-04-01_to_2023-06-30.md`
> **형식 DoD (작성·리뷰):** `docs-dev/summary-formats/` (제재는 `docs-dev/sanctions-format.md`)

# 에이전트 지침: Quality Updates – 회계·감사 규제 동향 요약

---

## 세션 시작 의식

### 1. Announce

스킬 호출 즉시 사용자에게 고지:

> `quality-updates-writer 스킬로 [작업 유형]을 시작합니다. SUMMARIZE 기준: gold-excerpts.md (Excerpt-only; 전문 gold는 선택 참고)`

### 2. 작업 유형 감지

사용자 요청을 분석해 **3개 유형 중 하나**로 분류:

| 유형 | 감지 키워드 |
|------|-------------|
| **SUMMARIZE** | "요약", "정리", "처리", "보도자료", "Phase" |
| **BOILERPLATE** | "보일러플레이트", "골격", "생성", "빈 문서" |
| **SKIP_REMOVAL** | "스킵 제거", "배포 정리", "skip 제거", "skip 삭제" |

### 3. TaskCreate 체크리스트 생성

유형별로 아래 태스크를 즉시 생성:

**SUMMARIZE**
- "Phase 0: 소스 경로 결정"
- "Phase 1: [링크 제목] 요약" (처리할 링크마다 1개)
- "품질 검증"

**BOILERPLATE**
- "대상 연도·분기 확인"
- "Q[N] 파일 생성" (없는 분기마다 1개)
- "완료 검증"

**SKIP_REMOVAL**
- "skip 쌍 스캔"
- "링크+skip 삭제 실행"
- "Appendix 보존 확인"

### 4. Gold / excerpts 확인 (SUMMARIZE만)

Phase 1 시작 전 **세션당 1회**:
1. `reference/gold-excerpts.md`를 Read한다.
2. 이후 링크 루프에서 gold-excerpts·전문 gold·이 SKILL.md 전문을 **다시 Read하지 않는다**. 컨텍스트 부족 시 발췌/gold를 다시 넣지 말고 §4c에 따라 REFERENCE **부분**만 로드.

### 4b. 분기 md 윈도우 (SUMMARIZE Phase 1)

대상 분기 파일 **전문 Read 금지**. 허용: 링크 줄 ±80줄, 소속 `##`/`####` 헤더, 삽입 후 해당 `!!! note`만 재확인. Appendix·타 기관 전체 로드 금지.

### 4c. REFERENCE 온디맨드

| 링크 유형 | 로드 |
|-----------|------|
| 일반 보도/공지 | A + B (세션 내 이미 로드됐으면 재Read 금지) |
| 제재·증선위 | + D |
| 입법예고·특수 | + E |
| Appendix | + G |
| 선별 판단 | + C |

매 링크 A–G 전체 재독 **금지**.

---

## 프로세스 흐름도

```dot
digraph quality_updates {
    rankdir=TB;
    "스킬 호출" [shape=doublecircle];
    "Announce" [shape=box];
    "작업 유형?" [shape=diamond];
    "TaskCreate: SUMMARIZE" [shape=box];
    "TaskCreate: BOILERPLATE" [shape=box];
    "TaskCreate: SKIP_REMOVAL" [shape=box];
    "Phase 0: 소스 결정" [shape=box];
    "Phase 1: 링크별 요약" [shape=box];
    "원문 접근?" [shape=diamond];
    "요약 작성" [shape=box];
    "OCR fallback" [shape=box];
    "접근 불가 처리" [shape=box];
    "대상 연도·분기 확인" [shape=box];
    "없는 분기 생성" [shape=box];
    "skip 스캔" [shape=box];
    "skip 쌍 삭제" [shape=box];
    "품질 검증" [shape=box];
    "완료" [shape=doublecircle];

    "스킬 호출" -> "Announce";
    "Announce" -> "작업 유형?";
    "작업 유형?" -> "TaskCreate: SUMMARIZE" [label="SUMMARIZE"];
    "작업 유형?" -> "TaskCreate: BOILERPLATE" [label="BOILERPLATE"];
    "작업 유형?" -> "TaskCreate: SKIP_REMOVAL" [label="SKIP_REMOVAL"];
    "TaskCreate: SUMMARIZE" -> "Phase 0: 소스 결정";
    "Phase 0: 소스 결정" -> "Phase 1: 링크별 요약";
    "Phase 1: 링크별 요약" -> "원문 접근?";
    "원문 접근?" -> "요약 작성" [label="예"];
    "원문 접근?" -> "OCR fallback" [label="아니오"];
    "OCR fallback" -> "요약 작성" [label="성공"];
    "OCR fallback" -> "접근 불가 처리" [label="실패"];
    "요약 작성" -> "품질 검증";
    "접근 불가 처리" -> "품질 검증";
    "TaskCreate: BOILERPLATE" -> "대상 연도·분기 확인";
    "대상 연도·분기 확인" -> "없는 분기 생성";
    "없는 분기 생성" -> "품질 검증";
    "TaskCreate: SKIP_REMOVAL" -> "skip 스캔";
    "skip 스캔" -> "skip 쌍 삭제";
    "skip 쌍 삭제" -> "품질 검증";
    "품질 검증" -> "완료";
}
```

---

## WORKFLOW — SUMMARIZE

### Phase 0: 소스 경로 결정

TaskUpdate → in_progress. 아래 우선순위 표 적용. 결정 후 TaskUpdate → completed.

| 우선순위 | 조건 | 동작 |
|----------|------|------|
| 1 | 사용자가 경로 지정 | 해당 경로 사용 |
| 2 | 해당 링크 아래 `<!-- source: … -->` 가 하나 이상 | 마커를 **모두** 사용 (아래 「여러 첨부」) |
| 3 | 요약 지시 (경로·마커 없음) | `downloads/*.pdf`에서 링크 제목 키워드 포함 파일 검색 → 매칭 시 사용 |
| 4 | "관련 PDF" 요청 | `downloads/1.pdf` 사용. 없으면 경로 확인 요청 |
| 5 | "최근 PDF" 요청 | `downloads/` 수정일 내림차순 첫 번째 파일 사용. 0건이면 경로 요청 |

**완성 요건 (첨부)**: 요약 대상 항목의 첨부 파일을 **모두** 받는다 → 마커에 있는 원문을 **끝까지** 읽는다 → 그 내용만으로 요약한다. `.hwp`/`.hwpx` 완독 = 마커 경로에 붙인 sidecar(`…/name.hwp.md` 등); `extract_hwp.py`는 이 파이프라인에서 쓰지 않는다.

`fetch_attachments.py`(또는 편집기 동일 경로)로 페이지 첨부를 모두 받아 `<!-- source: … -->`를 붙인다. 처리 기록이 `data/quarterly-processed/{분기 stem}/{YY-MM-DD}-{제목 앞 40자}.md`에 있고, 그 기록이 **같은 첨부 집합을 이미 완독**한 결과일 때만 기록을 재사용한다. 그렇지 않으면 첨부를 다시 끝까지 읽는다. 새로 확인한 사실은 표준 입력으로 `python scripts/write_quarterly_record.py <분기.md> --title <제목> --append-facts`에 넘긴다. `pdf_extracted.txt` 전문은 넘기지 않는다.

**여러 첨부**: 링크 바로 아래에 마커를 한 줄에 하나씩 연속으로 둔다. 마커가 하나인 기존 파일도 그대로 읽는다.

```
<!-- source: pdf|downloads/a.pdf -->
<!-- source: pdf|downloads/b.pdf -->
<!-- source: hwp|downloads/c.hwp -->
```

- 항목의 source 마커를 **모두** 사용한다. PDF가 있어도 같은 stem의 HWP/HWPX를 건너뛰지 않는다.
- `pdf` 마커마다 `scripts/pdf_path.txt`에 경로를 쓰고 `scripts/extract_pdf.py`로 추출한다. 순서는 마커 순서. 추출문을 **끝까지** 읽은 뒤 요약에 반영한다.
- `hwp` 마커(`.hwp` `.hwpx` `.hml`)마다 repo-root 기준 `{마커 경로}.md` sidecar를 열어 **끝까지** 읽는다. sidecar가 없으면 요약하지 않고 변환(`convert_hwp_sidecars.py` 또는 수집/fetch 재실행)을 먼저 한다.
- `file` 마커(zip·오피스 등)는 받아 둔 첨부다. 열 수 있는 본문은 끝까지 읽고, 못 열면 `web`/`clip`/`shot`으로 보완한다.
- `web` `clip` `shot` 은 아래 규칙을 따른다. 파일 마커와 함께 있으면 파일 추출을 먼저 하고, 파일에서 확인되지 않은 부분만 미리보기·클립을 본다.

**PDF 추출**: `scripts/pdf_path.txt`에 UTF-8로 경로 저장 → `scripts/extract_pdf.py` 실행 → `scripts/pdf_extracted.txt` 사용. `pypdf` 미설치 시 `pip install pypdf`. 마커가 여러 개면 이 절차를 마커마다 반복한다.

**추출 실패 시 OCR fallback (필수)**:
1. 추출 결과가 비어 있거나 의미 파악 불가 → 추출 실패로 간주
2. 우선순위 A: 큐레이터에서 미리보기 캡처 저장 → `shot` 소스 → 필요 시 OCR `clip` 근거 사용
3. 우선순위 B: 로컬 OCR 도구로 PDF→이미지 변환 후 OCR 텍스트 생성
4. OCR 후에도 확인 불가 → `<!-- 원문 접근 불가 -->` 처리 후 다음 링크

**경로 인코딩 이슈**: 파일명에 특수 유니코드(U+2019 등) 있으면 `FileNotFoundError` 발생 가능. 스크립트는 날짜 접두어(`250827*.pdf`) 패턴으로 glob 재시도함.

**WEB 소스**: 큐레이션 편집기에서 해당 링크의 WEB 미리보기(iframe) 내용을 원문 근거로 삼아 요약. 불안정 시 캡처(스크린샷) 저장 → `<!-- source: shot|downloads/...png -->`.

### Phase 1: 링크별 요약 블록 생성

링크마다: TaskUpdate → in_progress → 요약 작성 → TaskUpdate → completed.

**최우선 원칙**: 원문(PDF/HWP) 또는 큐레이터 미리보기에서 직접 확인된 내용만 포함. 추정 절대 금지.

**요약 배치**: 링크 줄 바로 하단, 사이 빈 줄 1개. 요약 블록 마지막 줄과 다음 링크 사이 빈 줄 1개.

→ 포맷·유형별 규칙: **§4c 온디맨드 표**에 따라 필요한 REFERENCE만 로드 (매 링크 A–G 전체 재독 금지)

**큐레이션 링크 상태 코드**:

| 상태 | 표시 | 처리 |
|------|------|------|
| 미결정 | 링크 줄만, source/요약 블록 없음 | 처리 전 — 제목·링크만 노출 수준 |
| 요약 필요 | `<!-- source: … -->` 를 한 줄에 하나, 첨부는 페이지에 있는 만큼 모두. `pdf`/`hwp`/`web`/`clip`/`shot`/`file` | Phase 0·1에서 마커 원문을 모두 끝까지 읽고 요약 |
| 요약 없음 | `<!-- no_summary -->` | 요약하지 않음 |
| 스킵 | `<!-- skip -->` | 편집기 저장 시 기록; 배포 전 제거 대상 |
| 완료 | `!!! note` | 기존 Phase 1 규칙대로 유지·보강 |

노트를 쓴 뒤 처리 기록이 없고 항목이 `skip`, `no_summary`가 아니면 `python scripts/write_quarterly_record.py <분기.md> --title <제목>`을 호출한다. 표준 입력은 원문에서 확인한 사실이며, 사이트 노트에 넣지 않은 사실도 포함한다. `data/quarterly-processed/` 파일은 직접 편집하지 않는다. `위원 논의`를 의사록으로 채운 뒤에는 `python scripts/write_quarterly_record.py <분기.md> --title <제목> --append-minutes`를 호출한다. 2026년 3분기 항목에는 이 명령을 실행하지 않는다. 그 항목의 첫 기록은 내보내기가 기존 노트에서 만든다. 같은 제목이 둘이면 `--date YY-MM-DD`를 붙인다.

---

## WORKFLOW — BOILERPLATE

**적용 시점**: 사용자가 "○년도 분기 보일러플레이트 생성", "○년 분기별 골격 추가" 등으로 요청한 경우.

### STEP 1: 연도·분기 확인

- 사용자 요청에서 대상 연도 추출
- `docs/quality-updates/{연도}/` 내 기존 파일 목록 확인
- 없는 분기만 생성 대상으로 설정 (기존 파일 덮어쓰기 절대 금지)

### STEP 2: 분기 파일 생성 (없는 분기마다 반복)

**우선**: 크롤러로 골격(링크 목록 + Appendix A) 생성.

```bash
python scripts/crawl.py --year {연도} --quarter {N}
```

- 출력: `docs/quality-updates/{연도}/{연도}-MM-DD_to_{연도}-MM-DD.md`
- 파일이 이미 있으면 skip (덮어쓰기 금지). 크롤러가 front matter·4개 기관 섹션·Appendix를 채움.
- **Phase 2 집계 요약(Executive Summary·기관별 요약·시사점)은 생성하지 않음** — SUMMARIZE는 Phase 1 링크 note만 추가.

크롤러를 쓸 수 없을 때만 아래 수동 템플릿으로 빈 골격을 작성한다.

**파일 경로**: `docs/quality-updates/{연도}/{연도}-MM-DD_to_{연도}-MM-DD.md`

**분기별 구간**:
- Q1: `01-01` ~ `03-31`
- Q2: `04-01` ~ `06-30`
- Q3: `07-01` ~ `09-30`
- Q4: `10-01` ~ `12-31`

**필수 구조**:

````markdown
---
title: "{연도} Q{N} 회계·감사 규제 동향"
description: "{연도}년 {N}분기 금융감독원·금융위원회·한국공인회계사회·한국회계기준원 주요 규제 동향"
jurisdiction: KR
year: {연도}
frequency: quarterly
period_label: "{연도}-Q{N}"
period:
  start: "{연도}-MM-DD"
  end: "{연도}-MM-DD"
category: regulatory-updates
agencies:
  - 금융감독원
  - 금융위원회
  - 한국공인회계사회
  - 한국회계기준원
tags:
  - 회계
  - 감사
  - 규제동향
---

## 금융감독원

#### 보도자료

해당사항 없음

#### 세칙제ㆍ개정예고

해당사항 없음

#### 회계감독 동향자료

해당사항 없음

---

## 금융위원회

#### 보도자료

해당사항 없음

#### 제재 의결

해당사항 없음

#### 고시/공고/훈령

해당사항 없음

#### 입법예고/규정변경예고

해당사항 없음

---

## 한국공인회계사회

#### 알림마당 - 공지사항

해당사항 없음

#### 회계감사 - 감사인증기준

해당사항 없음

---

## 한국회계기준원

#### 소통광장 - 공지사항

해당사항 없음

#### 소통광장 - 보도자료

해당사항 없음

#### 주요일정

해당사항 없음
````

**참고 템플릿**: `docs/quality-updates/2023/2023-04-01_to_2023-06-30.md` 참조.

### STEP 3: 완료 검증

생성된 파일 경로 목록 출력. 품질 검증 체크리스트(BOILERPLATE 유형) 확인.

---

## WORKFLOW — SKIP_REMOVAL

**적용 시점**: 사용자가 배포·정리 단계에서 "스킵 제거", "skip 삭제" 등을 요청한 경우.

### STEP 1: skip 쌍 스캔

- 대상: `docs/quality-updates/**/*.md` 본문 (특히 `## Appendix` 이전 구역)
- 식별: 표준 링크 줄 `- (YY-MM-DD) [제목](URL)` 바로 다음(빈 줄 0~1개 허용)에 **단독 줄** `<!-- skip -->`이 오는 쌍

### STEP 2: 삭제 실행

**우선**: `python scripts/prepare_deploy.py` (또는 `--dry-run`으로 미리보기). Appendix 이전 구역의 skip 쌍만 제거하고 `validate_content --strict`를 실행한다.

수동 삭제 시:

- 링크 줄 + `<!-- skip -->` 줄 함께 삭제
- 미결정 링크(skip 없음)는 보존
- 앞뒤 리스트 빈 줄 정리

### STEP 3: 보존 확인

- `## Appendix A. Complete List of Retrieved Items (Unfiltered)` 구역의 링크는 삭제하지 않음
- `<!-- skip -->`이 없는 링크만 있는 행은 미결정이므로 삭제하지 않음

---

## REFERENCE A. 블록 문법·들여쓰기

| 상황 | 문법 |
|------|------|
| 모든 링크 요약 (일반·긴 요약·Type A·Type B) | `!!! note "…"` (title만 유형별 상이) |
| Appendix·부가 목록 (REFERENCE G·E) | `??? info "…"` |

**들여쓰기**: 요약 블록은 링크 줄 하단 4칸, 블록 내용은 추가 4칸, 블록 줄과 첫 내용 사이 빈 줄 1개 필수.

```markdown
- (24-12-04) [제목](https://...)

    !!! note "주요 내용"

        - 첫 번째 불릿
            - 하위 불릿 (4칸 추가)
```

---

## REFERENCE B. 작성 규칙

- **불릿 수**: 3~7개 (긴 문서 8~9, 짧은 공지 2~3 허용)
- **접두어**: 블록 단위로 하나만 사용 (혼용 금지)
    - **스타일 A 괄호**: 서사적 흐름 — `(배경)`, `(개요)`, `(향후)` 등 (2~6자)
    - **스타일 B 볼드-콜론**: 독립 주제 — `**감사전 재무제표**: …`
- **볼드**: 핵심 제도명·기관명·기준치·키워드에만
- **어미**: 명사형/~함/~임/~예정 (음/슴체·합니다체 금지)
- **내용 증류**: what·why·impact 중심, 수치·금액·날짜는 보존, 원문 재현 금지

---

## REFERENCE C. 요약 대상 선별 기준

**요약 O**: 정책 변경·제도 개정, 감독 운영계획, 주요 간담회·설명회, 제재 조치(과징금·제재), 표준감사시간, 내부회계관리제도, 보험건전성(IFRS17·K-ICS), K-IFRS 제·개정, 입법예고/규정변경예고, 중대 회계부정 별도 보도, 심사·감리 지적사례, 회계기준원 질의회신

**요약 X**: 시험 일정·합격자, 단순 통계, 절차적 공지, 포상금 실적, 뉴스레터

**경계 사례**:
- 동일 보도자료 금감원·금융위 양쪽 → 원 발표 기관에 요약, 다른 쪽 링크만
- 동일 보도자료 금감원·기준원 양쪽 → 정책 주체에 요약, 기준원은 별도 관점(제·개정 공표 등) 있을 때만
- 조사·감리결과 금감원·금융위 동일 건 → 금융위에 Type A 표, 금융위 짝 있는 금감원 조사·감리결과는 본문에서 제외, 짝 없으면 링크 유지
- 2026-11-21 윤석님 결정
- 중대 회계부정 별도 보도 → Type A/B 표와 별도 `!!! note "주요 내용"` 서술 블록

---

## REFERENCE D. 제재 조치 표 스키마

### Type A — 금융위 최종 과징금 부과

표 스키마 (**변경 금지**): `| 회사명 | 대상자 | 위반내용 | 과징금 부과액 |`

- 금액: **N.N백만원**, 반복 부호(〃) → 원래 텍스트 치환
- 회사명: 변경 시만 기재, 후속 행 비움
- 대상자: `회사`, `대표이사`, `前대표이사 등 ○인`, `담당임원 등 ○인`, 회계법인명
- 위반: `회계처리기준을 위반하여 재무제표 작성` / `회계감사기준을 위반하여 감사업무 수행`

### Type B — 증선위 조치 의결

접기 블록 안에 **회사별 조치 요약** 표는 항상 포함. **감사인 및 공인회계사 조치 요약** 표는 붙임에 감사인·공인회계사 조치가 있을 때만 포함.

1. **회사별 조치 요약**: `| 회사명 | 구분 | 주요 지적사항 | 주요 조치 |`
2. **감사인 및 공인회계사 조치 요약** (조치 있을 때만): `| 회사 | 주요 지적사항 | 대상 | 조치 |`

- **구분**: 유가증권시장/코스닥시장 상장, 비상장 등 붙임 기준으로 구체 표기
- **지적사항·조치**: 붙임(PDF/HWP)에서 구체 위반 내용·조치 추출
- 한공회 위탁감리위원회 조치 → 회사 열에 `(한공회 위탁감리)`, 지적사항에 위반 유형·대상 회사 수

`제재 의결` 항목은 Type A 또는 Type B 표 아래에 `!!! info "안건 분석"`을 두고, 그 다음에 `!!! note "위원 논의"`를 둔다. 안건 분석에는 의안 번호, 지적, 조치안, 보도 표의 어느 행과 맞는지를 적는다. 위원 질의와 의결은 위원 논의에 둔다. 두 상자를 한 노트로 합치지 않는다. 의사록을 읽지 않았으면 `미공개` 한 줄만 둔다. 다시 요약할 때 이 노트를 지우지 않는다. 표의 회사명과 금액은 고치지 않는다. 문체는 명사형, `~함`, `~임`, `~예정`이다. 처리 기록이 있으면 그 기록의 `## 위원 논의`로 이 노트를 쓴다. 기록 파일은 `write_quarterly_record.py`로만 고친다.

안건 분석의 첫 불릿은 같은 항목 위원 논의의 출처 줄과 같다. `attach_sanction_minutes.decision_source_bullet`가 만든 `- (출처) [첨부 이름](https://www.fsc.go.kr/comm/getFile?srvcId=BBSTY1&upperNo=<글번호>&fileTy=ATTACH&fileNo=<n>)`을 둔다. 의안 번호가 있으면 한 칸 뒤에 적고, 공개일만 있으면 링크 바로 뒤에 `(YYYY.M.D. 공개)`를 붙인다. 첨부 이름은 확장자와 끝의 `(홈)`을 뺀 파일명이다. 회차는 증선위 의결정보(no020102)와 금융위 의결정보(no020101) 글 제목으로 맞춘다. 파일명에 `안건`과 `의결서`가 함께 있는 첨부 하나의 fileNo를 쓴다. 2로 고정하지 않는다. 그런 첨부가 없거나 둘 이상이면 링크를 만들지 않는다. 표시 이름에도 `안건`과 `의결서`가 함께 있어야 하고, `의사록`만 있는 이름은 통과하지 않는다. 이름이 `(공개용) 의결 NNN.`으로 시작하면 그 예외를 통과시킨다. 링크 뒤에는 `의결 제N호`가 있어야 하고, 보고 안건은 `보고 제N호`로 적는다. 2026년 1분기부터 이 줄이 없으면 `validate_content.py --strict`가 오류다. 그 전 분기 문서는 이 검사를 하지 않는다.

위원 논의의 의사록 출처는 `attach_sanction_minutes.minutes_source_bullet`가 만든다. 표시 이름은 지금처럼 「의사록」을 포함한 회의 이름이다. 주 링크는 그 글 첨부 목록에서 파일명에 「의사록」이 있는 파일의 `https://www.fsc.go.kr/comm/getFile?srvcId=BBSTY1&upperNo=<글번호>&fileTy=ATTACH&fileNo=<n>`이다. fileNo는 그 첨부의 번호다. fileNo를 하드코딩하지 않는다. 같은 줄 끝에는 가운데점(`·`) 앞뒤에 공백을 두고 `[게시물](https://www.fsc.go.kr/no020102/<글번호>)` 또는 `no020101` 게시글 주소를 붙인다. PDF 의사록이 있으면 그 파일을 고르고, PDF가 없고 HWP·HWPX 의사록만 있으면 그 파일을 고른다. 이름에 「의사록」인 첨부가 없으면 링크를 만들지 않고 위원 논의는 `미공개`다. 2026년 1분기부터 출처 줄이 있으면 주 링크가 위 getFile 주소이고 표시 이름에 「의사록」이 있어야 한다. `미공개` 줄은 통과한다. 확장자는 검사하지 않는다. 그 전 분기 문서는 이 검사를 하지 않는다.

의사록이 공개된 분기에서는 `attach_sanction_minutes.py`를 먼저 실행한다. 그 명령은 실명과 의안번호만 붙인다. 이어서 그 분기 파일에 의사록 마커가 있는 회의의 `downloads/sanctions/.../record.md`에서 연결이 `unmatched`인 PDF만 연다. 같은 회의의 보도 한 건과 지적사항·금액이 맞으면 그 의안의 unmatched 출처를 그 보도 항목으로 옮긴다. 기호가 비슷하다는 이유로는 옮기지 않는다. 실명인데 회사명 칸에 없어 스크립트가 놓친 파일도 여기서 읽는다. 맞는 보도가 없거나 둘 이상이면 `#### 제재 의결` 맨 끝에 헤더 없이 `- 분기중 미보도 항목` 불릿 하나로 둔다. 그 불릿 아래에 안건마다 `!!! info "안건 분석"`을 두고, 첫 불릿은 의결서 출처이며, 이어서 안건과 제목을 한 줄로 엮은 뒤 요약, 의결정보 순으로 적는다. 요약은 두 문장을 넘기지 않는다. PDF 출처는 그 불릿에 둔다. 조치 표와 `위원 논의`는 만들지 않는다. 같은 의안번호의 안건과 의결서는 한 항목에 둔다. 번호가 없는 보고는 파일마다 한 항목이다. 표시 제목은 `제N차 증권선물위원회(YYYY.M.D.)` 또는 `제N차 금융위원회(YYYY.M.D.)` 뒤에 의안 이름을 붙인다. 월·일의 앞쪽 0은 뺀다. 의안 이름은 공개용 안건 파일명을 우선하고, 없으면 의결서 파일명을 쓴다. 확장자, 앞쪽 `(공개용)`과 그 뒤 공백, 앞쪽 `(의결서)`와 그 뒤 공백, 앞쪽 `금융위 의결서(제YYYY-N호)_`, 끝의 `_공개용`을 뺀다. `의결128`은 `의결 128.`으로 맞춘다. 순서는 회의일, 그다음 의안번호다. 다시 요약할 때 `분기중 미보도 항목`, 보도 항목의 `안건 분석`, `위원 논의`는 지우지 않는다. `record.md`는 고치지 않는다. PDF를 읽을 수 없으면 제목만 쓰고 출처 마커는 쓰지 않는다.

---

## REFERENCE E. 특수 유형 요약

### 심사·감리 지적사례

`!!! note` 안에 **비불릿 서두 문단**(맥락·통계) + **중첩 `??? info`**(검색경로 링크, ■ 카테고리 헤더, 번호 목록)

### 중대 회계부정 서술 블록

Type A/B 표와 **별도 링크**에 대해 `!!! note "주요 내용"` 작성. 괄호 접두어((조치 개요)·(위반 1)·(유의사항)·(향후))로 서사 구성. 중대성 지표(자기자본 대비 비율, 검찰 고발 등) 포함.

### 입법예고/규정변경예고

외부감사법 관련 개정안 반드시 요약. 괄호 접두어((개정 이유)·(가중·감면)·(의견 제출) 등). 의견 제출 기한 **볼드**.

### 회계기준위원회·지속가능성기준위원회 회의(한국회계기준원 주요일정)

`!!! note "주요 내용"` 안에 `□ 의결 안건` / `□ 보고 안건` 헤더, 각 `- 제○호 …` 불릿.

- **줄 배치**: `□ 의결 안건` 다음 빈 줄 1개 → 의결 불릿 → 빈 줄 1개 → `□ 보고 안건` → 빈 줄 1개 → 보고 불릿
- **볼드**: 의결·보고 안건 내 제도명에 볼드 사용 안 함
- 해당 없으면 `해당사항 없음`
- 기준 예시: `docs/quality-updates/2026/2026-07-01_to_2026-09-30.md` 내 회계기준위원회·지속가능성기준위원회 요약 블록 참조 (`docs-dev/summary-formats/kasb-schedule.md`)

---

## REFERENCE G. Appendix A 구조

파일 말미에 크롤러 전체 목록(필터링 전)을 `??? info` 중첩 구조로 배치.

```markdown
## Appendix A. Complete List of Retrieved Items (Unfiltered)

??? info "전체 자료 (전문가 가공 전)"

    ??? info "금융감독원"
        **보도자료**
        - (YY-MM-DD) [제목](URL)
        ...
    ??? info "금융위원회"
        ...
```

---

## 출력 요건

- 언어: 한국어 / 포맷: Markdown (MkDocs 호환) / 복사-붙여넣기 즉시 사용 / 템플릿 밖 메타 텍스트 없음

---

## 품질 검증 체크리스트

완료 전 TaskCreate로 생성 후 항목별 확인:

`docs/` Markdown을 작성하거나 수정했으면 `npm run lint:md`를 실행하고, 실패하면 오류를 모두 고친 뒤 다시 통과시킨다. 절차는 `AGENTS.md`의 Markdown lint 제약을 따른다.

### SUMMARIZE 유형

- [ ] 유효한 MkDocs 마크다운 (admonition 중첩, 들여쓰기 4칸)
- [ ] 요약 블록 내 URL 없음
- [ ] 모든 note는 `!!! note` (Appendix·중첩 `??? info`는 REFERENCE E·G)
- [ ] 접두어 스타일 블록 내 일관 (스타일 A/B 혼용 없음)
- [ ] 어미 규칙 준수 (Phase 1: 명사형/~함/~임)
- [ ] 수치·날짜·기준치 원문 보존
- [ ] PDF 추출 실패 시 OCR fallback 1회 수행 후 접근불가 판단
- [ ] Type A 표: 스키마·백만원 단위·반복부호 치환
- [ ] Type B 표: 회사별 필수, 감사인 조치 표는 조치 있을 때만
- [ ] 안건 분석 첫 불릿은 `decision_source_bullet` 의결서 출처. fileNo는 2로 고정하지 않는다
- [ ] 위원 논의 의사록 출처는 `minutes_source_bullet`. 주 링크는 첨부 파일명의 「의사록」 fileNo이고, fileNo를 하드코딩하지 않는다. 같은 줄에 게시물 링크를 남긴다. 첨부가 없으면 `미공개`
- [ ] Appendix A 파일 말미 배치, 원본 링크 보존

### BOILERPLATE 유형

- [ ] 기존 파일 덮어쓰기 없음
- [ ] YAML frontmatter 완전 작성 (period_label, agencies 포함)
- [ ] 4개 기관 섹션 헤더 완전 포함

### SKIP_REMOVAL 유형

- [ ] Appendix A 구역 링크 삭제 없음
- [ ] 미결정 링크(skip 없음) 보존
- [ ] 삭제 전후 빈 줄 정리 완료

---

> 패턴 예시는 `reference/gold-excerpts.md` 우선. 전문 gold(`2026-07-01_to_2026-09-30.md`, `2025-10-01_to_2025-12-31.md`, `2023-04-01_to_2023-06-30.md`)는 선택 참고.
