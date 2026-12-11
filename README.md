# Open Source / DIY Marketing Engineering Tool

An autonomous marketing engine inspired by the architecture in Cody Schneider's masterclass.
It turns websites into high-converting paid static ads, UGC avatar videos, search intent audits, and closed-loop LTV tracking using a local Ollama server, DuckDB, Edge-TTS, and FFmpeg.

---

## Architecture Overview

```
                      ┌──────────────────────────────────────┐
                      │        Swipe Vault & Frameworks      │
                      │       (Ogilvy rules, winning copy)   │
                      └──────────────────┬───────────────────┘
                                         │
┌─────────────────────────┐   ┌──────────▼──────────┐   ┌─────────────────────────┐
│     RESEARCH ENGINE     │   │     OLLAMA LLM      │   │     CREATIVE ENGINE     │
│ • Brand Styler Scraper  ├──►│ http://61.2.142.91: │──►│ • Static Banners (PIL)  │
│ • Reddit Pain Points    │   │      :8885/         │   │ • Edge-TTS Voiceover    │
│ • Competitor Ad Library │   │ (llama3.2:3b / Qwen)│   │ • FFmpeg 9:16 Video     │
└─────────────────────────┘   └──────────┬──────────┘   └────────────┬────────────┘
                                         │                           │
                                         ▼                           ▼
                              ┌─────────────────────┐   ┌─────────────────────────┐
                              │  ANALYTICAL DUCKDB  │   │     META MARKETING      │
                              │  • Creative Records │   │     (WRITE-ONLY API)    │
                              │  • Closed-Loop LTV  │◄──┤ • Upload Creative       │
                              │  • Performance Data │   │ • Create Paused Adsets  │
                              └─────────────────────┘   └─────────────────────────┘
```

---

## Subscriptions & Free Models Summary

| Component | Technology | Cost / Subscription |
| :--- | :--- | :--- |
| **LLM Reasoning & Scriptwriting** | Ollama (`http://61.2.142.91:8885`) with `llama3.2:3b` or `qwen3.5:latest` | **$0 / No subscription** |
| **Data Warehouse** | DuckDB (`data/marketing_warehouse.duckdb`) | **$0 / No subscription** |
| **Voiceover Synthesis** | Edge-TTS (`en-US-AndrewMultilingualNeural`, etc.) | **$0 / No subscription** |
| **Video Editing & Upscaling** | FFmpeg | **$0 / No subscription** |
| **Static Ad Graphics** | Local Canvas (Pillow) with brand palettes & CTA | **$0 / No subscription** |
| **Ad Platforms** | Meta Marketing API (Write-Only) | **$0 / Dev Token Free** |

> **Recommended Additional Ollama Model:**
> If you want the Creative Director evaluator to audit images locally using a vision model, run on your Ollama server:
> ```bash
> ollama pull llama3.2-vision:11b
> ```

---

## Directory Structure (All files < 200 LOC)

```
marketing_tool/
├── config/
│   ├── settings.py           # Loads env, Ollama endpoint, paths (< 40 lines)
│   └── constants.py          # Ad specs, Ogilvy rules, voices (< 30 lines)
├── warehouse/
│   ├── db_client.py          # DuckDB database connection (< 35 lines)
│   ├── schema.py             # DDL: creatives, campaigns, ltv metrics (< 65 lines)
│   └── repository.py         # Analytical queries & storage (< 80 lines)
├── research/
│   ├── brand_scraper.py      # Extracts brand colors, fonts, copy (< 45 lines)
│   ├── reddit_scraper.py     # Mines customer complaints from Reddit (< 50 lines)
│   └── meta_ad_library.py    # Pulls active ads for benchmarks (< 50 lines)
├── llm/
│   ├── ollama_client.py      # Ollama HTTP client (< 60 lines)
│   ├── prompt_templates.py   # Direct response angles & script prompts (< 90 lines)
│   └── evaluator.py          # Creative director scoring (< 45 lines)
├── creative/
│   ├── static_generator.py   # On-brand ad graphic generator (< 90 lines)
│   ├── audio_generator.py    # Edge-TTS voiceover engine (< 50 lines)
│   ├── transcriber.py        # Word alignment & error checker (< 30 lines)
│   ├── avatar_generator.py   # Assembles audio + avatar into video (< 60 lines)
│   └── video_editor.py       # FFmpeg upscale, blur, and captions (< 85 lines)
├── ad_platforms/
│   └── meta_client.py        # Strict write-only Meta Marketing API client (< 70 lines)
├── swipe_vault/
│   ├── swipe_manager.py      # Knowledge store for winning copy (< 45 lines)
│   └── frameworks.py         # Ogilvy, PAS, BAB formulas (< 20 lines)
├── workflows/
│   ├── static_ads_flow.py    # 5-angle static ad generation pipeline (< 75 lines)
│   ├── ugc_video_flow.py     # End-to-end 30s UGC video pipeline (< 65 lines)
│   └── intent_audit_flow.py  # Google Ads pre-spend intent auditor (< 25 lines)
└── cli/
    └── main.py               # CLI commands (< 80 lines)
```

---

## Quickstart & CLI Commands

### 1. Generate 5 Static Direct-Response Ads
```bash
python cli/main.py static-ads "https://cursor.com"
```
* Scrapes the brand style guide & colors.
* Mines authentic customer pain points from Reddit.
* Generates 5 distinct angles (Pain Agitation, Contrarian, Desired Outcome, Social Proof, Direct Offer).
* Grades each concept with the Creative Director agent.
* Renders 5 high-resolution ad banners in `output/images/`.
* Stores all creative records and scores in DuckDB.

### 2. Generate a 30s UGC Avatar Video Ad
```bash
python cli/main.py ugc-ads "https://cursor.com"
```
* Generates a 30-second conversational UGC script.
* Synthesizes studio-grade voiceover audio with word timestamps.
* Checks phonetic alignment.
* Generates a vertical (9:16) video clip in `output/video/`.
* Applies FFmpeg cinematic upscaling and framing.

### 3. Pre-Spend Search Intent Audit (Google Ads)
```bash
python cli/main.py intent-audit "https://cursor.com" "cursor ai pricing" "how to code python" "best ai code editor"
```
* Evaluates keywords against landing page intent.
* Automatically prunes non-transactional queries into negative keywords before you spend ad budget.

### 4. Search the Swipe Vault
```bash
python cli/main.py swipe-search "SaaS"
```

### 5. Check Analytical LTV & ROAS Report
```bash
python cli/main.py ltv-report
```

