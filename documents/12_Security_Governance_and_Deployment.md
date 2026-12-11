# Security, Governance & Deployment Runbook — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | SEC-12 |
| **Title** | Security, Credential Governance, Rate-Limit Guardrails & Deployment Runbook |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-10 19:21:00 +05:30 |
| **Version** | 1.1 |

---

## 1. Purpose ("Add Anything Missed")

This document covers operational areas not detailed in `README.md`: credential hygiene, Meta API rate-limit safety, data privacy, dependency governance, and known technical debt items discovered during codebase audit and execution.

---

## 2. Secret & Credential Governance

1. **Git Hygiene (`.gitignore`):**
   - `.env`, `.env.local`, `.env.*.local`, `*.duckdb`, `output/`, `.venv/`, and `*.log` are excluded from version control.
   - `.env.example` contains variable names with empty secrets (`OPENAI_API_KEY=`, `FAL_KEY=`, `META_ACCESS_TOKEN=`, `META_AD_ACCOUNT_ID=`).
2. **Environment Variable Loading Behavior:**
   - `config/settings.py` calls `os.getenv(...)` directly and does **not** load `.env` automatically with `python-dotenv`.
   - Operators must export variables in their shell session (`$env:KEY="value"`) or wrap execution with a `.env` loader.
3. **Network Exposure Advisory (`OLLAMA_HOST`):**
   - The default `OLLAMA_HOST` (`http://61.2.142.91:8885`) uses unencrypted HTTP without authentication headers. Do not send regulated PII, payment data, or proprietary secrets in scraped landing pages/prompts over unencrypted HTTP; for sensitive workloads, point `OLLAMA_HOST` to `http://localhost:11434` or an HTTPS/TLS reverse proxy.

---

## 3. Ad Platform Safety & Rate-Limit Guardrails

1. **Meta Write-Only Guardrail (`ad_platforms/meta_client.py`):**
   - Never add polling loops (`GET` requests) to `MetaWriteClient`. Meta aggressively throttles and restricts tokens that poll Insights/Campaign endpoints continuously.
   - All newly created campaigns via `create_ad_campaign()` are hardcoded to `"status": "PAUSED"`, preventing accidental live ad spend prior to human QA.
2. **Closed-Loop Analytics Separation:**
   - Performance metrics are designed to be synced into DuckDB `performance_metrics` via external scheduled ETL (e.g., Airbyte) rather than on-demand API reads from the CLI.

---

## 4. Known Bugs & Technical Debt Backlog

| ID | Severity | Location | Finding | Recommended Fix |
| :--- | :---: | :--- | :--- | :--- |
| **TD-01** | High | `requirements.txt` | Missing `pillow` (used by `static_generator.py`) and `pandas` (needed for DuckDB `.df()` in `db_client.py`). | Add `pillow>=10.0.0` and `pandas>=2.0.0` to `requirements.txt`. |
| **TD-02** | Medium | `swipe_vault/swipe_manager.py` | **Resolved (2026-12-10):** Added `COUNT(*) > 0` guard in `populate_default_swipes()` to prevent duplicate seeding on import. | Done |
| **TD-03** | Medium | `config/settings.py` | `.env` file is ignored unless variables are exported manually to OS environment. | Load `.env` via `python-dotenv` (`load_dotenv()`) before instantiating `Settings()`. |
| **TD-04** | Low | `workflows/static_ads_flow.py` | `SYSTEM_MARKETER` is defined in `llm/prompt_templates.py` but not passed as `system=SYSTEM_MARKETER` to `ollama.generate_json()`. | Pass `system=SYSTEM_MARKETER` for stronger persona adherence. |
| **TD-05** | Low | `creative/avatar_generator.py` | `_call_fal_avatar` raises `NotImplementedError` even when `FAL_KEY` is provided. | Implement Fal REST upload & status polling or document as local-only. |
| **TD-06** | Low | `research/reddit_scraper.py` | `User-Agent` header contains placeholder `contact@example.com`. | Make contact email configurable in `settings.py`. |
| **TD-07** | High | `creative/video_editor.py` | **Resolved (2026-12-10):** Updated FFmpeg encoding to `-r 2 -preset ultrafast -threads 1`, resolving `-12 (Cannot allocate memory)` OOM. | Done |

---

## 5. Backup & Recovery Runbook

- **Database Backup:** Copy `data/marketing_warehouse.duckdb` when no CLI processes are running.
- **Database Reset:** Delete `data/marketing_warehouse.duckdb`; running any CLI command recreates the schema and default swipe vault automatically.
- **Media Cleanup:** Generated artifacts reside solely in `output/images/`, `output/audio/`, and `output/video/` and can be archived or purged without affecting DuckDB integrity (though `creatives.file_path` references those paths).
