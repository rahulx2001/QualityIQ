"""POST /api/ask — the Qubot surface (v3 §3.1, §13)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address

from src.api.qubot_public import QubotAnswerPublic, to_public
from src.config import settings
from src.qubot.agent import answer, answer_followup_from_plan
from src.qubot.plan_store import get_plan, register_answer
from src.security import require_api_key, validate_question

router = APIRouter(prefix="/api", tags=["qubot"])
limiter = Limiter(key_func=get_remote_address)


class AskRequest(BaseModel):
    question: str


class FollowupRequest(BaseModel):
    plan_id: str
    followup: str


@router.post("/ask", response_model=QubotAnswerPublic, dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_copilot)
def ask(request: Request, payload: AskRequest) -> QubotAnswerPublic:
    question = validate_question(payload.question)
    ans = answer(question, surface="api")
    pid = register_answer(ans)
    return to_public(ans, plan_id=pid)


@router.post(
    "/ask/followup",
    response_model=QubotAnswerPublic,
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit_copilot)
def ask_followup_route(request: Request, payload: FollowupRequest) -> QubotAnswerPublic:
    followup = validate_question(payload.followup)
    prior = get_plan(payload.plan_id.strip())
    if prior is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unknown or expired plan_id — submit a new question",
        )
    ans = answer_followup_from_plan(prior, followup, surface="api")
    pid = register_answer(ans)
    return to_public(ans, plan_id=pid)