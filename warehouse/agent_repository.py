"""Repository for persisting and querying AI Agent automation run history."""
import uuid
from typing import Dict, Any, List
from warehouse.db_client import warehouse


class AgentRepository:
    @staticmethod
    def log_run(
        agent_id: str,
        agent_name: str,
        role: str,
        section_key: str,
        goal_input: str,
        status: str,
        summary_output: str,
        duration_ms: float = 0.0
    ) -> str:
        """Records an AI Agent execution result into DuckDB."""
        run_id = f"agt_{uuid.uuid4().hex[:10]}"
        warehouse.execute(
            """INSERT INTO ai_agent_runs (
                run_id, agent_id, agent_name, role, section_key,
                goal_input, status, summary_output, duration_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (run_id, agent_id, agent_name, role, section_key, goal_input[:240], status, summary_output[:1500], round(float(duration_ms), 2))
        )
        return run_id

    @staticmethod
    def get_recent_runs(limit: int = 25) -> List[Dict[str, Any]]:
        """Returns recent AI agent execution logs."""
        df = warehouse.query_df(
            """SELECT run_id, agent_id, agent_name, role, section_key,
                      goal_input, status, summary_output, duration_ms,
                      CAST(created_at AS VARCHAR) AS created_at
               FROM ai_agent_runs
               ORDER BY created_at DESC
               LIMIT ?""",
            (limit,)
        )
        return df.to_dict(orient="records")

    @staticmethod
    def seed_prefill_runs() -> None:
        """Seeds sample agent run entries when empty so the AI Agents Hub is prefilled."""
        cnt = int(warehouse.query_df("SELECT COUNT(*) AS cnt FROM ai_agent_runs").iloc[0]["cnt"])
        if cnt > 0:
            return
        samples = [
            ("agt_demo_01", "growth_director", "Chief Growth Director", "Growth Strategist", "overview", "https://cursor.com", "completed",
             "Recommended prioritizing Pain Agitation UGC (5.93x ROAS) and pausing low-intent informational search terms.", 3210.4),
            ("agt_demo_02", "swipe_copy_agent", "Direct-Response Copy Strategist", "Copywriter", "swipe_vault", "Developer Tools SaaS", "completed",
             "Generated and stored PAS-framed hook targeting context-switching pain points for engineering teams.", 1980.0),
            ("agt_demo_03", "ltv_analyst_agent", "LTV & ROAS Performance Analyst", "Data Analyst", "ltv_report", "Analyze current warehouse ROAS", "completed",
             "Top performer: 'Why everyone is switching to Cursor' ($2,430 revenue on $410 spend, $345 avg LTV, 5.93x ROAS).", 1450.2)
        ]
        for rid, aid, name, role, sec, goal, st, out, dur in samples:
            warehouse.execute(
                """INSERT INTO ai_agent_runs (
                    run_id, agent_id, agent_name, role, section_key,
                    goal_input, status, summary_output, duration_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rid, aid, name, role, sec, goal, st, out, dur)
            )


agent_repo = AgentRepository()
agent_repo.seed_prefill_runs()
