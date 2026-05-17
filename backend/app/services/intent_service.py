"""LLM-driven intent + slot extraction. Output is validated by Pydantic."""
from __future__ import annotations

import json
import re

from app.llm.base import BaseLLMProvider, LLMError
from app.llm.prompts import INTENT_SYSTEM_PROMPT, build_intent_user_prompt
from app.models import IntentExtraction
from app.utils import logger


_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def _strip_to_json(text: str) -> str:
    """Robustly extract the first {...} block in case the model adds prose."""
    if not text:
        return "{}"
    text = text.strip()
    # Strip markdown code fences if present.
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    match = _JSON_BLOCK_RE.search(text)
    return match.group(0) if match else text


class IntentService:
    def __init__(self, provider: BaseLLMProvider) -> None:
        self.provider = provider

    async def extract(self, message: str, known_profile: dict) -> IntentExtraction:
        system = INTENT_SYSTEM_PROMPT
        user = build_intent_user_prompt(message, known_profile)

        try:
            raw = await self.provider.complete_json(system=system, user=user, temperature=0.0)
        except LLMError as exc:
            logger.error(f"intent extraction LLM failure: {exc}")
            return IntentExtraction()  # safe default → intent="other"

        cleaned = _strip_to_json(raw)
        try:
            payload = json.loads(cleaned)
            return IntentExtraction.model_validate(payload)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning(f"intent JSON parse failure: {exc} | raw={raw[:200]!r}")
            return IntentExtraction()
