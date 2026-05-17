"""Pydantic models for structured LLM outputs."""
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


VALID_INTENTS = {
    "greeting",
    "recommendation",
    "product_info",
    "product_compare",
    "fee_lookup",
    "eligibility_check",
    "provide_info",
    "out_of_scope",
    "other",
}


class UserAttributes(BaseModel):
    age: Optional[int] = None
    monthly_income: Optional[int] = None
    credit_score: Optional[int] = None


class IntentExtraction(BaseModel):
    """Schema enforced on the output of the intent-extraction LLM call."""

    intent: str = "other"
    products: List[str] = Field(default_factory=list)
    user_attributes: UserAttributes = Field(default_factory=UserAttributes)

    @field_validator("intent")
    @classmethod
    def _validate_intent(cls, v: str) -> str:
        v = (v or "other").lower().strip()
        return v if v in VALID_INTENTS else "other"
