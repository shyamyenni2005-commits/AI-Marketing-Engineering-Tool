# Traceability Matrix & Changelog — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | RTM-14 |
| **Title** | Requirements Traceability Matrix (RTM) & Release Changelog |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-11 08:45:00 +05:30 |
| **Version** | 1.2 |

---

## 1. End-to-End Traceability Matrix

| BRD Rule / Objective | Use Case | User Story | Implementation Module(s) | DuckDB Table(s) | Test Case(s) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BR-01** (5 Static Angles) | `UC-01` | `US-101`, `US-102`, `US-201` | `workflows/static_ads_flow.py`, `llm/prompt_templates.py`, `research/*` | `creatives` | `TC-05`, `TC-07`–`TC-10` |
| **BR-02** (Ogilvy Quality Gate `>= 8.0`) | `UC-01` | `US-202` | `llm/evaluator.py`, `config/constants.py` | `creatives` | `TC-05`, `TC-11`, `TC-12` |
| **BR-03** (UGC Audio Hygiene & Video) | `UC-02` | `US-301`, `US-302` | `workflows/ugc_video_flow.py`, `creative/audio_generator.py`, `creative/transcriber.py`, `creative/avatar_generator.py`, `creative/video_editor.py` | `creatives` | `TC-06`, `TC-13`, `TC-14` |
| **Pre-Spend Search Intent Audit** | `UC-03` | `US-401` | `workflows/intent_audit_flow.py`, `llm/evaluator.py` | — | `TC-04` |
| **Swipe Vault Search & Seeding** | `UC-04` | `US-103` | `swipe_vault/swipe_manager.py`, `swipe_vault/frameworks.py` | `swipe_vault` | `TC-02` |
| **BR-04, BR-05** (Write-Only Meta `PAUSED`) | `UC-06`, `UC-07` | `US-402` | `ad_platforms/meta_client.py`, `research/meta_ad_library.py` | `ad_deployments` | `TC-06F`, `TC-16`, `TC-17` |
| **BR-06** (Closed-Loop LTV & ROAS) | `UC-05` | `US-403` | `warehouse/repository.py`, `cli/main.py` | `creatives`, `ad_deployments`, `performance_metrics` | `TC-03`, `TC-06E`, `TC-18` |
| **`?` Help & Admin Passcode Gate + Prefill** | `UC-08`, `UC-09` | `US-501`, `US-502` | `warehouse/help_repository.py`, `web/server.py`, `web/index.html`, `web/app.js`, `cli/main.py` | `section_help`, all tables | `TC-06B`, `TC-06C`, `TC-06D`, `TC-06G` |

---

## 2. Release Changelog

| Date & Time (+05:30) | Version | Summary of Changes |
| :--- | :--- | :--- |
| `2026-12-10 18:51` | `v1.0` | Initial `.venv` setup (`pillow`, `pandas`, `numpy` added), CLI verification (`static-ads`, `intent-audit`, `swipe-search`, `ltv-report`), and initial `documents/` suite (`00`–`13`). |
| `2026-12-10 19:21` | `v1.1` | Added `section_help` DuckDB table, `warehouse/help_repository.py` prefill seeding, `web/` local dashboard (`http://127.0.0.1:8080`) with `?` popovers on all 8 sections & Admin passcode login (`ADMIN_PASSCODE`), CLI `?`/`web` commands, idempotent `swipe_vault` seeding, and `-r 2 -preset ultrafast -threads 1` FFmpeg OOM fix. |
| `2026-12-10 22:31` | `v1.2` | Synchronized `01_BRD.md`, `02_TRD.md`, `04_Use_Cases.md`, `10_Memory.md`, and added `14_Changelog_and_Traceability_Matrix.md` reflecting current DuckDB counts (`creatives=16`, `ad_deployments=3`, `performance_metrics=2`, `swipe_vault=28`, `section_help=9`). |
| `2026-12-10 22:39` | `v1.3` | Added inline `Edit` (`window.editHelp`) for `?` help entries in `web/app.js`, verified `TC-06G`, launched `http://127.0.0.1:8080`, and updated `03_TD`, `09_Prompt_History`, `11_Test_Cases`, and `14_Changelog_and_Traceability_Matrix`. |
| `2026-12-11 08:45` | `v1.4` | Added `llm_usage_logs` table, `warehouse/usage_repository.py`, Ollama token/latency logging per task, **⚙ Settings** modal with link to Section 9 (`llm_usage`), `cli/main.py llm-usage`, verified `TC-06H`, and updated docs. |
