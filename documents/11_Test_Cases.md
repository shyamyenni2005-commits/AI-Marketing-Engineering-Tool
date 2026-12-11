# Test Cases & Verification Results — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | QA-11 |
| **Title** | Test Cases & Observed Execution Matrix |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-11 08:45:00 +05:30 |
| **Version** | 1.3 |

---

## 1. Test Environment Summary

- **Python:** `3.15.0` inside `.venv`
- **Dependencies:** `requirements.txt` + `pillow==13.0.0` + `pandas==3.1.2` + `numpy==2.5.5`
- **Ollama Host:** `http://61.2.142.91:8885` (`llama3.2:3b`)
- **Database:** `data/marketing_warehouse.duckdb`
- **FFmpeg Binary:** `imageio-ffmpeg` (`ffmpeg-win-x86_64-v9.0.2.exe`)

---

## 2. Executed CLI & Integration Test Cases (Observed on 2026-12-10)

| Test ID | Test Case Name | Command / Input | Expected Result | Observed Result | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **TC-01** | CLI Help Menu | `.venv\Scripts\python.exe cli/main.py --help` | Exits `0` and lists 5 subcommands (`static-ads`, `ugc-ads`, `intent-audit`, `ltv-report`, `swipe-search`). | Printed full usage & 5 commands; exited `0`. | **PASS** |
| **TC-02** | Swipe Vault Search | `.venv\Scripts\python.exe cli/main.py swipe-search "SaaS"` | Returns matching SaaS hook(s) from DuckDB `swipe_vault`. | Returned `[Idea Browser - SaaS]` records (3 duplicate rows due to import seeding); exited `0`. | **PASS** *(with duplicate-seed quirk)* |
| **TC-03** | LTV Report (Empty Metrics) | `.venv\Scripts\python.exe cli/main.py ltv-report` | Handles empty `performance_metrics` gracefully without SQL error. | Printed `"No live ad performance data synced yet..."`; exited `0`. | **PASS** |
| **TC-04** | Pre-Spend Search Intent Audit | `.venv\Scripts\python.exe cli/main.py intent-audit "https://cursor.com" "cursor ai pricing" "how to code python" "best ai code editor"` | Scrapes `cursor.com`, evaluates 3 terms via Ollama, prints approved/pruned keywords & waste %. | Duration 45s: `Total Evaluated: 3`, `Potential Waste Avoided: 66.7%` (1 approved, 2 pruned); exited `0`. | **PASS** |
| **TC-05** | Static Ads Full E2E Pipeline | `.venv\Scripts\python.exe cli/main.py static-ads "https://cursor.com"` | Scrapes brand, mines VoC (Reddit/DDG), generates & scores 5 concepts, renders 5 `1080x1080` JPGs, persists 5 rows in `creatives`. | Duration 2m22s: generated `ad_cursor_1.jpg`..`ad_cursor_5.jpg` (scores `8.0`, `9`, `7.5`, `8.2`, `8`), `creatives` count = `5`; exited `0`. | **PASS** |
| **TC-06** | UGC Video Full E2E Pipeline | `.venv\Scripts\python.exe cli/main.py ugc-ads "https://cursor.com"` & `avatar_generator` render | Scrapes brand, writes 30s script, synthesizes MP3 via Edge-TTS, renders `1080x1920` MP4. | Initial FFmpeg OOM fixed (`-r 2 -preset ultrafast -threads 1`); two-pass `avatar_generator` produced `ugc_final_7c59125c.mp4` (`RC: 0`). (Live `edge-tts` call subject to external network reachability). | **PASS (Video Render Fixed)** |
| **TC-06B** | CLI `?` Help View & Admin Add | `.venv\Scripts\python.exe cli/main.py ? overview` & `? static_ads --add ... --passcode admin123` | Displays stored `?` help and appends Admin entry when passcode matches. | Printed `overview` help; inserted `help_e8a5e225` into `static_ads`. | **PASS** |
| **TC-06C** | Web Dashboard Prefill & Static Assets | `GET /`, `/styles.css`, `/app.js`, `/output/images/ad_cursor_1.jpg`, `/api/bootstrap` | All 8 sections prefilled with data and `?` help entries (`len(help_map)==8`). | HTTP 200 on all assets; `summary`: 6 creatives, 2 deployments, 2 metrics, 28 swipes, 9 help rows. | **PASS** |
| **TC-06D** | Admin Passcode Auth & `?` Help CRUD | `POST /api/help` (no auth -> 403), `POST /api/admin/login` (wrong -> 401, `admin123` -> 200), `POST`/`PUT`/`DELETE /api/help` | Non-admin blocked; Admin token enables adding, editing, and deleting custom `?` entries. | Verified 403/401 guards and full 201/200/200/200 CRUD lifecycle. | **PASS** |
| **TC-06E** | Closed-Loop LTV Report (Prefilled) | `.venv\Scripts\python.exe cli/main.py ltv-report` | Joins `creatives`, `ad_deployments`, `performance_metrics` and returns ROAS & avg LTV. | Returned 2 records (`roas` `5.93` and `5.06`); exited `0`. | **PASS** |
| **TC-06F** | Meta Offline Deploy Endpoint | `POST /api/meta/deploy` | Simulates upload & creates `PAUSED` deployment in `ad_deployments`. | Returned `DEPLOYED_PAUSED` status cleanly; exited `200`. | **PASS** |
| **TC-06G** | All 8 `?` Sections & Inline Edit/Delete UI | `GET /`, `GET /app.js`, `POST`/`PUT`/`DELETE /api/help` (`task-310`) | All 8 sections render `data-help-section`, `editHelp`/`deleteHelp` exposed, and full CRUD succeeds. | Verified 8 `data-help-section` buttons, `editHelp`/`deleteHelp` in `app.js`, and `POST`/`PUT`/`DELETE` HTTP 201/200/200 (`creatives=16`). | **PASS** |
| **TC-06H** | Settings Modal Link & LLM Usage Telemetry | `cli/main.py llm-usage`, `intent-audit "https://cursor.com" "best ai code editor"`, `GET /api/llm-usage`, `GET /` | Captures real Ollama `prompt_eval_count`/`eval_count` per task; Settings modal links to Section 9 (`llm_usage`) with `?` help. | Live log recorded (`search_intent_audit`: 352 prompt / 113 completion / 465 total tokens); 9 `data-help-section` buttons & `settingsBtn`/`openLlmUsageLink` verified; totals: 5 calls, 2,566 tokens. | **PASS** |

---

## 3. Unit & Functional Test Cases (Design & Coverage Matrix)

| Test ID | Module / Function | Scenario | Input / Setup | Expected Behavior |
| :--- | :--- | :--- | :--- | :--- |
| **TC-07** | `BrandScraper.extract_clean_brand_name` | Title with separators | `url="https://cursor.com"`, `title="Cursor - The AI Code Editor"` | Returns `"Cursor"` matching domain segment. |
| **TC-08** | `BrandScraper.extract_brand_profile` | Page without hex colors | Mock HTML with no `#hex` codes | Returns fallback `brand_colors = ["#1E40AF", "#F59E0B"]`. |
| **TC-09** | `VoiceOfCustomerScraper.scrape_reddit_pain_points` | Reddit HTTP 429/403 block | Mock Reddit 429 -> DuckDuckGo returns 2 posts | Falls back cleanly to DuckDuckGo results without raising. |
| **TC-10** | `VoiceOfCustomerScraper.scrape_reddit_pain_points` | Both Reddit and DDG fail | Mock network exceptions on both | Returns 1 generic fallback pain-point dictionary. |
| **TC-11** | `OllamaClient.generate` | Primary model timeout/error | `model="custom:model"` raises `RequestException`; `FAST_TEXT_MODEL="llama3.2:3b"` | Retries once against `FAST_TEXT_MODEL` with 60s timeout. |
| **TC-12** | `OllamaClient.generate_json` | JSON wrapped in markdown/prose | Raw output `"Here is JSON:\n{\"ok\": true}\nDone"` | Extracts `{...}` slice and returns `{"ok": True}`. |
| **TC-13** | `sanitize_speech_text` | Script with timestamps & stage cues | `"(0-3s) [Hook] Stop *wasting* time (smiling)!"` | Returns `"Stop wasting time!"` with no timestamps/brackets/markdown. |
| **TC-14** | `ScriptTranscriber.verify_alignment` | Matching vs mismatched tokens | `script_words=["hello","world"]` vs timestamps `["hello","word"]` | Returns `is_perfect_read=False`, `mismatch_count=1`, index `1`. |
| **TC-15** | `StaticAdGenerator._render_local_graphic` | Valid 6-char hex accent | `brand_colors=["#FF5500"]`, `width=1080`, `height=1080` | Saves `1080x1080` JPEG with accent RGB `(255, 85, 0)`. |
| **TC-16** | `MetaWriteClient.deploy_creative` | Offline mode (no token) | `META_ACCESS_TOKEN=""`, `META_AD_ACCOUNT_ID=""` | Returns `simulated_campaign_999`, `DEPLOYED_PAUSED`, inserts row into `ad_deployments`. |
| **TC-17** | `MetaWriteClient.create_ad_campaign` | Live Meta API call | Valid token + account ID | Sends `POST /v21.0/act_<id>/campaigns` with `status="PAUSED"`. |
| **TC-18** | `MarketingRepository.get_ltv_report` | Zero spend guard | Row with `spend_usd=0.00`, `revenue_usd=100.00` | `CASE WHEN SUM(m.spend_usd) > 0 ... ELSE 0` prevents divide-by-zero; returns `roas=0`. |
