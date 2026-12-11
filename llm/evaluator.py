"""Creative Director Evaluator Agent for ad quality and compliance grading."""
from typing import Dict, Any, List
from config.constants import OGILVY_EVALUATION_RULES
from llm.ollama_client import ollama

class CreativeDirectorEvaluator:
    @staticmethod
    def audit_ad_concept(concept: Dict[str, Any], brand_rules: str = "") -> Dict[str, Any]:
        """Audits an ad concept before rendering against Ogilvy principles and brand rules."""
        rules_text = "\n".join(f"- {r}" for r in OGILVY_EVALUATION_RULES)
        prompt = f"""You are the Executive Creative Director auditing an ad concept.
Ad Headline: "{concept.get('headline')}"
Subheadline: "{concept.get('subheadline')}"
Angle: "{concept.get('angle_type')}"
Visual Plan: "{concept.get('visual_description')}"

Ogilvy Direct Response Benchmark Rules:
{rules_text}

Additional Brand Guidelines:
{brand_rules or "Standard high-converting B2B/DTC guidelines."}

Rate this concept from 1 to 10. If score is under 8, provide specific actionable edits to improve the hook.

Return JSON:
{{
  "quality_score": 8.5,
  "passes_gate": true,
  "strengths": ["Clear pain point", "Strong action verb"],
  "improvements": ["Make headline more punchy"],
  "improved_headline": "Better version if needed, or null"
}}
"""
        return ollama.generate_json(
            prompt,
            system="You are a strict, world-class Creative Director.",
            task_name="creative_director_audit",
            target=str(concept.get("angle_type") or concept.get("headline") or "")
        )

    @staticmethod
    def batch_audit_search_terms(queries: List[str], landing_page_summary: str) -> List[Dict[str, Any]]:
        """Audits paid search terms at scale to prevent wasted spend before bidding."""
        results = []
        for q in queries:
            from llm.prompt_templates import build_search_intent_audit_prompt
            prompt = build_search_intent_audit_prompt(q, landing_page_summary)
            try:
                res = ollama.generate_json(prompt, task_name="search_intent_audit", target=q)
                results.append(res)
            except Exception as e:
                results.append({"query": q, "is_buyer_ready": False, "reasoning": f"Audit failed: {e}"})
        return results

evaluator = CreativeDirectorEvaluator()

