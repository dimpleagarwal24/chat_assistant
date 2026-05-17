"""Domain models for the catalog of financial products."""
from typing import List, Optional

from pydantic import BaseModel


class Eligibility(BaseModel):
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    min_monthly_income: Optional[int] = None
    min_credit_score: Optional[int] = None


class Product(BaseModel):
    id: str
    name: str
    description: str
    eligibility: Eligibility
    fees: str
    benefits: List[str]


class EligibilityResult(BaseModel):
    product_id: str
    product_name: str
    eligible: bool
    failed_criteria: List[str] = []
    missing_fields: List[str] = []
