"""
news_fetcher.py — Fetches latest news for major AI/LLM companies.

Sources:
  - Google News RSS (no API key)
  - NewsAPI.org (free tier, set NEWS_API_KEY in .env)
  - Hacker News Algolia API (no key)
  - Official company blogs via RSS
"""

import os
import time
import requests
import feedparser
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AINewsBot/1.0)"}

# ── Per-company configuration ──────────────────────────────────────────────────
COMPANY_CONFIG = {
    "OpenAI / GPT": {
        "queries": ["OpenAI GPT", "ChatGPT", "OpenAI o3", "GPT-5"],
        "blog_rss": "https://openai.com/blog/rss/",
        "gnews_terms": "OpenAI OR ChatGPT OR GPT-5",
    },
    "Anthropic / Claude": {
        "queries": ["Anthropic Claude", "Claude 3", "Claude Opus"],
        "blog_rss": "https://www.anthropic.com/news/rss",
        "gnews_terms": "Anthropic OR Claude AI",
    },
    "Google Gemini": {
        "queries": ["Google Gemini AI", "Gemini Ultra", "Google DeepMind"],
        "blog_rss": "https://blog.google/technology/ai/rss/",
        "gnews_terms": "Google Gemini OR Gemini AI",
    },
    "DeepSeek": {
        "queries": ["DeepSeek AI model", "DeepSeek V3", "DeepSeek LLM"],
        "blog_rss": "",
        "gnews_terms": "DeepSeek AI OR DeepSeek LLM",
    },
    "Ollama": {
        "queries": ["Ollama local LLM", "Ollama AI update"],
        "blog_rss": "",
        "gnews_terms": "Ollama LLM local",
    },
    "Meta / Llama": {
        "queries": ["Meta Llama AI", "Llama 4", "Meta AI model"],
        "blog_rss": "https://ai.meta.com/blog/rss/",
        "gnews_terms": "Meta Llama OR Llama 4",
    },
    "Mistral AI": {
        "queries": ["Mistral AI model", "Mistral Large"],
        "blog_rss": "",
        "gnews_terms": "Mistral AI OR Mistral model",
    },
}

# ── Google News RSS ────────────────────────────────────────────────────────────
def _fetch_google_news(term: str, max_items: int = 5) -> list[dict]:
    """Parse Google News RSS for a search term."""
    import urllib.parse
    encoded = urllib.parse.quote_plus(term)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"
    try:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:max_items]:
            items.append({
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "summary": entry.get("summary", "")[:400],
                "published": entry.get("published", ""),
                "source": "Google News",
            })
        return items
    except Exception as e:
        print(f"[Google News] Error for '{term}': {e}")
        return []


# ── Official blog RSS ──────────────────────────────────────────────────────────
def _fetch_blog_rss(rss_url: str, max_items: int = 3) -> list[dict]:
    """Parse a company's official blog RSS feed."""
    if not rss_url:
        return []
    try:
        feed = feedparser.parse(rss_url)
        items = []
        for entry in feed.entries[:max_items]:
            items.append({
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "summary": (entry.get("summary") or entry.get("description", ""))[:400],
                "published": entry.get("published", ""),
                "source": "Official Blog",
            })
        return items
    except Exception as e:
        print(f"[Blog RSS] Error for '{rss_url}': {e}")
        return []


# ── Hacker News via Algolia API ───────────────────────────────────────────────
def _fetch_hackernews(query: str, max_items: int = 3) -> list[dict]:
    """Search Hacker News for AI company mentions."""
    try:
        import urllib.parse
        encoded = urllib.parse.quote_plus(query)
        url = (
            f"https://hn.algolia.com/api/v1/search?"
            f"query={encoded}&tags=story&hitsPerPage={max_items}"
            f"&numericFilters=created_at_i>{int(time.time()) - 7 * 86400}"
        )
        resp = requests.get(url, headers=HEADERS, timeout=8)
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        items = []
        for h in hits:
            items.append({
                "title": h.get("title", ""),
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID','')}",
                "summary": "",
                "published": h.get("created_at", ""),
                "source": "Hacker News",
            })
        return items
    except Exception as e:
        print(f"[HackerNews] Error for '{query}': {e}")
        return []


# ── NewsAPI.org (free tier) ───────────────────────────────────────────────────
def _fetch_newsapi(query: str, max_items: int = 5) -> list[dict]:
    """Use NewsAPI.org; requires NEWS_API_KEY env var."""
    if not NEWS_API_KEY:
        return []
    try:
        from_date = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "sortBy": "publishedAt",
            "language": "en",
            "from": from_date,
            "pageSize": max_items,
            "apiKey": NEWS_API_KEY,
        }
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        articles = resp.json().get("articles", [])
        items = []
        for a in articles:
            items.append({
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "summary": (a.get("description") or "")[:400],
                "published": a.get("publishedAt", ""),
                "source": a.get("source", {}).get("name", "NewsAPI"),
            })
        return items
    except Exception as e:
        print(f"[NewsAPI] Error for '{query}': {e}")
        return []


# ── Public API ────────────────────────────────────────────────────────────────
def fetch_ai_news(
    companies: list[str] | None = None,
    max_per_source: int = 3,
) -> dict[str, list[dict]]:
    """
    Fetch latest news for each AI company.

    Args:
        companies: List of company names matching keys in COMPANY_CONFIG.
                   Defaults to all configured companies.
        max_per_source: Max articles per source per company.

    Returns:
        Dict mapping company name -> list of article dicts.
    """
    selected = companies or list(COMPANY_CONFIG.keys())
    results: dict[str, list[dict]] = {}

    for company in selected:
        cfg = COMPANY_CONFIG.get(company)
        if not cfg:
            continue
        print(f"  [News] Fetching news for: {company} …")
        articles: list[dict] = []
        seen_urls: set[str] = set()

        def _add(items):
            for item in items:
                u = item.get("url", "")
                if u and u not in seen_urls:
                    seen_urls.add(u)
                    item["company"] = company
                    articles.append(item)

        # Official blog first
        _add(_fetch_blog_rss(cfg["blog_rss"], max_per_source))
        # Google News
        _add(_fetch_google_news(cfg["gnews_terms"], max_per_source))
        # Hacker News
        _add(_fetch_hackernews(cfg["queries"][0], max_per_source))
        # NewsAPI (if key set)
        _add(_fetch_newsapi(cfg["queries"][0], max_per_source))

        results[company] = articles
        print(f"  [News] {company}: {len(articles)} articles found")

    return results


def format_news_for_prompt(news: dict[str, list[dict]]) -> str:
    """Render news dict as structured text for LLM consumption."""
    if not news:
        return "No news found."
    lines = []
    for company, articles in news.items():
        if not articles:
            continue
        lines.append(f"### {company}")
        for i, a in enumerate(articles[:5], 1):
            lines.append(
                f"  {i}. **{a['title']}** ({a.get('source','')})\n"
                f"     {a.get('summary','')}\n"
                f"     URL: {a['url']}"
            )
        lines.append("")
    return "\n".join(lines)


def get_top_topics(news: dict[str, list[dict]], limit: int = 3) -> list[str]:
    """Extract the most mentioned topics/companies for video focus."""
    company_counts = {c: len(arts) for c, arts in news.items() if arts}
    sorted_companies = sorted(company_counts, key=company_counts.get, reverse=True)
    return sorted_companies[:limit]
