"""Persist workspace LLM provider choice in ops DuckDB (BYOK settings)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from src.ai.providers.base import ProviderConfig
from src.ai.providers.registry import get_provider, list_provider_meta
from src.config import settings
from src.data.db import get_connection, init_db


def _mask_key(api_key: str | None) -> str | None:
    if not api_key:
        return None
    key = api_key.strip()
    if len(key) <= 8:
        return "••••"
    return f"••••{key[-4:]}"


def _ensure_schema() -> None:
    init_db()
    conn = get_connection()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS llm_provider_config (
        provider_id VARCHAR PRIMARY KEY,
        model VARCHAR,
        api_key VARCHAR,
        base_url VARCHAR,
        is_active BOOLEAN DEFAULT FALSE,
        updated_at TIMESTAMP
    )
    """)
    conn.close()


@dataclass(frozen=True)
class ResolvedLlmConfig:
    provider_id: str
    model: str
    base_url: str | None
    api_key: str
    source: str  # "store" | "env"


@dataclass(frozen=True)
class ProviderPublicView:
    id: str
    display_name: str
    default_model: str
    default_base_url: str | None
    key_env: str
    description: str
    model: str | None
    api_key_masked: str | None
    base_url: str | None
    is_active: bool
    configured: bool
    source: str


def _env_config_for(provider_id: str) -> ProviderConfig | None:
    pid = provider_id.lower()
    if pid == "claude":
        key = settings.claude_api_key
        if not key:
            return None
        return ProviderConfig(
            provider_id="claude",
            api_key=key,
            model=settings.claude_model,
            base_url=None,
        )
    if pid == "glm":
        key = settings.nvidia_api_key
        if not key:
            return None
        return ProviderConfig(
            provider_id="glm",
            api_key=key,
            model=settings.glm_model,
            base_url=settings.nvidia_base_url,
        )
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if pid == "openrouter" and openrouter_key:
        return ProviderConfig(
            provider_id="openrouter",
            api_key=openrouter_key,
            model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-sonnet-4"),
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        )
    return None


def resolve_active_config() -> ResolvedLlmConfig:
    """Active provider: DuckDB row marked active, else LLM_PROVIDER env fallback."""
    _ensure_schema()
    conn = get_connection()
    row = conn.execute(
        """
        SELECT provider_id, model, api_key, base_url
        FROM llm_provider_config
        WHERE is_active = TRUE
        ORDER BY updated_at DESC
        LIMIT 1
        """
    ).fetchone()
    conn.close()

    if row:
        provider_id, model, api_key, base_url = row
        provider = get_provider(provider_id)
        cfg = ProviderConfig(
            provider_id=provider_id,
            api_key=api_key or "",
            model=model or provider.meta.default_model,
            base_url=base_url or provider.meta.default_base_url,
        )
        if provider.is_configured(cfg):
            return ResolvedLlmConfig(
                provider_id=provider_id,
                model=cfg.model,
                base_url=cfg.base_url,
                api_key=cfg.api_key,
                source="store",
            )

    pid = settings.llm_provider
    env_cfg = _env_config_for(pid)
    if env_cfg and get_provider(pid).is_configured(env_cfg):
        return ResolvedLlmConfig(
            provider_id=pid,
            model=env_cfg.model,
            base_url=env_cfg.base_url,
            api_key=env_cfg.api_key,
            source="env",
        )

    raise RuntimeError(
        f"No configured LLM provider. Set keys in Settings or .env (LLM_PROVIDER={pid})."
    )


def list_public_providers() -> list[ProviderPublicView]:
    _ensure_schema()
    conn = get_connection()
    rows = {
        r[0]: r
        for r in conn.execute(
            "SELECT provider_id, model, api_key, base_url, is_active FROM llm_provider_config"
        ).fetchall()
    }
    active_row = conn.execute(
        "SELECT provider_id FROM llm_provider_config WHERE is_active = TRUE LIMIT 1"
    ).fetchone()
    conn.close()
    active_id = active_row[0] if active_row else settings.llm_provider

    views: list[ProviderPublicView] = []
    for meta in list_provider_meta():
        stored = rows.get(meta.id)
        env_cfg = _env_config_for(meta.id)
        provider = get_provider(meta.id)

        if stored:
            model = stored[1] or meta.default_model
            api_key = stored[2]
            base_url = stored[3] or meta.default_base_url
            is_active = meta.id == active_id
            cfg = ProviderConfig(meta.id, api_key or "", model, base_url)
            configured = provider.is_configured(cfg)
            source = "store"
            masked = _mask_key(api_key)
        elif env_cfg and provider.is_configured(env_cfg):
            model = env_cfg.model
            base_url = env_cfg.base_url
            is_active = meta.id == active_id
            configured = True
            source = "env"
            masked = _mask_key(env_cfg.api_key)
        else:
            model = meta.default_model
            base_url = meta.default_base_url
            is_active = False
            configured = False
            source = "unset"
            masked = None

        views.append(
            ProviderPublicView(
                id=meta.id,
                display_name=meta.display_name,
                default_model=meta.default_model,
                default_base_url=meta.default_base_url,
                key_env=meta.key_env,
                description=meta.description,
                model=model,
                api_key_masked=masked,
                base_url=base_url,
                is_active=is_active,
                configured=configured,
                source=source,
            )
        )
    return views


def upsert_provider_config(
    *,
    provider_id: str,
    model: str | None,
    api_key: str | None,
    base_url: str | None,
    set_active: bool,
) -> ProviderPublicView:
    _ensure_schema()
    provider = get_provider(provider_id)
    meta = provider.meta

    conn = get_connection()
    existing = conn.execute(
        "SELECT model, api_key, base_url FROM llm_provider_config WHERE provider_id = ?",
        (provider_id,),
    ).fetchone()

    final_model = (model or (existing[0] if existing else None) or meta.default_model).strip()
    final_key = (api_key or (existing[1] if existing else "") or "").strip()
    final_base = (base_url if base_url is not None else (existing[2] if existing else None))
    if final_base is None:
        final_base = meta.default_base_url

    if set_active:
        conn.execute("UPDATE llm_provider_config SET is_active = FALSE")

    conn.execute(
        """
        INSERT INTO llm_provider_config (provider_id, model, api_key, base_url, is_active, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (provider_id) DO UPDATE SET
            model = excluded.model,
            api_key = CASE WHEN excluded.api_key != '' THEN excluded.api_key ELSE llm_provider_config.api_key END,
            base_url = excluded.base_url,
            is_active = excluded.is_active,
            updated_at = excluded.updated_at
        """,
        (
            provider_id,
            final_model,
            final_key,
            final_base,
            set_active,
            datetime.now(),
        ),
    )
    conn.close()
    return next(v for v in list_public_providers() if v.id == provider_id)