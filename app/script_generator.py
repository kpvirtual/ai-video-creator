"""
Script generator for AI Video Creator.
Generates video scripts from fetched YouTube videos and news using OpenAI.
"""

import logging
from typing import Iterator, Optional

from openai import OpenAI

logger = logging.getLogger(__name__)

_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    """Return a cached OpenAI client instance."""
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _build_prompt(company_name: str, videos: list[dict], articles: list[dict]) -> str:
    """
    Build a prompt for the LLM from video and news data.

    Args:
        company_name: Human-readable company name.
        videos: List of video metadata dicts from youtube_fetcher.
        articles: List of article metadata dicts from news_fetcher.

    Returns:
        Formatted prompt string.
    """
    video_section = "\n".join(
        f"- [{v.get('published_at', '')}] {v.get('title', '')} ({v.get('url', '')})"
        for v in videos[:5]
    ) or "No videos available."

    news_section = "\n".join(
        f"- [{a.get('published_at', '')}] {a.get('title', '')} — {a.get('source', '')} ({a.get('url', '')})"
        for a in articles[:5]
    ) or "No news articles available."

    return (
        f"You are a professional YouTube video script writer specializing in AI technology news.\n\n"
        f"Create an engaging, informative 3-5 minute video script about recent AI developments "
        f"from {company_name}. Use the following sources as reference material:\n\n"
        f"**Recent YouTube Videos:**\n{video_section}\n\n"
        f"**Recent News Articles:**\n{news_section}\n\n"
        f"The script should include:\n"
        f"1. An attention-grabbing introduction\n"
        f"2. Key highlights from the recent content\n"
        f"3. Analysis of what these developments mean for the AI industry\n"
        f"4. A compelling call-to-action conclusion\n\n"
        f"Format the script with clear section headers and speaker cues."
    )


def generate(
    company_name: str,
    videos: list[dict],
    articles: list[dict],
    model: str = "gpt-4o-mini",
) -> str:
    """
    Generate a video script for a company using OpenAI.

    Args:
        company_name: Human-readable company name.
        videos: List of video metadata dicts from youtube_fetcher.
        articles: List of article metadata dicts from news_fetcher.
        model: OpenAI model to use for generation.

    Returns:
        Generated script as a string.
    """
    client = _get_client()
    prompt = _build_prompt(company_name, videos, articles)

    logger.info("Generating script for '%s' using model '%s'", company_name, model)

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
    )
    return response.choices[0].message.content or ""


def stream_generate(
    company_name: str,
    videos: list[dict],
    articles: list[dict],
    model: str = "gpt-4o-mini",
) -> Iterator[str]:
    """
    Stream a video script generation for a company using OpenAI.

    Args:
        company_name: Human-readable company name.
        videos: List of video metadata dicts from youtube_fetcher.
        articles: List of article metadata dicts from news_fetcher.
        model: OpenAI model to use for generation.

    Yields:
        Text chunks of the generated script as they arrive.
    """
    client = _get_client()
    prompt = _build_prompt(company_name, videos, articles)

    logger.info(
        "Streaming script generation for '%s' using model '%s'", company_name, model
    )

    stream = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        stream=True,
    )

    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content
