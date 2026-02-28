"""
Main application for AI Video Creator.
Orchestrates fetching YouTube videos and news, then generating video scripts.
"""

import json
import logging
import os
import sys

from config import COMPANY_CONFIG, OUTPUT_DIR
from youtube_fetcher import fetch_all_company_videos
from news_fetcher import fetch_all_company_news
from script_generator import generate

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def save_metadata(metadata: dict, output_dir: str) -> str:
    """
    Save fetched metadata (videos + news) to a JSON file.

    Args:
        metadata: Dictionary containing video and news data.
        output_dir: Directory path where the file will be written.

    Returns:
        Path to the saved metadata file.
    """
    os.makedirs(output_dir, exist_ok=True)
    metadata_path = os.path.join(output_dir, "metadata.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    logger.info("Metadata saved to %s", metadata_path)
    return metadata_path


def save_script(company_key: str, script: str, output_dir: str) -> str:
    """
    Save a generated script to a text file.

    Args:
        company_key: Company identifier used as part of the filename.
        script: Generated script content.
        output_dir: Directory path where the file will be written.

    Returns:
        Path to the saved script file.
    """
    os.makedirs(output_dir, exist_ok=True)
    script_path = os.path.join(output_dir, f"{company_key}_script.txt")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script)
    logger.info("Script for '%s' saved to %s", company_key, script_path)
    return script_path


def run(companies: list[str] | None = None, output_dir: str = OUTPUT_DIR) -> None:
    """
    Run the full pipeline: fetch videos + news, generate scripts.

    Args:
        companies: List of company keys to process. If None, processes all companies.
        output_dir: Directory where output files will be saved.
    """
    if companies is None:
        companies = list(COMPANY_CONFIG.keys())

    # Validate company keys
    unknown = [c for c in companies if c not in COMPANY_CONFIG]
    if unknown:
        raise ValueError(
            f"Unknown company keys: {unknown}. "
            f"Available: {list(COMPANY_CONFIG.keys())}"
        )

    logger.info("Starting AI Video Creator for companies: %s", companies)

    # Step 1: Fetch YouTube videos
    logger.info("Fetching YouTube videos...")
    all_videos = fetch_all_company_videos()
    videos_for_companies = {k: all_videos.get(k, []) for k in companies}

    # Step 2: Fetch news
    logger.info("Fetching news articles...")
    all_news = fetch_all_company_news()
    news_for_companies = {k: all_news.get(k, []) for k in companies}

    # Step 3: Save metadata
    metadata = {
        company_key: {
            "company": COMPANY_CONFIG[company_key]["name"],
            "videos": videos_for_companies[company_key],
            "news": news_for_companies[company_key],
        }
        for company_key in companies
    }
    save_metadata(metadata, output_dir)

    # Step 4: Generate and save scripts
    logger.info("Generating video scripts...")
    for company_key in companies:
        company_name = COMPANY_CONFIG[company_key]["name"]
        videos = videos_for_companies[company_key]
        articles = news_for_companies[company_key]

        logger.info(
            "Generating script for '%s' (%d videos, %d articles)...",
            company_name,
            len(videos),
            len(articles),
        )

        script = generate(company_name, videos, articles)
        save_script(company_key, script, output_dir)

    logger.info("Done! All scripts saved to '%s'.", output_dir)


if __name__ == "__main__":
    # Allow passing company keys as command-line arguments
    company_args = sys.argv[1:] if len(sys.argv) > 1 else None
    run(companies=company_args)
