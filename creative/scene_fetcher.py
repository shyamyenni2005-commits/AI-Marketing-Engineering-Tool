"""Topic-aware scene image fetcher (single-batch DuckDuckGo Images + Pollinations fallback)."""
import io
import requests
from pathlib import Path
from typing import List
from urllib.parse import quote
from PIL import Image
from config.settings import settings


def _save_valid_image(raw_bytes: bytes, out_path: Path) -> bool:
    """Validates downloaded image bytes with Pillow and saves as RGB JPEG."""
    try:
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        if img.width < 200 or img.height < 200:
            return False
        img.save(str(out_path), "JPEG", quality=92)
        return True
    except Exception:
        return False


def fetch_topic_scene_images(queries: List[str], video_id: str) -> List[Path | None]:
    """Fetches up to 3 distinct real images matching the requested video topic/type."""
    results: List[Path | None] = [None, None, None]
    used_urls: set[str] = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    primary_q = (queries[0] if queries else "modern product").strip()

    # 1. Single DuckDuckGo Image Search batch (avoids back-to-back rate limiting)
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            hits = list(ddgs.images(primary_q, max_results=15))
        slot = 0
        for h in hits:
            if slot >= 3:
                break
            img_url = h.get("image") or ""
            if not img_url or img_url in used_urls:
                continue
            out_path = settings.OUTPUT_DIR / "images" / f"topic_{video_id}_{slot + 1}.jpg"
            try:
                resp = requests.get(img_url, headers=headers, timeout=8)
                if resp.status_code == 200 and _save_valid_image(resp.content, out_path):
                    used_urls.add(img_url)
                    results[slot] = out_path
                    slot += 1
            except Exception:
                continue
    except Exception:
        pass

    # 2. Fill any remaining slot via Pollinations AI image generation
    for idx in range(3):
        if results[idx] is not None:
            continue
        q = queries[idx] if idx < len(queries) else primary_q
        out_path = settings.OUTPUT_DIR / "images" / f"topic_{video_id}_{idx + 1}.jpg"
        try:
            url = f"https://image.pollinations.ai/prompt/{quote(q)}?width=720&height=1280&nologo=true"
            resp = requests.get(url, timeout=20)
            if resp.status_code == 200 and _save_valid_image(resp.content, out_path):
                results[idx] = out_path
        except Exception:
            pass

    return results
