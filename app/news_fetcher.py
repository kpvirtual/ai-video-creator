"""
News fetcher for AI Video Creator.
Fetches AI-related news articles for major LLM companies using NewsAPI.
"""

import os
import logging
from datetime import datetime, timedelta

import requests

from config import COMPANY_CONFIG, MAX_RESULTS_PER_COMPANY

logger = logging.getLogger(__name__)

NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "")
NEWS_API_URL = "https://newsapi.org/v2/everything"


def fetch_news_for_query(
    query: str,
    page_size: int = MAX_RESULTS_PER_COMPANY,
    days_back: int = 7,
) -> list[dict]:
    """
    Fetch news articles matching a query from NewsAPI.

    Args:
        query: Search query string.
        page_size: Maximum number of results to return.
        days_back: Number of days back to search for articles.

    Returns:
        List of article metadata dictionaries.
    """
    if not NEWS_API_KEY:
        logger.warning(
            "NEWS_API_KEY not set. Skipping news fetch for query '%s'.", query
        )
        return []

    from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")

    params = {
        "q": query,
        "apiKey": NEWS_API_KEY,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "from": from_date,
    }

    try:
        response = requests.get(NEWS_API_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        articles = []
        for article in data.get("articles", []):
            articles.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "source": article.get("source", {}).get("name", ""),
                "published_at": article.get("publishedAt", ""),
                "query": query,
            })
        return articles
    except requests.RequestException as e:
        logger.error("News API error for query '%s': %s", query, e)
        return []


def fetch_all_company_news(
    page_size: int = MAX_RESULTS_PER_COMPANY,
    days_back: int = 7,
) -> dict[str, list[dict]]:
    """
    Fetch news articles for all companies defined in COMPANY_CONFIG.

    Args:
        page_size: Maximum number of articles per query.
        days_back: Number of days back to search.

    Returns:
        Dictionary mapping company key to list of article metadata dicts.
    """
    results: dict[str, list[dict]] = {}

    for company_key, company_info in COMPANY_CONFIG.items():
        company_articles: list[dict] = []
        for query in company_info["news_queries"]:
            articles = fetch_news_for_query(query, page_size, days_back)
            company_articles.extend(articles)
            logger.info(
                "Fetched %d articles for '%s' with query '%s'",
                len(articles),
                company_info["name"],
                query,
            )
        results[company_key] = company_articles

    return results
