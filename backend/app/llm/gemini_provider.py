"""Google Gemini provider (free tier).

Uses the v1beta `generateContent` REST endpoint so we don't need an extra SDK.
"""
from __future__ import annotations

import json

import httpx

from app.config import get_settings
from app.llm.base import BaseLLMProvider, LLMError
from app.utils import logger


BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key
        # If the user left MODEL_NAME pointing at a Groq model, fall back to a
        # sensible Gemini default.
        chosen = model or settings.model_name
        self.model = chosen if chosen.startswith("gemini") else "gemini-1.5-flash"
        self.timeout = settings.llm_timeout
        if not self.api_key:
            logger.warning("GEMINI_API_KEY is not set — Gemini calls will fail.")

    async def _generate(self, *, system: str, user: str, temperature: float, json_mode: bool) -> str:
        if not self.api_key:
            raise LLMError("GEMINI_API_KEY is not configured")

        url = f"{BASE}/{self.model}:generateContent?key={self.api_key}"
        generation_config: dict = {"temperature": temperature}
        if json_mode:
            generation_config["response_mime_type"] = "application/json"

        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": generation_config,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                raise LLMError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
            data = resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Gemini network error: {exc}") from exc

        try:
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
            return text
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"Malformed Gemini response: {json.dumps(data)[:300]}") from exc

    async def complete_json(self, *, system: str, user: str, temperature: float = 0.0) -> str:
        return await self._generate(system=system, user=user, temperature=temperature, json_mode=True)

    async def complete_text(self, *, system: str, user: str, temperature: float = 0.3) -> str:
        return await self._generate(system=system, user=user, temperature=temperature, json_mode=False)
