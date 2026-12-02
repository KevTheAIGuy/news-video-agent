"""Thin wrapper for Claude API access with OpenRouter fallback."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .config import get_settings
from .log import get_logger

log = get_logger(__name__)

MODEL = "claude-sonnet-4-6"  # per env: "Sonnet 4.6: 'claude-sonnet-4-6'"
OPENROUTER_MODEL = "anthropic/claude-sonnet-4.6"


def _have(key: str) -> bool:
    return bool(os.getenv(key, "").strip())


def call_claude(
    system: str,
    user: str,
    max_tokens: int = 2000,
    temperature: float = 0.6,
) -> str:
    """Returns the assistant's text content. Tries Anthropic SDK first, then OpenRouter."""
    s = get_settings()

    if _have("ANTHROPIC_API_KEY"):
        # Use anthropic SDK
        try:
            from anthropic import Anthropic
            client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
            resp = client.messages.create(
                model=MODEL,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            parts = []
            for block in resp.content:
                if getattr(block, "type", None) == "text":
                    parts.append(block.text)
            return "".join(parts).strip()
        except Exception as e:
            log.warning(f"Anthropic SDK failed ({e}); falling back to OpenRouter if available")

    if _have("OPENROUTER_API_KEY"):
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/KevTheAIGuy/news-video-agent",
            "X-Title": "ainews",
        }
        body = {
            "model": OPENROUTER_MODEL,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        with httpx.Client(timeout=120.0) as c:
            r = c.post(url, headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
        return data["choices"][0]["message"]["content"].strip()

    raise RuntimeError("No LLM API key available (neither ANTHROPIC_API_KEY nor OPENROUTER_API_KEY).")


def call_claude_json(system: str, user: str, max_tokens: int = 2000,
                     temperature: float = 0.4) -> Any:
    """Same but parses JSON. Strips ```json fences if present."""
    raw = call_claude(system, user, max_tokens, temperature)
    raw = raw.strip()
    if raw.startswith("```"):
        # strip first and last fence lines
        lines = raw.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        raw = "\n".join(lines).strip()
    return json.loads(raw)
