"""Data repository layer for inserting and querying marketing data."""
import uuid
from typing import Dict, Any, List, Optional
from warehouse.db_client import warehouse

class MarketingRepository:
    @staticmethod
    def save_creative(
        brand_name: str,
        brand_url: str,
        creative_type: str,
        headline: str,
        body_copy: str,
        angle_type: str,
        file_path: str,
        prompt_used: str,
        quality_score: float = 0.0,
        status: str = "draft"
    ) -> str:
        """Stores a generated ad creative into the warehouse."""
        creative_id = f"cr_{uuid.uuid4().hex[:10]}"
        query = """
        INSERT INTO creatives (
            creative_id, brand_name, brand_url, creative_type,
            headline, body_copy, angle_type, file_path,
            prompt_used, quality_score, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        warehouse.execute(query, (
            creative_id, brand_name, brand_url, creative_type,
            headline, body_copy, angle_type, file_path,
            prompt_used, quality_score, status
        ))
        return creative_id

    @staticmethod
    def get_creatives_by_brand(brand_name: str) -> List[Dict[str, Any]]:
        """Retrieves all creatives stored for a brand."""
        query = "SELECT * FROM creatives WHERE brand_name = ? ORDER BY created_at DESC"
        df = warehouse.query_df(query, (brand_name,))
        return df.to_dict(orient="records")

    @staticmethod
    def record_deployment(
        creative_id: str,
        platform: str,
        campaign_id: str,
        adset_id: str,
        external_ad_id: str
    ) -> str:
        """Logs an ad deployment to Meta or Google."""
        dep_id = f"dep_{uuid.uuid4().hex[:10]}"
        query = """
        INSERT INTO ad_deployments (
            deployment_id, creative_id, platform, campaign_id, adset_id, external_ad_id, status
        ) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE')
        """
        warehouse.execute(query, (dep_id, creative_id, platform, campaign_id, adset_id, external_ad_id))
        return dep_id

    @staticmethod
    def get_ltv_report() -> List[Dict[str, Any]]:
        """Closed-loop report joining ad creative with down-funnel LTV & ROAS."""
        query = """
        SELECT 
            c.headline,
            c.angle_type,
            d.platform,
            SUM(m.spend_usd) AS total_spend,
            SUM(m.revenue_usd) AS total_revenue,
            AVG(m.avg_customer_ltv) AS avg_ltv,
            CASE WHEN SUM(m.spend_usd) > 0 THEN SUM(m.revenue_usd) / SUM(m.spend_usd) ELSE 0 END AS roas
        FROM creatives c
        JOIN ad_deployments d ON c.creative_id = d.creative_id
        JOIN performance_metrics m ON d.external_ad_id = m.external_ad_id
        GROUP BY c.headline, c.angle_type, d.platform
        ORDER BY avg_ltv DESC
        """
        df = warehouse.query_df(query)
        return df.to_dict(orient="records")

    @staticmethod
    def get_recent_creatives(creative_type: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieves recent creatives optionally filtered by creative_type."""
        if creative_type:
            df = warehouse.query_df(
                "SELECT creative_id, brand_name, brand_url, creative_type, headline, body_copy, angle_type, file_path, quality_score, status, CAST(created_at AS VARCHAR) AS created_at "
                "FROM creatives WHERE creative_type = ? ORDER BY created_at DESC LIMIT ?",
                (creative_type, limit)
            )
        else:
            df = warehouse.query_df(
                "SELECT creative_id, brand_name, brand_url, creative_type, headline, body_copy, angle_type, file_path, quality_score, status, CAST(created_at AS VARCHAR) AS created_at "
                "FROM creatives ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        return df.to_dict(orient="records")

    @staticmethod
    def get_recent_deployments(limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieves recent ad deployments."""
        df = warehouse.query_df(
            "SELECT deployment_id, creative_id, platform, campaign_id, adset_id, external_ad_id, status, CAST(deployed_at AS VARCHAR) AS deployed_at "
            "FROM ad_deployments ORDER BY deployed_at DESC LIMIT ?",
            (limit,)
        )
        return df.to_dict(orient="records")

    @staticmethod
    def get_summary_counts() -> Dict[str, int]:
        """Returns aggregate counts across core warehouse tables."""
        tables = ["creatives", "ad_deployments", "performance_metrics", "swipe_vault", "section_help", "llm_usage_logs", "ai_agent_runs"]
        counts: Dict[str, int] = {}
        for t in tables:
            df = warehouse.query_df(f"SELECT COUNT(*) AS cnt FROM {t}")
            counts[t] = int(df.iloc[0]["cnt"])
        return counts

repo = MarketingRepository()

