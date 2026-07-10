"""LLM provider settings — BYOK for Qubot / SkewAI."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.ai.llm_config_store import list_public_providers, upsert_provider_config
from src.ai.providers.base import ProviderConfig
from src.ai.providers.registry import get_provider
from src.config import settings
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])


class ProviderUpdateRequest(BaseModel):
    model: str | None = None
    api_key: str | None = Field(default=None, description="Leave empty to keep existing key")
    base_url: str | None = None
    set_active: bool = True


class ProviderTestRequest(BaseModel):
    model: str | None = None
    api_key: str | None = None
    base_url: str | None = None


@router.get("/llm-providers")
def get_llm_providers(_: None = Depends(require_api_key)) -> dict:
    providers = list_public_providers()
    active = next((p for p in providers if p.is_active), None)
    return {
        "providers": [
            {
                "id": p.id,
                "display_name": p.display_name,
                "description": p.description,
                "default_model": p.default_model,
                "default_base_url": p.default_base_url,
                "key_env": p.key_env,
                "model": p.model,
                "api_key_masked": p.api_key_masked,
                "base_url": p.base_url,
                "is_active": p.is_active,
                "configured": p.configured,
                "source": p.source,
            }
            for p in providers
        ],
        "active_provider_id": active.id if active else settings.llm_provider,
        "daily_budget_usd": settings.max_daily_claude_cost,
    }


@router.put("/llm-providers/{provider_id}")
def update_llm_provider(
    provider_id: str,
    body: ProviderUpdateRequest,
    _: None = Depends(require_api_key),
) -> dict:
    try:
        updated = upsert_provider_config(
            provider_id=provider_id,
            model=body.model,
            api_key=body.api_key,
            base_url=body.base_url,
            set_active=body.set_active,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "id": updated.id,
        "display_name": updated.display_name,
        "model": updated.model,
        "api_key_masked": updated.api_key_masked,
        "base_url": updated.base_url,
        "is_active": updated.is_active,
        "configured": updated.configured,
        "source": updated.source,
    }


@router.post("/llm-providers/{provider_id}/test")
def test_llm_provider(
    provider_id: str,
    body: ProviderTestRequest,
    _: None = Depends(require_api_key),
) -> dict:
    try:
        provider = get_provider(provider_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    from src.ai.llm_config_store import _env_config_for, list_public_providers

    public = next((p for p in list_public_providers() if p.id == provider_id), None)
    env_cfg = _env_config_for(provider_id)

    api_key = (body.api_key or "").strip()
    if not api_key and public and public.source == "store":
        from src.data.db import get_connection

        conn = get_connection()
        row = conn.execute(
            "SELECT api_key FROM llm_provider_config WHERE provider_id = ?",
            (provider_id,),
        ).fetchone()
        conn.close()
        api_key = (row[0] if row else "") or ""
    if not api_key and env_cfg:
        api_key = env_cfg.api_key

    model = body.model or (public.model if public else None) or provider.meta.default_model
    base_url = body.base_url or (public.base_url if public else None) or provider.meta.default_base_url

    config = ProviderConfig(provider_id=provider_id, api_key=api_key, model=model, base_url=base_url)
    if not provider.is_configured(config):
        raise HTTPException(status_code=400, detail=f"{provider.meta.key_env} is required to test")

    try:
        result = provider.test_connection(config)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"provider_id": provider_id, **result}