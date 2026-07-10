"""Synthesis — narrate -> verify -> repair(1x) -> verify -> refuse (v3 §7.5).

The LLM ONLY narrates numbers the database computed. It may cite only IDs present in the
evidence; the verifier catches inventions, one bounded repair pass corrects them, and if it
still can't ground the claim it refuses rather than guesses. Max 2 LLM calls per question.
"""
from __future__ import annotations

import json
import re

from src.ai.claude_client import BudgetExceededError, LlmNotConfiguredError, call_llm
from src.ai.grounding import extract_narrated_numbers, verify_citations, verify_numeric_echo
from src.qubot.schemas import Citation, Evidence, Plan, QubotAnswer, RepairRecord

SYSTEM = (
    "You are SkewAI, the analytics narrator for NHTSA vehicle-safety data. "
    "STRICT RULES: (1) The evidence given to you contains the ONLY numbers you may state; "
    "never compute, estimate, or invent a number. (2) You may cite ONLY the ODI numbers and "
    "recall campaign numbers that appear in the evidence. (3) Disclose relevant caveats from "
    "the context. (4) Respond ONLY with a single JSON object: "
    '{"answer": "<prose>", "citations": [{"id": "<id>", "kind": "odi|recall"}]}. '
    "No markdown, no text outside the JSON."
)


def merge_citable_ids(evidence: list[Evidence]) -> set[str]:
    ids: set[str] = set()
    for e in evidence:
        ids.update(str(i) for i in e.citable_ids)
        for row in e.rows:
            for key in ("odi_number", "recall_id"):
                if key in row and row[key] is not None:
                    ids.add(str(row[key]))
    return ids


def _evidence_block(evidence: list[Evidence], max_rows: int = 50) -> str:
    parts = []
    for e in evidence:
        parts.append(f"[retriever: {e.retriever}]")
        for row in e.rows[:max_rows]:
            parts.append(json.dumps(row, default=str))
        if e.citable_ids:
            parts.append(f"citable_ids: {', '.join(map(str, e.citable_ids[:25]))}")
    return "\n".join(parts)


def build_prompt(
    question: str, evidence: list[Evidence], ctx_pack: str, *, max_evidence: int = 50
) -> str:
    return (
        f"CONTEXT (schemas, metric definitions, caveats):\n{ctx_pack}\n\n"
        f"EVIDENCE (the only numbers/IDs you may use):\n"
        f"{_evidence_block(evidence, max_rows=max_evidence)}\n\n"
        f"QUESTION: {question}\n\n"
        "Write a concise, accurate answer grounded ONLY in the evidence above. "
        "Cite specific ODI or recall IDs where they support a claim. Reply with JSON only."
    )


def repair_prompt(
    prev: dict,
    invalid_ids: list[str],
    invalid_numbers: list[str],
    shown: set[str],
) -> str:
    parts = []
    if invalid_ids:
        parts.append(
            f"cited IDs that do NOT appear in the evidence: {invalid_ids}. "
            f"Valid IDs: {sorted(shown)[:40]}"
        )
    if invalid_numbers:
        parts.append(f"stated numbers not present in the evidence: {invalid_numbers}")
    return (
        f"Your previous answer had grounding errors — {'; '.join(parts)}. "
        "Rewrite using ONLY numbers and IDs from the evidence. "
        f"Previous answer JSON: {json.dumps(prev)}. Reply with corrected JSON only."
    )


def _parse_json(raw: str) -> tuple[dict | None, bool]:
    """Return (report, parsed_ok). Unparseable JSON must not become free-form prose (GAP 54)."""
    raw = raw.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0)), True
        except json.JSONDecodeError:
            return None, False
    return None, False


def _to_citations(report: dict, shown: set[str]) -> list[Citation]:
    out: list[Citation] = []
    for c in report.get("citations", []) or []:
        if isinstance(c, dict) and str(c.get("id")) in shown:
            kind = c.get("kind") or ("recall" if re.match(r"\d{2}[VESTC]\d{6}", str(c["id"])) else "odi")
            out.append(Citation(id=str(c["id"]), kind=kind))
    return out


GLOSS_SYSTEM = (
    "You write exactly two short sentences that summarize a data table for a quality analyst. "
    "Use ONLY numbers and facts already stated in the table. Do not invent complaint IDs, "
    "recall IDs, or counts. Plain prose only — no JSON, no markdown."
)


def apply_table_gloss(
    question: str,
    plan: Plan,
    base: QubotAnswer,
    ctx_pack: str,
) -> QubotAnswer:
    """Deep + table playbooks (§7.2 lead_time_scoreboard): DB renders table, LLM adds 2-sentence gloss."""
    from src.qubot.retrievers import data_as_of

    if plan.llm_calls >= 2:
        return base

    prompt = (
        f"CONTEXT:\n{ctx_pack[:1500]}\n\n"
        f"TABLE (numbers are final — do not change them):\n{base.answer}\n\n"
        f"QUESTION: {question}\n\n"
        "Write exactly 2 sentences summarizing this table."
    )
    try:
        raw = call_llm(prompt, GLOSS_SYSTEM, tag="qubot_gloss", max_tokens=120)
    except BudgetExceededError:
        return base
    except (LlmNotConfiguredError, RuntimeError) as exc:
        if isinstance(exc, LlmNotConfiguredError) or "is not configured" in str(exc):
            return base
        raise

    plan.llm_calls += 1
    gloss = raw.text.strip()
    if gloss.startswith("{") and "answer" in gloss:
        parsed, ok = _parse_json(gloss)
        if ok and parsed:
            gloss = str(parsed.get("answer", gloss)).strip()

    # Gloss may only restate table numbers — refuse ungrounded counts (§7.5).
    allowed = extract_narrated_numbers(base.answer)
    gloss_nums = extract_narrated_numbers(gloss)
    bad = sorted(n for n in gloss_nums if n not in allowed)
    if bad:
        return base

    return base.model_copy(
        update={
            "answer": f"{base.answer}\n\n{gloss}",
            "plan": plan,
            "cost_usd": base.cost_usd + raw.cost_est,
            "cache_hit": raw.cache_hit,
            "data_as_of": data_as_of(),
        }
    )


def _llm_unavailable(plan: Plan, evidence: list[Evidence], detail: str) -> QubotAnswer:
    from src.qubot.retrievers import data_as_of

    return QubotAnswer(
        answer="I can't run narration right now — the LLM service or daily budget is unavailable.",
        plan=plan,
        refused=True,
        reason_code="llm_unavailable",
        evidence=evidence,
        suggestions=[
            "Try a skip-LLM question like 'what is spiking this month'",
            "Try again after the daily budget resets",
            "Check LLM_PROVIDER and the matching API key (CLAUDE_API_KEY or NVIDIA_API_KEY)",
        ],
        data_as_of=data_as_of(),
    )


def synthesize_with_repair(
    question: str,
    plan: Plan,
    evidence: list[Evidence],
    ctx_pack: str,
    *,
    max_evidence: int = 50,
) -> QubotAnswer:
    from src.qubot.retrievers import data_as_of

    shown = merge_citable_ids(evidence)
    total_cost = 0.0
    cache_hit = False

    def _grounding_errors(rep: dict) -> tuple[list[str], list[str]]:
        return verify_citations(rep, shown), verify_numeric_echo(rep, evidence)

    try:
        raw = call_llm(
            build_prompt(question, evidence, ctx_pack, max_evidence=max_evidence),
            SYSTEM,
            tag="qubot",
        )
    except BudgetExceededError:
        return _llm_unavailable(plan, evidence, "budget exceeded")
    except (LlmNotConfiguredError, RuntimeError) as exc:
        if isinstance(exc, LlmNotConfiguredError) or "is not configured" in str(exc):
            return _llm_unavailable(plan, evidence, "missing api key")
        raise

    plan.llm_calls += 1
    total_cost += raw.cost_est
    cache_hit = raw.cache_hit
    report, parsed_ok = _parse_json(raw.text)
    if not parsed_ok or report is None:
        return QubotAnswer(
            answer="I couldn't parse a grounded JSON answer from the narrator.",
            plan=plan, refused=True, reason_code="synthesis_unparseable",
            evidence=evidence, cost_usd=total_cost, cache_hit=cache_hit,
            data_as_of=data_as_of(),
        )

    invalid_ids, invalid_numbers = _grounding_errors(report)

    if invalid_ids or invalid_numbers:
        plan.repair = RepairRecord(
            invalid_ids=invalid_ids,
            invalid_numbers=invalid_numbers,
            source_retrievers=[e.retriever for e in evidence],
            succeeded=False,
        )
        try:
            raw2 = call_llm(
                repair_prompt(report, invalid_ids, invalid_numbers, shown),
                SYSTEM,
                tag="qubot_repair",
            )
        except BudgetExceededError:
            return _llm_unavailable(plan, evidence, "budget exceeded on repair")
        except (LlmNotConfiguredError, RuntimeError) as exc:
            if isinstance(exc, LlmNotConfiguredError) or "is not configured" in str(exc):
                return _llm_unavailable(plan, evidence, "missing api key on repair")
            raise

        plan.llm_calls += 1
        total_cost += raw2.cost_est
        cache_hit = cache_hit and raw2.cache_hit
        report, parsed_ok = _parse_json(raw2.text)
        if not parsed_ok or report is None:
            return QubotAnswer(
                answer="I couldn't parse a grounded JSON answer after citation repair.",
                plan=plan, refused=True, reason_code="synthesis_unparseable",
                evidence=evidence, cost_usd=total_cost, cache_hit=cache_hit,
                data_as_of=data_as_of(),
            )
        invalid_ids, invalid_numbers = _grounding_errors(report)
        plan.repair.succeeded = not invalid_ids and not invalid_numbers

    if invalid_ids or invalid_numbers:
        reason = "numeric_unverified" if invalid_numbers and not invalid_ids else "citation_unverified"
        return QubotAnswer(
            answer="I couldn't ground this answer to evidence-backed numbers and IDs, so I won't guess.",
            plan=plan, refused=True, reason_code=reason,
            evidence=evidence, cost_usd=total_cost, cache_hit=cache_hit,
            data_as_of=data_as_of(),
        )

    return QubotAnswer(
        answer=report.get("answer", "").strip(),
        citations=_to_citations(report, shown),
        evidence=evidence,
        plan=plan,
        cost_usd=total_cost,
        cache_hit=cache_hit,
        data_as_of=data_as_of(),
    )