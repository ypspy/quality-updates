# 분기 raw → 클라우드(Google Drive) 핸드오프 프롬프트

Cursor Automation / Cloud Agent **본문에 붙여 넣거나**, 분기·백필 프롬프트의 raw 절을 이 계약으로 덮을 때 쓴다.  
운영 SSOT: [intake-archive.md](intake-archive.md) §4.1 · [2026-12-02 ADE Drive handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md) · [2026-11-30 handoff](../superpowers/specs/2026-11-30-quarterly-raw-handoff-design.md) · `scripts/raw_dest.py`.

---

## 안정축 (요약)

1. **정본** = Google Drive 폴더 `quality-updates-raw/{YYYY-QN}/` — **`{YYYY-QN}-raw.zip`(export dest 풀 트리) + `MANIFEST.md`**. Drive 정본 루트 폴더 id는 **`1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`**(이름 `quality-updates-raw`, 현재 부모 `90. DB`).
2. **Automation / Cloud 기본** = `QU_RAW_DEST`를 **두지 않는다**. `export_quarterly_raw --dest <local-verify-path>`로 D2/E3 Pass(waiting 0, linked D/E orphan 없음)까지 검증한 뒤, 같은 CLI의 `--pack-zip <out-dir>`로 zip·MANIFEST를 만들고 **기존** `quality-updates-raw` 루트 아래 `{YYYY-QN}/`에 스테이징한다. PC Drive sync는 필수가 아니다.
3. **대용량 zip 업로드** = Drive MCP 업로드 한도(~750KiB)를 넘는 `{YYYY-QN}-raw.zip`은 **rclone**으로 올린다. Cursor Secrets 이름만: `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON`(값·JSON 본문은 채팅·PR·git에 쓰지 않음). 작은 `MANIFEST.md`는 Drive MCP로 올려도 된다. 대용량 zip에 multipart MCP를 쓰지 않는다.
4. **`storageQuotaExceeded` 우회:** SA가 shared My Drive에 **새 파일 생성** 시 `403 storageQuotaExceeded`가 나면, Drive MCP로 **사용자 소유 stub**(빈/작은 동명 파일)을 `{YYYY-QN}/`에 만든 뒤 rclone `copyto`로 **덮어쓴다**(SA는 기존 파일 갱신은 되는 경우가 많음). 이 경로가 알려진 워크어라운드다. 조용히 스킵하지 않는다.
5. **중첩 금지:** rclone `root_folder_id`를 `1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`로 두면 원격 경로는 이미 `quality-updates-raw` **안**이다. 스테이징은 `gdrive:{YYYY-QN}/` (또는 그 id 하위 경로)만 쓴다. **`gdrive:quality-updates-raw/…`를 쓰지 않는다** — 그렇게 하면 `quality-updates-raw/quality-updates-raw/{YYYY-QN}`가 생긴다. 같은 이름의 하위 폴더를 **새로 만들지 않는다**.
6. **Drive 완결 게이트:** export/`--pack-zip` Pass만으로는 분기·백필 **done이 아니다**. 스테이징 후 Drive `{YYYY-QN}/`에 **비어 있지 않은** `{YYYY-QN}-raw.zip` + `MANIFEST.md`가 있어야 한다. 확인: `rclone lsl gdrive:{YYYY-QN}/` (또는 Drive MCP list) → `python scripts/verify_drive_raw_quarter.py {YYYY-QN} --listing <file>` (exit 0). 누락·empty면 **draft PR을 열지 않거나 Fail**.
7. **선택(미러가 있을 때만)**: sync/미러 마운트가 **실제로 존재**하면 `QU_RAW_DEST` = 그 **루트**(`…/quality-updates-raw`)를 쓸 수 있다. 스크립트가 `/{YYYY-QN}/`를 붙인다. Cloud Automation에서는 선호하지 않는다.
8. Linked `downloads/sanctions/{회차}/` · `downloads/kasb-meetings/{세션}/` 안의 미마커 첨부(orphan) → `waiting` + `orphan …` → **exit ≠ 0** (조용히 zip에 넣지 않음).
9. 개별 `.md`의 Docs 변환에 의존하지 않는다. `wiki/` 금지. `downloads/`·raw 바이너리는 PUBLIC git에 커밋하지 않음. B/C 전량 raw는 이 계약 밖.

---

## Automation / Agent에 넣을 프롬프트 (아래 펜스 안 그대로)

```text
Raw handoff dest (Quality Updates) — Cloud-only default for Automation:

1. Durable SSOT: Google Drive tree quality-updates-raw/{YYYY-QN}/ with
   {YYYY-QN}-raw.zip (full export dest tree) + MANIFEST.md.
   Dest layout: quarter md, quality-updates-processed/{stem}/,
   quality-updates-sources/{stem}/; hwp/hwpx = binary + {path}.md sidecar.
   Scope = source markers (A + linked D/E). No B/C bulk archive. No wiki/.

2. Cursor Automation / Cloud Agent default (no PC Drive sync required):
   - Leave QU_RAW_DEST unset.
   - Run: python scripts/export_quarterly_raw.py <quarter.md> --dest <local-verify-path>
   - waiting/conflict/orphan → failure (exit ≠ 0). Pass = waiting 0.
   - Linked D/E session-folder orphans are failures (do not silently zip them).
   - On Pass, pack: python scripts/export_quarterly_raw.py <quarter.md> --dest <local-verify-path> --pack-zip <out-dir>
     → <out-dir>/{YYYY-QN}-raw.zip + MANIFEST.md
   - Stage those two files into the EXISTING Drive folder id
     1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL (name quality-updates-raw) as {YYYY-QN}/:
     - Large zip (over Drive MCP ~750KiB): install/use rclone with a Google Drive
       remote backed by Cursor secret name RCLONE_DRIVE_SERVICE_ACCOUNT_JSON only
       (write the env value to a temp JSON file mode 0600; never echo the value;
       never commit it; repo is PUBLIC). Remote config uses service_account_file →
       that temp JSON; scope=drive; root_folder_id=1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL.
       With that root_folder_id, remote paths are ALREADY inside quality-updates-raw.
       Example pattern (names only):
         rclone copy <local-zip> gdrive:{YYYY-QN}/
       NEVER use gdrive:quality-updates-raw/{YYYY-QN}/ when root_folder_id is already
       1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL — that nests quality-updates-raw/quality-updates-raw.
       NEVER create a new folder named quality-updates-raw under that id.
     - If rclone create hits storageQuotaExceeded: create a user-owned stub file of the
       same name in {YYYY-QN}/ via Drive MCP, then rclone copyto overwrite the stub
       (known workaround). Do not leave the Drive quarter empty.
     - Small MANIFEST.md: Drive MCP is allowed if useful (parent = quarter folder under
       the same root id; do not create a nested quality-updates-raw folder).
     - Do not prefer multipart Drive MCP for large zips.
     - Do not prefer sidecar-only zips; do not rely on Docs conversion of individual .md.
   - After staging, verify Drive completeness (export Pass alone is NOT done):
       rclone lsl gdrive:{YYYY-QN}/ > /tmp/qu-drive-{YYYY-QN}.lsl
       python scripts/verify_drive_raw_quarter.py {YYYY-QN} --listing /tmp/qu-drive-{YYYY-QN}.lsl
     Missing/empty {YYYY-QN}-raw.zip or MANIFEST.md → do not open the draft PR (Fail).
   - Precedent folder (re-stage to full-tree after ADE lands): https://drive.google.com/drive/folders/1aZNsGYFvKVYiko5d62L1XhQGjt3gYKQN
   - Do NOT write Obsidian wiki/. Do NOT commit downloads/ or vault raw trees to the PUBLIC git repo.
   - Never put secret values in PR/chat/docs — secret *names* only.

3. Optional only when a sync/mirror mount actually exists (not preferred for Cloud):
   - Set env QU_RAW_DEST to that root of quality-updates-raw (no secrets in the value), then:
     python scripts/export_quarterly_raw.py <quarter.md>
     (writes to $QU_RAW_DEST/{YYYY-QN}/; stdout includes "dest …").
   - Or --dest <path> for an exact one-off mirror folder.
   - --pack-zip still allowed after Pass.

4. PR body: resolved --dest / Drive folder link if uploaded (or QU_RAW_DEST only if a real sync mount was used), waiting/orphan notes, and Drive completeness verify result (verify_drive_raw_quarter or rclone lsl evidence); wiki ingest stays out of QU scope. Secret names only (e.g. RCLONE_DRIVE_SERVICE_ACCOUNT_JSON) — never values. Do not open the PR if Drive staging is missing/empty after pack.
```

---

## 개정

| 날짜 | 변경 |
|------|------|
| 2026-12-03 | Drive 완결 게이트: pack 후 `{YYYY-QN}-raw.zip`+`MANIFEST.md` 비empty 검증(`verify_drive_raw_quarter`); `storageQuotaExceeded` → MCP stub + rclone `copyto` |
| 2026-12-03 | rclone `root_folder_id=1OTzwrjh5bvJHsVrJSX7BILYyENiuluwL`일 때 경로는 `gdrive:{YYYY-QN}/`만; `quality-updates-raw/quality-updates-raw` 중첩 금지 |
| 2026-12-02 | 대용량 `{YYYY-QN}-raw.zip` → rclone + Cursor secret 이름 `RCLONE_DRIVE_SERVICE_ACCOUNT_JSON`; MANIFEST는 Drive MCP 허용; multipart MCP 비선호 |
| 2026-12-02 | Full-tree `{YYYY-QN}-raw.zip` + MANIFEST; `--pack-zip`; D/E orphan = failure ([ADE handoff](../superpowers/specs/2026-12-02-ade-drive-handoff-design.md)) |
| 2026-12-02 | Automation 기본을 Cloud-only(`--dest` + Drive 스테이징)로; `QU_RAW_DEST`는 sync/미러가 있을 때만 선택 |
| 2026-12-01 | 안정축: `QU_RAW_DEST` + `/{YYYY-QN}/`; MCP 업로드는 sync 없을 때 보조 |
| 2026-12-01 | 초판. Drive `quality-updates-raw/` 정본 + Cloud 스테이징·Q3 zip 선례 |
