# Use Cases — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | UC-04 |
| **Title** | System Use Cases |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 22:30:00 +05:30 |
| **Version** | 1.2 |

---

## Use Case Summary

| ID | Use Case Name | Primary Actor | Trigger |
| :--- | :--- | :--- | :--- |
| **UC-01** | Generate 5 On-Brand Static Direct-Response Ads | Growth Marketer / Founder | `python cli/main.py static-ads <url>` |
| **UC-02** | Generate 30s Vertical UGC Video Ad | Growth Marketer / Founder | `python cli/main.py ugc-ads <url>` |
| **UC-03** | Pre-Spend Google Ads Search Intent Audit | Paid Media Buyer | `python cli/main.py intent-audit <url> <terms...>` |
| **UC-04** | Search Swipe Vault for Winning Hooks | Copywriter / Marketing Engineer | `python cli/main.py swipe-search <query>` |
| **UC-05** | Generate Closed-Loop LTV & ROAS Report | Growth Analyst / Founder | `python cli/main.py ltv-report` |
| **UC-06** | Deploy Approved Creative to Meta (Write-Only, Paused) | Paid Media Buyer | Python call to `meta_client.deploy_creative(...)` |
| **UC-07** | Benchmark Competitor Ads via Meta Ad Library | Marketing Researcher | Python call or Web UI `Fetch Ads` |
| **UC-08** | View Section `?` Help Popover | Standard User / Marketer | Click `?` icon on any dashboard section or run `cli/main.py ?` |
| **UC-09** | Admin Add / Edit / Delete `?` Help Text | Admin User | Admin Passcode login (`admin123`) -> `+ Add Help Text` in `?` modal or Section 8 |

---

## UC-01: Generate 5 On-Brand Static Direct-Response Ads
- **Primary Actor:** Growth Marketer / Founder
- **Preconditions:** Target URL is accessible via HTTP/HTTPS; Ollama endpoint (`OLLAMA_HOST`) is reachable and serving `llama3.2:3b`.
- **Main Success Flow:**
  1. User runs `python cli/main.py static-ads "https://cursor.com"`.
  2. System scrapes brand name, colors, fonts, headings, and copy summary (`BrandScraper`).
  3. System queries Reddit JSON search (with DuckDuckGo fallback) for authentic customer pain points (`VoiceOfCustomerScraper`).
  4. System prompts Ollama to generate 5 JSON ad concepts across distinct direct-response angles.
  5. Creative Director Evaluator scores each concept against `OGILVY_EVALUATION_RULES` and refines headlines if needed.
  6. Unless `--no-images` is passed, Pillow renders 5 `1080x1080` JPEG banners into `output/images/`.
  7. System inserts all 5 records into DuckDB `creatives` (`approved` if `score >= 8.0`, else `draft`) and prints summary output.
- **Alternate / Exception Flows:**
  - *A1 (`--no-images`):* Skips step 6; stores `file_path = ""`.
  - *A2 (Reddit blocked / 0 posts):* Falls back to DuckDuckGo `site:reddit.com` search, then static generic pain points.
  - *A3 (OpenAI configured & fails):* Falls back to local Pillow graphic rendering.

---

## UC-02: Generate 30s Vertical UGC Video Ad
- **Primary Actor:** Growth Marketer / Founder
- **Preconditions:** Internet connectivity for Edge-TTS synthesis; Ollama reachable; `imageio-ffmpeg` or system `ffmpeg` available.
- **Main Success Flow:**
  1. User runs `python cli/main.py ugc-ads "https://cursor.com" [--voice <voice_name>]`.
  2. System scrapes landing page brand context and initializes a `Pain Agitation` angle.
  3. System generates a 30-second creator script JSON via Ollama.
  4. System strips stage directions, timestamps, and markdown via `sanitize_speech_text()`.
  5. Edge-TTS synthesizes `.mp3` voiceover in `output/audio/` and records `WordBoundary` timestamps.
  6. `ScriptTranscriber.verify_alignment()` checks script tokens against TTS word boundaries.
  7. `AvatarGenerator` creates a `1080x1920` reference creator image and runs two-pass FFmpeg composition + Lanczos/unsharp upscaling into `output/video/ugc_final_<id>.mp4`.
  8. System persists record in DuckDB `creatives` (`creative_type = 'ugc_video'`, `quality_score = 9.0`).
- **Alternate Flows:**
  - *A1 (`--voice` specified):* Uses specified Edge-TTS voice instead of `DEFAULT_VOICE`.
  - *A2 (`FAL_KEY` set):* Attempts Fal cloud adapter, catches `NotImplementedError`, and falls back to local FFmpeg.

---

## UC-03: Pre-Spend Google Ads Search Intent Audit
- **Primary Actor:** Paid Media Buyer
- **Preconditions:** Landing page URL accessible; Ollama reachable.
- **Main Success Flow:**
  1. User executes `python cli/main.py intent-audit "<url>" "<term1>" "<term2>" ...`.
  2. System scrapes landing page summary.
  3. System evaluates each keyword via Ollama for commercial buyer readiness (`is_buyer_ready`, `confidence_score`, `reasoning`).
  4. System partitions results into **Approved Bids** and **Pruned Negative Keywords** and calculates `saved_budget_potential_pct`.
- **Exception Flow:**
  - *E1 (LLM JSON error on a keyword):* Marks keyword `is_buyer_ready: False` with error reason to prevent unverified ad spend.

---

## UC-04: Search Swipe Vault for Winning Hooks
- **Primary Actor:** Copywriter / Marketing Engineer
- **Preconditions:** DuckDB warehouse initialized (`swipe_vault` populated).
- **Main Success Flow:**
  1. User runs `python cli/main.py swipe-search "SaaS"`.
  2. System executes case-insensitive `LIKE` query against `hook` and `niche` columns (`LIMIT 5`).
  3. System prints matching brand, niche, hook, and full copy.

---

## UC-05: Generate Closed-Loop LTV & ROAS Report
- **Primary Actor:** Growth Analyst / Founder
- **Preconditions:** DuckDB warehouse initialized.
- **Main Success Flow:**
  1. User runs `python cli/main.py ltv-report`.
  2. System joins `creatives`, `ad_deployments`, and `performance_metrics` and aggregates spend, revenue, avg LTV, and ROAS.
  3. If rows exist, prints JSON report; otherwise prints onboarding guidance to sync ad performance data.

---

## UC-06: Deploy Approved Creative to Meta (Write-Only, Paused)
- **Primary Actor:** Paid Media Buyer
- **Preconditions:** Valid `creative_id` and rendered image path; optionally `META_ACCESS_TOKEN` and `META_AD_ACCOUNT_ID`.
- **Main Success Flow:**
  1. Caller invokes `meta_client.deploy_creative(creative_id, campaign_name, headline, image_path)`.
  2. Uploads ad image to `POST /v21.0/act_<id>/adimages`.
  3. Creates campaign in `PAUSED` status via `POST /v21.0/act_<id>/campaigns`.
  4. Records deployment in DuckDB `ad_deployments`.
- **Alternate Flow:**
  - *A1 (No Meta credentials):* Logs offline mode, uses simulated hash & campaign ID, still writes deployment record to DuckDB.

---

## UC-07: Benchmark Competitor Ads via Meta Ad Library
- **Primary Actor:** Marketing Researcher
- **Preconditions:** Optional `META_ACCESS_TOKEN`.
- **Main Success Flow:**
  1. Caller invokes `meta_ad_library.fetch_active_ads(brand_name, country="US", limit=5)` or clicks **Fetch Ads** in Section 7.
  2. Queries `GET /v21.0/ads_archive` for `ACTIVE` ads if token exists; otherwise returns 2 reference benchmark ad structures.

---

## UC-08: View Section `?` Help Popover
- **Primary Actor:** Standard User / Marketer
- **Preconditions:** DuckDB initialized (`section_help` seeded by `HelpRepository.ensure_prefilled_data()`).
- **Main Success Flow:**
  1. User opens `http://127.0.0.1:8080` and clicks the **`?`** button in any of the 8 section headers (or runs `cli/main.py ? <section>`).
  2. System displays all ordered help entries from `section_help` with author and timestamp metadata.

---

## UC-09: Admin Add / Edit / Delete `?` Help Text
- **Primary Actor:** Admin User
- **Preconditions:** Admin knows `ADMIN_PASSCODE` (default `admin123`).
- **Main Success Flow:**
  1. Admin clicks **Admin Login** (or enters `--passcode` in CLI) and authenticates via `POST /api/admin/login`.
  2. Inside any section's **`?`** modal or Section 8 (**Admin Help Manager**), Admin enters new help guidance and submits (`POST /api/help`).
  3. System inserts the new row into `section_help` (`is_default = FALSE`, `updated_by = 'admin'`) and refreshes the `?` popover immediately.
  4. Admin can also edit (`PUT /api/help`) or delete custom entries (`DELETE /api/help`, preserving system defaults).
