"""Public HTTP API contract."""
from typing import List

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str
    matched_products: List[str] = Field(default_factory=list)
    requires_more_info: bool = False
    missing_fields: List[str] = Field(default_factory=list)
