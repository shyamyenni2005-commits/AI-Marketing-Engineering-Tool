"""Catalog of LLM-powered AI Agents mapped across every section of the app."""
from typing import Dict, Any, List

AGENT_CATALOG: List[Dict[str, Any]] = [
    {
        "agent_id": "growth_director",
        "name": "Chief Growth Director",
        "role": "Growth Strategist",
        "section_key": "overview",
        "section_label": "1. Overview & Status",
        "description": "Synthesizes live warehouse KPIs, creative inventory, LTV metrics, and token usage into an actionable weekly growth plan.",
        "automatable_tasks": [
            "Audit creative approval rates & pipeline health across all tables",
            "Recommend next highest-leverage experiments by channel",
            "Flag token cost/latency hotspots from llm_usage_logs"
        ],
        "default_goal": "Produce weekly growth priorities from current DuckDB metrics"
    },
    {
        "agent_id": "static_ad_agent",
        "name": "Static Ad Creative Agent",
        "role": "Direct-Response Designer & Copywriter",
        "section_key": "static_ads",
        "section_label": "2. Static Ads",
        "description": "End-to-end automates brand extraction, Reddit pain-point mining, 5-angle copy generation, Ogilvy scoring, and 1080x1080 Pillow rendering.",
        "automatable_tasks": [
            "Scrape brand colors, headings, and value proposition from URL",
            "Mine Reddit/DuckDuckGo customer complaints (VoC)",
            "Generate & grade 5 angles and render ready-to-review JPEGs"
        ],
        "default_goal": "https://cursor.com"
    },
    {
        "agent_id": "ugc_producer_agent",
        "name": "UGC Video Producer Agent",
        "role": "Video Producer & Scriptwriter",
        "section_key": "ugc_video",
        "section_label": "3. UGC Video Studio",
        "description": "Automates 30-second TikTok/Reels scriptwriting, speech sanitization, Edge-TTS MP3 synthesis, word alignment checks, and 9:16 FFmpeg rendering.",
        "automatable_tasks": [
            "Write Hook-Problem-Solution-CTA creator script without stage cues",
            "Generate neural voiceover MP3 + word boundary timestamps",
            "Verify phonetic alignment and compose 1080x1920 vertical video"
        ],
        "default_goal": "https://cursor.com"
    },
    {
        "agent_id": "search_intent_agent",
        "name": "Search Intent Auditor Agent",
        "role": "Google Ads PPC Specialist",
        "section_key": "intent_audit",
        "section_label": "4. Search Intent Audit",
        "description": "Evaluates paid search keywords against landing page intent to separate high-intent buyer terms from wasted informational spend.",
        "automatable_tasks": [
            "Score each keyword for commercial buyer readiness",
            "Automatically prune low-intent terms into negative keyword lists",
            "Quantify potential wasted budget avoided (%)"
        ],
        "default_goal": "cursor ai pricing, how to code python, best ai code editor"
    },
    {
        "agent_id": "swipe_copy_agent",
        "name": "Copy Strategist & Swipe Agent",
        "role": "Conversion Copywriter",
        "section_key": "swipe_vault",
        "section_label": "5. Swipe Vault",
        "description": "Applies proven direct-response formulas (PAS, BAB, Contrarian, Specific Proof) to generate and save fresh winning hooks into the Swipe Vault.",
        "automatable_tasks": [
            "Draft high-converting hooks tailored to any niche or product",
            "Match hooks to PAS/BAB/Contrarian copy frameworks",
            "Persist approved swipe templates directly into DuckDB swipe_vault"
        ],
        "default_goal": "Developer Tools SaaS"
    },
    {
        "agent_id": "ltv_analyst_agent",
        "name": "LTV & ROAS Analyst Agent",
        "role": "Performance Data Analyst",
        "section_key": "ltv_report",
        "section_label": "6. LTV & ROAS Report",
        "description": "Reads closed-loop DuckDB performance metrics and recommends which creative angles to scale, iterate, or pause based on LTV and ROAS.",
        "automatable_tasks": [
            "Rank creative angles by ROAS and average customer LTV",
            "Identify top-performing hooks for budget scaling",
            "Summarize actionable optimization steps in plain English"
        ],
        "default_goal": "Analyze current closed-loop LTV and ROAS performance"
    },
    {
        "agent_id": "media_buyer_agent",
        "name": "Paid Media Buyer Agent",
        "role": "Meta Media Buyer (Write-Only)",
        "section_key": "meta_deploy",
        "section_label": "7. Meta Deploy & Ad Library",
        "description": "Selects the highest-scoring approved creative and prepares a safe write-only PAUSED Meta campaign plus competitor Ad Library benchmark notes.",
        "automatable_tasks": [
            "Select top-scoring approved creative from DuckDB",
            "Create safe PAUSED campaign record (offline simulation if no token)",
            "Synthesize competitor ad hooks from Meta Ad Library"
        ],
        "default_goal": "Auto_Paused_Launch"
    },
    {
        "agent_id": "help_curator_agent",
        "name": "Knowledge & Help Curator Agent",
        "role": "Documentation & Enablement Admin",
        "section_key": "admin_help",
        "section_label": "8. ? Help Studio",
        "description": "Generates clear, concise ? help tips and SOP guidance for any app section; automatically saves to section_help when run by an Admin.",
        "automatable_tasks": [
            "Draft concise onboarding tips for any section's ? popover",
            "Capture team SOPs and troubleshooting checklists",
            "Persist directly to section_help (Admin auth required for auto-save)"
        ],
        "default_goal": "intent_audit"
    },
    {
        "agent_id": "reels_maker_agent",
        "name": "Reels & Short Video Agent",
        "role": "Short-Form Video Editor",
        "section_key": "reels_maker",
        "section_label": "11. Reels Maker",
        "description": "Automatically selects top brand images, writes a punchy Reel hook via LLM, and renders a 9:16 Ken Burns slideshow with background music.",
        "automatable_tasks": [
            "Pick top available ad images from output/images/",
            "Generate short high-retention Reel headline via Ollama",
            "Mix upbeat background music and render 9:16 MP4 Reel"
        ],
        "default_goal": "upbeat_lofi"
    }
]

AGENT_MAP: Dict[str, Dict[str, Any]] = {a["agent_id"]: a for a in AGENT_CATALOG}
