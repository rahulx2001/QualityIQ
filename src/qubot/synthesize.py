"""Synthesis — narrate -> verify -> repair(1x) -> verify -> refuse (v3 §7.5).

The LLM ONLY narrates numbers the database computed. It may cite only IDs present in the
evidence; the verifier catches inventions, one bounded repair pass corrects them, and if it
still can't ground the claim it refuses rather than guesses. Max 2 LLM calls per question.
"""
from __future__ import annotations

import json
import re

from src.ai.claude_client import call_claude
from src.ai.grounding import verify_citations
from src.qubot.schemas import Citation, Evidence, Plan, QubotAnswer, RepairRecord

SYSTEM = (
    "You are QualityIQ's analytics narrator for NHTSA vehicle-safety data. "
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


def _evidence_block(evidence: list[Evidence]) -> str:
    parts = []
    for e in evidence:
        parts.append(f"[retriever: {e.retriever}]")
        for row in e.rows[:50]:
            parts.append(json.dumps(row, default=str))
        if e.citable_ids:
            parts.append(f"citable_ids: {', '.join(map(str, e.citable_ids[:25]))}")
    return "\n".join(parts)


def build_prompt(question: str, evidence: list[Evidence], ctx_pack: str) -> str:
    return (
        f"CONTEXT (schemas, metric definitions, caveats):\n{ctx_pack}\n\n"
        f"EVIDENCE (the only numbers/IDs you may use):\n{_evidence_block(evidence)}\n\n"
        f"QUESTION: {question}\n\n"
        "Write a concise, accurate answer grounded ONLY in the evidence above. "
        "Cite specific ODI or recall IDs where they support a claim. Reply with JSON only."
    )


def repair_prompt(prev: dict, invalid: list[str], shown: set[str]) -> str:
    return (
        f"Your previous answer cited IDs that do NOT appear in the evidence: {invalid}. "
        f"These are the ONLY valid IDs you may cite: {sorted(shown)[:40]}. "
        "Rewrite the answer removing or replacing every invalid citation. "
        f"Previous answer JSON: {json.dumps(prev)}. Reply with corrected JSON only."
    )


def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {"answer": raw, "citations": []}


def _to_citations(report: dict, shown: set[str]) -> list[Citation]:
    out: list[Citation] = []
    for c in report.get("citations", []) or []:
        if isinstance(c, dict) and str(c.get("id")) in shown:
            kind = c.get("kind") or ("recall" if re.match(r"\d{2}[VESTC]\d{6}", str(c["id"])) else "odi")
            out.append(Citation(id=str(c["id"]), kind=kind))
    return out


def synthesize_with_repair(
    question: str, plan: Plan, evidence: list[Evidence], ctx_pack: str
) -> QubotAnswer:
    from src.qubot.retrievers import data_as_of

    shown = merge_citable_ids(evidence)
    raw = call_claude(build_prompt(question, evidence, ctx_pack), SYSTEM, tag="qubot")
    plan.llm_calls += 1
    report = _parse_json(raw.text)
    invalid = verify_citations(report, shown)

    if invalid:
        plan.repair = RepairRecord(
            invalid_ids=invalid,
            source_retrievers=[e.retriever for e in evidence],
            succeeded=False,
        )
        raw2 = call_claude(repair_prompt(report, invalid, shown), SYSTEM, tag="qubot_repair")
        plan.llm_calls += 1
        report = _parse_json(raw2.text)
        invalid = verify_citations(report, shown)
        plan.repair.succeeded = not invalid
        raw = raw2  # cost/cache reflect the last call

    if invalid:
        return QubotAnswer(
            answer="I couldn't ground this answer to specific complaints, so I won't guess.",
            plan=plan, refused=True, reason_code="citation_unverified",
            evidence=evidence, cost_usd=raw.cost_est, cache_hit=raw.cache_hit,
            data_as_of=data_as_of(),
        )

    return QubotAnswer(
        answer=report.get("answer", "").strip(),
        citations=_to_citations(report, shown),
        evidence=evidence,
        plan=plan,
        cost_usd=raw.cost_est,
        cache_hit=raw.cache_hit,
        data_as_of=data_as_of(),
    )
