"""
YouTube video fetcher for AI Video Creator.
Fetches AI-related videos from YouTube for major LLM companies.
"""

import os
import logging
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import COMPANY_CONFIG, MAX_RESULTS_PER_COMPANY

logger = logging.getLogger(__name__)

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")


def get_youtube_client():
    """Build and return a YouTube API client."""
    if not YOUTUBE_API_KEY:
        raise ValueError(
            "YOUTUBE_API_KEY environment variable is not set. "
            "Please set it before running the application."
        )
    return build("youtube", "v3", developerKey=YOUTUBE_API_KEY)


def fetch_videos_for_query(youtube, query: str, max_results: int = MAX_RESULTS_PER_COMPANY) -> list[dict]:
    """
    Fetch YouTube videos matching a search query.

    Args:
        youtube: YouTube API client.
        query: Search query string.
        max_results: Maximum number of results to return.

    Returns:
        List of video metadata dictionaries.
    """
    try:
        request = youtube.search().list(
            part="snippet",
            q=query,
            type="video",
            maxResults=max_results,
            order="date",
            relevanceLanguage="en",
        )
        response = request.execute()
        videos = []
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            video_id = item.get("id", {}).get("videoId", "")
            videos.append({
                "video_id": video_id,
                "title": snippet.get("title", ""),
                "description": snippet.get("description", ""),
                "channel": snippet.get("channelTitle", ""),
                "published_at": snippet.get("publishedAt", ""),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "query": query,
            })
        return videos
    except HttpError as e:
        logger.error("YouTube API error for query '%s': %s", query, e)
        return []


def fetch_all_company_videos(max_results: int = MAX_RESULTS_PER_COMPANY) -> dict[str, list[dict]]:
    """
    Fetch YouTube videos for all companies defined in COMPANY_CONFIG.

    Args:
        max_results: Maximum number of videos to fetch per search term.

    Returns:
        Dictionary mapping company key to list of video metadata dicts.
    """
    youtube = get_youtube_client()
    results: dict[str, list[dict]] = {}

    for company_key, company_info in COMPANY_CONFIG.items():
        company_videos: list[dict] = []
        for term in company_info["search_terms"]:
            videos = fetch_videos_for_query(youtube, term, max_results)
            company_videos.extend(videos)
            logger.info(
                "Fetched %d videos for company '%s' with query '%s'",
                len(videos),
                company_info["name"],
                term,
            )
        results[company_key] = company_videos

    return results


def fetch_company_videos(company_key: str, max_results: int = MAX_RESULTS_PER_COMPANY) -> list[dict]:
    """
    Fetch YouTube videos for a single company.

    Args:
        company_key: Key from COMPANY_CONFIG (e.g. 'google', 'openai').
        max_results: Maximum number of videos per search term.

    Returns:
        List of video metadata dictionaries.

    Raises:
        KeyError: If company_key is not found in COMPANY_CONFIG.
    """
    if company_key not in COMPANY_CONFIG:
        raise KeyError(f"Company '{company_key}' not found in COMPANY_CONFIG. "
                       f"Available companies: {list(COMPANY_CONFIG.keys())}")

    youtube = get_youtube_client()
    company_info = COMPANY_CONFIG[company_key]
    videos: list[dict] = []

    for term in company_info["search_terms"]:
        fetched = fetch_videos_for_query(youtube, term, max_results)
        videos.extend(fetched)
        logger.info(
            "Fetched %d videos for '%s' with query '%s'",
            len(fetched),
            company_info["name"],
            term,
        )

    return videos
