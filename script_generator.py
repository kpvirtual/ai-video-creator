"""
script_generator.py — Uses Groq LLM to generate structured video scripts
from AI news and YouTube video metadata.
"""

from llm import generate, stream_generate
from youtube_fetcher import format_for_prompt
from news_fetcher import format_news_for_prompt

# ── System Prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are an expert YouTube content creator and AI/Tech journalist.
You specialise in creating engaging, fact-rich video scripts about the latest developments
in Large Language Models (LLMs) and AI. Your scripts are:
- Energetic and hook-driven (first 30 seconds must grab viewers)
- Well-structured with clear transitions
- Accurate and technically credible (no hype without substance)
- Optimised for on-camera delivery with natural pauses marked [PAUSE]
- Written at a pace of ~130 words per minute

The videos target tech-savvy viewers: developers, researchers, and AI enthusiasts.
Author persona: Khush Prakash Kaushik — AI/ML engineer and tech commentator."""

# ── Prompts ───────────────────────────────────────────────────────────────────
TITLE_META_PROMPT = """
Based on the AI news and YouTube trends below, output ONLY a JSON object:
{
  "video_title": "<punchy YouTube title ≤70 chars, include numbers/power words>",
  "hook_line": "<one-sentence opening hook that creates curiosity>",
  "focus_topics": ["<topic1>", "<topic2>", "<topic3>"],
  "tags": ["<5-10 SEO YouTube tags>"],
  "thumbnail_text": "<bold 4-6 word text for thumbnail overlay>"
}
No markdown fences. Raw JSON only.

NEWS SUMMARY:
{news_summary}

YOUTUBE TRENDS:
{youtube_summary}
"""

SCRIPT_PROMPT = """
Write a complete YouTube video script (900-1200 words, ~7-9 minutes).

VIDEO TITLE: {video_title}
HOOK LINE: {hook_line}
FOCUS TOPICS: {focus_topics}

Use this exact structure:

## 🎬 HOOK (0:00 - 0:30)
[Dramatic opening that teases the biggest story. NO intro fluff.]

## 👋 INTRO (0:30 - 1:00)
[Brief channel intro + roadmap of what we'll cover today]

## 📰 SEGMENT 1 — {topic1} (1:00 - 3:00)
[Cover key news, why it matters, technical insight]

## 📰 SEGMENT 2 — {topic2} (3:00 - 5:30)
[Cover key news, comparisons, real-world impact]

## 📰 SEGMENT 3 — {topic3} (5:30 - 7:30)
[Cover key news, community reaction, what to watch next]

## 🔮 BIG PICTURE (7:30 - 8:30)
[Synthesis: what does all this mean for the next 6 months of AI?]

## 👊 OUTRO & CTA (8:30 - 9:00)
[Subscribe CTA, comment question, next video tease]

---
Mark natural pauses as [PAUSE].
Mark B-roll suggestions in (parentheses like this).
Mark on-screen text as [TEXT: your text here].

Use the following real data for accuracy:

LATEST NEWS:
{news_context}

RELATED YOUTUBE VIDEOS (for reference/comparison):
{youtube_context}

Write the full script now. Be conversational, punchy, and technically accurate.
"""

DESCRIPTION_PROMPT = """
Write a YouTube video description for this script. Include:
1. First 2 lines: compelling summary with keywords (shown before "more...")
2. Timestamps matching the script sections
3. Referenced companies/tools with brief explanation
4. 3-5 bullet points of "What you'll learn"
5. Social links placeholder: [SOCIAL LINKS]
6. Hashtags: 10 relevant hashtags

VIDEO TITLE: {video_title}
FOCUS TOPICS: {focus_topics}
"""


# ── Main generation functions ─────────────────────────────────────────────────
def generate_script_metadata(
    news_data: dict,
    videos: list[dict],
    api_key: str | None = None,
) -> dict:
    """Generate video title, hook, tags from news + YouTube data."""
    import json, re
    news_summary = format_news_for_prompt(news_data)[:3000]
    youtube_summary = format_for_prompt(videos[:8])[:2000]

    prompt = TITLE_META_PROMPT.format(
        news_summary=news_summary,
        youtube_summary=youtube_summary,
    )
    raw = generate(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=prompt,
        api_key=api_key,
        max_tokens=512,
        temperature=0.8,
    )
    # Parse JSON
    try:
        clean = re.sub(r"```[a-z]*", "", raw).strip().strip("`")
        return json.loads(clean)
    except Exception:
        # Fallback defaults
        return {
            "video_title": "AI News This Week: GPT, Claude, Gemini & More!",
            "hook_line": "The AI world just changed — here's everything you missed this week.",
            "focus_topics": list(news_data.keys())[:3],
            "tags": ["AI news", "LLM", "GPT", "Claude", "Gemini", "DeepSeek", "Ollama"],
            "thumbnail_text": "AI JUST CHANGED EVERYTHING",
        }


def generate_full_script(
    metadata: dict,
    news_data: dict,
    videos: list[dict],
    api_key: str | None = None,
    stream: bool = False,
):
    """
    Generate the full video script.

    Args:
        stream: If True, yields text chunks (for Streamlit streaming display).
    """
    focus = metadata.get("focus_topics", list(news_data.keys())[:3])
    topic1 = focus[0] if len(focus) > 0 else "OpenAI / GPT"
    topic2 = focus[1] if len(focus) > 1 else "Google Gemini"
    topic3 = focus[2] if len(focus) > 2 else "Anthropic / Claude"

    news_ctx = format_news_for_prompt(news_data)[:4000]
    yt_ctx = format_for_prompt(videos[:10])[:2000]

    prompt = SCRIPT_PROMPT.format(
        video_title=metadata["video_title"],
        hook_line=metadata["hook_line"],
        focus_topics=", ".join(focus),
        topic1=topic1,
        topic2=topic2,
        topic3=topic3,
        news_context=news_ctx,
        youtube_context=yt_ctx,
    )

    if stream:
        return stream_generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
            api_key=api_key,
            max_tokens=2048,
            temperature=0.75,
        )
    else:
        return generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
            api_key=api_key,
            max_tokens=2048,
            temperature=0.75,
        )


def generate_video_description(
    metadata: dict,
    api_key: str | None = None,
) -> str:
    """Generate the YouTube video description."""
    prompt = DESCRIPTION_PROMPT.format(
        video_title=metadata["video_title"],
        focus_topics=", ".join(metadata.get("focus_topics", [])),
    )
    return generate(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=prompt,
        api_key=api_key,
        max_tokens=800,
        temperature=0.7,
    )


def estimate_duration_minutes(script: str) -> float:
    """Estimate video duration based on word count at ~130 wpm."""
    word_count = len(script.split())
    return round(word_count / 130, 1)
