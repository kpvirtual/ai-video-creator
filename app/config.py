"""
Configuration for AI Video Creator automation tool.
Defines company search terms for YouTube and news fetching.
"""

COMPANY_CONFIG = {
    "google": {
        "name": "Google",
        "search_terms": ["Google AI", "Google Gemini", "Google DeepMind"],
        "news_queries": ["Google AI news", "Google Gemini update", "Google DeepMind"],
    },
    "openai": {
        "name": "OpenAI",
        "search_terms": ["OpenAI", "ChatGPT", "GPT-4", "GPT-5"],
        "news_queries": ["OpenAI news", "ChatGPT update", "OpenAI GPT"],
    },
    "anthropic": {
        "name": "Anthropic",
        "search_terms": ["Anthropic Claude", "Anthropic AI"],
        "news_queries": ["Anthropic AI news", "Claude AI update", "Anthropic"],
    },
    "ollama": {
        "name": "Ollama",
        "search_terms": ["Ollama AI", "Ollama local LLM"],
        "news_queries": ["Ollama AI news", "Ollama open source LLM"],
    },
    "deepseek": {
        "name": "DeepSeek",
        "search_terms": ["DeepSeek AI", "DeepSeek R1", "DeepSeek model"],
        "news_queries": ["DeepSeek AI news", "DeepSeek model update"],
    },
}

# Maximum number of results to fetch per company per source
MAX_RESULTS_PER_COMPANY = 3

# Output directory for generated scripts and metadata
OUTPUT_DIR = "output"
