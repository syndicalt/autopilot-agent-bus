"""
Cloud jet — fallback to cloud LLMs when local confidence is too low.

Reads API keys from environment:
    OPENAI_API_KEY       → OpenAI GPT-4 / GPT-3.5
    ANTHROPIC_API_KEY    → Claude (future)

If no keys are configured, returns a low-confidence local fallback.
"""

import os
from typing import Any


def jet_classify(text: str, categories: list[str]) -> dict[str, Any]:
    """Classify text using a cloud LLM. Returns same shape as local classify."""
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        return _openai_classify(text, categories, openai_key)

    # No cloud keys available
    return {
        "category": categories[0] if categories else "Unknown",
        "confidence": 0.0,
        "source": "cloud_unavailable",
        "all_scores": {},
    }


def _openai_classify(text: str, categories: list[str], api_key: str) -> dict[str, Any]:
    import urllib.request
    import json

    prompt = (
        f"Classify the following text into exactly one of these categories: "
        f"{', '.join(categories)}.\n\n"
        f"Text: \"{text}\"\n\n"
        f"Respond with ONLY the category name, nothing else."
    )

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps({
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }).encode(),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode())
            content = data["choices"][0]["message"]["content"].strip()
            # Validate the response is one of our categories
            chosen = content if content in categories else categories[0]
            return {
                "category": chosen,
                "confidence": 0.85,
                "source": "cloud_openai",
                "all_scores": {chosen: 0.85},
            }
    except Exception as e:
        return {
            "category": categories[0] if categories else "Unknown",
            "confidence": 0.0,
            "source": "cloud_error",
            "error": str(e),
            "all_scores": {},
        }
