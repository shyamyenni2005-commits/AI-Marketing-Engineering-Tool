"""Autonomous UGC Video Pipeline Orchestrator supporting any video type, suitable audio matching, and existing audio reuse."""
from pathlib import Path
from typing import Dict, Any, Optional
from config.settings import settings
from research.brand_scraper import brand_scraper
from llm.ollama_client import ollama
from llm.prompt_templates import build_ugc_script_prompt
from creative.audio_generator import audio_generator, sanitize_speech_text
from creative.transcriber import transcriber
from creative.avatar_generator import avatar_generator
from warehouse.repository import repo

VIDEO_STYLES: Dict[str, Dict[str, Any]] = {
    "testimonial": {
        "label": "Creator Testimonial",
        "voice": "en-US-AvaMultilingualNeural",
        "bgm": "warm_pad",
        "s1_badge": "REAL REVIEW",
        "s2_badge": "WHY IT WORKS",
        "s3_badge": "TRY IT YOURSELF",
        "accent_rgb": (16, 185, 129),
        "s2_top": (6, 40, 35),
        "s2_bot": (15, 118, 110),
    },
    "product_demo": {
        "label": "Product Demo / Explainer",
        "voice": "en-US-AndrewMultilingualNeural",
        "bgm": "tech_pulse",
        "s1_badge": "PRODUCT DEMO",
        "s2_badge": "HOW IT WORKS",
        "s3_badge": "START FREE",
        "accent_rgb": (37, 99, 235),
        "s2_top": (10, 25, 47),
        "s2_bot": (17, 94, 89),
    },
    "founder_story": {
        "label": "Founder Story",
        "voice": "en-US-BrianMultilingualNeural",
        "bgm": "warm_pad",
        "s1_badge": "FOUNDER STORY",
        "s2_badge": "THE MISSION",
        "s3_badge": "JOIN US",
        "accent_rgb": (139, 92, 246),
        "s2_top": (24, 16, 54),
        "s2_bot": (67, 56, 202),
    },
    "before_after": {
        "label": "Before vs After",
        "voice": "en-US-EmmaMultilingualNeural",
        "bgm": "upbeat_lofi",
        "s1_badge": "BEFORE VS AFTER",
        "s2_badge": "THE UPGRADE",
        "s3_badge": "SWITCH TODAY",
        "accent_rgb": (14, 165, 233),
        "s2_top": (12, 34, 58),
        "s2_bot": (3, 105, 161),
    },
    "flash_offer": {
        "label": "Offer / Promo",
        "voice": "en-GB-RyanNeural",
        "bgm": "tech_pulse",
        "s1_badge": "LIMITED OFFER",
        "s2_badge": "WHAT YOU GET",
        "s3_badge": "CLAIM OFFER",
        "accent_rgb": (245, 158, 11),
        "s2_top": (45, 22, 12),
        "s2_bot": (146, 64, 14),
    },
}


def _resolve_style(video_type: str, user_prompt: str) -> tuple[str, Dict[str, Any]]:
    vt = (video_type or "auto").strip().lower()
    if vt in VIDEO_STYLES:
        return vt, VIDEO_STYLES[vt]
    txt = (user_prompt or "").lower()
    if any(k in txt for k in ("review", "testimonial", "customer", "love", "switched")):
        return "testimonial", VIDEO_STYLES["testimonial"]
    if any(k in txt for k in ("founder", "story", "why we built", "journey", "calm")):
        return "founder_story", VIDEO_STYLES["founder_story"]
    if any(k in txt for k in ("before", "after", "vs", "replace", "old way")):
        return "before_after", VIDEO_STYLES["before_after"]
    if any(k in txt for k in ("sale", "offer", "discount", "promo", "deal", "free trial")):
        return "flash_offer", VIDEO_STYLES["flash_offer"]
    return "product_demo", VIDEO_STYLES["product_demo"]


class UGCVideoWorkflow:
    @staticmethod
    def run(
        brand_url: str = "",
        chosen_angle: Optional[Dict[str, Any]] = None,
        voice: Optional[str] = None,
        custom_script: str = "",
        headline: str = "",
        video_type: str = "auto",
        bgm_style: str = "auto",
        existing_audio: str = ""
    ) -> Dict[str, Any]:
        """Executes UGC video pipeline for any requested video type, matching suitable voice/BGM or reusing existing audio."""
        clean_url = (brand_url or "").strip()
        custom_clean = (custom_script or "").strip()
        hl_clean = (headline or "").strip()

        # If user asked for a specific topic/video while leaving default cursor.com URL, honor the user's topic!
        topic_override = bool(custom_clean) and (not clean_url or ("cursor.com" in clean_url.lower() and "cursor" not in custom_clean.lower()))
        if clean_url and not topic_override:
            print(f"\n[1/5] Extracting brand context from {clean_url}...")
            brand_data = brand_scraper.extract_brand_profile(clean_url)
            brand_name = brand_data.get("brand_name") or "Brand"
        else:
            subject = hl_clean or " ".join(custom_clean.split()[:5]) or "Featured Product"
            brand_data = {"brand_name": subject, "meta_description": custom_clean[:160] or subject}
            brand_name = subject

        resolved_type, style_cfg = _resolve_style(video_type, f"{hl_clean} {custom_clean}")
        selected_voice = voice if (voice and voice != "auto") else style_cfg["voice"]
        selected_bgm = bgm_style if (bgm_style and bgm_style != "auto") else style_cfg["bgm"]

        angle = chosen_angle or {
            "angle_type": style_cfg["label"],
            "headline": hl_clean or f"{brand_name}",
            "subheadline": brand_data.get("meta_description", "Get more done with less effort.")
        }

        if custom_clean and len(custom_clean.split()) >= 14 and not any(k in custom_clean.lower() for k in ("create a", "make a", "video about", "promo for", "generate")):
            print("[2/5] Using provided spoken script directly...")
            topic_kw = hl_clean or " ".join(custom_clean.split()[:4])
            script_data = {
                "creator_demographic": "Friendly creator talking to camera",
                "full_spoken_script": custom_clean,
                "headline": angle["headline"],
                "scene2_title": style_cfg["label"],
                "scene2_subtitle": brand_data.get("meta_description", "")[:140],
                "scene_queries": [f"{topic_kw} aesthetic", f"{topic_kw} closeup", f"{topic_kw} lifestyle"],
            }
        else:
            print(f"[2/5] Writing '{style_cfg['label']}' script & scene image plan using Ollama for {brand_name}...")
            if custom_clean:
                angle["subheadline"] = f"Video Request: {custom_clean}. Brand info: {angle['subheadline']}"
            script_prompt = (
                build_ugc_script_prompt(brand_name, angle)
                + f'\nRequested Video Type: "{style_cfg["label"]}". User Request: "{custom_clean or brand_name}".\n'
                + 'Also include in the JSON: "headline" (4-6 punchy words), "scene2_title" (3-5 words), "scene2_subtitle" (short 1-line), and "scene_queries" (array of 3 specific photo search queries matching this exact topic for scenes 1, 2, 3).'
            )
            try:
                script_data = ollama.generate_json(script_prompt, task_name="ugc_script_generation", target=f"{brand_name}:{resolved_type}")
            except Exception as e:
                print(f"[UGC] Ollama fallback ({e}); using topic template script.")
                topic_kw = custom_clean or brand_name
                script_data = {
                    "creator_demographic": "Creator in home studio",
                    "headline": hl_clean or topic_kw[:42],
                    "full_spoken_script": f"{custom_clean or 'Still doing this the hard way?'} {brand_name} makes it effortless. Try it free today.",
                    "scene_queries": [f"{topic_kw}", f"{topic_kw} product", f"{topic_kw} happy customer"],
                }

        if not script_data.get("scene_queries"):
            q_base = custom_clean or hl_clean or brand_name
            script_data["scene_queries"] = [f"{q_base} photo", f"{q_base} closeup", f"{q_base} lifestyle"]

        raw_spoken_text = script_data.get("full_spoken_script", "")
        clean_spoken_text = sanitize_speech_text(raw_spoken_text)

        # Reuse existing audio file if user selected one, else synthesize suitable voice
        ex_aud = (existing_audio or "").strip()
        if ex_aud and ex_aud != "auto":
            cand = Path(ex_aud) if Path(ex_aud).exists() else (settings.OUTPUT_DIR / "audio" / ex_aud)
            if not cand.exists():
                raise FileNotFoundError(f"Selected existing audio not found: {ex_aud}")
            print(f"[3/5] Reusing existing audio file: {cand.name}...")
            audio_info = {
                "file_path": str(cand),
                "voice": f"existing:{cand.name}",
                "cleaned_text": clean_spoken_text,
                "word_timestamps": []
            }
        else:
            print(f"[3/5] Generating suitable voiceover ({selected_voice}) via Edge-TTS...")
            audio_info = audio_generator.generate_speech(clean_spoken_text, voice=selected_voice)

        print("[4/5] Running word alignment check...")
        alignment = transcriber.verify_alignment(clean_spoken_text.split(), audio_info["word_timestamps"])

        print(f"[5/5] Rendering '{style_cfg['label']}' video with {selected_bgm} audio...")
        script_data["headline"] = headline.strip() or script_data.get("headline") or angle["headline"]
        scene_plan = {
            **style_cfg,
            "s2_title": script_data.get("scene2_title") or style_cfg["label"],
            "s2_subtitle": script_data.get("scene2_subtitle") or brand_data.get("meta_description", "Automate and scale faster.")[:140],
        }
        video_result = avatar_generator.generate_avatar_video(
            script=script_data,
            audio_info=audio_info,
            bgm_style=selected_bgm,
            scene_plan=scene_plan
        )

        cr_id = repo.save_creative(
            brand_name=brand_name,
            brand_url=clean_url,
            creative_type="ugc_video",
            headline=script_data["headline"],
            body_copy=clean_spoken_text,
            angle_type=style_cfg["label"],
            file_path=video_result["video_path"],
            prompt_used=f"type={resolved_type} | voice={audio_info['voice']} | bgm={selected_bgm}",
            quality_score=9.0,
            status="approved"
        )

        return {
            "creative_id": cr_id,
            "brand_name": brand_name,
            "video_type": resolved_type,
            "voice_used": audio_info["voice"],
            "bgm_used": selected_bgm,
            "spoken_script": clean_spoken_text,
            "video_path": video_result["video_path"],
            "audio_path": audio_info["file_path"],
            "alignment": alignment
        }

ugc_workflow = UGCVideoWorkflow()
