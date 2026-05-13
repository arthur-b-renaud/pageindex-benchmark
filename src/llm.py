"""Single OpenRouter entry point.

Why one wrapper: every LLM call in the repo, direct or via PageIndex, must
share the same key, base URL, and usage accounting. A second client would
silently drift on pricing and headers.
"""

from __future__ import annotations

import time
from typing import Any

from openai import OpenAI

from src.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        if not OPENROUTER_API_KEY:
            raise RuntimeError("OPENROUTER_API_KEY not set. Copy .env.example to .env and fill it.")
        _client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENROUTER_BASE_URL)
    return _client


def complete(model: str, messages: list[dict], **kwargs: Any) -> tuple[str, dict]:
    """Run a chat completion via OpenRouter.

    Returns (response_text, usage_dict). usage_dict has prompt_tokens,
    completion_tokens, total_tokens, cost_usd, latency_s, model.
    """
    client = _get_client()
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        extra_headers={"HTTP-Referer": "https://github.com/arthur-b-renaud/pageindex-benchmark"},
        **kwargs,
    )
    latency = time.perf_counter() - t0

    text = resp.choices[0].message.content or ""
    usage = resp.usage.model_dump() if resp.usage else {}
    # OpenRouter returns cost in `usage` under non-standard keys; pull what's available.
    cost = float(getattr(resp, "cost", 0.0) or usage.get("cost", 0.0) or 0.0)

    return text, {
        "model": model,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
        "cost_usd": cost,
        "latency_s": latency,
    }
