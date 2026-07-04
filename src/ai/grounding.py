"""The ONE citation verifier (v3 §1.2). Single implementation, one behavior.

Used by BOTH Phase-8 RCA reports and Qubot synthesis. Citation units:
  - ODI numbers      -> complaints  (6+ digit integers)
  - NHTSA campaign #  -> recalls     (e.g. 23V456000: 2 digits, a letter, 6 digits)

The rule this enforces: the LLM may only cite IDs that were actually shown to it in the
evidence. Anything else is a hallucination and must be caught before it reaches the user.
"""
from __future__ import annotations

import re

# An ID token as it might appear inside model prose. We normalize before comparing so
# "ODI 12345678", "#12345678" and "12345678" all reduce to "12345678".
_ODI_RE = re.compile(r"\b(\d{6,})\b")
_RECALL_RE = re.compile(r"\b(\d{2}[VESTC]\d{6})\b", re.IGNORECASE)


def normalize_id(raw: str) -> str:
    return str(raw).strip().upper().lstrip("#")


def extract_cited_ids(text: str) -> set[str]:
    """Pull every citable-looking ID out of a block of model text."""
    ids: set[str] = set()
    for m in _RECALL_RE.finditer(text):
        ids.add(normalize_id(m.group(1)))
    for m in _ODI_RE.finditer(text):
        token = normalize_id(m.group(1))
        # A recall id embeds digits too; don't double-count its digit runs as ODI ids.
        if not _RECALL_RE.search(token):
            ids.add(token)
    return ids


def _report_text(report: dict) -> str:
    """Concatenate every string field the model produced, plus any explicit citation list."""
    parts: list[str] = []
    for key in ("answer", "narrative", "summary", "text"):
        val = report.get(key)
        if isinstance(val, str):
            parts.append(val)
    for cit in report.get("citations", []) or []:
        if isinstance(cit, dict):
            parts.append(str(cit.get("id", "")))
        else:
            parts.append(str(cit))
    return "\n".join(parts)


def verify_citations(report: dict, shown_ids: set[str]) -> list[str]:
    """Return the list of cited IDs NOT present in shown_ids. Empty list = grounded.

    One implementation, one behavior, used by Phase-8 RCA and Qubot alike (v3 §1.2).
    """
    shown = {normalize_id(s) for s in shown_ids}
    cited = extract_cited_ids(_report_text(report))
    return sorted(cited - shown)
