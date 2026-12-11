"""Brand style guide and landing page scraper."""
import re
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, List

class BrandScraper:
    @staticmethod
    def extract_clean_brand_name(url: str, title: str) -> str:
        """Derives clean brand name from domain and page title instead of raw SEO tags."""
        domain_part = urlparse(url).netloc.replace("www.", "").split(".")[0].strip()
        domain_name = domain_part.capitalize() if domain_part else ""

        segments = [s.strip() for s in re.split(r'[-|•:–]', title) if s.strip()]
        if not segments:
            return domain_name or "Brand"

        # If domain name matches one of the segments, prioritize it
        if domain_name:
            for s in segments:
                if s.lower() == domain_name.lower():
                    return s

        # Look for shortest reasonable segment (brands are usually short, e.g. "Cursor")
        shortest = min(segments, key=len)
        if len(shortest) <= 25:
            return shortest
        return domain_name or segments[0]

    @classmethod
    def extract_brand_profile(cls, url: str) -> Dict[str, Any]:
        """Scrapes landing page to extract colors, fonts, title, and core copy with resilient fallbacks."""
        raw_url = (url or "").strip()
        if raw_url and not raw_url.startswith(("http://", "https://")):
            raw_url = "https://" + raw_url
        url = raw_url

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        html = ""
        try:
            resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            if resp.status_code < 400:
                html = resp.text
            else:
                print(f"[BrandScraper] HTTP {resp.status_code} for {url}. Using search/domain fallback...")
        except Exception as e:
            print(f"[BrandScraper] Request failed for {url}: {e}. Using search/domain fallback...")

        soup = BeautifulSoup(html, "html.parser") if html else BeautifulSoup("", "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        meta_desc = ""
        desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
        if desc_tag and desc_tag.get("content"):
            meta_desc = desc_tag["content"].strip()

        headings = [h.get_text().strip() for h in soup.find_all(["h1", "h2"]) if h.get_text().strip()]
        unique_headings = list(dict.fromkeys(headings))[:8]

        hex_colors = list(set(re.findall(r"#(?:[0-9a-fA-F]{3}){1,2}\b", html))) if html else []
        primary_colors = [c.upper() for c in hex_colors if c.upper() not in ["#FFF", "#FFFFFF", "#000", "#000000"]][:5]

        font_matches = re.findall(r"font-family:\s*([^;]+);", html, re.IGNORECASE) if html else []
        fonts = list(set([f.strip().strip("'\"") for f in font_matches]))[:4]

        paragraphs = [p.get_text().strip() for p in soup.find_all("p") if len(p.get_text().strip()) > 40]
        body_sample = " ".join(paragraphs[:5])[:800]

        brand_name = cls.extract_clean_brand_name(url, title)

        # Fallback to DuckDuckGo summary if site blocked scraping or returned JS-only shell
        if not meta_desc and not body_sample:
            try:
                from duckduckgo_search import DDGS
                domain = urlparse(url).netloc.replace("www.", "")
                with DDGS() as ddgs:
                    hits = list(ddgs.text(f"{domain} {brand_name}", max_results=3))
                if hits:
                    title = title or hits[0].get("title", brand_name)
                    body_sample = " ".join(h.get("body", "") for h in hits)[:700]
            except Exception:
                pass

        summary = f"{title or brand_name}. {meta_desc}. Key benefits: {' | '.join(unique_headings[:3])}. {body_sample}".strip()
        if len(summary) < 25:
            summary = f"{brand_name} ({url}) — modern software/product offering automated solutions for customers."

        return {
            "url": url,
            "brand_name": brand_name,
            "title": title or brand_name,
            "meta_description": meta_desc or f"Discover {brand_name} at {url}",
            "headings": unique_headings,
            "brand_colors": primary_colors or ["#1E40AF", "#F59E0B"],
            "fonts": fonts or ["Inter", "system-ui"],
            "summary": summary
        }

brand_scraper = BrandScraper()
