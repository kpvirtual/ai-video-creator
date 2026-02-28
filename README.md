# AI Video Creator

An automation tool that fetches AI-related videos from YouTube and news from major LLM companies (Google, OpenAI, Anthropic, Ollama, DeepSeek, Gemini), then generates video scripts using OpenAI.

## Features

- Fetches recent YouTube videos for major LLM companies using the YouTube Data API
- Fetches recent news articles using NewsAPI
- Generates engaging video scripts using OpenAI's GPT models
- Saves metadata (videos + articles) and scripts to an output directory

## Supported Companies

| Key | Company |
|-----|---------|
| `google` | Google (AI / DeepMind / Gemini) |
| `openai` | OpenAI (ChatGPT / GPT-4) |
| `anthropic` | Anthropic (Claude) |
| `ollama` | Ollama |
| `deepseek` | DeepSeek |

## Requirements

- Python 3.10+
- A [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) key
- An [OpenAI API key](https://platform.openai.com/api-keys)
- *(Optional)* A [NewsAPI key](https://newsapi.org/) for news fetching

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set the following environment variables before running:

```bash
export YOUTUBE_API_KEY="your-youtube-api-key"
export OPENAI_API_KEY="your-openai-api-key"
export NEWS_API_KEY="your-news-api-key"   # optional
```

## Usage

Run the full pipeline for all companies:

```bash
cd app
python app.py
```

Run for specific companies only:

```bash
cd app
python app.py openai anthropic
```

## Output

Generated files are saved to the `output/` directory:

- `output/metadata.json` — raw video and news metadata for all companies
- `output/<company>_script.txt` — generated video script for each company

## Project Structure

```
app/
├── __init__.py
├── config.py           # COMPANY_CONFIG and global settings
├── youtube_fetcher.py  # YouTube Data API integration
├── news_fetcher.py     # NewsAPI integration
├── script_generator.py # OpenAI script generation
└── app.py              # Main orchestration entry point
requirements.txt
README.md
```
