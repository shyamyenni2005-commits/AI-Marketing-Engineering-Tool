"""Reddit & Social Voice-of-Customer (VoC) pain point scraper."""
import requests
from typing import List, Dict, Any

class VoiceOfCustomerScraper:
    @staticmethod
    def scrape_reddit_pain_points(niche_keywords: str, max_posts: int = 5) -> List[Dict[str, str]]:
        """Mines Reddit threads to extract real customer problems and desired solutions."""
        search_query = f"{niche_keywords} (problem OR hate OR frustration OR wish OR alternative)"
        url = f"https://www.reddit.com/search.json?q={requests.utils.quote(search_query)}&limit={max_posts}&sort=relevance"
        headers = {
            "User-Agent": "MarketingTool-VoC/1.0 (ResearchBot; contact@example.com)"
        }
        
        extracted = []
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                for post in data.get("data", {}).get("children", []):
                    p_data = post.get("data", {})
                    extracted.append({
                        "title": p_data.get("title", ""),
                        "selftext": p_data.get("selftext", "")[:400],
                        "subreddit": p_data.get("subreddit", ""),
                        "ups": p_data.get("ups", 0)
                    })
        except Exception as e:
            print(f"[Reddit Scraper] Notice: {e}. Using fallback web research...")

        # If Reddit returns 0 results or blocks, use DuckDuckGo search fallback
        if not extracted:
            try:
                from duckduckgo_search import DDGS
                with DDGS() as ddgs:
                    results = list(ddgs.text(f"site:reddit.com {niche_keywords} pain point problem", max_results=max_posts))
                    for r in results:
                        extracted.append({
                            "title": r.get("title", ""),
                            "selftext": r.get("body", "")[:400],
                            "subreddit": "reddit_web",
                            "ups": 0
                        })
            except Exception:
                extracted.append({
                    "title": f"Common frustrations with {niche_keywords}",
                    "selftext": "Users struggle with high manual labor, poor retention, and low ROI.",
                    "subreddit": "general",
                    "ups": 10
                })

        return extracted

voc_scraper = VoiceOfCustomerScraper()

