# Tables Used & Data Dictionary — AI Marketing Engineering Tool

| Metadata | Value |
| :--- | :--- |
| **Document ID** | DB-07 |
| **Title** | DuckDB Warehouse Tables Used & Data Dictionary |
| **Database Engine** | DuckDB (`data/marketing_warehouse.duckdb`) |
| **Defined In** | `warehouse/schema.py` |
| **Last Updated (Date & Time)** | 2026-12-10 23:02:00 +05:30 |
| **Version** | 1.2 |

---

## 1. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    creatives {
        VARCHAR creative_id PK
        VARCHAR brand_name
        VARCHAR brand_url
        VARCHAR creative_type
        VARCHAR headline
        VARCHAR body_copy
        VARCHAR angle_type
        VARCHAR file_path
        VARCHAR prompt_used
        FLOAT quality_score
        VARCHAR status
        TIMESTAMP created_at
    }

    ad_deployments {
        VARCHAR deployment_id PK
        VARCHAR creative_id FK
        VARCHAR platform
        VARCHAR campaign_id
        VARCHAR adset_id
        VARCHAR external_ad_id
        VARCHAR status
        TIMESTAMP deployed_at
    }

    performance_metrics {
        VARCHAR metric_id PK
        VARCHAR external_ad_id
        DATE date
        BIGINT impressions
        BIGINT clicks
        DECIMAL_12_2 spend_usd
        INT conversions
        DECIMAL_12_2 revenue_usd
        DECIMAL_12_2 avg_customer_ltv
        TIMESTAMP synced_at
    }

    swipe_vault {
        VARCHAR swipe_id PK
        VARCHAR brand
        VARCHAR niche
        VARCHAR hook
        VARCHAR full_copy
        VARCHAR format
        VARCHAR notes
        TIMESTAMP added_at
    }

    creatives ||--o{ ad_deployments : "creative_id"
    ad_deployments ||--o{ performance_metrics : "external_ad_id"
```

---

## 2. Table Catalog

### 2.1 `creatives`
Stores all generated ad assets (static banners, UGC videos, scripts) along with their creative angle, local asset path, and Creative Director evaluation score.

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `creative_id` | `VARCHAR` | `PRIMARY KEY` | Unique ID generated as `cr_<10_hex_chars>` |
| `brand_name` | `VARCHAR` | Nullable | Extracted brand name (e.g., `Cursor`) |
| `brand_url` | `VARCHAR` | Nullable | Target landing page URL |
| `creative_type` | `VARCHAR` | Nullable | `'static_image'`, `'ugc_video'`, or `'script'` |
| `headline` | `VARCHAR` | Nullable | Primary ad headline (or improved headline from evaluator) |
| `body_copy` | `VARCHAR` | Nullable | Subheadline (static) or sanitized spoken script (UGC) |
| `angle_type` | `VARCHAR` | Nullable | Direct-response angle (e.g., `Pain Agitation`, `Contrarian`) |
| `file_path` | `VARCHAR` | Nullable | Local path to rendered `.jpg` or `.mp4` (empty if `--no-images`) |
| `prompt_used` | `VARCHAR` | Nullable | Visual description or visual directions prompt |
| `quality_score` | `FLOAT` | Nullable | Creative Director rating (1.0–10.0) |
| `status` | `VARCHAR` | Nullable | `'draft'`, `'approved'`, `'deployed'`, `'archived'` |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Row creation timestamp |

---

### 2.2 `ad_deployments`
Tracks write-only deployments of generated creatives to external ad platforms (Meta / Google).

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `deployment_id` | `VARCHAR` | `PRIMARY KEY` | Unique ID generated as `dep_<10_hex_chars>` |
| `creative_id` | `VARCHAR` | `REFERENCES creatives(creative_id)` | Foreign key to `creatives` |
| `platform` | `VARCHAR` | Nullable | Target platform (`'meta'`, `'google'`) |
| `campaign_id` | `VARCHAR` | Nullable | External platform campaign ID (or `'simulated_campaign_999'`) |
| `adset_id` | `VARCHAR` | Nullable | Ad set ID (e.g., `'adset_auto_gen'`) |
| `external_ad_id` | `VARCHAR` | Nullable | External ad ID used to join down-funnel metrics |
| `status` | `VARCHAR` | Nullable | `'ACTIVE'` or `'PAUSED'` (defaults `'ACTIVE'` in `record_deployment`) |
| `deployed_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Deployment record timestamp |

---

### 2.3 `performance_metrics`
Stores daily ad performance and down-funnel Customer LTV data (intended sync target for Airbyte / external ETL).

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `metric_id` | `VARCHAR` | `PRIMARY KEY` | Unique metric record ID |
| `external_ad_id` | `VARCHAR` | Nullable | Logical join key to `ad_deployments.external_ad_id` |
| `date` | `DATE` | Nullable | Reporting calendar date |
| `impressions` | `BIGINT` | Nullable | Ad impression count |
| `clicks` | `BIGINT` | Nullable | Ad click count |
| `spend_usd` | `DECIMAL(12, 2)` | Nullable | Ad spend in USD |
| `conversions` | `INT` | Nullable | Attributed conversions |
| `revenue_usd` | `DECIMAL(12, 2)` | Nullable | Attributed revenue in USD |
| `avg_customer_ltv` | `DECIMAL(12, 2)` | Nullable | Average customer lifetime value in USD |
| `synced_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | ETL sync timestamp |

---

### 2.4 `swipe_vault`
Knowledge base of proven high-converting hooks and full ad copy across niches.

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `swipe_id` | `VARCHAR` | `PRIMARY KEY` | Unique ID generated as `sw_<8_hex_chars>` |
| `brand` | `VARCHAR` | Nullable | Reference brand (e.g., `Idea Browser`, `Cursor`, `David Protein`, `Late Checkout`) |
| `niche` | `VARCHAR` | Nullable | Market niche (`SaaS`, `Developer Tools`, `DTC`, `Agency`) |
| `hook` | `VARCHAR` | Nullable | Opening ad hook |
| `full_copy` | `VARCHAR` | Nullable | Supporting ad body copy |
| `format` | `VARCHAR` | Nullable | Creative format (`'static'`, `'ugc_video'`) |
| `notes` | `VARCHAR` | Nullable | Optional analyst notes |
| `added_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Row creation timestamp |

---

### 2.5 `section_help`
Stores default and Admin-added `?` help text entries per UI/CLI section (`overview`, `static_ads`, `ugc_video`, `intent_audit`, `swipe_vault`, `ltv_report`, `meta_deploy`, `admin_help`, `llm_usage`).

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `help_id` | `VARCHAR` | `PRIMARY KEY` | Deterministic ID (`help_def_*`) for defaults or `help_<8_hex>` for custom Admin entries |
| `section_key` | `VARCHAR` | `NOT NULL` | Section identifier matching UI `[data-help-section]` |
| `section_title` | `VARCHAR` | `NOT NULL` | Human-readable section heading |
| `help_text` | `VARCHAR` | `NOT NULL` | Help tip / guidance rendered inside `?` popover |
| `sort_order` | `INT` | `DEFAULT 0` | Display order within the section popover |
| `is_default` | `BOOLEAN` | `DEFAULT FALSE` | `TRUE` for prefilled system entries, `FALSE` for Admin-added entries |
| `updated_by` | `VARCHAR` | `DEFAULT 'system'` | `'system'`, `'admin'`, or `'admin_cli'` |
| `updated_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Last update timestamp |

---

### 2.6 `llm_usage_logs`
Records every Ollama LLM invocation with task purpose, target, model, token usage, latency, and status.

| Column | Data Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `usage_id` | `VARCHAR` | `PRIMARY KEY` | Unique ID (`llm_<10_hex>` or `llm_demo_*` prefill) |
| `task_name` | `VARCHAR` | `NOT NULL` | Task label (`static_ads_angles`, `creative_director_audit`, `ugc_script_generation`, `search_intent_audit`, etc.) |
| `brand_or_target` | `VARCHAR` | Nullable | Brand name, angle type, or keyword evaluated |
| `model` | `VARCHAR` | `NOT NULL` | Ollama model name used |
| `prompt_tokens` | `INT` | `DEFAULT 0` | Input tokens (`prompt_eval_count`) |
| `completion_tokens` | `INT` | `DEFAULT 0` | Output tokens (`eval_count`) |
| `total_tokens` | `INT` | `DEFAULT 0` | `prompt_tokens + completion_tokens` |
| `duration_ms` | `DOUBLE` | `DEFAULT 0` | Execution latency in milliseconds |
| `status` | `VARCHAR` | `DEFAULT 'success'` | `'success'`, `'fallback_success'`, or `'error'` |
| `error_message` | `VARCHAR` | `DEFAULT ''` | Failure detail when `status = 'error'` |
| `prompt_preview` | `VARCHAR` | `DEFAULT ''` | Truncated first 180 chars of prompt |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Invocation timestamp |

---

## 3. Module Read/Write Matrix

| Module / Function | `creatives` | `ad_deployments` | `performance_metrics` | `swipe_vault` | `section_help` | `llm_usage_logs` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `warehouse.db_client.WarehouseClient._init_db` | DDL | DDL | DDL | DDL | DDL | DDL |
| `warehouse.help_repository.HelpRepository.ensure_prefilled_data` | **SEED** | **SEED** | **SEED** | — | **SEED** | — |
| `warehouse.help_repository.HelpRepository` (CRUD) | — | — | — | — | **SELECT / INSERT / UPDATE / DELETE** | — |
| `warehouse.usage_repository.UsageRepository` / `OllamaClient` | — | — | — | — | — | **SEED / INSERT / SELECT** |
| `workflows.static_ads_flow` -> `repo.save_creative` | **INSERT** | — | — | — | — | — |
| `workflows.ugc_video_flow` -> `repo.save_creative` | **INSERT** | — | — | — | — | — |
| `repo.get_creatives_by_brand` / `get_recent_creatives` | **SELECT** | — | — | — | — | — |
| `ad_platforms.meta_client.deploy_creative` -> `repo.record_deployment` | — | **INSERT** | — | — | — | — |
| `cli/main.py ltv-report` -> `repo.get_ltv_report` | **SELECT** | **SELECT** | **SELECT** | — | — | — |
| `swipe_vault.swipe_manager.add_swipe` / `populate_default_swipes` | — | — | — | **INSERT** | — | — |
| `cli/main.py swipe-search` / `list_swipes` | — | — | — | **SELECT** | — | — |
| External ETL (Airbyte / Stripe / CRM) | — | — | **INSERT/UPSERT** | — | — | — |
