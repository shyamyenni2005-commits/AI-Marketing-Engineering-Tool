# User Manual — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | UM-06 |
| **Title** | Operator User Manual (Setup, CLI Usage, URLs & Multi-Level Access Guide) |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 23:02:00 +05:30 |
| **Version** | 1.3 |

---

## 1. Prerequisites & Installation

### 1.1 System Requirements
- **OS:** Windows 10/11 (PowerShell), macOS, or Linux
- **Python:** Python 3.10+ (verified on Python 3.15.0)
- **Network:** Access to Ollama server (`http://61.2.142.91:8885`), target landing pages, Reddit/DuckDuckGo, and Microsoft Edge-TTS service.
- **FFmpeg:** Automatically provided via `imageio-ffmpeg` (no separate system install required).

### 1.2 Virtual Environment Setup (Windows PowerShell)
```powershell
cd "c:\Users\Windows\Documents\ai marketing_tool"
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt pillow pandas
```

> **Important Note:** `pillow` and `pandas` (plus `numpy`) are required at runtime by `creative/static_generator.py` and `warehouse/db_client.py` (`.df()`), even though they are not yet listed in `requirements.txt`.

---

## 2. URLs & Login / Authentication Details at Different Levels

Because this tool integrates local storage, an unauthenticated Ollama server, free public services, and optional paid ad/media platforms, access is organized into **5 distinct security/access levels**.

> [!IMPORTANT]
> **Credential Security Policy:** No hardcoded passwords or personal user logins exist in this repository. All secrets are supplied via environment variables (see `.env.example`) and **must never be committed to Git** (`.env` is gitignored).

### Level 1 — Local Workstation, Web Dashboard & Analytical Warehouse
| Component | Path / URL | Auth / Login Details | Privilege Level |
| :--- | :--- | :--- | :--- |
| **Web Dashboard UI (Standard User)** | `http://127.0.0.1:8080` (configurable via `WEB_HOST`, `WEB_PORT`) | No login required to view prefilled sections, run workflows, or read `?` help popovers | Standard User (Read `?` + Run Pipelines) |
| **Web Dashboard UI (Admin Mode)** | `http://127.0.0.1:8080` -> **Admin Login** button / `/api/admin/login` | Passcode via `ADMIN_PASSCODE` env var (default in `.env.example`: `admin123`) | Admin (Add, Edit, Delete `?` help entries in `section_help`) |
| **CLI Entry Point** | `cli/main.py` (local filesystem) | OS session; `help-section` / `? --add` requires `--passcode <ADMIN_PASSCODE>` | Full local execution / Admin CLI |
| **DuckDB Database** | `data/marketing_warehouse.duckdb` | Local file lock; no username/password | Read / Write / DDL |
| **Output Media Folders** | `output/images/`, `output/audio/`, `output/video/` | Local filesystem permissions (served at `/output/...` by Web UI) | Read / Write |

### Level 2 — Local / Remote Ollama LLM Inference Server (Network Endpoint, No User Login by Default)
| Component | Endpoint URL | Auth / Login Details | Models Configured |
| :--- | :--- | :--- | :--- |
| **Ollama Base URL** | `http://61.2.142.91:8885` | No API key or login header used by `OllamaClient`; controlled via network/firewall reachability | `llama3.2:3b` (default & fallback) |
| **Ollama Generate API** | `http://61.2.142.91:8885/api/generate` | HTTP `POST` JSON (`OLLAMA_TIMEOUT=120`s) | `DEFAULT_TEXT_MODEL`, `FAST_TEXT_MODEL` |
| **Ollama Model List** | `http://61.2.142.91:8885/api/tags` | HTTP `GET` (health/model inspection) | Includes `llama3.2:3b`, `qwen2.5-coder:14b`, etc. |
| **Vision Model (Optional)** | `http://61.2.142.91:8885` | Requires pulling `llama3.2-vision:11b` on server | `VISION_MODEL=llama3.2-vision:11b` |

*To override with your own local Ollama instance:*
```powershell
$env:OLLAMA_HOST = "http://localhost:11434"
$env:DEFAULT_TEXT_MODEL = "llama3.2:3b"
```

### Level 3 — Free Public Web & Speech Services (Unauthenticated)
| Service | URL Used in Code | Auth / Login Details | Rate / Access Notes |
| :--- | :--- | :--- | :--- |
| **Target Landing Pages** | User-supplied URL (e.g., `https://cursor.com`) | Public HTTP/HTTPS GET with browser `User-Agent` | Must be publicly reachable without login |
| **Reddit VoC Search** | `https://www.reddit.com/search.json` | Custom `User-Agent: MarketingTool-VoC/1.0 (ResearchBot; contact@example.com)` — no OAuth login | Falls back to DuckDuckGo if blocked (429/403) |
| **DuckDuckGo Fallback** | `duckduckgo-search` (`DDGS`) | Anonymous public search | Automatic fallback in `reddit_scraper.py` |
| **Microsoft Edge-TTS** | Edge ReadAloud WebSocket (managed by `edge-tts`) | Free public endpoint; no Microsoft login or API key | Requires outbound internet |

### Level 4 — Optional Paid Media & Ad Platform APIs (Token / API-Key Authenticated)
When credentials below are **left blank**, the tool runs in **Safe Offline / Simulation Mode** (or falls back to Pillow / FFmpeg / static benchmark ads).

| Platform | API Endpoint URL | Portal / Login URL to Obtain Credentials | Required Env Vars | Access Scope / Level |
| :--- | :--- | :--- | :--- | :--- |
| **Meta Marketing API (Write-Only)** | `https://graph.facebook.com/v21.0/act_<ID>/adimages` & `/campaigns` | Meta for Developers (`https://developers.facebook.com/`) & Meta Business Suite (`https://business.facebook.com/`) — login with your Meta Business Admin account | `META_ACCESS_TOKEN`<br>`META_AD_ACCOUNT_ID` | **Write-Only** (`ads_management` permission; creates `PAUSED` campaigns only) |
| **Meta Ad Library** | `https://graph.facebook.com/v21.0/ads_archive` | Meta Ad Library API (`https://www.facebook.com/ads/library/api/`) — requires Meta Developer identity verification | `META_ACCESS_TOKEN` | **Read-Only** public active ads archive |
| **OpenAI Image API (Optional)** | `https://api.openai.com/v1/images/generations` | OpenAI Platform (`https://platform.openai.com/api-keys`) — login with OpenAI account | `IMAGE_PROVIDER=openai`<br>`OPENAI_API_KEY` | Bearer Token (`dall-e-3` image generation) |
| **Fal.ai Avatar API (Optional)** | Configured via `FAL_KEY` (adapter stub in `avatar_generator.py`) | Fal.ai Dashboard (`https://fal.ai/dashboard/keys`) — login with Fal account | `FAL_KEY` | `Authorization: Key <FAL_KEY>` (currently falls back to FFmpeg) |
| **Google Ads (Future Sync)** | External ETL / Airbyte target | Google Ads (`https://ads.google.com/`) | `GOOGLE_ADS_CUSTOMER_ID` | Placeholder in `config/settings.py` |

### Level 5 — Configuring Credentials Safely in PowerShell
Copy `.env.example` to `.env` for reference, and export needed variables in your PowerShell session before running commands (note: `config/settings.py` reads `os.getenv`, not `.env` files directly):
```powershell
$env:OLLAMA_HOST = "http://61.2.142.91:8885"
$env:META_ACCESS_TOKEN = "<your_meta_token>"
$env:META_AD_ACCOUNT_ID = "<your_numeric_account_id>"
$env:OPENAI_API_KEY = "<optional_openai_key>"
```

---

## 3. CLI Command Reference

Always run from the project root using `.venv\Scripts\python.exe`:

### 3.1 Generate 5 Static Ads
```powershell
.\.venv\Scripts\python.exe cli/main.py static-ads "https://cursor.com"
```
- **Copy-only mode (skip image rendering):**
```powershell
.\.venv\Scripts\python.exe cli/main.py static-ads "https://cursor.com" --no-images
```
- **Outputs:** 5 scored concepts printed to stdout, 5 JPEGs in `output/images/ad_<brand>_1..5.jpg`, and 5 rows in DuckDB `creatives`.

### 3.2 Generate a 30s UGC Avatar Video Ad
```powershell
.\.venv\Scripts\python.exe cli/main.py ugc-ads "https://cursor.com"
```
- **With custom Edge-TTS voice:**
```powershell
.\.venv\Scripts\python.exe cli/main.py ugc-ads "https://cursor.com" --voice "en-US-AvaMultilingualNeural"
```
- **Available built-in voice presets (`config/constants.py`):**
  - `en-US-AndrewMultilingualNeural` (default)
  - `en-US-BrianMultilingualNeural`
  - `en-US-AvaMultilingualNeural`
  - `en-US-EmmaMultilingualNeural`
  - `en-GB-SoniaNeural`
  - `en-GB-RyanNeural`
- **Outputs:** MP3 in `output/audio/voice_<id>.mp3`, avatar frame in `output/images/avatar_face_<id>.jpg`, raw & upscaled MP4 in `output/video/ugc_final_<id>.mp4`, plus DuckDB row.

### 3.3 Pre-Spend Search Intent Audit (Google Ads)
```powershell
.\.venv\Scripts\python.exe cli/main.py intent-audit "https://cursor.com" "cursor ai pricing" "how to code python" "best ai code editor"
```
- **Outputs:** Approved high-intent keywords, pruned low-intent negative keywords, and `Potential Waste Avoided` percentage.

### 3.4 Search the Swipe Vault
```powershell
.\.venv\Scripts\python.exe cli/main.py swipe-search "SaaS"
```
- **Outputs:** Up to 5 matching hooks and copy entries from `swipe_vault`.

### 3.5 View Closed-Loop LTV & ROAS Report
```powershell
.\.venv\Scripts\python.exe cli/main.py ltv-report
```
- **Outputs:** JSON breakdown of `headline`, `angle_type`, `platform`, `total_spend`, `total_revenue`, `avg_ltv`, `roas` (or notice if `performance_metrics` is empty).

### 3.6 Launch the Web Dashboard UI (with `?` Help Popovers & Prefilled Sections)
```powershell
.\.venv\Scripts\python.exe cli/main.py web --host 127.0.0.1 --port 8080
```
- Open `http://127.0.0.1:8080` in your browser.
- Every section (`overview`, `static_ads`, `ugc_video`, `intent_audit`, `swipe_vault`, `ltv_report`, `meta_deploy`, `admin_help`, `llm_usage`) displays prefilled data and a clickable **`?`** button.
- Click **⚙ Settings** in the top bar and follow **📊 LLM Usage History & Token Usage** to jump directly to Section 9 and inspect prompt/completion tokens, task names, models, and latency per LLM call.
- Click **Admin Login** (passcode: `admin123` or `ADMIN_PASSCODE`) to add (`+ Add Help Text`), inline edit (`Edit`), or delete (`Delete`) custom help entries inside any **`?`** popover or in Section 8.

### 3.7 View or Add `?` Help Text & Inspect LLM Usage via CLI
```powershell
.\.venv\Scripts\python.exe cli/main.py ? overview
.\.venv\Scripts\python.exe cli/main.py ? static_ads --add "Your team tip here" --passcode admin123
.\.venv\Scripts\python.exe cli/main.py llm-usage
```

---

## 4. Troubleshooting Guide

| Symptom | Cause | Resolution |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'numpy'` on `swipe-search` / `ltv-report` | `pandas`/`numpy` missing from environment | Run `.\.venv\Scripts\pip.exe install pandas` |
| `ModuleNotFoundError: No module named 'PIL'` | `pillow` missing from environment | Run `.\.venv\Scripts\pip.exe install pillow` |
| `Ollama request failed` or timeout | `OLLAMA_HOST` unreachable or slow model | Verify `http://61.2.142.91:8885/api/tags` or increase `$env:OLLAMA_TIMEOUT="240"` |
| `DuckDB IO Error: Cannot open file` | Another process holds a lock on `marketing_warehouse.duckdb` | Close open DB viewers/notebooks/CLI runs before running again |
| Duplicate entries in `swipe-search` | `populate_default_swipes()` inserts 4 default rows on every import | Deduplicate or query `DISTINCT` (see `10_Memory.md`) |
| `ugc-ads` FFmpeg fails (`exit status 4294967284` / `-12 Cannot allocate memory`) | Default multi-threaded `libx264` buffering on `1080x1920` `-loop 1` exceeds available RAM | Reduce FFmpeg memory pressure (e.g., pass `-threads 2` / lower FPS) or free system RAM |
