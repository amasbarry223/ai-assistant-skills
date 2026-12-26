"""Route FastAPI. Brancher get_user_id sur l'authentification existante."""
import logging
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .llm import stream_chat

router = APIRouter()
SYSTEM_PROMPT = "À remplir d'après assistant-spec.md"
_hits: dict[str, list[float]] = {}  # une seule instance ; sinon Redis


async def augment(user_id: str, messages: list) -> list:
    return messages  # RAG : voir rag.py


def get_user_id() -> str:
    raise HTTPException(401, "Authentification non branchée")  # fermé par défaut


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class Body(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=20)


@router.post("/api/chat")
async def chat(body: Body, user: str = Depends(get_user_id)):
    now = time.monotonic()
    recent = [t for t in _hits.get(user, []) if now - t < 60]
    if len(recent) >= 10:
        raise HTTPException(429, "Trop de requêtes")
    _hits[user] = recent + [now]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [m.model_dump() for m in body.messages]
    try:
        messages = await augment(user, messages)
    except Exception:
        logging.exception("Recherche documentaire impossible")
        raise HTTPException(502, "Assistant indisponible")
    stream = stream_chat(os.environ["LLM_BASE_URL"], os.environ["LLM_MODEL"], messages,
                         os.getenv("LLM_API_KEY"))
    try:
        first = await anext(stream, "")
    except Exception:
        logging.exception("Appel LLM impossible")
        raise HTTPException(502, "Assistant indisponible")

    async def output():
        yield first
        async for text in stream:
            yield text

    return StreamingResponse(output(), media_type="text/plain; charset=utf-8")
