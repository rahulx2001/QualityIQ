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


# ── numeric echo (blueprint §22, GAP 55) ───────────────────────────────────

_NUM_TOKEN_RE = re.compile(r"\b(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\b")


def normalize_number(raw) -> str:
    """Canonical form for comparing narrated counts to evidence values."""
    if isinstance(raw, bool):
        return ""
    if isinstance(raw, float) and raw == int(raw):
        return str(int(raw))
    s = str(raw).strip().replace(",", "")
    if not s:
        return ""
    try:
        f = float(s)
    except ValueError:
        return s
    if f == int(f):
        return str(int(f))
    return s.rstrip("0").rstrip(".") if "." in s else s


def _scrub_ids_from_text(text: str) -> str:
    """Remove recall/ODI tokens so their digits are not treated as narrated counts."""
    scrubbed = text
    for m in _RECALL_RE.finditer(text):
        scrubbed = scrubbed.replace(m.group(0), " ")
    for m in _ODI_RE.finditer(text):
        if len(m.group(1)) >= 6:
            scrubbed = scrubbed.replace(m.group(0), " ")
    return scrubbed


def extract_evidence_numbers(evidence) -> set[str]:
    """Pull every numeric field value from retriever evidence rows."""
    allowed: set[str] = set()
    for ev in evidence:
        for row in getattr(ev, "rows", []) or []:
            for val in row.values():
                if isinstance(val, bool) or val is None:
                    continue
                if isinstance(val, (int, float)):
                    n = normalize_number(val)
                    if n:
                        allowed.add(n)
                elif isinstance(val, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", val.replace(",", "")):
                    n = normalize_number(val)
                    if n:
                        allowed.add(n)
    return allowed


def extract_narrated_numbers(text: str) -> set[str]:
    """Numbers the model stated in prose (excluding ID tokens)."""
    scrubbed = _scrub_ids_from_text(text)
    out: set[str] = set()
    for m in _NUM_TOKEN_RE.finditer(scrubbed):
        n = normalize_number(m.group(1))
        if n:
            out.add(n)
    return out


def verify_numeric_echo(report: dict, evidence) -> list[str]:
    """Return narrated numbers not present in evidence. Empty list = echo-verified."""
    allowed = extract_evidence_numbers(evidence)
    narrated = extract_narrated_numbers(report.get("answer", "") or "")
    ungrounded: list[str] = []
    for n in sorted(narrated):
        if n in allowed:
            continue
        # Calendar years in prose are usually dates, not DB-computed counts.
        if len(n) == 4 and n.isdigit() and n.startswith(("19", "20")):
            continue
        ungrounded.append(n)
    return ungrounded
