"""
app.py — Streamlit UI for the AI Video Creator Tool.

Full pipeline:
  1. Fetch AI/LLM news (Google, OpenAI, Anthropic, DeepSeek, Ollama, Meta, Mistral)
  2. Fetch trending AI YouTube videos
  3. Generate video script via Groq LLM
  4. Generate TTS voiceover + slide images
  5. Export final MP4 video

Run:
    streamlit run app.py
"""

import os
import sys
import time
import json
from pathlib import Path
from datetime import datetime

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from youtube_fetcher import fetch_ai_videos, DEFAULT_QUERIES
from news_fetcher import fetch_ai_news, COMPANY_CONFIG, format_news_for_prompt, get_top_topics
from script_generator import (
    generate_script_metadata,
    generate_full_script,
    generate_video_description,
    estimate_duration_minutes,
)
from video_creator import (
    parse_script_sections,
    create_video,
    create_thumbnail,
    cleanup_temp_files,
    OUTPUT_DIR,
    TTS_VOICE,
    TTS_VOICE_ALT,
)

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Video Creator",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
.section-card {
    background: #0d1117;
    border: 1px solid #21262d;
    border-left: 4px solid #58a6ff;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
.news-pill {
    display: inline-block;
    background: #1c2a3a;
    color: #58a6ff;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 0.8rem;
    margin: 2px 4px 2px 0;
}
.stat-box {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 12px;
    text-align: center;
}
.big-number { font-size: 2rem; font-weight: 700; color: #58a6ff; }
.pipeline-step {
    background: #0d1117;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 10px 16px;
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 10px;
}
</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────
for key in ["videos", "news", "metadata", "script", "description", "video_path", "sections"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    groq_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Free at console.groq.com — no credit card needed",
    )
    youtube_key = st.text_input(
        "YouTube API Key (optional)",
        value=os.getenv("YOUTUBE_API_KEY", ""),
        type="password",
        help="Optional — tool falls back to yt-dlp if not set",
    )
    news_api_key = st.text_input(
        "NewsAPI Key (optional)",
        value=os.getenv("NEWS_API_KEY", ""),
        type="password",
        help="Optional — free at newsapi.org",
    )

    if groq_key:
        os.environ["GROQ_API_KEY"] = groq_key
    if youtube_key:
        os.environ["YOUTUBE_API_KEY"] = youtube_key
    if news_api_key:
        os.environ["NEWS_API_KEY"] = news_api_key

    st.divider()
    st.markdown("### 🏢 AI Companies to Cover")
    all_companies = list(COMPANY_CONFIG.keys())
    selected_companies = st.multiselect(
        "Select companies",
        options=all_companies,
        default=all_companies,
    )

    st.divider()
    st.markdown("### 🎙️ Voice Settings")
    voice_choice = st.selectbox(
        "TTS Voice",
        options=[TTS_VOICE, TTS_VOICE_ALT, "en-GB-RyanNeural", "en-AU-WilliamNeural"],
        index=0,
        help="Microsoft Neural voices (free via edge-tts)",
    )
    videos_per_query = st.slider("YouTube Videos per Query", 2, 8, 3)
    news_per_source = st.slider("News Articles per Source", 2, 6, 3)

    st.divider()
    st.markdown("### 🎬 Video Options")
    create_mp4 = st.checkbox("Generate MP4 Video", value=True)
    gen_thumbnail = st.checkbox("Generate Thumbnail", value=True)
    cleanup_temp = st.checkbox("Cleanup temp files after render", value=True)

    st.divider()
    st.caption("**Author:** Khush Prakash Kaushik")
    st.caption("**LLM:** Groq / llama-3.3-70b-versatile")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("# 🎬 AI Video Creator")
st.markdown(
    "Automated pipeline: **AI News** + **YouTube Trends** → "
    "**LLM Script** → **TTS Voiceover** → **MP4 Video**"
)
st.divider()

# ── Tab Layout ────────────────────────────────────────────────────────────────
tab_pipeline, tab_news, tab_youtube, tab_script, tab_video = st.tabs([
    "🚀 Pipeline", "📰 News", "▶️ YouTube", "📝 Script", "🎬 Video",
])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — PIPELINE (main control)
# ═══════════════════════════════════════════════════════════════════════════════
with tab_pipeline:
    st.markdown("## Run the Full Pipeline")

    col1, col2, col3 = st.columns([2, 2, 2])
    with col1:
        st.markdown('<div class="stat-box"><div class="big-number">6</div><div>LLM Companies</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="stat-box"><div class="big-number">7</div><div>Search Queries</div></div>', unsafe_allow_html=True)
    with col3:
        estimated = "~8 min"
        st.markdown(f'<div class="stat-box"><div class="big-number">{estimated}</div><div>Est. Video Length</div></div>', unsafe_allow_html=True)

    st.divider()

    # Step-by-step buttons
    col_fetch, col_script, col_video_btn = st.columns(3)

    with col_fetch:
        if st.button("📡 Step 1: Fetch News & Videos", use_container_width=True, type="primary"):
            if not groq_key:
                st.error("Please enter your Groq API key in the sidebar.")
            else:
                with st.spinner("Fetching AI news and YouTube videos …"):
                    pd_news = st.progress(0, "Fetching news …")
                    news = fetch_ai_news(
                        companies=selected_companies,
                        max_per_source=news_per_source,
                    )
                    st.session_state["news"] = news
                    pd_news.progress(50, "Fetching YouTube videos …")
                    videos = fetch_ai_videos(max_per_query=videos_per_query)
                    st.session_state["videos"] = videos
                    pd_news.progress(100, "Done!")
                    time.sleep(0.5)
                    pd_news.empty()

                total_news = sum(len(v) for v in news.values())
                st.success(f"✅ Fetched {total_news} news articles and {len(videos)} YouTube videos!")

    with col_script:
        fetch_done = st.session_state["news"] is not None
        if st.button(
            "✍️ Step 2: Generate Script",
            use_container_width=True,
            type="primary",
            disabled=not fetch_done,
        ):
            with st.spinner("Generating video script via Groq LLM …"):
                metadata = generate_script_metadata(
                    st.session_state["news"],
                    st.session_state["videos"] or [],
                    api_key=groq_key,
                )
                st.session_state["metadata"] = metadata

                script_placeholder = st.empty()
                script_text = ""
                for chunk in generate_full_script(
                    metadata,
                    st.session_state["news"],
                    st.session_state["videos"] or [],
                    api_key=groq_key,
                    stream=True,
                ):
                    script_text += chunk
                    script_placeholder.markdown(f"```\n{script_text[-500:]}\n```")

                st.session_state["script"] = script_text
                script_placeholder.empty()

                desc = generate_video_description(metadata, api_key=groq_key)
                st.session_state["description"] = desc
                st.session_state["sections"] = parse_script_sections(script_text)

            duration = estimate_duration_minutes(script_text)
            st.success(f"✅ Script generated! Estimated duration: {duration} minutes")

    with col_video_btn:
        script_done = st.session_state["script"] is not None
        if st.button(
            "🎥 Step 3: Create Video",
            use_container_width=True,
            type="primary",
            disabled=not script_done or not create_mp4,
        ):
            sections = st.session_state["sections"]
            metadata = st.session_state["metadata"] or {}
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            video_path = str(OUTPUT_DIR / f"ai_news_{timestamp}.mp4")

            progress_bar = st.progress(0, "Starting video generation …")

            def on_progress(step, total, msg):
                pct = int((step / total) * 100)
                progress_bar.progress(pct, msg)

            with st.spinner("Generating TTS + slides + video …"):
                path = create_video(
                    sections=sections,
                    output_path=video_path,
                    voice=voice_choice,
                    progress_callback=on_progress,
                )
                st.session_state["video_path"] = path

                if gen_thumbnail and st.session_state["news"]:
                    thumb_path = str(OUTPUT_DIR / f"thumbnail_{timestamp}.jpg")
                    create_thumbnail(
                        title=metadata.get("video_title", "AI News"),
                        thumbnail_text=metadata.get("thumbnail_text", "AI NEWS"),
                        companies=get_top_topics(st.session_state["news"], limit=4),
                        output_path=thumb_path,
                    )

                if cleanup_temp:
                    cleanup_temp_files()

            progress_bar.progress(100, "Done!")
            if path:
                st.success(f"✅ Video saved to: `{path}`")
                st.balloons()
            else:
                st.error("❌ Video generation failed. Check console for details.")

    # ── Pipeline Status ──────────────────────────────────────────────────────
    st.divider()
    st.markdown("### Pipeline Status")
    steps = [
        ("📡 News & Videos", st.session_state["news"] is not None),
        ("✍️ Script Generated", st.session_state["script"] is not None),
        ("🎬 Video Created", bool(st.session_state["video_path"])),
    ]
    for label, done in steps:
        icon = "✅" if done else "⏳"
        st.markdown(f"{icon} **{label}**")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — NEWS
# ═══════════════════════════════════════════════════════════════════════════════
with tab_news:
    st.markdown("## 📰 Latest AI/LLM Company News")

    if st.session_state["news"] is None:
        st.info("Run **Step 1** in the Pipeline tab to fetch news.")
    else:
        news = st.session_state["news"]
        total_articles = sum(len(a) for a in news.values())
        st.caption(f"Total articles fetched: **{total_articles}**")

        for company, articles in news.items():
            if not articles:
                continue
            with st.expander(f"**{company}** — {len(articles)} articles", expanded=False):
                for a in articles:
                    st.markdown(
                        f'<div class="section-card">'
                        f'<strong>{a["title"]}</strong><br>'
                        f'<span class="news-pill">{a.get("source","")}</span>'
                        f'<span class="news-pill">{a.get("published","")[:16]}</span><br>'
                        f'<small>{a.get("summary","")}</small><br>'
                        f'<a href="{a["url"]}" target="_blank">🔗 Read more</a>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — YOUTUBE
# ═══════════════════════════════════════════════════════════════════════════════
with tab_youtube:
    st.markdown("## ▶️ Trending AI YouTube Videos")

    if st.session_state["videos"] is None:
        st.info("Run **Step 1** in the Pipeline tab to fetch YouTube videos.")
    else:
        videos = st.session_state["videos"]
        st.caption(f"Unique videos fetched: **{len(videos)}**")

        cols = st.columns(3)
        for i, vid in enumerate(videos):
            with cols[i % 3]:
                thumb = vid.get("thumbnail", "")
                if thumb:
                    st.image(thumb, use_container_width=True)
                st.markdown(f"**[{vid['title']}]({vid['url']})**")
                st.caption(
                    f"📺 {vid.get('channel','Unknown')} | "
                    f"{'👁️ ' + str(vid.get('view_count','?')) if vid.get('view_count') else ''}"
                )
                st.markdown("---")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — SCRIPT
# ═══════════════════════════════════════════════════════════════════════════════
with tab_script:
    st.markdown("## 📝 Generated Video Script")

    if st.session_state["script"] is None:
        st.info("Run **Step 2** in the Pipeline tab to generate the script.")
    else:
        metadata = st.session_state["metadata"] or {}
        script = st.session_state["script"]
        desc = st.session_state["description"] or ""
        sections = st.session_state["sections"] or []

        # Metadata card
        st.markdown("### 🎯 Video Metadata")
        col1, col2 = st.columns([3, 2])
        with col1:
            st.markdown(f"**Title:** {metadata.get('video_title','')}")
            st.markdown(f"**Hook:** _{metadata.get('hook_line','')}_")
            st.markdown(f"**Thumbnail Text:** `{metadata.get('thumbnail_text','')}`")
        with col2:
            tags = metadata.get("tags", [])
            st.markdown("**SEO Tags:**")
            st.markdown(" ".join([f'<span class="news-pill">{t}</span>' for t in tags]), unsafe_allow_html=True)

        st.divider()

        # Duration estimate
        duration = estimate_duration_minutes(script)
        sections_count = len(sections)
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Est. Duration", f"{duration} min")
        col_b.metric("Word Count", str(len(script.split())))
        col_c.metric("Sections", str(sections_count))

        st.divider()

        # Full script viewer
        st.markdown("### 🎬 Full Script")
        st.markdown(script)

        st.divider()

        # Description
        if desc:
            st.markdown("### 📋 YouTube Description")
            st.text_area("Copy this description:", desc, height=300)

        # Downloads
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                "⬇️ Download Script (.md)",
                data=script,
                file_name=f"script_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
            )
        with col_dl2:
            if desc:
                st.download_button(
                    "⬇️ Download Description (.txt)",
                    data=desc,
                    file_name=f"description_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                    mime="text/plain",
                )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 — VIDEO
# ═══════════════════════════════════════════════════════════════════════════════
with tab_video:
    st.markdown("## 🎬 Generated Video")

    if not st.session_state["video_path"]:
        st.info("Run **Step 3** in the Pipeline tab to generate the video.")
        st.markdown("""
        ### What the video generator creates:
        - **One slide per script section** (1920×1080 PNG)
        - **TTS voiceover** per section using Microsoft Neural voices
        - **Combined MP4** with audio + slides synced
        - **YouTube thumbnail** (1280×720 JPEG)
        
        ### Requirements:
        ```
        pip install edge-tts moviepy Pillow
        ```
        
        ### Supported voices:
        | Voice | Style |
        |---|---|
        | `en-US-AndrewNeural` | Male, professional |
        | `en-US-JennyNeural` | Female, conversational |
        | `en-GB-RyanNeural` | British male |
        | `en-AU-WilliamNeural` | Australian male |
        """)
    else:
        video_path = st.session_state["video_path"]
        st.success(f"✅ Video generated: `{video_path}`")

        if os.path.exists(video_path):
            with open(video_path, "rb") as f:
                video_bytes = f.read()
            st.video(video_bytes)
            st.download_button(
                "⬇️ Download MP4",
                data=video_bytes,
                file_name=Path(video_path).name,
                mime="video/mp4",
            )

        # Show thumbnail if exists
        output_dir = Path(video_path).parent
        thumbs = list(output_dir.glob("thumbnail_*.jpg"))
        if thumbs:
            st.markdown("### 🖼️ Generated Thumbnail")
            st.image(str(thumbs[-1]), use_container_width=False, width=640)
            with open(str(thumbs[-1]), "rb") as f:
                st.download_button(
                    "⬇️ Download Thumbnail",
                    data=f.read(),
                    file_name=thumbs[-1].name,
                    mime="image/jpeg",
                )
