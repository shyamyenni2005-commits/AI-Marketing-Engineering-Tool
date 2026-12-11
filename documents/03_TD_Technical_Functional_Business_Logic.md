# Tech Document (TD): Technical, Functional & Business Logic Documentation

| Metadata | Value |
| :--- | :--- |
| **Document ID** | TD-03 |
| **Title** | Technical, Functional & Business Logic Specification |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 22:39:14 +05:30 |
| **Version** | 1.2 |

---

## 1. Functional Architecture Overview

The system implements 5 user-facing functional pipelines exposed via `cli/main.py`, backed by 6 core domain subsystems (`config`, `research`, `llm`, `creative`, `warehouse`, `ad_platforms`, `swipe_vault`).

---

## 2. Module-by-Module Technical & Functional Breakdown

### 2.1 Configuration (`config/settings.py`, `config/constants.py`)
- **Functional Behavior:** Instantiates a singleton `settings = Settings()` and calls `settings.ensure_directories()` at import time.
- **Technical Constants:**
  - `AD_FORMATS`: `feed_square` (`1080x1080`, `1:1`), `story_vertical` (`1080x1920`, `9:16`), `landscape` (`1200x628`, `1.91:1`).
  - `NATURAL_VOICES`: 6 Edge-TTS neural voices (`andrew_male`, `brian_male`, `ava_female`, `emma_female`, `sonia_female_uk`, `ryan_male_uk`).
  - `OGILVY_EVALUATION_RULES`: 6 evaluation rules enforced in `CreativeDirectorEvaluator`.

### 2.2 Research Engine (`research/`)
1. **Brand Scraper (`research/brand_scraper.py`):**
   - Requests landing page HTML (`requests.get(url, timeout=15)` with Chrome desktop `User-Agent`).
   - Parses DOM with `BeautifulSoup`: extracts `<title>`, `<meta name="description">` or `og:description`, up to 8 unique `<h1>`/`<h2>` headings, up to 5 non-black/non-white hex color codes via regex `#(?:[0-9a-fA-F]{3}){1,2}\b`, up to 4 CSS `font-family` declarations, and up to 800 characters of `<p>` body text (paragraphs > 40 chars).
   - **Business Logic (`extract_clean_brand_name`):** Splits `<title>` on `[-|•:–]`, matches against the root domain segment if present, otherwise picks the shortest segment `<= 25` chars or falls back to capitalized domain name / `"Brand"`.
   - **Default Fallbacks:** If no colors/fonts are found, defaults to `["#1E40AF", "#F59E0B"]` and `["Inter", "system-ui"]`.
2. **Voice of Customer Scraper (`research/reddit_scraper.py`):**
   - Queries `https://www.reddit.com/search.json?q=<niche> (problem OR hate OR frustration OR wish OR alternative)&limit=5&sort=relevance`.
   - **Fallback Chain (3-tier):**
     1. Reddit JSON API (status 200, extracts `title`, first 400 chars of `selftext`, `subreddit`, `ups`).
     2. DuckDuckGo text search (`site:reddit.com <niche> pain point problem`) via `DDGS`.
     3. Hardcoded generic pain point object if both network sources fail/block.
3. **Meta Ad Library (`research/meta_ad_library.py`):**
   - Queries `https://graph.facebook.com/v21.0/ads_archive` when `META_ACCESS_TOKEN` is set; otherwise returns 2 static benchmark reference ads.

### 2.3 LLM Engine (`llm/`)
1. **Ollama Client (`llm/ollama_client.py`):**
   - Sends `POST {OLLAMA_HOST}/api/generate` with `stream: false` and optional `format: "json"`.
   - **Fallback Business Logic:** If `RequestException` occurs and `selected_model != FAST_TEXT_MODEL`, automatically retries with `FAST_TEXT_MODEL` (`timeout=60`).
   - **JSON Recovery Logic (`generate_json`):** Calls `json.loads(raw)`. If extra prose wraps the JSON, slices substring from first `{` to last `}` and re-parses.
2. **Creative Director Evaluator (`llm/evaluator.py`):**
   - **`audit_ad_concept`:** Evaluates headline, subheadline, angle, and visual plan against `OGILVY_EVALUATION_RULES`. Returns `quality_score`, `passes_gate`, `strengths`, `improvements`, `improved_headline`.
   - **`batch_audit_search_terms`:** Iterates over search queries sequentially, scoring `is_buyer_ready` (`bool`) and `confidence_score` (`0.0–1.0`). On exception, fails safe to `is_buyer_ready: False` so unverified queries do not receive ad spend.

### 2.4 Creative Engine (`creative/`)
1. **Static Ad Generator (`creative/static_generator.py`):**
   - Checks if `OPENAI_API_KEY` is set and `IMAGE_PROVIDER == "openai"` -> calls DALL-E 3 (`1024x1024`); on error falls back to Pillow.
   - **Local Pillow Rendering Business Logic (`_render_local_graphic`):**
     - Creates `1080x1080` RGB canvas (`bg_color=(15,23,42)`, `card_color=(30,41,59)`).
     - Converts `brand_colors[0]` hex (if 6 chars) to RGB `accent_color` (default `(37, 99, 235)`).
     - Draws rounded container card (`margin=70`, `radius=32`), top `angle_type` badge, word-wrapped headline (max 28 chars/line, max 4 lines), truncated subheadline (`[:90]`), and bottom CTA button (`TRY FREE NOW` default).
2. **Audio Generator (`creative/audio_generator.py`):**
   - **Speech Sanitization Logic (`sanitize_speech_text`):**
     1. Strips bracketed/parenthesized timestamps like `(0-3s)`, `[3-12s]`, `[0:00-0:03]`.
     2. Strips any remaining `[...]` stage directions.
     3. Strips known parenthetical cues (`pause`, `smiling`, `laughs`, `camera`, `cut`, `zoom`, `music`, etc.).
     4. Replaces `|` with `,`, strips `*` and `~`, normalizes whitespace before punctuation.
   - **Synthesis:** Uses `edge_tts.Communicate(...).stream()` asynchronously inside a dedicated `asyncio.new_event_loop()`, writing MP3 audio bytes and capturing `WordBoundary` events (`offset_ms = offset / 10000`, `duration_ms = duration / 10000`).
3. **Transcriber (`creative/transcriber.py`):**
   - Compares stripped alphanumeric lowercase script words index-by-index against Edge-TTS `WordBoundary` tokens to flag mismatches (`is_perfect_read`, `mismatch_count`, `mismatches`).
4. **Avatar & Video Editor (`creative/avatar_generator.py`, `creative/video_editor.py`):**
   - Generates a `1080x1920` reference creator image (via `static_generator`) if `creator_image_path` is not supplied.
   - Checks `FAL_KEY` (currently raises `NotImplementedError` and falls back to local FFmpeg).
   - **Step 1 FFmpeg (`create_video_with_audio_and_image`):** Loops still image over MP3 audio (`-loop 1 -r 2 ... -shortest`), scales/pads to `1080x1920` (`libx264`, `-preset ultrafast`, `-threads 1`, `-tune stillimage`, `aac 192k`, `yuv420p`).
   - **Step 2 FFmpeg (`apply_upscale_and_blur`):** Re-encodes with `scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0.0` (`-preset ultrafast`, `-threads 1`, `-crf 18`, `-c:a copy`).

### 2.5 Warehouse, Prefill & Section Help (`warehouse/`, `swipe_vault/`)
- **Singleton Initialization:** Importing `warehouse.db_client` creates `data/marketing_warehouse.duckdb` and runs all 5 `CREATE TABLE IF NOT EXISTS` DDL statements (`creatives`, `ad_deployments`, `performance_metrics`, `swipe_vault`, `section_help`).
- **Swipe Vault Auto-Seeding:** Importing `swipe_vault.swipe_manager` checks `COUNT(*) FROM swipe_vault` and seeds 4 default records only when empty (idempotent).
- **Prefill & `?` Help Repository (`warehouse/help_repository.py`):**
  - `ensure_prefilled_data()` idempotently seeds default `?` help entries across all 8 sections (`overview`, `static_ads`, `ugc_video`, `intent_audit`, `swipe_vault`, `ltv_report`, `meta_deploy`, `admin_help`) and ensures sample records exist in `creatives`, `ad_deployments`, and `performance_metrics` when empty so every dashboard section is prefilled on first load.
  - Supports `add_help_text`, `update_help_text`, and `delete_help_text` (`is_default = FALSE` guard preserves system defaults).

### 2.6 Ad Platform Integration (`ad_platforms/meta_client.py`)
- **Write-Only Guardrail:** Only implements `POST` endpoints (`/act_{id}/adimages`, `/act_{id}/campaigns` with `"status": "PAUSED"`).
- **Offline Simulation:** If `META_ACCESS_TOKEN` or `META_AD_ACCOUNT_ID` is empty, returns `"simulated_hash_12345"` and `"simulated_campaign_999"`, while still recording the deployment in DuckDB `ad_deployments`.

### 2.7 Web Dashboard & Admin Role Gate (`web/server.py`, `web/index.html`, `web/app.js`)
- Uses Python's `ThreadingHTTPServer` serialized over DuckDB with `DB_LOCK`.
- Every UI section embeds a `.help-btn[data-help-section]` (`?`) button that fetches/renders ordered help rows from `section_help`.
- Admin role authentication verifies `passcode == settings.ADMIN_PASSCODE` at `POST /api/admin/login`, issues an in-memory bearer token (`X-Admin-Token`), and unlocks adding, inline editing (`window.editHelp` -> `PUT /api/help`), and deleting custom `?` entries (`window.deleteHelp` -> `DELETE /api/help`) inside both every `?` modal and Section 8 (`admin_help`).

---

## 3. End-to-End Business Logic Flows

### 3.1 `static-ads` Workflow (`workflows/static_ads_flow.py`)
1. Scrape landing page -> `brand_data`.
2. Scrape Reddit / DuckDuckGo for `brand_name` -> `pain_summary`.
3. Prompt Ollama for 5 JSON concepts (`build_static_angles_prompt`).
4. For each concept: audit via `evaluator.audit_ad_concept`. Update `quality_score`, `eval_feedback`, and overwrite `headline` if `improved_headline` is truthy.
5. Render `1080x1080` JPG (unless `--no-images`), save record to `creatives` table with `status = "approved"` if `quality_score >= 8.0` else `"draft"`.

### 3.2 `ugc-ads` Workflow (`workflows/ugc_video_flow.py`)
1. Scrape landing page -> `brand_data`; construct default `Pain Agitation` angle if none passed.
2. Prompt Ollama for 30s UGC script JSON (`creator_demographic`, `full_spoken_script`, `visual_directions`).
3. Sanitize `full_spoken_script` via `sanitize_speech_text`.
4. Synthesize MP3 + word timestamps via Edge-TTS.
5. Run word alignment verification via `transcriber.verify_alignment`.
6. Generate `1080x1920` avatar frame + FFmpeg raw video + FFmpeg Lanczos/unsharp final video.
7. Save record to `creatives` table (`creative_type="ugc_video"`, `quality_score=9.0`, `status="approved"`).

### 3.3 `intent-audit` Workflow (`workflows/intent_audit_flow.py`)
1. Scrape landing page -> `page_summary`.
2. Evaluate each search term via Ollama (`is_buyer_ready`, `confidence_score`, `reasoning`).
3. Partition into `approved_bids` and `pruned_negative_keywords`; compute `saved_budget_potential_pct = round((len(pruned) / max(len(search_terms), 1)) * 100, 1)`.
