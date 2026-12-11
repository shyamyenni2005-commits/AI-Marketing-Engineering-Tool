# Business Requirements Document (BRD) — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | BRD-01 |
| **Title** | Business Requirements Document |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 22:30:00 +05:30 |
| **Version** | 1.2 |

---

## 1. Executive Summary

Paid acquisition teams and solo founders typically pay recurring SaaS fees across creative design tools, AI copywriters, UGC video studios, voiceover platforms, and ad analytics dashboards—while still suffering from slow creative iteration and wasted Google/Meta ad spend.

The **AI Marketing Engineering Tool** consolidates the entire autonomous paid-media workflow into a zero-subscription, local-first CLI & Web Dashboard platform powered by Ollama LLMs, DuckDB, Pillow, Edge-TTS, and FFmpeg. Given only a landing page URL, the system extracts brand identity, mines real customer pain points, generates scored ad creatives (static & UGC video), audits search keywords prior to bidding, provides contextual `?` help popovers across all 8 sections with Admin customization, and tracks closed-loop Customer Lifetime Value (LTV) and Return on Ad Spend (ROAS).

---

## 2. Business Objectives

1. **Eliminate Recurring SaaS Creative Costs ($0 Tooling Baseline):** Replace paid copywriting, TTS, video assembly, and analytics tools with local open-source components (Ollama, DuckDB, Pillow, Edge-TTS, FFmpeg).
2. **Compress Creative Turnaround Time:** Turn any target product URL into 5 evaluated static ad concepts + rendered `1080x1080` creatives or a 30-second `1080x1920` UGC video clip in minutes.
3. **Ground Ad Copy in Real Customer Voice (VoC):** Automatically mine Reddit discussions and fallback web search results so ad hooks reflect authentic objections rather than generic AI fluff.
4. **Enforce Quality Gate Before Spend:** Audit every generated ad concept against David Ogilvy direct-response principles (`quality_score` 1–10; approval threshold `>= 8.0`).
5. **Prevent Wasted Search Ad Spend:** Filter non-transactional Google Ads keywords into negative keyword lists before campaigns launch.
6. **Protect Ad Accounts from API Bans:** Enforce a strict write-only Meta Marketing API pattern (deploying campaigns in `PAUSED` state for human review) and decouple reporting reads via DuckDB ETL sync.
7. **Optimize for Down-Funnel LTV, Not Vanity Clicks:** Connect creative angle types (`Pain Agitation`, `Contrarian`, `Desired Outcome`, `Social Proof`, `Direct Offer`) directly to `revenue_usd`, `spend_usd`, and `avg_customer_ltv`.

---

## 3. Stakeholders & Personas

| Persona | Role | Primary Goals |
| :--- | :--- | :--- |
| **Growth / Marketing Engineer** | Technical operator running CLI pipelines | Generate high-volume ad variations, tune prompts/models, inspect DuckDB warehouse. |
| **Founder / Solo Marketer** | End user promoting a product URL | Quickly produce ready-to-review static banners and UGC videos without hiring agencies. |
| **Creative Director (Human / AI Gate)** | Quality reviewer | Review `approved` vs `draft` creatives (`>= 8.0` score), approve `PAUSED` Meta campaigns before activation. |
| **Paid Media Buyer** | Google & Meta campaign manager | Run pre-spend search intent audits, deploy creatives, monitor closed-loop ROAS & LTV. |

---

## 4. Project Scope

### 4.1 In Scope
- Brand style extraction (brand name, title, meta description, headings, hex palette, fonts) from any public HTTP/HTTPS landing page.
- Voice-of-Customer (VoC) pain-point mining from Reddit JSON search with DuckDuckGo web fallback.
- LLM-driven 5-angle static ad generation and Ogilvy-based Creative Director scoring via Ollama.
- Local `1080x1080` Pillow static ad rendering (with optional OpenAI DALL-E 3 provider support).
- 30-second UGC script generation, speech text sanitization, Edge-TTS MP3 synthesis with word boundary timestamps, phoneme/word alignment verification, and FFmpeg `1080x1920` video composition + upscaling.
- Pre-spend Google Ads search term intent auditing.
- Local DuckDB analytical warehouse (`creatives`, `ad_deployments`, `performance_metrics`, `swipe_vault`, `section_help`) with idempotent prefill seed data across all sections.
- Local Web Dashboard (`http://127.0.0.1:8080`) with prefilled forms/tables, clickable `?` help popovers on all 8 sections, and Admin passcode role gating (`ADMIN_PASSCODE`) to add/edit/delete custom `?` help entries.
- Meta Marketing API write-only image upload and `PAUSED` campaign creation (with offline simulation fallback).
- Meta Ad Library active ad lookup (with benchmark fallback when unauthenticated).

### 4.2 Out of Scope (Current Release)
- Automated Airbyte / ETL sync scheduler (schema `performance_metrics` is ready as a sync target, but ingestion connectors are external).
- Automated lip-sync cloud rendering (Fal.ai `_call_fal_avatar` is a stub raising `NotImplementedError` and falling back to local FFmpeg composition).
- Automated campaign activation (`ACTIVE` state on Meta) — human review is intentionally required from `PAUSED` state.
- Multi-tenant SaaS OAuth / enterprise SSO (uses local single-admin passcode `ADMIN_PASSCODE` for `?` help governance).

---

## 5. Business Rules

| Rule ID | Business Rule | Enforcement Location |
| :--- | :--- | :--- |
| **BR-01** | Every generated static ad run produces 5 direct-response angles: Pain Agitation, Contrarian / Category Reframe, Desired Outcome / Speed, Social Proof / Before-After, Direct Offer / Feature Callout. | `llm/prompt_templates.py` |
| **BR-02** | Creatives scoring `>= 8.0` are saved with status `approved`; scores `< 8.0` are saved as `draft`. | `workflows/static_ads_flow.py` |
| **BR-03** | UGC spoken scripts must exclude timestamps (`(0-3s)`), stage directions (`[Hook]`, `(smiling)`), and markdown formatting before TTS synthesis. | `creative/audio_generator.py` |
| **BR-04** | Meta Marketing API client MUST operate write-only and create new campaigns strictly in `PAUSED` status. | `ad_platforms/meta_client.py` |
| **BR-05** | If external credentials (`META_ACCESS_TOKEN`, `META_AD_ACCOUNT_ID`, `OPENAI_API_KEY`, `FAL_KEY`) are absent, workflows must gracefully degrade to local/offline alternatives instead of crashing. | `meta_client.py`, `static_generator.py`, `avatar_generator.py`, `meta_ad_library.py` |
| **BR-06** | ROAS is computed as `SUM(revenue_usd) / SUM(spend_usd)` when `SUM(spend_usd) > 0`, otherwise `0`. | `warehouse/repository.py` |

---

## 6. Success Metrics (KPIs)

- **Creative Generation Cost:** \$0 marginal software cost in local/default configuration.
- **Pipeline Completion Rate:** 100% completion across CLI workflows (`static-ads`, `ugc-ads`, `intent-audit`, `swipe-search`, `ltv-report`) with fallback resilience.
- **Intent Audit Waste Reduction:** Percentage of non-buyer-ready keywords pruned prior to bidding (`saved_budget_potential_pct`).
- **Creative Quality Pass Rate:** Share of generated concepts achieving `quality_score >= 8.0`.
- **Closed-Loop Attribution:** Every generated creative traceable via `creative_id` -> `ad_deployments.external_ad_id` -> `performance_metrics`.
