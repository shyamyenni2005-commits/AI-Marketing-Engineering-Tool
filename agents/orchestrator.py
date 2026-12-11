"""Autonomous AI Agent Orchestrator using Ollama LLM with full DuckDB & token logging."""
import json
import time
from typing import Dict, Any, List, Optional

from agents.catalog import AGENT_MAP, AGENT_CATALOG
from llm.ollama_client import ollama
from warehouse.repository import repo
from warehouse.usage_repository import usage_repo
from warehouse.help_repository import help_repo
from warehouse.agent_repository import agent_repo
from swipe_vault.swipe_manager import swipe_vault
from workflows.static_ads_flow import static_ads_workflow
from workflows.ugc_video_flow import ugc_workflow
from workflows.intent_audit_flow import intent_audit_workflow
from ad_platforms.meta_client import meta_client
from research.meta_ad_library import meta_ad_library
from creative.reels_maker import list_reel_assets, create_reel_from_images


def _ask_agent_llm(agent_id: str, target: str, prompt: str, system: str) -> str:
    """Runs an LLM reasoning step with usage telemetry tagged to the agent."""
    return ollama.generate(prompt, system=system, task_name=f"agent_{agent_id}", target=target)


def run_agent(
    agent_id: str,
    url: str = "https://cursor.com",
    goal: str = "",
    terms: Optional[List[str]] = None,
    is_admin: bool = False
) -> Dict[str, Any]:
    """Executes a single specialized AI agent and logs the run in ai_agent_runs."""
    agent = AGENT_MAP.get(agent_id)
    if not agent:
        raise ValueError(f"Unknown agent_id: {agent_id}")

    t0 = time.perf_counter()
    input_label = goal or url or agent["default_goal"]
    try:
        if agent_id == "growth_director":
            counts = repo.get_summary_counts()
            ltv = repo.get_ltv_report()
            usage = usage_repo.get_usage_summary()["totals"]
            prompt = (
                f"Warehouse counts: {json.dumps(counts)}\nLTV rows: {json.dumps(ltv)}\n"
                f"LLM usage: {json.dumps(usage)}\nGoal: {input_label}\n"
                "Give a concise 4-bullet weekly marketing engineering execution plan."
            )
            summary = _ask_agent_llm(agent_id, input_label, prompt, "You are a Chief Growth Director AI agent.")
            result_data: Dict[str, Any] = {"summary": summary, "counts": counts}

        elif agent_id == "static_ad_agent":
            target_url = url if url.startswith("http") else "https://cursor.com"
            res = static_ads_workflow.run(target_url, auto_render_images=True)
            summary = f"Generated {len(res['creatives'])} static ads for {res['brand_name']}."
            result_data = {"summary": summary, "brand_name": res["brand_name"], "creative_count": len(res["creatives"])}

        elif agent_id == "ugc_producer_agent":
            target_url = url if url.startswith("http") else "https://cursor.com"
            res = ugc_workflow.run(target_url)
            summary = f"Generated UGC video for {res['brand_name']}: {res['video_path']}"
            result_data = {"summary": summary, "video_path": res["video_path"]}

        elif agent_id == "search_intent_agent":
            kw_list = terms or [t.strip() for t in (goal or agent["default_goal"]).split(",") if t.strip()]
            res = intent_audit_workflow.audit_search_terms(url, kw_list)
            summary = f"Evaluated {res['total_evaluated']} terms: {len(res['approved_bids'])} approved, {len(res['pruned_negative_keywords'])} pruned ({res['saved_budget_potential_pct']}% waste avoided)."
            result_data = {"summary": summary, "audit": res}

        elif agent_id == "swipe_copy_agent":
            niche = goal or agent["default_goal"]
            prompt = (
                f"Create 1 high-converting direct-response swipe hook for niche '{niche}' using PAS formula. "
                'Return JSON: {"brand":"<brand>","niche":"<niche>","hook":"<short hook>","full_copy":"<supporting copy>","format":"static"}'
            )
            data = ollama.generate_json(prompt, task_name=f"agent_{agent_id}", target=niche)
            sid = swipe_vault.add_swipe(
                data.get("brand", niche), data.get("niche", niche),
                data.get("hook", ""), data.get("full_copy", ""), data.get("format", "static"), "Created by Swipe Copy Agent"
            )
            summary = f"Saved swipe {sid}: \"{data.get('hook', '')}\""
            result_data = {"summary": summary, "swipe_id": sid, "swipe": data}

        elif agent_id == "ltv_analyst_agent":
            ltv = repo.get_ltv_report()
            prompt = (
                f"Analyze this closed-loop LTV & ROAS data:\n{json.dumps(ltv)}\n"
                "Recommend which creative angles to scale, iterate, or pause in 3 concise bullets."
            )
            summary = _ask_agent_llm(agent_id, "ltv_report", prompt, "You are a senior marketing LTV & ROAS analyst.")
            result_data = {"summary": summary, "ltv_rows": ltv}

        elif agent_id == "media_buyer_agent":
            top = repo.get_recent_creatives(limit=1)
            if not top:
                raise RuntimeError("No creatives available to deploy.")
            cr = top[0]
            dep = meta_client.deploy_creative(cr["creative_id"], goal or f"{cr['brand_name']}_Agent_PAUSED", cr["headline"], cr.get("file_path", ""))
            ads = meta_ad_library.fetch_active_ads(cr["brand_name"])
            summary = f"Deployed {cr['creative_id']} ({dep['status']}) to {dep['campaign_id']} and benchmarked {len(ads)} Ad Library ads."
            result_data = {"summary": summary, "deployment": dep, "ad_library_count": len(ads)}

        elif agent_id == "help_curator_agent":
            sec = goal if goal in ("overview", "static_ads", "ugc_video", "intent_audit", "swipe_vault", "ltv_report", "meta_deploy", "admin_help", "llm_usage", "ai_agents") else "intent_audit"
            prompt = f"Write one crisp 1-sentence operator tip for the '{sec}' section's ? help popover."
            tip = _ask_agent_llm(agent_id, sec, prompt, "You are a concise product documentation curator.")
            saved = False
            if is_admin:
                help_repo.add_help_text(sec, tip, updated_by="help_curator_agent")
                saved = True
            summary = f"{'Saved to' if saved else 'Drafted for'} '{sec}' ?: {tip}"
            result_data = {"summary": summary, "section_key": sec, "tip": tip, "saved": saved}
        elif agent_id == "reels_maker_agent":
            assets = list_reel_assets()
            imgs = assets["images"][:3]
            if not imgs:
                raise RuntimeError("No images available in output/images/ to create a Reel.")
            hook = _ask_agent_llm(agent_id, url, f"Write a 4-word punchy Reels title for {url}. Return text only.", "You write viral 4-word Reel hooks.")
            sound = goal if goal in assets["bgm_presets"] else "upbeat_lofi"
            reel = create_reel_from_images(imgs, sound_choice=sound, title_overlay=hook.strip('" ')[:40])
            summary = f"Created {reel['duration_s']}s Reel ({reel['slide_count']} slides, sound={sound}): {reel['video_path']}"
            result_data = {"summary": summary, "reel": reel}
        else:
            raise ValueError(f"Unhandled agent_id: {agent_id}")

        dur_ms = (time.perf_counter() - t0) * 1000
        run_id = agent_repo.log_run(agent_id, agent["name"], agent["role"], agent["section_key"], input_label, "completed", summary, dur_ms)
        return {"run_id": run_id, "agent": agent, "status": "completed", "duration_ms": round(dur_ms, 1), **result_data}
    except Exception as exc:
        dur_ms = (time.perf_counter() - t0) * 1000
        agent_repo.log_run(agent_id, agent["name"], agent["role"], agent["section_key"], input_label, "error", str(exc), dur_ms)
        raise


def run_safe_suite(url: str = "https://cursor.com", is_admin: bool = False) -> Dict[str, Any]:
    """Runs a fast, reliable multi-agent suite across strategy, copy, LTV, and help curation."""
    sequence = ["growth_director", "swipe_copy_agent", "ltv_analyst_agent", "help_curator_agent"]
    results = []
    for aid in sequence:
        results.append(run_agent(aid, url=url, is_admin=is_admin))
    return {"suite_count": len(results), "results": results}


def list_agents() -> List[Dict[str, Any]]:
    return AGENT_CATALOG
