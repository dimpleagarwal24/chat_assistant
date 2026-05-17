"""Hard-coded catalogue. Treat as the single source of truth — do NOT modify."""
from app.models.product_models import Eligibility, Product


PRODUCTS: list[Product] = [
    Product(
        id="travel_card",
        name="Travel Credit Card",
        description=(
            "Useful for frequent travellers. Offers airport lounge access, "
            "reward points on flights, travel insurance, and low forex markup."
        ),
        eligibility=Eligibility(min_age=21, max_age=60, min_monthly_income=50000),
        fees="Annual fee ₹2,999",
        benefits=[
            "4 lounge visits per quarter",
            "5x rewards on flights",
            "Travel insurance",
            "1% forex markup",
        ],
    ),
    Product(
        id="cashback_card",
        name="Cashback Credit Card",
        description=(
            "Useful for online shopping, groceries, bill payments, and daily spends."
        ),
        eligibility=Eligibility(min_age=21, max_age=60, min_monthly_income=30000),
        fees="Annual fee ₹999",
        benefits=[
            "5% cashback online",
            "1% cashback offline",
            "Fuel surcharge waiver",
        ],
    ),
    Product(
        id="personal_loan",
        name="Personal Loan",
        description="Useful for short-term cash needs. No collateral required.",
        eligibility=Eligibility(min_monthly_income=40000, min_credit_score=700),
        fees="Processing fee 1.5%",
        benefits=["Instant approval", "Flexible tenure", "No collateral"],
    ),
]


PRODUCT_INDEX: dict[str, Product] = {p.id: p for p in PRODUCTS}
PRODUCT_NAMES: list[str] = [p.name for p in PRODUCTS]
