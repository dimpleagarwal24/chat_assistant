"""Factory + FastAPI dependency for the active LLM provider."""
from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.llm.base import BaseLLMProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.groq_provider import GroqProvider


@lru_cache
def _build_provider() -> BaseLLMProvider:
    name = (get_settings().llm_provider or "groq").lower().strip()
    if name == "gemini":
        return GeminiProvider()
    return GroqProvider()


def get_llm_provider() -> BaseLLMProvider:
    """FastAPI dependency. Tests override this with `app.dependency_overrides`."""
    return _build_provider()


def reset_provider_cache() -> None:
    """Clear the cached provider — used in tests."""
    _build_provider.cache_clear()
