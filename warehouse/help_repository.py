"""Repository for section help texts (?) and idempotent prefill data across all sections."""
import uuid
from typing import List, Dict, Any, Optional
from warehouse.db_client import warehouse

DEFAULT_SECTION_HELP = [
    ("help_def_overview", "overview", "Dashboard Overview & Quick Status",
     "Displays live counts across creatives, deployments, metrics, swipe vault hooks, and help notes. Click the ? icon on any section for usage guidance; switch to Admin mode to append custom team notes."),
    ("help_def_static_ads", "static_ads", "Static Direct-Response Ads",
     "Enter any public landing page URL to extract brand colors/copy, mine Reddit VoC pain points, generate 5 Ogilvy-scored angles via Ollama, and render 1080x1080 JPEG banners into output/images/."),
    ("help_def_ugc_video", "ugc_video", "UGC Avatar Video Studio",
     "Generates a 30-second conversational TikTok/Reels script, strips stage cues, synthesizes Edge-TTS MP3 audio with word timestamps, checks phonetic alignment, and composes a 9:16 vertical MP4."),
    ("help_def_intent_audit", "intent_audit", "Pre-Spend Search Intent Audit",
     "Evaluates Google Ads keywords against your landing page summary to separate transactional buyer intent (Approved Bids) from informational waste (Pruned Negative Keywords) before spending budget."),
    ("help_def_swipe_vault", "swipe_vault", "Swipe Vault & Copy Frameworks",
     "Search proven direct-response hooks (PAS, BAB, Contrarian, Specific Proof) or store new winning ad copy into DuckDB for creative team inspiration."),
    ("help_def_ltv_report", "ltv_report", "Closed-Loop LTV & ROAS Report",
     "Joins creatives, ad_deployments, and performance_metrics in DuckDB to measure total spend, revenue, average customer LTV, and ROAS per creative angle instead of vanity click metrics."),
    ("help_def_meta_deploy", "meta_deploy", "Meta Write-Only Deploy & Ad Library",
     "Strictly write-only Meta Graph API v21.0 integration that uploads creatives and creates campaigns in PAUSED state (never live spend without human approval), plus offline simulation when no token is set."),
    ("help_def_admin_help", "admin_help", "Admin Help Manager (? Content Studio)",
     "Admin-only workspace (unlocked via Admin passcode) to add extra help tips, SOP links, or team guidelines to any section's ? popover, edit custom notes, or remove outdated entries."),
    ("help_def_llm_usage", "llm_usage", "LLM Usage History & Token Telemetry",
     "Tracks every Ollama LLM request with task_name (static_ads_angles, creative_director_audit, ugc_script_generation, search_intent_audit), model, prompt/completion/total tokens, latency, and status. Accessible directly via the link inside Settings."),
    ("help_def_ai_agents", "ai_agents", "AI Agents Automation Hub",
     "Specialized LLM-powered agents that automate every section of the app—from growth strategy and ad generation to search intent pruning, swipe vault writing, LTV analysis, PAUSED Meta deployments, and ? help curation. Every run logs results to ai_agent_runs and tokens to llm_usage_logs."),
    ("help_def_reels_maker", "reels_maker", "Reels & Short Video Maker (Images + Sound)",
     "Select existing ad images or upload your own photos, pick a built-in background beat (Upbeat Lo-Fi, Tech Pulse, Warm Pad) or voiceover MP3, and render a Ken Burns motion 9:16 Reel or 1:1 square MP4.")
]


class HelpRepository:
    @staticmethod
    def ensure_prefilled_data() -> None:
        """Idempotently seeds default ? help entries and sample prefill records for empty tables."""
        for help_id, sec_key, sec_title, text in DEFAULT_SECTION_HELP:
            exists = warehouse.query_df("SELECT COUNT(*) AS cnt FROM section_help WHERE help_id = ?", (help_id,))
            if int(exists.iloc[0]["cnt"]) == 0:
                warehouse.execute(
                    "INSERT INTO section_help (help_id, section_key, section_title, help_text, sort_order, is_default, updated_by) VALUES (?, ?, ?, ?, 1, TRUE, 'system')",
                    (help_id, sec_key, sec_title, text)
                )

        # Prefill sample static + UGC creative if creatives lacks a ugc_video or is empty
        cr_cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM creatives").iloc[0]["cnt"])
        if cr_cnt == 0:
            warehouse.execute(
                """INSERT INTO creatives (creative_id, brand_name, brand_url, creative_type, headline, body_copy, angle_type, file_path, prompt_used, quality_score, status)
                   VALUES ('cr_demo_static_01', 'Cursor', 'https://cursor.com', 'static_image', 'Code 5x Faster Without Context Switching',
                   'AI that understands your entire repository in seconds.', 'Pain Agitation', '', 'High-contrast dark IDE card', 8.8, 'approved')"""
            )
        ugc_cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM creatives WHERE creative_type = 'ugc_video'").iloc[0]["cnt"])
        if ugc_cnt == 0:
            warehouse.execute(
                """INSERT INTO creatives (creative_id, brand_name, brand_url, creative_type, headline, body_copy, angle_type, file_path, prompt_used, quality_score, status)
                   VALUES ('cr_demo_ugc_01', 'Cursor', 'https://cursor.com', 'ugc_video', 'Why everyone is switching to Cursor',
                   'Still wasting hours hunting bugs across ten files? Cursor reads your whole codebase and ships fixes in seconds. Try it free today.',
                   'Pain Agitation', '', '28yo software engineer in home office', 9.0, 'approved')"""
            )

        # Pick an existing creative_id to link prefilled deployments & metrics when empty
        dep_cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM ad_deployments").iloc[0]["cnt"])
        if dep_cnt == 0:
            first_cr = warehouse.query_df("SELECT creative_id FROM creatives ORDER BY created_at ASC LIMIT 1")
            ref_cr_id = str(first_cr.iloc[0]["creative_id"]) if not first_cr.empty else "cr_demo_ugc_01"
            warehouse.execute(
                """INSERT INTO ad_deployments (deployment_id, creative_id, platform, campaign_id, adset_id, external_ad_id, status)
                   VALUES ('dep_demo_01', ?, 'meta', 'simulated_campaign_999', 'adset_auto_gen', 'meta_ad_demo_001', 'PAUSED')""",
                (ref_cr_id,)
            )
            warehouse.execute(
                """INSERT INTO ad_deployments (deployment_id, creative_id, platform, campaign_id, adset_id, external_ad_id, status)
                   VALUES ('dep_demo_02', 'cr_demo_ugc_01', 'meta', 'simulated_campaign_ugc', 'adset_reels_01', 'meta_ad_demo_002', 'PAUSED')"""
            )

        met_cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM performance_metrics").iloc[0]["cnt"])
        if met_cnt == 0:
            warehouse.execute(
                """INSERT INTO performance_metrics (metric_id, external_ad_id, date, impressions, clicks, spend_usd, conversions, revenue_usd, avg_customer_ltv)
                   VALUES
                   ('met_demo_01', 'meta_ad_demo_001', DATE '2026-12-08', 24500, 612, 320.00, 18, 1620.00, 290.00),
                   ('met_demo_02', 'meta_ad_demo_002', DATE '2026-12-09', 38200, 1140, 410.00, 27, 2430.00, 345.00)"""
            )

    @staticmethod
    def get_all_help() -> Dict[str, List[Dict[str, Any]]]:
        """Returns all ? help entries grouped by section_key."""
        df = warehouse.query_df(
            "SELECT help_id, section_key, section_title, help_text, sort_order, is_default, updated_by, CAST(updated_at AS VARCHAR) AS updated_at "
            "FROM section_help ORDER BY section_key ASC, sort_order ASC, updated_at ASC"
        )
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for row in df.to_dict(orient="records"):
            grouped.setdefault(row["section_key"], []).append(row)
        return grouped

    @staticmethod
    def get_section_help(section_key: str) -> List[Dict[str, Any]]:
        """Returns ordered help entries for a single section."""
        df = warehouse.query_df(
            "SELECT help_id, section_key, section_title, help_text, sort_order, is_default, updated_by, CAST(updated_at AS VARCHAR) AS updated_at "
            "FROM section_help WHERE section_key = ? ORDER BY sort_order ASC, updated_at ASC",
            (section_key,)
        )
        return df.to_dict(orient="records")

    @staticmethod
    def add_help_text(section_key: str, help_text: str, section_title: Optional[str] = None, updated_by: str = "admin") -> Dict[str, Any]:
        """Appends a new help note to a section's ? popover."""
        existing = HelpRepository.get_section_help(section_key)
        next_order = (max((item["sort_order"] for item in existing), default=0)) + 1
        title = section_title or (existing[0]["section_title"] if existing else section_key.replace("_", " ").title())
        help_id = f"help_{uuid.uuid4().hex[:8]}"
        warehouse.execute(
            "INSERT INTO section_help (help_id, section_key, section_title, help_text, sort_order, is_default, updated_by) VALUES (?, ?, ?, ?, ?, FALSE, ?)",
            (help_id, section_key, title, help_text.strip(), next_order, updated_by)
        )
        return {"help_id": help_id, "section_key": section_key, "section_title": title, "help_text": help_text.strip(), "sort_order": next_order, "is_default": False, "updated_by": updated_by}

    @staticmethod
    def update_help_text(help_id: str, help_text: str, updated_by: str = "admin") -> bool:
        """Updates an existing help entry."""
        warehouse.execute(
            "UPDATE section_help SET help_text = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE help_id = ?",
            (help_text.strip(), updated_by, help_id)
        )
        return True

    @staticmethod
    def delete_help_text(help_id: str) -> bool:
        """Deletes a custom help entry (preserves default entries unless forced)."""
        warehouse.execute("DELETE FROM section_help WHERE help_id = ? AND is_default = FALSE", (help_id,))
        return True


help_repo = HelpRepository()
help_repo.ensure_prefilled_data()
