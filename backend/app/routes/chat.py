from fastapi import APIRouter, Depends, HTTPException, status

from app.llm.base import BaseLLMProvider
from app.llm.provider_factory import get_llm_provider
from app.models import ChatRequest, ChatResponse
from app.services import ChatService
from app.services.memory_service import memory_service
from app.utils import logger, sanitise_user_id


router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    provider: BaseLLMProvider = Depends(get_llm_provider),
) -> ChatResponse:
    user_id = sanitise_user_id(payload.user_id)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id is required",
        )

    service = ChatService(provider)
    try:
        return await service.handle(user_id, payload.message.strip())
    except Exception as exc:  # noqa: BLE001 — last-resort safety net
        logger.exception(f"chat handler crashed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal error processing chat",
        ) from exc


@router.post("/reset/{user_id}")
async def reset_memory(user_id: str) -> dict:
    """Clear the in-memory profile for a given user_id."""
    uid = sanitise_user_id(user_id)
    if not uid:
        raise HTTPException(status_code=400, detail="user_id is required")
    memory_service.reset(uid)
    return {"status": "ok", "user_id": uid}
