"""Marketing Tool CLI Interface."""
import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import argparse
import json
from workflows.static_ads_flow import static_ads_workflow
from workflows.ugc_video_flow import ugc_workflow
from workflows.intent_audit_flow import intent_audit_workflow
from warehouse.repository import repo
from warehouse.help_repository import help_repo
from warehouse.usage_repository import usage_repo
from swipe_vault.swipe_manager import swipe_vault
from config.settings import settings

def main():
    parser = argparse.ArgumentParser(description="Autonomous Marketing Engineering CLI Tool")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: static-ads
    static_parser = subparsers.add_parser("static-ads", help="Generate 5 on-brand static ads from a URL")
    static_parser.add_argument("url", help="Landing page URL (e.g. https://cursor.com)")
    static_parser.add_argument("--no-images", action="store_true", help="Skip image rendering, generate copy only")

    # Command: ugc-ads
    ugc_parser = subparsers.add_parser("ugc-ads", help="Generate a UGC avatar video ad from a URL")
    ugc_parser.add_argument("url", help="Landing page URL")
    ugc_parser.add_argument("--voice", help="Edge-TTS voice name", default=None)

    # Command: intent-audit
    audit_parser = subparsers.add_parser("intent-audit", help="Audit search terms before bidding")
    audit_parser.add_argument("url", help="Landing page URL")
    audit_parser.add_argument("terms", nargs="+", help="List of search terms to audit")

    # Command: ltv-report
    subparsers.add_parser("ltv-report", help="Display full-funnel LTV & ROAS analytical report")

    # Command: swipe-search
    swipe_parser = subparsers.add_parser("swipe-search", help="Search the swipe vault for winning copy hooks")
    swipe_parser.add_argument("query", help="Keyword or niche to search")

    # Command: help-section (?)
    help_parser = subparsers.add_parser("help-section", aliases=["?"], help="View or (as admin) add ? help text for sections")
    help_parser.add_argument("section", nargs="?", default=None, help="Optional section key (e.g. static_ads, ugc_video)")
    help_parser.add_argument("--add", dest="add_text", default=None, help="Admin: append new help text to the section")
    help_parser.add_argument("--passcode", default="", help="Admin passcode required with --add")

    # Command: web
    web_parser = subparsers.add_parser("web", help="Launch the local Web Dashboard UI with ? help popovers")
    web_parser.add_argument("--host", default=settings.WEB_HOST, help="Bind host")
    web_parser.add_argument("--port", type=int, default=settings.WEB_PORT, help="Bind port")

    # Command: llm-usage
    subparsers.add_parser("llm-usage", help="Display LLM usage history and token consumption by task")

    # Command: agents
    agents_parser = subparsers.add_parser("agents", help="List or run autonomous AI agents across app sections")
    agents_parser.add_argument("action", choices=["list", "run"], help="list or run")
    agents_parser.add_argument("agent_id", nargs="?", default=None, help="Agent ID when action is 'run'")
    agents_parser.add_argument("--url", default="https://cursor.com", help="Target brand URL")
    agents_parser.add_argument("--goal", default="", help="Optional goal, niche, keywords, or section key")
    agents_parser.add_argument("--passcode", default="", help="Optional Admin passcode (for help_curator_agent auto-save)")

    # Command: create-reel
    reel_parser = subparsers.add_parser("create-reel", help="Create a 9:16 or 1:1 Reel video from images + background sound")
    reel_parser.add_argument("images", nargs="+", help="Image filenames in output/images/ or paths")
    reel_parser.add_argument("--sound", default="upbeat_lofi", help="upbeat_lofi, tech_pulse, warm_pad, or audio filename/path")
    reel_parser.add_argument("--title", default="", help="Optional headline banner on slide 1")
    reel_parser.add_argument("--aspect", default="9:16", choices=["9:16", "1:1"], help="Aspect ratio")

    args = parser.parse_args()

    if args.command == "static-ads":
        res = static_ads_workflow.run(args.url, auto_render_images=not args.no_images)
        print("\n=== GENERATED STATIC ADS ===")
        for c in res["creatives"]:
            print(f"[{c.get('angle_type')}] Score: {c.get('quality_score')}/10")
            print(f"Headline: {c.get('headline')}")
            print(f"Subhead:  {c.get('subheadline')}")
            if c.get("image_file"):
                print(f"Image:    {c.get('image_file')}")
            print("-" * 50)

    elif args.command == "ugc-ads":
        res = ugc_workflow.run(args.url, voice=args.voice)
        print("\n=== GENERATED UGC VIDEO AD ===")
        print(f"Brand: {res['brand_name']}")
        print(f"Script: {res['spoken_script']}")
        print(f"Video File: {res['video_path']}")
        print(f"Audio File: {res['audio_path']}")

    elif args.command == "intent-audit":
        res = intent_audit_workflow.audit_search_terms(args.url, args.terms)
        print("\n=== SEARCH INTENT AUDIT REPORT ===")
        print(f"Total Evaluated: {res['total_evaluated']}")
        print(f"Potential Waste Avoided: {res['saved_budget_potential_pct']}%")
        print("\nApproved Bids (High Buyer Intent):")
        for b in res["approved_bids"]:
            print(f"  + {b['query']}: {b.get('reasoning')}")
        print("\nPruned Negative Keywords (Low Intent):")
        for p in res["pruned_negative_keywords"]:
            print(f"  - {p['query']}: {p.get('reasoning')}")

    elif args.command == "ltv-report":
        data = repo.get_ltv_report()
        print("\n=== CLOSED-LOOP LTV REPORT ===")
        if not data:
            print("No live ad performance data synced yet. Ingest ad data via Airbyte or ad_deployments.")
        else:
            print(json.dumps(data, indent=2))

    elif args.command == "swipe-search":
        swipes = swipe_vault.search_swipes(args.query)
        print(f"\n=== SWIPE VAULT RESULTS FOR '{args.query}' ===")
        for s in swipes:
            print(f"[{s['brand']} - {s['niche']}] Hook: {s['hook']}")
            print(f"Copy: {s['full_copy']}\n")

    elif args.command in ("help-section", "?"):
        if args.add_text:
            if not args.section:
                print("Error: specify a section key when using --add.")
                sys.exit(1)
            if args.passcode != settings.ADMIN_PASSCODE:
                print("Error: invalid admin passcode.")
                sys.exit(1)
            entry = help_repo.add_help_text(args.section, args.add_text, updated_by="admin_cli")
            print(f"Added help entry {entry['help_id']} to section '{args.section}'.")
        elif args.section:
            items = help_repo.get_section_help(args.section)
            print(f"\n=== ? HELP FOR '{args.section}' ===")
            for item in items:
                print(f"- [{item['updated_by']}] {item['help_text']}")
        else:
            grouped = help_repo.get_all_help()
            print("\n=== ALL SECTION ? HELP TEXTS ===")
            for sec, items in grouped.items():
                print(f"\n[{sec}]")
                for item in items:
                    print(f"  - ({item['updated_by']}) {item['help_text']}")

    elif args.command == "web":
        from web.server import run_server
        run_server(host=args.host, port=args.port)

    elif args.command == "llm-usage":
        print("\n=== LLM USAGE & TOKEN TELEMETRY ===")
        print(json.dumps(usage_repo.get_usage_summary(), indent=2, default=str))

    elif args.command == "agents":
        from agents.orchestrator import list_agents, run_agent
        if args.action == "list":
            print("\n=== AI AGENTS CATALOG ===")
            for a in list_agents():
                print(f"- {a['agent_id']} | {a['name']} ({a['role']}) -> {a['section_label']}")
                print(f"  {a['description']}")
        else:
            if not args.agent_id:
                print("Error: specify agent_id with 'agents run <agent_id>'.")
                sys.exit(1)
            res = run_agent(args.agent_id, url=args.url, goal=args.goal, is_admin=(args.passcode == settings.ADMIN_PASSCODE))
            print(f"\n=== AGENT RUN: {res['agent']['name']} ({res['duration_ms']} ms) ===")
            print(res["summary"])

    elif args.command == "create-reel":
        from creative.reels_maker import create_reel_from_images
        res = create_reel_from_images(args.images, sound_choice=args.sound, title_overlay=args.title, aspect_ratio=args.aspect)
        print(f"\n=== CREATED REEL VIDEO ({res['duration_s']}s, {res['slide_count']} slides) ===")
        print(f"Video File: {res['video_path']}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
