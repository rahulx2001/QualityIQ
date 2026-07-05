"""Deterministic entity extraction (v3 §3 step 2, §4.1).

Regex + gazetteers + synonym map parsed from context/routing/entities.md. NO LLM — safe to
run on garbage input. Output is a `Filters` object plus a `missing` list of entities the
question implied but we could not resolve (feeds the entity-aware policy gate).
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from src.qubot.schemas import Filters
from src.qubot.retrievers import _conn

_ENTITIES_MD = Path(__file__).resolve().parents[2] / "context" / "routing" / "entities.md"

_ODI_RE = re.compile(r"\bODI[\s:]*?(\d{6,})\b", re.IGNORECASE)
_ODI_BARE_RE = re.compile(r"\b(\d{8,})\b")
_RECALL_RE = re.compile(r"\b(\d{2}[VESTC]\d{6})\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(19[9]\d|20[0-2]\d)\b")


# ───────────────────────────── gazetteer loading ──────────────────────────


def _parse_list(section_body: str) -> list[str]:
    """Comma-or-newline separated canonical values under a heading."""
    items: list[str] = []
    for line in section_body.splitlines():
        line = line.strip().lstrip("-").strip()
        if not line or line.startswith("#"):
            continue
        items.extend(x.strip() for x in line.split(",") if x.strip())
    return items


def _parse_synonyms(section_body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in section_body.splitlines():
        line = line.strip().lstrip("-").strip()
        if "=>" in line:
            k, v = line.split("=>", 1)
            out[k.strip().lower()] = v.strip()
    return out


@lru_cache(maxsize=1)
def _gazetteers() -> dict:
    text = _ENTITIES_MD.read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current:
                sections[current] = "\n".join(buf)
            current = line[3:].strip().lower()
            buf = []
        else:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf)

    makes = _parse_list(sections.get("makes (canonical)", ""))
    models = _parse_list(sections.get("models (canonical)", ""))
    components = _parse_list(sections.get("components (canonical — nhtsa taxonomy)", ""))
    return {
        "makes": makes,
        "make_syn": _parse_synonyms(sections.get("make synonyms", "")),
        "models": models,
        "model_syn": _parse_synonyms(sections.get("model synonyms", "")),
        "components": components,
        "component_syn": _parse_synonyms(sections.get("component synonyms", "")),
    }


@lru_cache(maxsize=1)
def _make_models() -> dict[str, set[str]]:
    """make -> set(models) from the frozen data; drives the ambiguity/clarify signal."""
    con = _conn()
    try:
        rows = con.execute("SELECT DISTINCT make, model FROM complaints").fetchall()
    finally:
        con.close()
    out: dict[str, set[str]] = {}
    for mk, md in rows:
        out.setdefault(mk, set()).add(md)
    return out


# ─────────────────────────────── date parsing ─────────────────────────────


def gazetteers() -> dict:
    """Public accessor for entity gazetteers (follow-up + tests)."""
    return _gazetteers()


def resolve_dates(q: str, as_of: date | None = None) -> tuple[date | None, date | None]:
    """Public date-range resolver from question text."""
    return _resolve_dates(q, as_of or data_as_of())


def _resolve_dates(q: str, as_of: date) -> tuple[date | None, date | None]:
    ql = q.lower()
    if any(w in ql for w in ["last 30 days", "past 30 days", "this month", "right now",
                             "this week", "currently", "at the moment"]):
        return as_of - timedelta(days=30), as_of
    if "this year" in ql:
        return date(as_of.year, 1, 1), as_of
    if "last year" in ql:
        y = as_of.year - 1
        return date(y, 1, 1), date(y, 12, 31)
    years = [int(y) for y in _YEAR_RE.findall(q)]
    # A single explicit year -> that calendar year (unless it's clearly a model year noun).
    if len(years) == 1:
        y = years[0]
        return date(y, 1, 1), date(y, 12, 31)
    return None, None


def comparison_years(q: str) -> list[int]:
    """Two years around a 'vs'/'versus'/'compared to' -> comparison mode (§7.6)."""
    if not re.search(r"\bvs\.?\b|\bversus\b|\bcompared to\b|\bcompare\b", q, re.IGNORECASE):
        return []
    years = sorted({int(y) for y in _YEAR_RE.findall(q)})
    return years if len(years) == 2 else []


def data_as_of() -> date:
    # Delegate to the single canonical source (retrievers) — no independent cache here.
    # A second @lru_cache would defeat retrievers' TTL + invalidate_data_as_of_cache() and
    # go stale after a re-ingest in a long-lived process (GAP 83).
    from src.qubot.retrievers import data_as_of as _dao
    return _dao()


# ─────────────────────────────── the extractor ────────────────────────────


def extract(question: str) -> Filters:
    g = _gazetteers()
    ql = f" {question.lower()} "
    f = Filters()

    # identifiers
    m = _ODI_RE.search(question) or _ODI_BARE_RE.search(question)
    if m:
        f.odi_number = m.group(1)
    m = _RECALL_RE.search(question)
    if m:
        f.recall_id = m.group(1).upper()

    # make (synonym first, then canonical)
    for syn, canon in g["make_syn"].items():
        if f" {syn} " in ql:
            if canon in g["makes"]:
                f.make = canon
            elif "make" not in f.missing:
                f.missing.append("make")  # known synonym, out-of-catalog target
    if not f.make:
        for mk in g["makes"]:
            if f" {mk.lower()} " in ql:
                f.make = mk
                break

    # model (synonym first, then canonical; longest match wins)
    for syn, canon in sorted(g["model_syn"].items(), key=lambda kv: -len(kv[0])):
        if f" {syn} " in ql:
            f.model = canon
            break
    if not f.model:
        for md in sorted(g["models"], key=len, reverse=True):
            if f" {md.lower()} " in ql:
                f.model = md
                break

    # component (synonym first — longest match — then canonical)
    for syn, canon in sorted(g["component_syn"].items(), key=lambda kv: -len(kv[0])):
        if f" {syn} " in ql:
            f.component = canon
            break
    if not f.component:
        for comp in sorted(g["components"], key=len, reverse=True):
            if f" {comp.lower()} " in ql:
                f.component = comp
                break

    # infer make from a resolved model (a model uniquely implies its make in this catalog)
    if f.model and not f.make:
        for mk, models in _make_models().items():
            if f.model in models:
                f.make = mk
                break

    # model_year vs date range: a 4-digit year attached to "model year"/"MY" is a model_year
    if re.search(r"\bmodel year\b|\bmy\b", ql):
        yrs = _YEAR_RE.findall(question)
        if yrs:
            f.model_year = int(yrs[0])
    else:
        f.date_from, f.date_to = _resolve_dates(question, data_as_of())

    # missing-entity signal: a make with several catalog models but no model specified,
    # AND the question is specific enough that the model matters (a subsystem or an
    # investigative intent). A bare "how many Hyundai complaints" aggregates instead.
    if f.make and not f.model:
        candidates = _make_models().get(f.make, set())
        specific = bool(f.component) or bool(re.search(
            r"\bwhy\b|\bspik|\bsurg|\brecall\b|\btrend|\bbefore\b", ql))
        if len(candidates) > 1 and specific:
            f.missing.append("model")

    return f
