"""Autonomous Static Ads Pipeline Orchestrator."""
from typing import Dict, Any, List
from research.brand_scraper import brand_scraper
from research.reddit_scraper import voc_scraper
from llm.ollama_client import ollama
from llm.prompt_templates import build_static_angles_prompt
from llm.evaluator import evaluator
from creative.static_generator import static_generator
from warehouse.repository import repo

class StaticAdsWorkflow:
    @staticmethod
    def run(brand_url: str, auto_render_images: bool = True) -> Dict[str, Any]:
        """Executes full autonomous static ad creation pipeline from a website URL."""
        print(f"\n[1/5] Extracting brand style guide from {brand_url}...")
        brand_data = brand_scraper.extract_brand_profile(brand_url)
        brand_name = brand_data.get("brand_name") or "Brand"

        print(f"[2/5] Mining customer pain points and objections from Reddit...")
        reddit_posts = voc_scraper.scrape_reddit_pain_points(brand_name)
        pain_summary = "\n".join([f"- {p['title']}: {p['selftext'][:120]}" for p in reddit_posts])

        print(f"[3/5] Generating 5 direct-response ad angles using Ollama...")
        prompt = build_static_angles_prompt(
            brand_name=brand_name,
            site_summary=brand_data["summary"],
            pain_points=pain_summary
        )
        angles_json = ollama.generate_json(prompt, task_name="static_ads_angles", target=brand_name)
        concepts = angles_json.get("concepts", [])

        print(f"[4/5] Auditing concepts with Creative Director Evaluator...")
        evaluated_concepts: List[Dict[str, Any]] = []
        for c in concepts:
            eval_res = evaluator.audit_ad_concept(c)
            c["quality_score"] = eval_res.get("quality_score", 8.0)
            c["eval_feedback"] = eval_res.get("improvements", [])
            if eval_res.get("improved_headline"):
                c["headline"] = eval_res["improved_headline"]
            evaluated_concepts.append(c)

        print(f"[5/5] Rendering on-brand static ad graphics...")
        created_creatives = []
        for i, concept in enumerate(evaluated_concepts, 1):
            img_path = ""
            if auto_render_images:
                try:
                    img_path = static_generator.generate_ad_image(
                        concept=concept,
                        brand_colors=brand_data["brand_colors"],
                        output_filename=f"ad_{brand_name.lower().replace(' ', '_')}_{i}.jpg"
                    )
                except Exception as e:
                    print(f"Image render failed for concept {i}: {e}")

            # Save into warehouse
            cr_id = repo.save_creative(
                brand_name=brand_name,
                brand_url=brand_url,
                creative_type="static_image",
                headline=concept.get("headline", ""),
                body_copy=concept.get("subheadline", ""),
                angle_type=concept.get("angle_type", "Pain Agitation"),
                file_path=img_path,
                prompt_used=concept.get("visual_description", ""),
                quality_score=concept.get("quality_score", 8.0),
                status="approved" if concept.get("quality_score", 0) >= 8.0 else "draft"
            )
            concept["creative_id"] = cr_id
            concept["image_file"] = img_path
            created_creatives.append(concept)

        return {
            "brand_name": brand_name,
            "brand_colors": brand_data["brand_colors"],
            "creatives": created_creatives
        }

static_ads_workflow = StaticAdsWorkflow()

