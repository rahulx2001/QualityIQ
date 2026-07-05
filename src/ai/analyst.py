"""Phase-8 grounded RCA analyst (v3 §1, G0-7).

Uses the pinned call_llm(tag=) client and verify_citations — the same trust chain as Qubot.
"""
from __future__ import annotations

from src.ai.claude_client import call_llm
from src.ai.grounding import verify_citations

SYSTEM = (
    "You are a quality intelligence analyst. Narrate only facts present in the evidence. "
    "Respond with JSON: "
    '{"narrative": "<prose>", "citations": [{"id": "<id>", "kind": "odi|recall"}]}'
)


def generate_rca_report(evidence_text: str, *, tag: str = "rca") -> dict:
    """Generate a grounded RCA narrative from pre-computed evidence (no DB access here)."""
    prompt = f"EVIDENCE:\n{evidence_text}\n\nWrite a concise root-cause summary. JSON only."
    result = call_llm(prompt, SYSTEM, tag=tag)
    import json
    import re

    raw = result.text.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    report = json.loads(m.group(0)) if m else {"narrative": raw, "citations": []}
    shown = set()
    invalid = verify_citations(report, shown)
    report["_grounded"] = not invalid
    report["_cost_usd"] = result.cost_est
    return report