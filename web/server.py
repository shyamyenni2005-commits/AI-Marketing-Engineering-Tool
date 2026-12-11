"""Local Web Dashboard HTTP server and JSON API for all marketing workflows and ? help CRUD."""
import json
import mimetypes
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from config.settings import settings
from config.constants import NATURAL_VOICES
from warehouse.repository import repo
from warehouse.help_repository import help_repo
from warehouse.usage_repository import usage_repo
from warehouse.agent_repository import agent_repo
from agents.orchestrator import list_agents, run_agent, run_safe_suite
from swipe_vault.swipe_manager import swipe_vault
from swipe_vault.frameworks import COPY_FORMULAS
from workflows.static_ads_flow import static_ads_workflow
from workflows.ugc_video_flow import ugc_workflow
from workflows.intent_audit_flow import intent_audit_workflow
from ad_platforms.meta_client import meta_client
from research.meta_ad_library import meta_ad_library
from creative.reels_maker import list_reel_assets, create_reel_from_images

WEB_DIR = Path(__file__).resolve().parent
ADMIN_TOKENS: set[str] = set()
DB_LOCK = threading.Lock()

PREFILL_INTENT_AUDIT = {
    "landing_page": "https://cursor.com",
    "total_evaluated": 3,
    "saved_budget_potential_pct": 66.7,
    "approved_bids": [
        {"query": "best ai code editor", "is_buyer_ready": True, "confidence_score": 0.92,
         "reasoning": "High commercial evaluation intent matching AI code editor landing page."}
    ],
    "pruned_negative_keywords": [
        {"query": "cursor ai pricing", "is_buyer_ready": False, "confidence_score": 0.45,
         "reasoning": "Exploratory comparison query pruned in sample audit."},
        {"query": "how to code python", "is_buyer_ready": False, "confidence_score": 0.12,
         "reasoning": "Informational tutorial query with low purchase intent."}
    ]
}


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return

    def _send_json(self, payload: dict | list, status: int = 200) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, BrokenPipeError):
            pass

    def _send_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self._send_json({"error": "File not found"}, 404)
            return
        mime, _ = mimetypes.guess_type(str(file_path))
        if file_path.suffix.lower() == ".mp4":
            mime = "video/mp4"
        data = file_path.read_bytes()
        total = len(data)
        range_hdr = self.headers.get("Range")
        try:
            if range_hdr and range_hdr.startswith("bytes="):
                start_s, end_s = range_hdr[6:].split("-", 1)
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else total - 1
                end = min(end, total - 1)
                chunk = data[start:end + 1]
                self.send_response(206)
                self.send_header("Content-Type", mime or "application/octet-stream")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                self.send_header("Content-Length", str(len(chunk)))
                self.end_headers()
                self.wfile.write(chunk)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(total))
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionAbortedError, BrokenPipeError):
            pass

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def _is_admin(self, body: dict | None = None) -> bool:
        token = self.headers.get("X-Admin-Token", "")
        if token and token in ADMIN_TOKENS:
            return True
        if body and body.get("passcode") == settings.ADMIN_PASSCODE:
            return True
        return False

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path, qs = parsed.path, parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            return self._send_file(WEB_DIR / "index.html")
        if path in ("/styles.css", "/app.js"):
            return self._send_file(WEB_DIR / path.lstrip("/"))
        if path.startswith("/output/"):
            rel = path.lstrip("/")
            target = (settings.BASE_DIR / rel).resolve()
            if settings.OUTPUT_DIR.resolve() in target.parents:
                return self._send_file(target)
            return self._send_json({"error": "Forbidden"}, 403)

        with DB_LOCK:
            if path == "/api/bootstrap":
                return self._send_json({
                    "summary": repo.get_summary_counts(),
                    "help_map": help_repo.get_all_help(),
                    "static_creatives": repo.get_recent_creatives("static_image", 20),
                    "ugc_creatives": repo.get_recent_creatives("ugc_video", 20),
                    "swipes": swipe_vault.list_swipes(30),
                    "frameworks": COPY_FORMULAS,
                    "ltv_report": repo.get_ltv_report(),
                    "deployments": repo.get_recent_deployments(20),
                    "voices": NATURAL_VOICES,
                    "prefill_intent_audit": PREFILL_INTENT_AUDIT,
                    "ad_library": meta_ad_library.fetch_active_ads("Cursor"),
                    "llm_usage": usage_repo.get_usage_summary(),
                    "agents": list_agents(),
                    "agent_runs": agent_repo.get_recent_runs(25),
                    "reel_creatives": repo.get_recent_creatives("reel_video", 12),
                    "reel_assets": list_reel_assets(),
                    "config_status": {
                        "ollama_host": settings.OLLAMA_HOST,
                        "default_model": settings.DEFAULT_TEXT_MODEL,
                        "fast_model": settings.FAST_TEXT_MODEL,
                        "vision_model": settings.VISION_MODEL,
                        "ollama_timeout": settings.OLLAMA_TIMEOUT,
                        "default_voice": settings.DEFAULT_VOICE,
                        "image_provider": settings.IMAGE_PROVIDER,
                        "web_url": f"http://{settings.WEB_HOST}:{settings.WEB_PORT}",
                        "meta_configured": bool(settings.META_ACCESS_TOKEN and settings.META_AD_ACCOUNT_ID),
                        "openai_configured": bool(settings.OPENAI_API_KEY)
                    }
                })
            if path == "/api/llm-usage":
                return self._send_json(usage_repo.get_usage_summary())
            if path == "/api/agents":
                return self._send_json({"agents": list_agents(), "runs": agent_repo.get_recent_runs(25)})
            if path == "/api/help":
                sec = qs.get("section", [None])[0]
                return self._send_json({"items": help_repo.get_section_help(sec)} if sec else {"help_map": help_repo.get_all_help()})
            if path == "/api/swipes":
                q = qs.get("q", [""])[0].strip()
                items = swipe_vault.search_swipes(q, limit=25) if q else swipe_vault.list_swipes(30)
                return self._send_json({"swipes": items})
            if path == "/api/meta/ad-library":
                brand = qs.get("brand", ["Cursor"])[0]
                return self._send_json({"ads": meta_ad_library.fetch_active_ads(brand)})

        self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except Exception:
            return self._send_json({"error": "Invalid JSON body"}, 400)

        if path == "/api/admin/login":
            if body.get("passcode") == settings.ADMIN_PASSCODE:
                tok = secrets.token_hex(16)
                ADMIN_TOKENS.add(tok)
                return self._send_json({"authenticated": True, "token": tok})
            return self._send_json({"authenticated": False, "error": "Invalid admin passcode"}, 401)

        if path == "/api/help":
            if not self._is_admin(body):
                return self._send_json({"error": "Admin login required to add help text"}, 403)
            sec, txt = body.get("section_key", "").strip(), body.get("help_text", "").strip()
            if not sec or not txt:
                return self._send_json({"error": "section_key and help_text are required"}, 400)
            with DB_LOCK:
                entry = help_repo.add_help_text(sec, txt, body.get("section_title"), updated_by="admin")
            return self._send_json({"item": entry}, 201)

        if path == "/api/swipes":
            with DB_LOCK:
                sid = swipe_vault.add_swipe(
                    body.get("brand", "Custom"), body.get("niche", "SaaS"),
                    body.get("hook", ""), body.get("full_copy", ""),
                    body.get("format", "static"), body.get("notes", "")
                )
            return self._send_json({"swipe_id": sid}, 201)

        try:
            if path == "/api/run/static-ads":
                return self._send_json(static_ads_workflow.run(body.get("url", ""), auto_render_images=not body.get("no_images", False)))
            if path == "/api/run/ugc-ads":
                return self._send_json(ugc_workflow.run(
                    brand_url=body.get("url", ""),
                    voice=body.get("voice") or None,
                    custom_script=body.get("custom_script", ""),
                    headline=body.get("headline", ""),
                    video_type=body.get("video_type", "auto"),
                    bgm_style=body.get("bgm_style", "auto"),
                    existing_audio=body.get("existing_audio", "")
                ))
            if path == "/api/run/intent-audit":
                return self._send_json(intent_audit_workflow.audit_search_terms(body.get("url", ""), body.get("terms", [])))
            if path == "/api/meta/deploy":
                return self._send_json(meta_client.deploy_creative(
                    body["creative_id"], body["campaign_name"], body.get("headline", ""), body.get("image_path", "")
                ))
            if path == "/api/agents/run":
                return self._send_json(run_agent(
                    body["agent_id"],
                    url=body.get("url", "https://cursor.com"),
                    goal=body.get("goal", ""),
                    terms=body.get("terms"),
                    is_admin=self._is_admin(body)
                ))
            if path == "/api/agents/run-suite":
                return self._send_json(run_safe_suite(
                    url=body.get("url", "https://cursor.com"),
                    is_admin=self._is_admin(body)
                ))
            if path == "/api/reels/upload":
                import base64
                kind = body.get("kind", "image")
                fname = Path(body.get("filename", "upload.bin")).name
                raw = base64.b64decode(body["data_b64"].split(",")[-1])
                subdir = "audio" if kind == "audio" else "images"
                dest = settings.OUTPUT_DIR / subdir / f"up_{secrets.token_hex(4)}_{fname}"
                dest.write_bytes(raw)
                return self._send_json({"filename": dest.name, "kind": kind}, 201)
            if path == "/api/reels/create":
                return self._send_json(create_reel_from_images(
                    image_names_or_paths=body.get("images", []),
                    sound_choice=body.get("sound", "upbeat_lofi"),
                    title_overlay=body.get("title", ""),
                    sec_per_image=float(body.get("sec_per_image", 2.5)),
                    aspect_ratio=body.get("aspect_ratio", "9:16"),
                    bgm_volume=float(body.get("volume", 0.65)),
                    brand_name=body.get("brand_name", "Custom"),
                ))
        except Exception as exc:
            return self._send_json({"error": str(exc)}, 500)

        self._send_json({"error": "Not found"}, 404)

    def do_PUT(self) -> None:
        path = urlparse(self.path).path
        body = self._read_json()
        if path == "/api/help":
            if not self._is_admin(body):
                return self._send_json({"error": "Admin login required"}, 403)
            with DB_LOCK:
                help_repo.update_help_text(body["help_id"], body["help_text"], updated_by="admin")
            return self._send_json({"updated": True})
        self._send_json({"error": "Not found"}, 404)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/help":
            if not self._is_admin():
                return self._send_json({"error": "Admin login required"}, 403)
            help_id = parse_qs(parsed.query).get("help_id", [""])[0]
            with DB_LOCK:
                help_repo.delete_help_text(help_id)
            return self._send_json({"deleted": True})
        self._send_json({"error": "Not found"}, 404)


def run_server(host: str = settings.WEB_HOST, port: int = settings.WEB_PORT) -> None:
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    print(f"AI Marketing Engineering Dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    run_server()
