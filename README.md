# 🎬 AI Video Creator

Automated pipeline that monitors the latest AI/LLM news and YouTube trends, then generates a complete video — **script**, **TTS voiceover**, **slide visuals**, and **exported MP4**.

## Covered Companies

| Company        | Models Tracked                       |
| -------------- | ------------------------------------ |
| **OpenAI**     | GPT-4o, GPT-5, o3                    |
| **Anthropic**  | Claude 3, Claude Opus                |
| **Google**     | Gemini Ultra, Gemini Flash, DeepMind |
| **DeepSeek**   | V3, R1                               |
| **Ollama**     | Local LLM updates                    |
| **Meta**       | Llama 3, Llama 4                     |
| **Mistral AI** | Mistral Large, Mixtral               |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Streamlit UI (app.py)                   │
└───────────┬──────────────┬──────────────┬───────────────────┘
            │              │              │
   ┌────────▼──────┐ ┌─────▼──────┐ ┌────▼──────────────┐
   │ news_fetcher  │ │ youtube_   │ │  script_generator  │
   │               │ │ fetcher    │ │  (Groq LLM)        │
   │ • Google News │ │            │ │  • Metadata/title  │
   │ • Blog RSS    │ │ • yt-dlp   │ │  • Full script     │
   │ • HackerNews  │ │ • YT API   │ │  • YT description  │
   │ • NewsAPI     │ │ • Scraper  │ │                    │
   └───────────────┘ └────────────┘ └────────────────────┘
                                            │
                               ┌────────────▼────────────┐
                               │    video_creator.py      │
                               │  • Script parser         │
                               │  • edge-tts (TTS audio)  │
                               │  • Pillow (slide images) │
                               │  • moviepy (MP4 export)  │
                               │  • Thumbnail generator   │
                               └─────────────────────────┘
```

---

## Quick Start

### 1. Install dependencies

```bash
cd ai-video-creator
pip install -r requirements.txt
```

> **Note:** FFmpeg is required for video export.
>
> - **Windows:** `winget install ffmpeg` or download from https://ffmpeg.org
> - **Mac:** `brew install ffmpeg`
> - **Linux:** `apt install ffmpeg`

### 2. Set up API keys

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY (required, free at console.groq.com)
```

### 3. Run

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501)

---

## API Keys

| Key               | Required    | Where to get                                             |
| ----------------- | ----------- | -------------------------------------------------------- |
| `GROQ_API_KEY`    | ✅ Required | [console.groq.com](https://console.groq.com) (free)      |
| `YOUTUBE_API_KEY` | Optional    | [Google Cloud Console](https://console.cloud.google.com) |
| `NEWS_API_KEY`    | Optional    | [newsapi.org](https://newsapi.org/register) (free tier)  |

> **Free operation:** Only `GROQ_API_KEY` is required. YouTube uses `yt-dlp` without a key, and News uses Google News RSS + HackerNews (no key needed).

---

## Pipeline Steps

### Step 1 — Fetch News & Videos

- Scrapes Google News RSS for each AI company
- Fetches official company blog RSS feeds
- Searches HackerNews for last 7 days
- Searches YouTube via yt-dlp or YouTube Data API

### Step 2 — Generate Script

Sends all fetched content to **Groq LLM** (llama-3.3-70b) and generates:

- **Video title** and SEO tags
- **Structured script** (~900-1200 words, ~8 minutes)
- **YouTube description** with timestamps

### Step 3 — Create Video

- Parses script into sections (HOOK, INTRO, SEGMENTs, BIG PICTURE, OUTRO)
- Generates **TTS voiceover** per section using Microsoft Neural voices (edge-tts)
- Creates **1920×1080 slide images** per section with Pillow
- Combines into **final MP4** using moviepy
- Generates **YouTube thumbnail** (1280×720)

---

## Docker

```bash
cp .env.example .env
# Add your GROQ_API_KEY to .env
docker-compose up --build
```

Access at [http://localhost:8502](http://localhost:8502)

---

## Output Files

All outputs saved to `output/` directory:

```
output/
  ai_news_20261201_143022.mp4    ← Final video
  thumbnail_20261201_143022.jpg  ← YouTube thumbnail
```

---

## Project Structure

```
ai-video-creator/
  app.py               ← Streamlit UI
  youtube_fetcher.py   ← YouTube video discovery
  news_fetcher.py      ← AI company news aggregation
  script_generator.py  ← LLM-powered script generation
  video_creator.py     ← TTS + slides + MP4 export
  requirements.txt
  Dockerfile
  docker-compose.yml
  .env.example
  output/              ← Generated videos & thumbnails
```
