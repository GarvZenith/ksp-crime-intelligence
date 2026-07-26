"""LLM provider abstraction.

Selected via env var KSP_AI_PROVIDER: "mock" (default) | "ollama" | "anthropic".

Design goal — DEMO NEVER FAILS: every provider error falls back to the
deterministic MockProvider, so AI features always return something sensible
even with no network, no API key, and no local model.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod

from app.core import config

try:  # optional — only needed for ollama/anthropic providers
    import httpx
except ImportError:  # pragma: no cover
    httpx = None


class LLMProvider(ABC):
    @abstractmethod
    def complete(self, system: str, prompt: str, max_tokens: int = 700) -> str: ...


class MockProvider(LLMProvider):
    """Deterministic template-based responses.

    The prompt builders in summary.py embed a pre-computed 'FACTS' JSON block;
    the mock renders those facts into readable prose — so even the mock output
    is data-driven and truthful, just not generative.
    """

    def complete(self, system: str, prompt: str, max_tokens: int = 700) -> str:
        start = prompt.find("<FACTS>")
        end = prompt.find("</FACTS>")
        if start == -1 or end == -1:
            return "Analysis unavailable in offline mode."
        facts = json.loads(prompt[start + 7:end])
        return facts.get("_mock_rendering", "Analysis unavailable.")


class OllamaProvider(LLMProvider):
    def complete(self, system: str, prompt: str, max_tokens: int = 700) -> str:
        r = httpx.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={"model": config.OLLAMA_MODEL, "system": system, "prompt": prompt,
                  "stream": False, "options": {"num_predict": max_tokens}},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["response"].strip()


class AnthropicProvider(LLMProvider):
    def complete(self, system: str, prompt: str, max_tokens: int = 700) -> str:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": config.ANTHROPIC_API_KEY,
                     "anthropic-version": "2023-06-01"},
            json={"model": config.ANTHROPIC_MODEL, "max_tokens": max_tokens,
                  "system": system,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["content"][0]["text"].strip()


_PROVIDERS = {"mock": MockProvider, "ollama": OllamaProvider, "anthropic": AnthropicProvider}
_fallback = MockProvider()


def get_provider() -> LLMProvider:
    return _PROVIDERS.get(config.AI_PROVIDER, MockProvider)()


def safe_complete(system: str, prompt: str, max_tokens: int = 700) -> tuple[str, str]:
    """Returns (text, provider_used). Falls back to mock on ANY error."""
    provider = get_provider()
    try:
        return provider.complete(system, prompt, max_tokens), config.AI_PROVIDER
    except Exception:
        return _fallback.complete(system, prompt, max_tokens), "mock-fallback"
