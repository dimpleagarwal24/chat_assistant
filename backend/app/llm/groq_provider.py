"""Groq provider — uses the OpenAI-compatible chat-completions API."""
from __future__ import annotations

import httpx

from app.config import get_settings
from app.llm.base import BaseLLMProvider, LLMError
from app.utils import logger


GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider(BaseLLMProvider):
    name = "groq"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.groq_api_key
        self.model = model or settings.model_name
        self.timeout = settings.llm_timeout
        if not self.api_key:
            logger.warning("GROQ_API_KEY is not set — Groq calls will fail.")

    async def _post(self, payload: dict) -> dict:
        if not self.api_key:
            raise LLMError("GROQ_API_KEY is not configured")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(GROQ_URL, headers=headers, json=payload)
            if resp.status_code >= 400:
                raise LLMError(f"Groq HTTP {resp.status_code}: {resp.text[:300]}")
            return resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Groq network error: {exc}") from exc

    def _extract(self, data: dict) -> str:
        try:
            return data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"Malformed Groq response: {exc}") from exc

    async def complete_json(self, *, system: str, user: str, temperature: float = 0.0) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        data = await self._post(payload)
        return self._extract(data)

    async def complete_text(self, *, system: str, user: str, temperature: float = 0.3) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
        }
        data = await self._post(payload)
        return self._extract(data)
