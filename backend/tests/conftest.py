"""Shared pytest fixtures.

Tests use a fully deterministic FakeLLMProvider — no network calls. The fake
implements the two LLM behaviours the system needs:

1. complete_json — return an intent-extraction JSON object built from a
   simple rule-based parser of the user message. Tests can also enqueue
   specific responses via `fake_llm.queue_intent({...})`.
2. complete_text — echoes a deterministic string derived from the FACTS
   payload so tests can assert grounded behaviour.
"""
from __future__ import annotations

import json
import re
from collections import deque

import pytest
from fastapi.testclient import TestClient

from app.llm.base import BaseLLMProvider
from app.llm.provider_factory import get_llm_provider
from app.main import app as fastapi_app
from app.memory import memory_store


# ----------------------------- Fake LLM ------------------------------------


PRODUCT_KEYWORDS = {
    "travel_card": ["travel", "travel card", "travel credit"],
    "cashback_card": ["cashback", "cash back"],
    "personal_loan": ["loan", "personal loan"],
}


OUT_OF_SCOPE_KEYWORDS = [
    "stock", "stocks", "crypto", "bitcoin", "ethereum", "mutual fund",
    "tax", "taxes", "mortgage", "home loan", "car loan", "invest",
    "investment", "credit repair", "insurance",
]


def _extract_int(pattern: str, text: str) -> int | None:
    """Find a number near a labelled phrase."""
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).replace(",", "").replace("_", "").lower()
    # "60k" / "1.2 lakh" handling
    if raw.endswith("k"):
        try:
            return int(float(raw[:-1]) * 1000)
        except ValueError:
            return None
    if "lakh" in raw or "lac" in raw:
        num = re.search(r"[\d.]+", raw)
        if num:
            try:
                return int(float(num.group(0)) * 100000)
            except ValueError:
                return None
        return None
    try:
        return int(float(raw))
    except ValueError:
        return None


def _rule_based_extract(message: str) -> dict:
    msg = message.lower()

    # Out-of-scope wins early
    if any(kw in msg for kw in OUT_OF_SCOPE_KEYWORDS):
        return {
            "intent": "out_of_scope",
            "products": [],
            "user_attributes": {"age": None, "monthly_income": None, "credit_score": None},
        }

    products = []
    for pid, kws in PRODUCT_KEYWORDS.items():
        if any(kw in msg for kw in kws):
            products.append(pid)

    # Attribute extraction
    age = _extract_int(r"\bage\s*(?:is|=|:)?\s*(\d{1,3})\b", message)
    if age is None:
        age = _extract_int(r"\bi(?:'m| am)\s+(\d{1,3})\b", message)
    if age is None:
        age = _extract_int(r"\b(\d{1,3})\s*(?:years?\s*old|yo)\b", message)

    income = _extract_int(
        r"(?:income|salary|earn|make)[^\d]{0,20}(?:is\s*|of\s*|=\s*|:\s*)?₹?\$?\s*"
        r"([\d.,]+\s*(?:k|lakh|lac)?)",
        message,
    )

    score = _extract_int(
        r"(?:credit\s*score|cibil)[^\d]{0,20}(?:is\s*|of\s*|=\s*|:\s*)?(\d{3,4})",
        message,
    )

    # Intent
    if any(w in msg for w in ["compare", "vs", "versus", "difference"]):
        intent = "product_compare"
        if not products:
            products = ["travel_card", "cashback_card", "personal_loan"]
    elif any(w in msg for w in ["fee", "annual fee", "charges", "cost"]):
        intent = "fee_lookup"
    elif any(w in msg for w in ["eligible", "qualify", "can i get", "am i"]):
        intent = "eligibility_check"
    elif any(w in msg for w in ["recommend", "suggest", "which card", "what should", "best for me"]):
        intent = "recommendation"
    elif any(w in msg for w in ["hello", "hi ", "hey", "hi!", "hi.", "hi"]) and len(msg.split()) <= 3:
        intent = "greeting"
    elif products and not (age or income or score):
        intent = "product_info"
    elif age or income or score:
        intent = "provide_info"
    else:
        intent = "other"

    return {
        "intent": intent,
        "products": products,
        "user_attributes": {
            "age": age,
            "monthly_income": income,
            "credit_score": score,
        },
    }


class FakeLLMProvider(BaseLLMProvider):
    name = "fake"

    def __init__(self) -> None:
        self._intent_queue: deque[dict] = deque()
        self._text_queue: deque[str] = deque()
        self.calls_json: list[dict] = []
        self.calls_text: list[dict] = []

    def queue_intent(self, payload: dict) -> None:
        self._intent_queue.append(payload)

    def queue_text(self, text: str) -> None:
        self._text_queue.append(text)

    async def complete_json(self, *, system, user, temperature: float = 0.0) -> str:
        self.calls_json.append({"system": system, "user": user, "temperature": temperature})
        if self._intent_queue:
            payload = self._intent_queue.popleft()
        else:
            # Pull the most-recent "User message:" line and rule-extract.
            m = re.search(r"User message:\s*(.+?)\s*$", user, re.DOTALL)
            text = m.group(1).strip() if m else ""
            payload = _rule_based_extract(text)
        return json.dumps(payload)

    async def complete_text(self, *, system, user, temperature: float = 0.3) -> str:
        self.calls_text.append({"system": system, "user": user, "temperature": temperature})
        if self._text_queue:
            return self._text_queue.popleft()

        # Build a deterministic grounded reply from FACTS so tests can assert on it.
        m = re.search(r"FACTS \(.*?\):\s*(\{.*?\})\s*User's latest", user, re.DOTALL)
        if not m:
            return "OK."
        try:
            facts = json.loads(m.group(1))
        except json.JSONDecodeError:
            return "OK."

        if facts.get("out_of_scope"):
            return (
                "I can only help with Travel Credit Card, Cashback Credit Card, "
                "and Personal Loan."
            )

        missing = facts.get("missing_fields") or []
        if facts.get("requires_more_info") and missing:
            return "Could you share your " + ", ".join(missing) + "?"

        results = facts.get("eligibility_results") or []
        if results:
            eligible = [r["product_name"] for r in results if r["eligible"]]
            not_eligible = [r for r in results if not r["eligible"]]
            chunks = []
            if eligible:
                chunks.append("You qualify for: " + ", ".join(eligible) + ".")
            for r in not_eligible:
                if r["failed_criteria"]:
                    chunks.append(
                        f"Not eligible for {r['product_name']}: "
                        + "; ".join(r["failed_criteria"]) + "."
                    )
            if chunks:
                return " ".join(chunks)

        focus = facts.get("products_in_focus") or []
        if focus:
            return " ".join(f"{p['name']} — {p['fees']}." for p in focus)

        return "How can I help you with our cards or personal loan?"


# ----------------------------- Fixtures ------------------------------------


@pytest.fixture
def fake_llm() -> FakeLLMProvider:
    return FakeLLMProvider()


@pytest.fixture
def client(fake_llm: FakeLLMProvider):
    # Always start each test with a clean memory store.
    memory_store.reset_all()
    fastapi_app.dependency_overrides[get_llm_provider] = lambda: fake_llm
    try:
        with TestClient(fastapi_app) as c:
            yield c
    finally:
        fastapi_app.dependency_overrides.clear()
        memory_store.reset_all()
