# Prompt History — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | PH-09 |
| **Title** | Session Prompt History & Engineered LLM Prompt Templates |
| **Project** | Open Source / DIY Marketing Engineering Tool |
| **Last Updated (Date & Time)** | 2026-12-11 08:45:00 +05:30 |
| **Version** | 1.3 |

---

## 1. User Session Prompt History

| # | Timestamp (Local +05:30) | User Prompt | Action / Outcome |
| :--- | :--- | :--- | :--- |
| 1 | 2026-12-10 18:29:25 | `run this` *(with `README.md` open)* | Inspected codebase, created `.venv`, installed `requirements.txt` + `pillow` + `pandas`, verified Ollama endpoint (`http://61.2.142.91:8885`), executed `cli/main.py` (`--help`, `swipe-search`, `ltv-report`, `intent-audit`, `static-ads`). |
| 2 | 2026-12-10 18:46:54 | `in documents folder, create use case, user stories, user manual, brd, trd, tables used, create table sql, prompt history, memory, test cases add anything i missed too, create a tech document td for technical functional , business logic documentations , in all document headers - put the date & time of updation of each document. Put urls and login details at different levels also to user manual.` *(with `.env.example` open)* | Audited every source module & schema, verified CLI runs, and authored the complete `documents/` documentation suite (`00` through `13`). |
| 3 | 2026-12-10 18:58:39 | `add a ? question mark as a help to all sections. admin can add more help text to each ?, need a table to store the help text for each section. Prefil data to all sections too` *(with `creative/video_editor.py` open)* | Clarified Web Dashboard + CLI + Admin Passcode role design; added `section_help` DuckDB table, prefill seeding across all tables, `web/` dashboard with `?` popovers & Admin editor, CLI `?` & `web` commands, FFmpeg low-memory `-r 2 -threads 1 -preset ultrafast` fix, and updated all docs. |
| 4 | 2026-12-10 22:28:57 | Refreshed `documents/` suite (`00`–`14`) | Synced `01_BRD.md`, `02_TRD.md`, `04_Use_Cases.md`, `10_Memory.md`, and created `14_Changelog_and_Traceability_Matrix.md` with current DuckDB counts (`creatives=16`). |
| 5 | 2026-12-10 22:32:57 / 22:38:18 | Added inline `Edit` control for `?` help entries + final doc sync | Added `window.editHelp` (`PUT /api/help`) to `?` modal and Section 8 in `web/app.js`, verified all 8 `?` sections & CRUD (`task-310`), launched server on `127.0.0.1:8080` (`task-315`), and updated all document timestamps. |
| 6 | 2026-12-10 22:59:37 / 2026-12-11 08:44:28 | `add a link in setting to see the LLM usage history & token usage for which task it used etc` | Added `llm_usage_logs` DuckDB table, `warehouse/usage_repository.py`, Ollama token telemetry logging (`prompt_tokens`, `completion_tokens`, `task_name`, `brand_or_target`, `duration_ms`), **⚙ Settings** modal link -> Section 9 (`llm_usage`) with `?` help, `cli/main.py llm-usage`, verified live token capture (`352` prompt + `113` completion = `465` total tokens for `search_intent_audit`). |

---

## 2. Engineered Application Prompt Templates

The system embeds 4 structured prompt templates across `llm/prompt_templates.py` and `llm/evaluator.py` sent to Ollama (`/api/generate` with `format: "json"`).

### 2.1 System Persona (`SYSTEM_MARKETER` in `llm/prompt_templates.py`)
```text
You are a world-class Direct Response Marketing Engineer (inspired by David Ogilvy and Eugene Schwartz). 
You produce punchy, hook-driven, high-converting ad copy and scripts based on real human pain points and desired outcomes. 
Never write vague marketing fluff or generic corporate buzzwords.
```
*(Note: Defined in `llm/prompt_templates.py`; currently `StaticAdsWorkflow` and `UGCVideoWorkflow` call `ollama.generate_json(prompt)` without explicitly passing `system=SYSTEM_MARKETER`, whereas `CreativeDirectorEvaluator.audit_ad_concept` passes `system="You are a strict, world-class Creative Director."`.)*

---

### 2.2 Static Ad Angles Prompt (`build_static_angles_prompt`)
- **Inputs:** `brand_name`, `site_summary`, `pain_points`
- **Target Output Schema:**
```json
{
  "brand": "<brand_name>",
  "concepts": [
    {
      "id": 1,
      "angle_type": "Pain Agitation | Contrarian / Category Reframe | Desired Outcome / Speed | Social Proof / Before-After | Direct Offer / Feature Callout",
      "headline": "Short punchy headline (under 8 words)",
      "subheadline": "Benefit-driven supporting text",
      "visual_description": "Detailed image scene prompt with high visual contrast",
      "call_to_action": "e.g. Try Free, Learn More"
    }
  ]
}
```

---

### 2.3 Creative Director Audit Prompt (`CreativeDirectorEvaluator.audit_ad_concept`)
- **Inputs:** `concept` (`headline`, `subheadline`, `angle_type`, `visual_description`), `OGILVY_EVALUATION_RULES` (6 rules from `config/constants.py`), optional `brand_rules`.
- **System Prompt:** `"You are a strict, world-class Creative Director."`
- **Target Output Schema:**
```json
{
  "quality_score": 8.5,
  "passes_gate": true,
  "strengths": ["Clear pain point", "Strong action verb"],
  "improvements": ["Make headline more punchy"],
  "improved_headline": "Better version if needed, or null"
}
```

---

### 2.4 UGC 30s Creator Script Prompt (`build_ugc_script_prompt`)
- **Inputs:** `brand_name`, `chosen_angle` (`angle_type`, `headline`, `subheadline`)
- **Story Arc Constraints:**
  - Hook (0-3s): Pattern interrupt addressing the viewer directly.
  - Problem (3-12s): Agitate the annoying problem.
  - Solution (12-22s): Reveal how `{brand_name}` solves it effortlessly.
  - Call to Action (22-30s): Tell viewer to click the link.
- **Audio Hygiene Rule:** Explicitly instructs the LLM NOT to include timing stamps like `(0-3s)` or stage directions inside `full_spoken_script`.
- **Target Output Schema:**
```json
{
  "creator_demographic": "e.g. 28yo software engineer in home office",
  "full_spoken_script": "Natural spoken words only. No timestamps or stage directions.",
  "visual_directions": "Notes on camera angle, props, and facial expressions"
}
```

---

### 2.5 Search Intent Audit Prompt (`build_search_intent_audit_prompt`)
- **Inputs:** `query`, `landing_page_summary`
- **Purpose:** Evaluates commercial transactional buyer intent before spending Google Ads budget.
- **Target Output Schema:**
```json
{
  "query": "<query>",
  "is_buyer_ready": true,
  "confidence_score": 0.0,
  "reasoning": "Brief 1-sentence evaluation"
}
```
