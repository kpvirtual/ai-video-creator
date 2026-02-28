"""
llm.py — Groq cloud LLM client (free tier).

Sign up for a free API key at: https://console.groq.com
No credit card required. Generous free limits (6000 tokens/min).
"""

import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")


def get_client(api_key: str | None = None) -> Groq:
    """Return a Groq client using the provided key or the one from .env."""
    key = api_key or os.getenv("GROQ_API_KEY", "")
    if not key or key == "your_key_here":
        raise ValueError(
            "GROQ_API_KEY is not set. "
            "Get a free key at https://console.groq.com and add it to .env "
            "or paste it in the sidebar."
        )
    return Groq(api_key=key)


def generate(
    system_prompt: str,
    user_prompt: str,
    api_key: str | None = None,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> str:
    """
    Call Groq and return the full response text (non-streaming).

    Args:
        system_prompt: Instruction for the model's persona/behaviour
        user_prompt:   The actual task content
        api_key:       Optional override for GROQ_API_KEY env var
        model:         Model ID (default: llama-3.3-70b-versatile)
        temperature:   Sampling temperature (0.0-1.0)
        max_tokens:    Maximum output tokens

    Returns:
        Model's text response as a string
    """
    client = get_client(api_key)
    chosen_model = model or DEFAULT_MODEL

    chat_completion = client.chat.completions.create(
        model=chosen_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return chat_completion.choices[0].message.content


def stream_generate(
    system_prompt: str,
    user_prompt: str,
    api_key: str | None = None,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
):
    """
    Call Groq with streaming and yield text chunks.

    Usage:
        for chunk in stream_generate(sys_p, usr_p):
            print(chunk, end="", flush=True)
    """
    client = get_client(api_key)
    chosen_model = model or DEFAULT_MODEL

    stream = client.chat.completions.create(
        model=chosen_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
