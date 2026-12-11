"""Repository for tracking and querying LLM usage history and token consumption per task."""
import uuid
from typing import Dict, Any, List
from warehouse.db_client import warehouse


class UsageRepository:
    @staticmethod
    def log_llm_usage(
        task_name: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        duration_ms: float = 0.0,
        brand_or_target: str = "",
        status: str = "success",
        error_message: str = "",
        prompt_preview: str = ""
    ) -> str:
        """Persists a single LLM invocation with token counts and task metadata."""
        usage_id = f"llm_{uuid.uuid4().hex[:10]}"
        total_tokens = int(prompt_tokens) + int(completion_tokens)
        warehouse.execute(
            """INSERT INTO llm_usage_logs (
                usage_id, task_name, brand_or_target, model,
                prompt_tokens, completion_tokens, total_tokens,
                duration_ms, status, error_message, prompt_preview
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                usage_id, task_name, brand_or_target[:120], model,
                int(prompt_tokens), int(completion_tokens), total_tokens,
                round(float(duration_ms), 2), status, error_message[:300], prompt_preview[:180]
            )
        )
        return usage_id

    @staticmethod
    def get_usage_summary() -> Dict[str, Any]:
        """Returns aggregate token usage and breakdown grouped by task_name and model."""
        totals_df = warehouse.query_df(
            """SELECT
                COUNT(*) AS total_calls,
                COALESCE(SUM(prompt_tokens), 0) AS total_prompt_tokens,
                COALESCE(SUM(completion_tokens), 0) AS total_completion_tokens,
                COALESCE(SUM(total_tokens), 0) AS total_tokens,
                COALESCE(AVG(duration_ms), 0) AS avg_duration_ms
            FROM llm_usage_logs"""
        )
        by_task_df = warehouse.query_df(
            """SELECT
                task_name,
                model,
                COUNT(*) AS calls,
                COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                COALESCE(SUM(total_tokens), 0) AS total_tokens,
                ROUND(COALESCE(AVG(duration_ms), 0), 1) AS avg_duration_ms
            FROM llm_usage_logs
            GROUP BY task_name, model
            ORDER BY total_tokens DESC"""
        )
        recent_df = warehouse.query_df(
            """SELECT
                usage_id, task_name, brand_or_target, model,
                prompt_tokens, completion_tokens, total_tokens,
                duration_ms, status, error_message, prompt_preview,
                CAST(created_at AS VARCHAR) AS created_at
            FROM llm_usage_logs
            ORDER BY created_at DESC
            LIMIT 50"""
        )
        totals = totals_df.to_dict(orient="records")[0] if not totals_df.empty else {}
        return {
            "totals": totals,
            "by_task": by_task_df.to_dict(orient="records"),
            "recent_logs": recent_df.to_dict(orient="records")
        }

    @staticmethod
    def seed_prefill_logs() -> None:
        """Seeds sample LLM usage rows if empty so Settings -> LLM Usage is prefilled on first load."""
        cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM llm_usage_logs").iloc[0]["cnt"])
        if cnt > 0:
            return
        samples = [
            ("llm_demo_01", "static_ads_angles", "Cursor", "llama3.2:3b", 412, 538, 4820.5, "success", "Generate 5 distinct paid static ad concepts for Cursor"),
            ("llm_demo_02", "creative_director_audit", "Pain Agitation", "llama3.2:3b", 245, 118, 1940.2, "success", "Audit ad concept against Ogilvy Direct Response rules"),
            ("llm_demo_03", "ugc_script_generation", "Cursor", "llama3.2:3b", 310, 214, 2650.0, "success", "Write a 30-second TikTok / Reels UGC creator script"),
            ("llm_demo_04", "search_intent_audit", "best ai code editor", "llama3.2:3b", 188, 76, 1120.4, "success", "Evaluate commercial transactional intent for query")
        ]
        for uid, task, target, model, ptok, ctok, dur, st, prev in samples:
            warehouse.execute(
                """INSERT INTO llm_usage_logs (
                    usage_id, task_name, brand_or_target, model,
                    prompt_tokens, completion_tokens, total_tokens,
                    duration_ms, status, error_message, prompt_preview
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?)""",
                (uid, task, target, model, ptok, ctok, ptok + ctok, dur, st, prev)
            )


usage_repo = UsageRepository()
usage_repo.seed_prefill_logs()
