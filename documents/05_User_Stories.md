# User Stories — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | US-05 |
| **Title** | Agile User Stories & Acceptance Criteria |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 19:15:00 +05:30 |
| **Version** | 1.1 |

---

## Epic 1: Autonomous Research & Copy Strategy

### US-101: Automatic Brand Extraction
- **As a** Growth Marketer,
- **I want** the tool to scrape my landing page URL automatically,
- **So that** generated ads use my real brand name, value proposition, fonts, and brand hex colors without manual briefing.
- **Acceptance Criteria:**
  - Extracts `<title>`, meta/OG description, up to 8 headings, up to 5 non-black/white hex colors, and body copy sample.
  - Derives a clean short brand name from domain/title (`extract_clean_brand_name`).
  - Falls back to default colors (`#1E40AF`, `#F59E0B`) if none are found in HTML.

### US-102: Reddit Voice-of-Customer Mining
- **As a** Copywriter,
- **I want** the system to pull real customer frustrations from Reddit before writing ad hooks,
- **So that** ad headlines resonate with actual user pain points instead of generic AI phrasing.
- **Acceptance Criteria:**
  - Queries Reddit `/search.json` with frustration keywords (`problem OR hate OR frustration OR wish OR alternative`).
  - Falls back to DuckDuckGo `site:reddit.com` if Reddit blocks or returns zero items.
  - Never crashes the pipeline if both external search calls fail.

### US-103: Swipe Vault Hook Retrieval
- **As a** Marketing Engineer,
- **I want** to search a local library of proven ad hooks by niche or keyword,
- **So that** I can quickly reference high-converting copy structures.
- **Acceptance Criteria:**
  - `cli/main.py swipe-search <query>` returns up to 5 matching records from `swipe_vault`.
  - Default vault includes seed examples for SaaS, Developer Tools, DTC, and Agency.

---

## Epic 2: Static Creative Generation & Quality Gating

### US-201: Five-Angle Static Ad Generation
- **As a** Founder,
- **I want** 5 distinct direct-response static ad variations generated from a single command,
- **So that** I can test Pain Agitation, Contrarian, Desired Outcome, Social Proof, and Direct Offer angles simultaneously.
- **Acceptance Criteria:**
  - Produces 5 structured concepts via Ollama JSON mode.
  - Renders 5 `1080x1080` JPEG images in `output/images/` using brand accent colors.
  - Supports `--no-images` flag for fast copy-only runs.

### US-202: Ogilvy Creative Director Quality Audit
- **As a** Creative Director,
- **I want** every ad concept scored from 1 to 10 against David Ogilvy rules before saving,
- **So that** weak headlines are flagged or rewritten automatically.
- **Acceptance Criteria:**
  - Evaluates each concept via `evaluator.audit_ad_concept()`.
  - Applies `improved_headline` when provided.
  - Marks creatives `approved` when `quality_score >= 8.0`, otherwise `draft`.

---

## Epic 3: Autonomous UGC Video Production

### US-301: Clean Spoken UGC Script & Voiceover Synthesis
- **As a** Paid Social Manager,
- **I want** a 30-second conversational UGC script converted to natural MP3 audio without reading bracketed stage cues out loud,
- **So that** the voiceover sounds human and ready for Reels/TikTok.
- **Acceptance Criteria:**
  - `sanitize_speech_text()` strips `(0-3s)`, `[Hook]`, `(smiling)`, pipes, and markdown characters.
  - Generates MP3 via Edge-TTS and supports custom `--voice` selection.
  - Captures word boundary timestamps and runs `verify_alignment()`.

### US-302: Vertical 9:16 Video Assembly & Upscaling
- **As a** Paid Social Manager,
- **I want** the audio and creator visual automatically combined into an upscaled `1080x1920` MP4 file,
- **So that** I have a ready-to-upload vertical video asset without manual editing.
- **Acceptance Criteria:**
  - Outputs `1080x1920` H.264/AAC MP4 in `output/video/`.
  - Applies Lanczos scaling and unsharp post-processing (`CRF 18`).
  - Persists video metadata in DuckDB `creatives`.

---

## Epic 4: Paid Media Protection & Closed-Loop Analytics

### US-401: Pre-Spend Search Intent Pruning
- **As a** Google Ads Buyer,
- **I want** to audit keyword lists against my landing page before bidding,
- **So that** informational/non-buyer queries are pruned into negative keywords before wasting budget.
- **Acceptance Criteria:**
  - Evaluates every search term via Ollama.
  - Separates output into **Approved Bids** and **Pruned Negative Keywords** with `saved_budget_potential_pct`.

### US-402: Write-Only Safe Meta Deployment
- **As an** Ad Account Owner,
- **I want** Meta deployments to use write-only API calls and default to `PAUSED` campaigns,
- **So that** I avoid rate-limit bans and never accidentally spend money without human review.
- **Acceptance Criteria:**
  - No read-polling loops against Meta Graph API inside `MetaWriteClient`.
  - Campaigns created strictly with `"status": "PAUSED"`.
  - Works in simulated offline mode when `META_ACCESS_TOKEN` is unset.

### US-403: Closed-Loop LTV & ROAS Reporting
- **As a** Growth Analyst,
- **I want** a single report joining creative angles with spend, revenue, average customer LTV, and ROAS,
- **So that** I scale creatives driving highest long-term customer value.
- **Acceptance Criteria:**
  - `cli/main.py ltv-report` and Dashboard Section 6 join `creatives`, `ad_deployments`, and `performance_metrics`.
  - Pre-seeded sample deployments and metrics ensure Section 6 displays sample closed-loop ROAS/LTV data immediately on first run.

---

## Epic 5: Contextual `?` Help & Prefilled Dashboard Experience

### US-501: Section `?` Help Popovers & Prefilled Data
- **As a** Standard User,
- **I want** every dashboard section prefilled with ready-to-use sample data and a clickable `?` button,
- **So that** I understand how each section works without leaving the screen.
- **Acceptance Criteria:**
  - All 8 sections display prefilled data/forms immediately on `/api/bootstrap`.
  - Clicking `?` on any section queries/displays stored rows from DuckDB `section_help`.

### US-502: Admin `?` Help Content Management
- **As an** Admin,
- **I want** to log in with an Admin passcode and append additional help text to any section's `?`,
- **So that** I can add team-specific SOPs, examples, or troubleshooting tips over time.
- **Acceptance Criteria:**
  - Admin authenticates via `/api/admin/login` (`ADMIN_PASSCODE`) or CLI `--passcode`.
  - Admin can add new help entries to any section (`POST /api/help`), edit (`PUT /api/help`), or delete custom entries (`DELETE /api/help`) while default entries remain protected.
