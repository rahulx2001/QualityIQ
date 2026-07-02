"""Security helpers used by the API and Claude integration."""
from __future__ import annotations

import hashlib
import hmac
import re
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from src.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

SECRET_PATTERNS = [
    (re.compile(r"sk-ant-[a-zA-Z0-9_-]+"), "sk-ant-***REDACTED***"),
    (re.compile(r"CUST-\d+"), "CUST-***"),
    (re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}"), "***@***.***"),
]


def require_api_key(api_key: Annotated[str | None, Depends(api_key_header)]) -> None:
    """Protect API endpoints when an API key is configured.

    Local development can run without a key, but production fails at config load
    if DASHBOARD_API_KEY is missing.
    """
    expected = settings.dashboard_api_key
    if not expected and not settings.is_production:
        return
    if not api_key or not expected or not hmac.compare_digest(api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )


def sanitize_log(message: str) -> str:
    clean = message
    for pattern, replacement in SECRET_PATTERNS:
        clean = pattern.sub(replacement, clean)
    return clean


def cache_key_for_prompt(prompt: str, system: str = "") -> str:
    raw = f"{system}\n\n{prompt}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate_question(question: str, max_chars: int | None = None) -> str:
    max_len = max_chars or settings.max_question_chars
    clean = question.strip()
    if not clean:
        raise HTTPException(status_code=422, detail="Question cannot be empty")
    if len(clean) > max_len:
        raise HTTPException(status_code=413, detail=f"Question exceeds {max_len} characters")
    return clean
