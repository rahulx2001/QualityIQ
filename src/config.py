"""Centralized server-side configuration.

Frontend code must never read this module. Secrets are loaded only in the
backend process from environment variables or a local .env file.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    environment: str
    db_path: str
    claude_api_key: str | None
    claude_model: str
    max_tokens: int
    max_daily_claude_cost: float
    dashboard_api_key: str | None
    allowed_origins: list[str]
    allowed_hosts: list[str]
    max_question_chars: int
    rate_limit_copilot: str
    rate_limit_read: str

    @classmethod
    def from_env(cls) -> "Settings":
        environment = os.getenv("APP_ENV", "development").lower()
        settings = cls(
            environment=environment,
            db_path=os.getenv("DB_PATH", "data/pipeline.db"),
            claude_api_key=os.getenv("CLAUDE_API_KEY"),
            claude_model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
            max_tokens=int(os.getenv("MAX_TOKENS", "300")),
            max_daily_claude_cost=float(os.getenv("MAX_DAILY_CLAUDE_COST", "1.00")),
            dashboard_api_key=os.getenv("DASHBOARD_API_KEY"),
            allowed_origins=_split_csv(os.getenv("ALLOWED_ORIGINS", "http://127.0.0.1:8787,http://localhost:8787")),
            allowed_hosts=_split_csv(os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")),
            max_question_chars=int(os.getenv("MAX_QUESTION_CHARS", "500")),
            rate_limit_copilot=os.getenv("RATE_LIMIT_COPILOT", "10/minute"),
            rate_limit_read=os.getenv("RATE_LIMIT_READ", "30/minute"),
        )
        settings.validate()
        return settings

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def validate(self) -> None:
        if "*" in self.allowed_origins:
            raise ValueError("ALLOWED_ORIGINS must not contain '*'")
        if self.is_production and not self.claude_api_key:
            raise ValueError("CLAUDE_API_KEY is required in production")
        if self.is_production and not self.dashboard_api_key:
            raise ValueError("DASHBOARD_API_KEY is required in production")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)


settings = Settings.from_env()
