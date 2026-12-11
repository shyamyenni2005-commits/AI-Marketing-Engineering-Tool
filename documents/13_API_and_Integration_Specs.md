# API & Integration Specifications — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | API-13 |
| **Title** | External API & Service Integration Contracts |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 23:02:00 +05:30 |
| **Version** | 1.2 |

---

## 1. Ollama REST API (`llm/ollama_client.py`)

- **Base URL:** `OLLAMA_HOST` (default `http://61.2.142.91:8885`)
- **Endpoints:**
  - `POST /api/generate`
    - **Request JSON:** `{"model": "<model>", "prompt": "<prompt>", "stream": false, "system": "<optional>", "format": "json"}`
    - **Response JSON:** `{"response": "<text_or_json_string>"}`
    - **Timeout:** `OLLAMA_TIMEOUT` (default `120`s; fallback model uses `60`s).
  - `GET /api/tags` *(used operationally to inspect available models)*

---

## 2. Meta Marketing API v21.0 (`ad_platforms/meta_client.py`)

- **Base URL:** `https://graph.facebook.com/v21.0`
- **Upload Ad Image:**
  - `POST /act_{ad_account_id}/adimages`
  - **Params:** `access_token={META_ACCESS_TOKEN}`
  - **Multipart File:** `filename=<binary_jpg>`
  - **Response Path:** `images.<filename>.hash`
- **Create Paused Campaign:**
  - `POST /act_{ad_account_id}/campaigns`
  - **Form Payload:** `name`, `objective="OUTCOME_SALES"`, `status="PAUSED"`, `special_ad_categories="NONE"`, `access_token`
  - **Response:** `{"id": "<campaign_id>"}`

---

## 3. Meta Ad Library API v21.0 (`research/meta_ad_library.py`)

- **Endpoint:** `GET https://graph.facebook.com/v21.0/ads_archive`
- **Query Params:** `access_token`, `ad_reached_countries="['US']"`, `search_terms`, `ad_active_status="ACTIVE"`, `ad_type="ALL"`, `fields="id,ad_creation_time,ad_creative_bodies,ad_creative_link_titles,publisher_platforms"`, `limit=5`.
- **Fallback:** Returns 2 local reference ad dicts if `META_ACCESS_TOKEN` is empty or request fails.

---

## 4. Reddit Search JSON & DuckDuckGo (`research/reddit_scraper.py`)

- **Primary:** `GET https://www.reddit.com/search.json?q=<encoded_query>&limit=5&sort=relevance`
  - Header: `User-Agent: MarketingTool-VoC/1.0 (ResearchBot; contact@example.com)`
- **Secondary Fallback:** `duckduckgo_search.DDGS().text("site:reddit.com <niche> pain point problem", max_results=5)`
- **Tertiary Fallback:** Static pain-point dict.

---

## 5. Microsoft Edge-TTS (`creative/audio_generator.py`)

- **Library:** `edge_tts.Communicate(text, voice, rate=VOICE_RATE, pitch=VOICE_PITCH)`
- **Stream Events Consumed:**
  - `chunk["type"] == "audio"` -> written to `output/audio/voice_<id>.mp3`
  - `chunk["type"] == "WordBoundary"` -> `offset_ms = offset / 10000`, `duration_ms = duration / 10000`

---

## 6. OpenAI DALL-E 3 (`creative/static_generator.py`)

- **Condition:** `OPENAI_API_KEY` non-empty AND `IMAGE_PROVIDER == "openai"`
- **Endpoint:** `POST https://api.openai.com/v1/images/generations`
- **Headers:** `Authorization: Bearer {OPENAI_API_KEY}`
- **Payload:** `{"model": "dall-e-3", "prompt": "<visual_description>", "size": "1024x1024"}`
- **Fallback:** Pillow local `1080x1080` canvas renderer.

---

## 7. Local FFmpeg (`creative/video_editor.py`)

- **Binary Resolution:** `imageio_ffmpeg.get_ffmpeg_exe()` (falls back to `"ffmpeg"` on `PATH`).
- **Pass 1 (Compose 9:16):** `-loop 1 -r 2 -i <image> -i <mp3> -vf scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black -c:v libx264 -preset ultrafast -threads 1 -tune stillimage -c:a aac -b:a 192k -pix_fmt yuv420p -shortest`
- **Pass 2 (Upscale & Sharpen):** `-vf scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0.0 -c:v libx264 -preset ultrafast -threads 1 -crf 18 -c:a copy`

---

## 8. Local Web Dashboard REST API (`web/server.py`)

- **Base URL:** `http://127.0.0.1:8080` (`WEB_HOST` / `WEB_PORT`)
- **Read Endpoints:** `GET /`, `GET /api/bootstrap`, `GET /api/help?section=<key>`, `GET /api/llm-usage`, `GET /api/swipes?q=<query>`, `GET /api/meta/ad-library?brand=<name>`, `GET /output/<subdir>/<file>`
- **Admin Auth & Help CRUD:**
  - `POST /api/admin/login` (`{"passcode": "..."}` -> returns `{"authenticated": true, "token": "..."}`)
  - `POST /api/help` (requires `X-Admin-Token` or `passcode`)
  - `PUT /api/help` (requires `X-Admin-Token` or `passcode`)
  - `DELETE /api/help?help_id=<id>` (requires `X-Admin-Token`)
- **Workflow Execution Endpoints:** `POST /api/run/static-ads`, `POST /api/run/ugc-ads`, `POST /api/run/intent-audit`, `POST /api/swipes`, `POST /api/meta/deploy`
