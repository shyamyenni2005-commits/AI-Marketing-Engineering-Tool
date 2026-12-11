# Technical Requirements Document (TRD) — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | TRD-02 |
| **Title** | Technical Requirements Document |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 22:30:00 +05:30 |
| **Version** | 1.2 |

---

## 1. System Architecture

The application is structured as a modular Python monolith organized into 9 domain packages under a CLI entry point (`cli/main.py`) and local Web Dashboard (`web/server.py`):

```
cli/main.py  /  web/server.py (ThreadingHTTPServer + web/index.html, styles.css, app.js)
 ├── workflows/
 │    ├── static_ads_flow.py   ──► research/ (brand_scraper, reddit_scraper)
 │    │                        ──► llm/ (ollama_client, prompt_templates, evaluator)
 │    │                        ──► creative/static_generator.py
 │    │                        ──► warehouse/repository.py
 │    ├── ugc_video_flow.py    ──► research/brand_scraper.py
 │    │                        ──► llm/ (ollama_client, prompt_templates)
 │    │                        ──► creative/ (audio_generator, transcriber, avatar_generator, video_editor)
 │    │                        ──► warehouse/repository.py
 │    └── intent_audit_flow.py ──► research/brand_scraper.py
 │                             ──► llm/evaluator.py
 ├── warehouse/
 │    ├── db_client.py, schema.py, repository.py
 │    └── help_repository.py   (section_help CRUD + prefill seeding)
 ├── swipe_vault/
 │    ├── swipe_manager.py     ──► warehouse/db_client.py
 │    └── frameworks.py
 ├── ad_platforms/
 │    └── meta_client.py       ──► warehouse/repository.py
 └── config/
      ├── settings.py          (Pydantic BaseModel + env vars)
      └── constants.py         (Ad dimensions, Edge-TTS voices, Ogilvy rules)
```

---

## 2. Technology Stack & Dependencies

### 2.1 Runtime & Core Stack
- **Language:** Python (verified on Python 3.15.0 in local `.venv`).
- **Configuration:** `pydantic>=2.0.0` (`Settings` class in `config/settings.py`).
- **LLM Engine:** Ollama HTTP REST API (`/api/generate`) targeting `http://61.2.142.91:8885` with `llama3.2:3b` (default & fallback).
- **Analytical Database:** DuckDB (`duckdb>=1.0.0`, file: `data/marketing_warehouse.duckdb`), queried with `.df()` requiring `pandas` & `numpy`.
- **Web Scraping & Search:** `requests>=2.31.0`, `beautifulsoup4>=4.12.0`, `duckduckgo-search>=6.0.0`.
- **Static Image Rendering:** `Pillow` (`PIL.Image`, `ImageDraw`, `ImageFont`).
- **Voice Synthesis:** `edge-tts>=7.0.0` (Microsoft Edge online neural TTS).
- **Video Processing:** `imageio-ffmpeg>=0.5.0` (bundles FFmpeg executable; falls back to system `ffmpeg` on `PATH`).

### 2.2 Dependency Note (`requirements.txt` Gap Identified)
During environment verification, two runtime packages imported by the codebase were absent from `requirements.txt` and had to be installed into `.venv`:
- `pillow` (imported by `creative/static_generator.py`)
- `pandas` (and transitive `numpy`, required by `duckdb`'s `.df()` method in `warehouse/db_client.py`)

---

## 3. Environment & Configuration Requirements

Configuration is loaded via `os.getenv(...)` in `config/settings.py` (note: `.env` is **not** automatically parsed by `python-dotenv`; variables must be exported in the shell or loaded prior to invocation):

| Variable | Default Value | Purpose |
| :--- | :--- | :--- |
| `OLLAMA_HOST` | `http://61.2.142.91:8885` | Base URL for Ollama inference server |
| `DEFAULT_TEXT_MODEL` | `llama3.2:3b` | Primary text/JSON generation model |
| `FAST_TEXT_MODEL` | `llama3.2:3b` | Fallback model on timeout/failure |
| `VISION_MODEL` | `llama3.2-vision:11b` | Configured for vision evaluation |
| `OLLAMA_TIMEOUT` | `120` | HTTP request timeout in seconds |
| `DEFAULT_VOICE` | `en-US-AndrewMultilingualNeural` | Default Edge-TTS voice |
| `VOICE_RATE` | `+0%` | Edge-TTS speech rate modifier |
| `VOICE_PITCH` | `+0Hz` | Edge-TTS pitch modifier |
| `IMAGE_PROVIDER` | `pollinations` | Image provider (`pollinations`, `fal`, `openai`) |
| `OPENAI_API_KEY` | `""` | Optional DALL-E 3 API key |
| `FAL_KEY` | `""` | Optional Fal.ai API key |
| `META_ACCESS_TOKEN` | `""` | Optional Meta Graph API token |
| `META_AD_ACCOUNT_ID` | `""` | Optional Meta Ad Account ID (`act_` prefix stripped) |
| `GOOGLE_ADS_CUSTOMER_ID` | `""` | Optional Google Ads Customer ID |
| `WEB_HOST` | `127.0.0.1` | Bind host for local Web Dashboard |
| `WEB_PORT` | `8080` | Bind port for local Web Dashboard |
| `ADMIN_PASSCODE` | `admin123` | Admin passcode unlocking `?` help add/edit/delete |

---

## 4. Directory & Storage Requirements

Automatically created on import by `settings.ensure_directories()`:
- `data/` — Stores `marketing_warehouse.duckdb`.
- `output/images/` — Rendered `1080x1080` ad JPEGs and `1080x1920` avatar frame JPEGs.
- `output/audio/` — Synthesized Edge-TTS `.mp3` voiceovers.
- `output/video/` — Raw (`ugc_raw_*.mp4`) and upscaled (`ugc_final_*.mp4`) vertical videos.

---

## 5. Non-Functional Requirements (NFRs)

| Category | Requirement | Current Implementation |
| :--- | :--- | :--- |
| **Maintainability** | Keep source files concise (< 200 LOC per file). | All 23 Python modules are under 110 lines. |
| **Resilience / Fault Tolerance** | External APIs must not hard-crash pipelines when offline or unconfigured. | Fallbacks in `OllamaClient` (model fallback), `VoiceOfCustomerScraper` (Reddit -> DuckDuckGo -> static default), `MetaWriteClient` (simulated IDs), `MetaAdLibraryScraper` (reference benchmarks), `StaticAdGenerator` (OpenAI -> Pillow), `AvatarGenerator` (Fal -> FFmpeg). |
| **Cost Efficiency** | Zero mandatory paid API keys for core workflows. | Core flows operate 100% free via Ollama, DuckDB, Pillow, Edge-TTS, and `imageio-ffmpeg`. |
| **Platform Compatibility** | Windows PowerShell & Linux/macOS Python 3.x support. | Path handling uses `pathlib.Path`; FFmpeg resolved dynamically via `imageio_ffmpeg.get_ffmpeg_exe()`. |
| **API Safety** | Prevent Meta account rate-limit bans. | `MetaWriteClient` performs write-only `POST` requests and creates `PAUSED` campaigns. |
| **Performance** | LLM generation within `OLLAMA_TIMEOUT` (120s default); FFmpeg encoding with `libx264` CRF 18. | Configurable timeout; fallback model uses 60s timeout. |
