"""Deterministic eligibility engine. The LLM is NEVER involved here."""
from __future__ import annotations

from typing import Iterable

from app.models import EligibilityResult, Product


# Maps an eligibility constraint key to the user-profile field it requires.
_REQUIRED_FIELD = {
    "min_age": "age",
    "max_age": "age",
    "min_monthly_income": "monthly_income",
    "min_credit_score": "credit_score",
}


class EligibilityService:
    """Pure functions — no I/O, no LLM calls."""

    @staticmethod
    def required_fields(product: Product) -> list[str]:
        elig = product.eligibility
        fields: list[str] = []
        if elig.min_age is not None or elig.max_age is not None:
            fields.append("age")
        if elig.min_monthly_income is not None:
            fields.append("monthly_income")
        if elig.min_credit_score is not None:
            fields.append("credit_score")
        # Preserve order, dedupe
        return list(dict.fromkeys(fields))

    @classmethod
    def evaluate(cls, product: Product, profile: dict) -> EligibilityResult:
        missing: list[str] = []
        failed: list[str] = []
        elig = product.eligibility

        age = profile.get("age")
        income = profile.get("monthly_income")
        score = profile.get("credit_score")

        if elig.min_age is not None or elig.max_age is not None:
            if age is None:
                missing.append("age")
            else:
                if elig.min_age is not None and age < elig.min_age:
                    failed.append(f"age must be at least {elig.min_age}")
                if elig.max_age is not None and age > elig.max_age:
                    failed.append(f"age must be at most {elig.max_age}")

        if elig.min_monthly_income is not None:
            if income is None:
                missing.append("monthly_income")
            elif income < elig.min_monthly_income:
                failed.append(
                    f"monthly income must be at least ₹{elig.min_monthly_income:,}"
                )

        if elig.min_credit_score is not None:
            if score is None:
                missing.append("credit_score")
            elif score < elig.min_credit_score:
                failed.append(
                    f"credit score must be at least {elig.min_credit_score}"
                )

        eligible = not failed and not missing
        return EligibilityResult(
            product_id=product.id,
            product_name=product.name,
            eligible=eligible,
            failed_criteria=failed,
            missing_fields=missing,
        )

    @classmethod
    def evaluate_many(
        cls, products: Iterable[Product], profile: dict
    ) -> list[EligibilityResult]:
        return [cls.evaluate(p, profile) for p in products]


eligibility_service = EligibilityService()
