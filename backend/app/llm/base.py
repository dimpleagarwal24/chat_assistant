"""Abstract base class for swappable LLM providers."""
from __future__ import annotations

from abc import ABC, abstractmethod


class LLMError(Exception):
    """Raised when an LLM call fails irrecoverably."""


class BaseLLMProvider(ABC):
    """Minimal interface every provider must implement."""

    name: str = "base"

    @abstractmethod
    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.0,
    ) -> str:
        """Return a JSON-only string response."""

    @abstractmethod
    async def complete_text(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.3,
    ) -> str:
        """Return a free-form text response."""
