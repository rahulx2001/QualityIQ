from __future__ import annotations

import importlib

import pytest

from src.ai.llm_config_store import list_public_providers, upsert_provider_config


@pytest.fixture()
def isolated_ops_db(tmp_path, monkeypatch):
    db_path = tmp_path / "ops.duckdb"
    monkeypatch.setenv("OPS_DB_PATH", str(db_path))
    monkeypatch.setenv("QUBOT_TESTING", "1")
    import src.config as cfg
    import src.ai.llm_config_store as store
    import src.data.db as db

    importlib.reload(cfg)
    importlib.reload(db)
    importlib.reload(store)
    yield store
    importlib.reload(store)


def test_upsert_and_list_providers(isolated_ops_db):
    upsert_provider_config(
        provider_id="openrouter",
        model="tencent/hy3:free",
        api_key="sk-or-test-key-1234",
        base_url="https://openrouter.ai/api/v1",
        set_active=True,
    )
    providers = list_public_providers()
    orow = next(p for p in providers if p.id == "openrouter")
    assert orow.is_active is True
    assert orow.configured is True
    assert orow.api_key_masked.endswith("1234")
    assert orow.model == "tencent/hy3:free"