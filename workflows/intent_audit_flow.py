"""Google Ads Pre-Spend Search Intent Auditor Workflow."""
from typing import List, Dict, Any
from research.brand_scraper import brand_scraper
from llm.evaluator import evaluator

class IntentAuditWorkflow:
    @staticmethod
    def audit_search_terms(landing_page_url: str, search_terms: List[str]) -> Dict[str, Any]:
        """Audits a list of paid search keywords to prune non-buyer intent before spending ad dollars."""
        print(f"Scraping landing page: {landing_page_url}...")
        brand_data = brand_scraper.extract_brand_profile(landing_page_url)
        page_summary = brand_data["summary"]

        print(f"Auditing {len(search_terms)} search terms for transactional buyer readiness...")
        audit_results = evaluator.batch_audit_search_terms(search_terms, page_summary)

        approved = [r for r in audit_results if r.get("is_buyer_ready")]
        pruned = [r for r in audit_results if not r.get("is_buyer_ready")]

        return {
            "landing_page": landing_page_url,
            "total_evaluated": len(search_terms),
            "approved_bids": approved,
            "pruned_negative_keywords": pruned,
            "saved_budget_potential_pct": round((len(pruned) / max(len(search_terms), 1)) * 100, 1)
        }

intent_audit_workflow = IntentAuditWorkflow()

