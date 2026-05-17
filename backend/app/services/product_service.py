"""Product catalogue access."""
from __future__ import annotations

from typing import Iterable

from app.data import PRODUCT_INDEX, PRODUCTS
from app.models import Product


class ProductService:
    @staticmethod
    def list_all() -> list[Product]:
        return list(PRODUCTS)

    @staticmethod
    def get(product_id: str) -> Product | None:
        return PRODUCT_INDEX.get(product_id)

    @staticmethod
    def get_many(product_ids: Iterable[str]) -> list[Product]:
        out: list[Product] = []
        seen: set[str] = set()
        for pid in product_ids:
            if pid in seen:
                continue
            seen.add(pid)
            p = PRODUCT_INDEX.get(pid)
            if p:
                out.append(p)
        return out

    @staticmethod
    def all_ids() -> list[str]:
        return list(PRODUCT_INDEX.keys())


product_service = ProductService()
