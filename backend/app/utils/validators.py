"""Light-weight input validators and coercion helpers."""
from typing import Optional


def coerce_int(value) -> Optional[int]:
    """Best-effort conversion to int. Returns None on failure or non-positive
    sentinel values that the LLM may emit (-1, 0)."""
    if value is None:
        return None
    if isinstance(value, bool):  # bool is an int subclass — reject
        return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    if n <= 0:
        return None
    return n


def sanitise_user_id(user_id: str) -> str:
    """Strip control chars / whitespace from a user id."""
    return "".join(ch for ch in user_id.strip() if ch.isprintable())
