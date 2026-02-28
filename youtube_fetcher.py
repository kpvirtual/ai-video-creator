"""
youtube_fetcher.py — Fetches AI/LLM-related videos from YouTube.

Uses the `yt-dlp` library for search (no API key required).
Falls back to YouTube Data API v3 if a key is provided via YOUTUBE_API_KEY env.
"""

import os
import re
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")

# ── AI company / topic search queries ─────────────────────────────────────────
DEFAULT_QUERIES = [
    "OpenAI GPT AI news 2025",
    "Anthropic Claude AI news 2025",
    "Google Gemini AI news 2025",
    "DeepSeek AI model news 2025",
    "Ollama local LLM news 2025",
    "Meta Llama AI model 2025",
    "AI LLM breakthrough 2025",
]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AIVideoBot/1.0)"}


# ── YouTube Data API v3 (preferred if key available) ──────────────────────────
def _fetch_via_api(query: str, max_results: int = 5) -> list[dict]:
    """Fetch videos using the official YouTube Data API v3."""
    if not YOUTUBE_API_KEY:
        return []
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "order": "date",
        "maxResults": max_results,
        "publishedAfter": "2025-01-01T00:00:00Z",
        "key": YOUTUBE_API_KEY,
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        results = []
        for item in items:
            snippet = item.get("snippet", {})
            video_id = item.get("id", {}).get("videoId", "")
            results.append({
                "title": snippet.get("title", ""),
                "description": snippet.get("description", "")[:300],
                "channel": snippet.get("channelTitle", ""),
                "published_at": snippet.get("publishedAt", ""),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "video_id": video_id,
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "source": "youtube_api",
                "query": query,
            })
        return results
    except Exception as e:
        print(f"[YouTube API] Error for '{query}': {e}")
        return []


# ── Fallback: yt-dlp search (no API key needed) ───────────────────────────────
def _fetch_via_ytdlp(query: str, max_results: int = 5) -> list[dict]:
    """Use yt-dlp to search YouTube without an API key."""
    try:
        import yt_dlp

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "default_search": f"ytsearch{max_results}",
            "skip_download": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch{max_results}:{query}", download=False)
            entries = info.get("entries", []) if info else []
            results = []
            for entry in entries:
                if not entry:
                    continue
                video_id = entry.get("id", "")
                results.append({
                    "title": entry.get("title", ""),
                    "description": (entry.get("description") or "")[:300],
                    "channel": entry.get("channel") or entry.get("uploader", ""),
                    "published_at": entry.get("upload_date", ""),
                    "url": entry.get("url") or f"https://www.youtube.com/watch?v={video_id}",
                    "video_id": video_id,
                    "thumbnail": entry.get("thumbnail", ""),
                    "view_count": entry.get("view_count", 0),
                    "duration": entry.get("duration", 0),
                    "source": "yt_dlp",
                    "query": query,
                })
            return results
    except ImportError:
        print("[yt-dlp] Not installed. Install with: pip install yt-dlp")
        return []
    except Exception as e:
        print(f"[yt-dlp] Error for '{query}': {e}")
        return []


# ── Scraper fallback: YouTube search HTML ─────────────────────────────────────
def _fetch_via_scrape(query: str, max_results: int = 5) -> list[dict]:
    """Minimal HTML scrape of YouTube search (last resort)."""
    try:
        import urllib.parse
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={encoded}&sp=CAISAhAB"
        resp = requests.get(url, headers=HEADERS, timeout=12)
        video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', resp.text)
        titles = re.findall(r'"title":\{"runs":\[\{"text":"([^"]+)"', resp.text)
        unique_ids = list(dict.fromkeys(video_ids))[:max_results]
        results = []
        for i, vid_id in enumerate(unique_ids):
            results.append({
                "title": titles[i] if i < len(titles) else f"Video {vid_id}",
                "description": "",
                "channel": "",
                "published_at": "",
                "url": f"https://www.youtube.com/watch?v={vid_id}",
                "video_id": vid_id,
                "thumbnail": f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg",
                "source": "scrape",
                "query": query,
            })
        return results
    except Exception as e:
        print(f"[Scraper] Error for '{query}': {e}")
        return []


# ── Public API ────────────────────────────────────────────────────────────────
def fetch_ai_videos(
    queries: list[str] | None = None,
    max_per_query: int = 3,
) -> list[dict]:
    """
    Fetch AI/LLM-related YouTube videos for all configured queries.

    Priority:
      1. YouTube Data API v3 (if YOUTUBE_API_KEY set)
      2. yt-dlp (no key required)
      3. HTML scraping (last resort)

    Returns:
        Deduplicated list of video dicts.
    """
    queries = queries or DEFAULT_QUERIES
    seen_ids: set[str] = set()
    all_videos: list[dict] = []

    for query in queries:
        print(f"  [YouTube] Fetching: {query} …")
        videos = (
            _fetch_via_api(query, max_per_query)
            or _fetch_via_ytdlp(query, max_per_query)
            or _fetch_via_scrape(query, max_per_query)
        )
        for v in videos:
            vid = v.get("video_id", v.get("url", ""))
            if vid and vid not in seen_ids:
                seen_ids.add(vid)
                all_videos.append(v)

    print(f"  [YouTube] Total unique videos fetched: {len(all_videos)}")
    return all_videos


def format_for_prompt(videos: list[dict]) -> str:
    """Render video list as a readable string for LLM consumption."""
    if not videos:
        return "No YouTube videos found."
    lines = []
    for i, v in enumerate(videos, 1):
        lines.append(
            f"{i}. [{v['title']}]({v['url']})\n"
            f"   Channel: {v.get('channel','Unknown')} | "
            f"Published: {v.get('published_at','?')}\n"
            f"   {v.get('description','')}"
        )
    return "\n\n".join(lines)
