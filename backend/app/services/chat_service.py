"""Chat orchestration.

Flow:
  1. Load the user's stored profile (memory).
  2. LLM #1 — extract intent + slots from the latest message.
  3. Merge any new slots into memory (latest non-null wins).
  4. Deterministically:
       - resolve which products are relevant
       - compute eligibility
       - compute missing required fields
       - enforce out-of-scope policy
  5. Build a "FACTS" payload — the ONLY truth the response LLM may see.
  6. LLM #2 — generate the natural-language reply, grounded in FACTS.
  7. Return a structured ChatResponse.
"""
from __future__ import annotations

from typing import Any

from app.data import PRODUCT_NAMES
from app.llm.base import BaseLLMProvider
from app.models import ChatResponse, EligibilityResult, IntentExtraction, Product
from app.services.eligibility_service import EligibilityService, eligibility_service
from app.services.intent_service import IntentService
from app.services.memory_service import memory_service
from app.services.product_service import product_service
from app.services.response_service import ResponseService
from app.utils import logger


OUT_OF_SCOPE_REPLY = (
    "I can only help with our listed financial products: "
    "Travel Credit Card, Cashback Credit Card, and Personal Loan. "
    "Could I help you explore one of those?"
)


class ChatService:
    def __init__(self, provider: BaseLLMProvider) -> None:
        self.provider = provider
        self.intent = IntentService(provider)
        self.response = ResponseService(provider)

    # ---------- public ----------

    async def handle(self, user_id: str, message: str) -> ChatResponse:
        profile_before = memory_service.get_profile(user_id)

        extraction = await self.intent.extract(message, profile_before)
        logger.info(
            f"user={user_id} intent={extraction.intent} "
            f"products={extraction.products} attrs={extraction.user_attributes.model_dump()}"
        )

        profile = memory_service.merge_attributes(
            user_id, extraction.user_attributes.model_dump()
        )

        # ---------- out-of-scope short-circuit ----------
        if extraction.intent == "out_of_scope":
            facts = {
                "out_of_scope": True,
                "products_allowed": PRODUCT_NAMES,
            }
            reply = await self.response.generate(facts, message, OUT_OF_SCOPE_REPLY)
            return ChatResponse(
                reply=reply,
                matched_products=[],
                requires_more_info=False,
                missing_fields=[],
            )

        # ---------- resolve target products ----------
        target_products = self._resolve_targets(extraction, profile)

        # ---------- deterministic eligibility ----------
        eligibility_results: list[EligibilityResult] = (
            eligibility_service.evaluate_many(target_products, profile)
            if target_products
            else []
        )

        missing_fields = self._aggregate_missing(target_products, eligibility_results)
        requires_more_info = bool(missing_fields) and extraction.intent in {
            "eligibility_check",
            "recommendation",
            "provide_info",
        }

        matched_products = self._matched_products(
            extraction, eligibility_results, target_products
        )

        facts = self._build_facts(
            extraction=extraction,
            profile=profile,
            target_products=target_products,
            eligibility_results=eligibility_results,
            missing_fields=missing_fields,
            requires_more_info=requires_more_info,
        )

        fallback = self._fallback_reply(
            extraction, target_products, eligibility_results, missing_fields
        )
        reply = await self.response.generate(facts, message, fallback)

        return ChatResponse(
            reply=reply,
            matched_products=matched_products,
            requires_more_info=requires_more_info,
            missing_fields=missing_fields,
        )

    # ---------- helpers ----------

    @staticmethod
    def _resolve_targets(extraction: IntentExtraction, profile: dict) -> list[Product]:
        """Decide which products the turn is about."""
        explicit = product_service.get_many(extraction.products)
        if explicit:
            return explicit

        if extraction.intent in {"recommendation", "eligibility_check", "provide_info"}:
            # Consider the whole catalogue.
            return product_service.list_all()

        if extraction.intent == "product_compare":
            return product_service.list_all()

        return []  # greeting / other / fee_lookup without a referenced product

    @staticmethod
    def _aggregate_missing(
        target_products: list[Product],
        results: list[EligibilityResult],
    ) -> list[str]:
        """Union of missing fields across all targeted products, in stable order."""
        if not target_products:
            return []

        # If every targeted product is already eligible OR has only failed_criteria
        # (i.e. user has supplied all needed info), nothing is missing.
        any_missing = any(r.missing_fields for r in results)
        if not any_missing:
            return []

        ordered: list[str] = []
        for field in ("age", "monthly_income", "credit_score"):
            for r in results:
                if field in r.missing_fields and field not in ordered:
                    ordered.append(field)
                    break
        return ordered

    @staticmethod
    def _matched_products(
        extraction: IntentExtraction,
        results: list[EligibilityResult],
        targets: list[Product],
    ) -> list[str]:
        """Products the assistant is talking about in this turn.

        - For eligibility/recommendation: only those the user QUALIFIES for.
        - For info/compare/fee_lookup with explicit refs: the referenced products.
        - Otherwise: empty.
        """
        intent = extraction.intent

        if intent in {"eligibility_check", "recommendation"}:
            return [r.product_id for r in results if r.eligible]

        if intent in {"product_info", "product_compare", "fee_lookup"}:
            return [p.id for p in targets]

        if intent == "provide_info":
            return [r.product_id for r in results if r.eligible]

        return []

    @staticmethod
    def _build_facts(
        *,
        extraction: IntentExtraction,
        profile: dict,
        target_products: list[Product],
        eligibility_results: list[EligibilityResult],
        missing_fields: list[str],
        requires_more_info: bool,
    ) -> dict[str, Any]:
        """Build the grounded FACTS payload for the response LLM."""
        return {
            "intent": extraction.intent,
            "out_of_scope": False,
            "user_profile": profile,
            "products_allowed": PRODUCT_NAMES,
            "products_in_focus": [
                {
                    "id": p.id,
                    "name": p.name,
                    "description": p.description,
                    "fees": p.fees,
                    "benefits": p.benefits,
                    "eligibility": p.eligibility.model_dump(exclude_none=True),
                    "required_fields_for_eligibility": EligibilityService.required_fields(p),
                }
                for p in target_products
            ],
            "eligibility_results": [r.model_dump() for r in eligibility_results],
            "missing_fields": missing_fields,
            "requires_more_info": requires_more_info,
        }

    @staticmethod
    def _fallback_reply(
        extraction: IntentExtraction,
        targets: list[Product],
        results: list[EligibilityResult],
        missing: list[str],
    ) -> str:
        """Deterministic reply used when the LLM call fails."""
        if extraction.intent == "greeting":
            return (
                "Hi! I can help you with the Travel Credit Card, Cashback Credit "
                "Card, and Personal Loan. What would you like to know?"
            )

        if missing:
            fields = ", ".join(missing)
            return f"To help further, could you share your {fields}?"

        if extraction.intent in {"eligibility_check", "recommendation", "provide_info"} and results:
            eligible = [r.product_name for r in results if r.eligible]
            not_eligible = [r for r in results if not r.eligible]
            parts = []
            if eligible:
                parts.append("You qualify for: " + ", ".join(eligible) + ".")
            for r in not_eligible:
                if r.failed_criteria:
                    parts.append(
                        f"Not eligible for {r.product_name}: "
                        + "; ".join(r.failed_criteria)
                        + "."
                    )
            return " ".join(parts) if parts else "I couldn't find a matching product yet."

        if extraction.intent == "fee_lookup" and targets:
            return " ".join(f"{p.name}: {p.fees}." for p in targets)

        if extraction.intent in {"product_info", "product_compare"} and targets:
            return " ".join(f"{p.name} — {p.description}" for p in targets)

        return (
            "I can help with the Travel Credit Card, Cashback Credit Card, and "
            "Personal Loan. What would you like to explore?"
        )
