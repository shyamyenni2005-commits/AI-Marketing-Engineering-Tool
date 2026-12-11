# Documentation Index & Overview — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | DOC-00 |
| **Title** | Master Documentation Index, Glossary & Architecture Summary |
| **Project** | Open Source / DIY Marketing Engineering Tool (`ai marketing_tool`) |
| **Last Updated (Date & Time)** | 2026-12-10 22:31:00 +05:30 |
| **Status** | Active |

---

## 1. Purpose

This directory (`documents/`) contains the complete product, business, technical, database, operational, prompt, memory, and QA documentation for the **AI Marketing Engineering Tool**, an autonomous direct-response marketing engine inspired by Cody Schneider's marketing engineering architecture.

---

## 2. Document Catalog

| # | File | Document Type | Description |
| :--- | :--- | :--- | :--- |
| 00 | [00_README_INDEX.md](./00_README_INDEX.md) | Index & Glossary | Master navigation, glossary of terms, and coverage checklist |
| 01 | [01_BRD.md](./01_BRD.md) | Business Requirements Document | Business objectives, stakeholders, scope, KPIs, and constraints |
| 02 | [02_TRD.md](./02_TRD.md) | Technical Requirements Document | System architecture, stack, dependencies, NFRs, and hardware/network specs |
| 03 | [03_TD_Technical_Functional_Business_Logic.md](./03_TD_Technical_Functional_Business_Logic.md) | Tech Document (TD) | Deep-dive technical, functional, and business logic specifications per module |
| 04 | [04_Use_Cases.md](./04_Use_Cases.md) | Use Cases | Actor-driven end-to-end use cases (`UC-01` to `UC-07`) |
| 05 | [05_User_Stories.md](./05_User_Stories.md) | User Stories | Agile user stories with acceptance criteria across all personas |
| 06 | [06_User_Manual.md](./06_User_Manual.md) | User Manual | Setup, CLI guide, troubleshooting, and **multi-level URLs & login/auth matrix** |
| 07 | [07_Tables_Used.md](./07_Tables_Used.md) | Data Dictionary & Tables Used | DuckDB schema catalog, ERD, column definitions, and read/write matrix |
| 08 | [08_Create_Table_SQL.sql](./08_Create_Table_SQL.sql) | Create Table SQL | Executable DuckDB DDL statements for all 4 warehouse tables |
| 09 | [09_Prompt_History.md](./09_Prompt_History.md) | Prompt History | Session prompt log + engineered LLM prompt templates and JSON schemas |
| 10 | [10_Memory.md](./10_Memory.md) | Project Memory & Context | Architectural decisions, environment discoveries, bugs found, and current state |
| 11 | [11_Test_Cases.md](./11_Test_Cases.md) | Test Cases | Unit, integration, CLI E2E, fallback, and verified execution test cases |
| 12 | [12_Security_Governance_and_Deployment.md](./12_Security_Governance_and_Deployment.md) | Added: Security, Governance & Runbook | Secret management, Meta write-only rate-limit safety, technical debt & deployment |
| 13 | [13_API_and_Integration_Specs.md](./13_API_and_Integration_Specs.md) | Added: API & Integration Specs | Payload/response contracts for Ollama, Meta Graph API, Edge-TTS, OpenAI, Reddit, Web API |
| 14 | [14_Changelog_and_Traceability_Matrix.md](./14_Changelog_and_Traceability_Matrix.md) | Added: RTM & Changelog | End-to-end Requirements Traceability Matrix and release changelog |

---

## 3. Domain Glossary

| Term | Definition |
| :--- | :--- |
| **Direct Response Marketing** | Advertising designed to evoke an immediate measurable action (click, trial, purchase) using hooks, pain points, and clear CTAs. |
| **UGC (User-Generated Content)** | Authentic, creator-style vertical (`9:16`) video ads mimicking organic TikTok/Reels clips. |
| **VoC (Voice of Customer)** | Mining real user complaints, frustrations, and desired outcomes (e.g., from Reddit) to ground ad copy. |
| **Swipe Vault** | Persistent database (`swipe_vault` table) of proven high-converting hooks and copywriting frameworks (PAS, BAB, Contrarian, Specific Proof). |
| **Ogilvy Rules** | Six core direct-response evaluation criteria defined in `config/constants.py` (`OGILVY_EVALUATION_RULES`) used by the Creative Director Evaluator. |
| **Write-Only Meta Pattern** | Architectural guardrail where `MetaWriteClient` only executes `POST` writes (`PAUSED` campaigns/images) and avoids read polling to prevent rate-limit bans; performance metrics are synced separately via ETL (e.g., Airbyte). |
| **Closed-Loop LTV / ROAS** | Joining creative metadata (`creatives`), placement IDs (`ad_deployments`), and down-funnel revenue/LTV (`performance_metrics`) in DuckDB. |
| **Intent Audit** | Pre-spend evaluation of paid search keywords against landing page copy to prune non-transactional queries as negative keywords. |
