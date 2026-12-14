from fastapi import APIRouter, HTTPException

from app.brewbuddy import baseline, optimized
from app.schemas import BaselineChatRequest, ChatResponse, OptimizedChatRequest

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/baseline", response_model=ChatResponse)
def chat_baseline(payload: BaselineChatRequest):
    try:
        return baseline.answer(payload.question)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/optimized", response_model=ChatResponse)
def chat_optimized(payload: OptimizedChatRequest):
    try:
        return optimized.answer(payload.question, country=payload.country)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
