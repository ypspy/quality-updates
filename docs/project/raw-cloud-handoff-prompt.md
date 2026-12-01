# 분기 raw → 클라우드(Google Drive) 핸드오프 프롬프트

Cursor Automation / Cloud Agent **본문에 붙여 넣거나**, 분기·백필 프롬프트의 raw 절을 이 계약으로 덮을 때 쓴다.  
운영 SSOT: [intake-archive.md](intake-archive.md) §4.1 · [2026-11-30 handoff](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md).

---

## Automation / Agent에 넣을 프롬프트 (아래 펜스 안 전부)

```text
Raw handoff dest (Quality Updates):

1. Canonical dest for quarterly raw is Google Drive folder tree:
   quality-updates-raw/{YYYY-QN}/
   under that, keep the same layout export_quarterly_raw would write:
   - quality-updates-{stem}.md (and dated variants)
   - quality-updates-processed/{stem}/
   - quality-updates-sources/{stem}/  (every source-marker file; for hwp/hwpx BOTH binary and {path}.md sidecar)

2. On Cursor Cloud (no laptop Obsidian vault):
   - Run: python scripts/export_quarterly_raw.py <quarter.md> --dest <local-verify-path>
   - Treat waiting/conflict as failure (exit ≠ 0). D2 Pass = waiting 0.
   - Then upload the verify-path tree (or at least all *.hwp.md / *.hwpx.md sidecars plus a zip of sidecars) to Drive quality-updates-raw/{YYYY-QN}/ via Google Drive MCP. Prefer a single zip archive for bulk sidecars plus MANIFEST.md listing names/sizes.
   - Do NOT write Obsidian wiki/. Do NOT commit downloads/ binaries or vault raw trees to the PUBLIC git repo.

3. Laptop / bot box may still use a local vault raw path or a Drive Desktop sync mirror of quality-updates-raw/. Prefer Drive as the durable copy when the human says raw goes to cloud.

4. Temporary precedent (2026-Q3): Cloud-produced HWP sidecars were staged at
   https://drive.google.com/drive/folders/1aZNsGYFvKVYiko5d62L1XhQGjt3gYKQN
   (2026-Q3-hwp-sidecars.zip + MANIFEST.md). Follow the same folder pattern for later quarters.

5. PR body must note: D2 verify dest used, Drive folder link or path uploaded, sidecar count, and that wiki ingest remains out of QU scope.
```

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-01 | 초판. Drive `quality-updates-raw/` 정본 + Cloud 스테이징·Q3 zip 선례 |
