"""POST /api/ask — the Qubot surface (v3 §3.1, §13).

Inherits the EXISTING require_api_key dependency and slowapi rate limit already used by the
toy copilot it replaces (auth is free in this codebase; we reuse, not rebuild). Calls the
single agent.answer() entry point — identical routing to CLI and digest.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address

from src.config import settings
from src.qubot.agent import answer
from src.qubot.schemas import QubotAnswer
from src.security import require_api_key, validate_question

router = APIRouter(prefix="/api", tags=["qubot"])
limiter = Limiter(key_func=get_remote_address)


class AskRequest(BaseModel):
    question: str


@router.post("/ask", response_model=QubotAnswer, dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_copilot)
def ask(request: Request, payload: AskRequest) -> QubotAnswer:
    question = validate_question(payload.question)
    return answer(question, surface="api")
