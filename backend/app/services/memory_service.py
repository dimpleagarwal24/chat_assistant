"""Thin facade over the global memory store."""
from __future__ import annotations

from app.memory import memory_store
from app.utils import coerce_int


class MemoryService:
    @staticmethod
    def get_profile(user_id: str) -> dict:
        return memory_store.get(user_id)

    @staticmethod
    def merge_attributes(user_id: str, attrs: dict) -> dict:
        """Coerce + merge non-null attributes. Latest non-null value wins."""
        cleaned = {
            "age": coerce_int(attrs.get("age")),
            "monthly_income": coerce_int(attrs.get("monthly_income")),
            "credit_score": coerce_int(attrs.get("credit_score")),
        }
        cleaned = {k: v for k, v in cleaned.items() if v is not None}
        return memory_store.update(user_id, cleaned)

    @staticmethod
    def reset(user_id: str) -> None:
        memory_store.reset(user_id)


memory_service = MemoryService()
