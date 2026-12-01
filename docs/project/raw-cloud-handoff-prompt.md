# 분기 raw → 클라우드(Google Drive) 핸드오프 프롬프트

Cursor Automation / Cloud Agent **본문에 붙여 넣거나**, 분기·백필 프롬프트의 raw 절을 이 계약으로 덮을 때 쓴다.  
운영 SSOT: [intake-archive.md](intake-archive.md) §4.1 · [2026-11-30 handoff](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md) · `scripts/raw_dest.py`.

---

## 안정축 (요약)

1. **정본** = Google Drive 폴더 `quality-updates-raw/{YYYY-QN}/` (레이아웃은 `export_quarterly_raw` 출력과 동일).
2. **쓰기 경로** = 그 트리를 가리키는 **파일시스템 dest** (Drive Desktop sync, 봇 미러, 또는 Cloud `--dest` 검증 경로). 랩탑 자체가 필수는 아님.
3. **설정**: 환경변수 이름 `QU_RAW_DEST` = sync/미러 **루트** (`…/quality-updates-raw`). 스크립트가 `/{YYYY-QN}/`를 붙인다. `--dest`가 있으면 그 경로를 그대로 쓴다.
4. MCP로 파일 낱개 업로드는 **Cloud에 sync가 없을 때** 보조(가능하면 zip + MANIFEST). `wiki/` 금지. `downloads/`·raw 바이너리는 PUBLIC git에 커밋하지 않음.

---

## Automation / Agent에 넣을 프롬프트 (아래 펜스 안 그대로)

```text
Raw handoff dest (Quality Updates) — stable axis:

1. Durable copy: Google Drive tree quality-updates-raw/{YYYY-QN}/ with the same layout export_quarterly_raw writes (quarter md, quality-updates-processed/{stem}/, quality-updates-sources/{stem}/; hwp/hwpx = binary + {path}.md sidecar).

2. Filesystem dest (required for the script):
   - Preferred: set env QU_RAW_DEST to the local sync/mirror root of quality-updates-raw (no secrets in the value). Then:
     python scripts/export_quarterly_raw.py <quarter.md>
     (writes to $QU_RAW_DEST/{YYYY-QN}/; stdout includes "dest …").
   - Or pass an exact folder: --dest <path> (Cloud verify path, one-off mirror, etc.).
   - waiting/conflict → failure (exit ≠ 0). D2 Pass = waiting 0.
   - Do NOT write Obsidian wiki/. Do NOT commit downloads/ or vault raw trees to the PUBLIC git repo.

3. Cursor Cloud without a Drive sync mount:
   - export with --dest <local-verify-path> until D2 Pass;
   - then stage to Drive quality-updates-raw/{YYYY-QN}/ (prefer one zip of sidecars + MANIFEST.md via Drive MCP; avoid relying on Docs conversion of individual .md files).
   - Precedent 2026-Q3: https://drive.google.com/drive/folders/1aZNsGYFvKVYiko5d62L1XhQGjt3gYKQN

4. PR body: resolved dest (or QU_RAW_DEST used), Drive folder link if uploaded, sidecar/waiting notes; wiki ingest stays out of QU scope.
```

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-01 | 안정축: `QU_RAW_DEST` + `/{YYYY-QN}/`; MCP 업로드는 sync 없을 때 보조 |
| 2026-12-01 | 초판. Drive `quality-updates-raw/` 정본 + Cloud 스테이징·Q3 zip 선례 |
