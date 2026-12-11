# Project Memory & Context Log — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | MEM-10 |
| **Title** | Project Memory, Decisions, Environment State & Findings |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-11 08:45:00 +05:30 |
| **Version** | 1.4 |

---

## 1. Core Architectural & Design Memory

1. **Masterclass Inspiration:** Built around Cody Schneider's autonomous marketing engineering architecture (referenced in `README.md` and `transcript.txt`), prioritizing zero-subscription local/open tools.
2. **Modular < 200 LOC Design:** Every Python source file is intentionally kept small and single-purpose (< 110 lines per module).
3. **Meta API Write-Only Principle:** `ad_platforms/meta_client.py` intentionally prohibits Meta API read-polling to avoid rate-limit bans. All campaigns are created in `PAUSED` state, while metrics ingestion is decoupled for external ETL (`performance_metrics` table).
4. **Zero-Key Fallback Design:** Every paid or external integration (`OPENAI_API_KEY`, `FAL_KEY`, `META_ACCESS_TOKEN`, Reddit JSON) has a deterministic fallback so workflows still execute end-to-end offline or without paid subscriptions.

---

## 2. Environment & Setup Discoveries (2026-12-10)

| Item | Observed State | Notes |
| :--- | :--- | :--- |
| **Host OS & Shell** | Windows (PowerShell 5.1) | Workspace: `c:\Users\Windows\Documents\ai marketing_tool` |
| **Python Interpreter** | Python `3.15.0` | Virtual environment created at `.venv\` (gitignored) |
| **Dependency Gap 1 (`pillow`)** | Missing from `requirements.txt` | Required by `creative/static_generator.py` (`from PIL import Image, ...`); installed `pillow==13.0.0` into `.venv`. |
| **Dependency Gap 2 (`pandas` / `numpy`)** | Missing from `requirements.txt` | Required by `warehouse/db_client.py` (`conn.execute(...).df()`); installed `pandas==3.1.2` and `numpy==2.5.5` into `.venv`. |
| **Deprecation Warning (`duckduckgo-search`)** | Installed `8.1.1` | Emits `RuntimeWarning` at runtime noting package was renamed to `ddgs`. |
| **FFmpeg Availability** | System `ffmpeg` absent on PATH | `imageio-ffmpeg==0.8.2` provides FFmpeg binary automatically via `imageio_ffmpeg.get_ffmpeg_exe()`. |
| **Ollama Server Connectivity** | `http://61.2.142.91:8885` reachable | `/api/tags` confirmed `llama3.2:3b` and additional local/cloud models are available. |
| **`.env` File Handling** | `.env.example` exists; `.env` not auto-loaded | `config/settings.py` reads `os.getenv(...)` directly without `python-dotenv`. |

---

## 3. Verified Runtime Behavior & Known Quirks

1. **Swipe Vault Duplicate Seeding (`swipe_vault/swipe_manager.py`):**
   - `swipe_vault.populate_default_swipes()` executes unconditionally on module import and generates a fresh `uuid.uuid4()` `swipe_id` each run.
   - Observed: Running `cli/main.py swipe-search "SaaS"` returned 3 identical `[Idea Browser - SaaS]` rows (from repeated imports/runs).
2. **DuckDB File Locking:**
   - DuckDB opens `data/marketing_warehouse.duckdb` with an exclusive file lock per process. CLI commands must run sequentially, not concurrently.
3. **Verified End-to-End Runs (2026-12-10):**
   - `cli/main.py --help`: Passed.
   - `cli/main.py swipe-search "SaaS"`: Passed (returned seeded SaaS rows).
   - `cli/main.py ltv-report`: Passed (reported empty performance data notice).
   - `cli/main.py intent-audit "https://cursor.com" "cursor ai pricing" "how to code python" "best ai code editor"`: Passed in 45s (1 approved, 2 pruned, 66.7% potential waste avoided).
   - `cli/main.py static-ads "https://cursor.com"`: Passed in 2m22s; rendered `output/images/ad_cursor_1.jpg` through `ad_cursor_5.jpg` with scores `8.0`, `9.0`, `7.5`, `8.2`, `8.0`.
   - `cli/main.py ugc-ads "https://cursor.com"`: Initial run hit FFmpeg `-12 (Cannot allocate memory)` in Step 5 (`task-118`); fixed `creative/video_editor.py` (`-r 2 -preset ultrafast -threads 1`) and verified `avatar_generator.generate_avatar_video` produced `output/video/ugc_final_7c59125c.mp4` (`RC: 0`). *(Note: one follow-up `ugc-ads` attempt hit a transient `edge-tts` WebSocket `ConnectionTimeoutError` to `speech.platform.bing.com`.)*
   - `cli/main.py ? overview` & `cli/main.py ? static_ads --add ... --passcode admin123`: Passed.
   - `cli/main.py ltv-report` (with prefilled demo data): Passed; returned 2 closed-loop LTV/ROAS rows (`roas` 5.93x and 5.06x).
   - Web Dashboard (`web/server.py`, `web/index.html`, `web/app.js`): Verified `/`, `/styles.css`, `/app.js`, `/output/images/ad_cursor_1.jpg`, `/api/bootstrap` (8 `?` help sections + prefilled data across all sections), Admin login (`admin123`), `?` help CRUD (`POST`/`PUT`/`DELETE`), and `/api/meta/deploy` offline simulation.
4. **Current Verified DuckDB Row Counts (`data/marketing_warehouse.duckdb` at 2026-12-10 22:29):**
   - `creatives`: `16` rows
   - `ad_deployments`: `3` rows
   - `performance_metrics`: `2` rows
   - `swipe_vault`: `28` rows
   - `section_help`: `9` rows (8 prefilled section defaults + 1 Admin CLI entry)
5. **Resolutions Applied:**
   - Added `section_help` table and `warehouse/help_repository.py` for `?` help storage and idempotent prefill across all tables.
   - Fixed `swipe_vault.populate_default_swipes()` to seed only when `COUNT(*) == 0`.
   - Updated `creative/video_editor.py` to `-r 2 -preset ultrafast -threads 1` to avoid FFmpeg memory exhaustion.
   - Moved DuckDB `threading.RLock()` into `warehouse/db_client.py` so long-running LLM workflows no longer block `GET /api/bootstrap` or `?` help requests.
   - Added `llm_usage_logs` table, `warehouse/usage_repository.py`, **⚙ Settings** modal link -> Section 9 (`llm_usage`) with `?` help, and `cli/main.py llm-usage` (`TC-06H` passed with real token capture: `352` prompt + `113` completion = `465` total tokens).

---

## 4. Recommended Next Improvements

1. Update `requirements.txt` to include `pillow` and `pandas` (and migrate `duckduckgo-search` -> `ddgs`).
2. Make `populate_default_swipes()` idempotent (check existing rows or use fixed deterministic IDs with `INSERT OR IGNORE`).
3. Add `python-dotenv` support in `config/settings.py` so `.env` files load automatically.
4. Pass `system=SYSTEM_MARKETER` in `static_ads_flow.py` and `ugc_video_flow.py` calls to `ollama.generate_json()`.
5. Add automated `pytest` unit/integration tests under `tests/`.
