"""Builds the grounded facts payload and asks the LLM for a natural reply."""
from __future__ import annotations

from typing import Any

from app.llm.base import BaseLLMProvider, LLMError
from app.llm.prompts import RESPONSE_SYSTEM_PROMPT, build_response_user_prompt
from app.utils import logger


class ResponseService:
    def __init__(self, provider: BaseLLMProvider) -> None:
        self.provider = provider

    async def generate(self, facts: dict[str, Any], message: str, fallback: str) -> str:
        """Return a free-text reply. On any LLM failure, return `fallback`."""
        try:
            text = await self.provider.complete_text(
                system=RESPONSE_SYSTEM_PROMPT,
                user=build_response_user_prompt(facts, message),
                temperature=0.2,
            )
            text = (text or "").strip()
            return text or fallback
        except LLMError as exc:
            logger.error(f"response LLM failure: {exc}")
            return fallback
