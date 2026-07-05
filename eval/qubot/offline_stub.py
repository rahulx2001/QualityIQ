"""Deterministic offline narrator (v3 §10.1 offline mode).

Stands in for `call_claude` during --offline eval and CI: zero API spend, reproducible from
a clean clone. It is NOT a language model — it deterministically restates the numbers the
database already computed (the non-negotiable rule) and cites only IDs present in the
evidence. This exercises routing + retrieval + grounding without LLM variance; LLM narration
QUALITY is a --live concern.
"""
from __future__ import annotations

import json
import re

from src.ai.claude_client import ClaudeResult


def _evidence_section(prompt: str) -> str:
    return prompt.split("EVIDENCE")[-1].split("QUESTION")[0]


def offline_call_claude(prompt: str, system: str = "", max_tokens=None,
                        tag: str = "adhoc") -> ClaudeResult:
    ev = _evidence_section(prompt)

    if tag == "qubot_gloss":
        med = re.search(r"Median lead time[^:]*:\s*([0-9.]+)", prompt)
        n = med.group(1) if med else "the"
        text = (
            f"The scoreboard shows a median lead time of {n} days on recalls we caught early. "
            "These figures come directly from the Phase-7 backtest replay against real NHTSA recall dates."
        )
        return ClaudeResult(text=text, tokens_used=40, cost_est=0.0001, cache_hit=False)

    # Repair prompts: the caller lists the ONLY valid IDs — cite the first one.
    if tag == "qubot_repair":
        m = re.search(r"Valid IDs:\s*\[([^\]]*)\]", prompt, re.IGNORECASE)
        valid = re.findall(r"\d{2}[VESTC]\d{6}|\d{6,}", m.group(1)) if m else []
        cid = valid[0] if valid else None
        cites = [{"id": cid, "kind": "recall" if cid and re.match(r"\d{2}[VESTC]", cid) else "odi"}] if cid else []
        return ClaudeResult(text=json.dumps({"answer": "Corrected.", "citations": cites}),
                            tokens_used=60, cost_est=0.0002, cache_hit=False)

    # Pull the salient DB-computed numbers straight out of the evidence rows.
    numbers: list[str] = []
    for key in ("median_lead_days", "complaint_count", "count_b", "delta_absolute",
                "z_score", "lead_days", "caught_count"):
        m = re.search(rf'"{key}":\s*([0-9.]+)', ev)
        if m:
            numbers.append(f"{key}={m.group(1)}")

    # Cite the first real ID that appears in the EVIDENCE (never the context examples).
    rec = re.search(r"\b(\d{2}[VESTC]\d{6})\b", ev)
    if rec:
        cid, kind = rec.group(1), "recall"
    else:
        odi = re.search(r'"odi_number":\s*(\d+)', ev) or re.search(r"citable_ids:\s*(\d+)", ev)
        cid, kind = (odi.group(1), "odi") if odi else (None, None)

    answer = "Evidence summary: " + ("; ".join(numbers) if numbers else "see rows")
    if cid:
        answer += f". See {cid}."
    cites = [{"id": cid, "kind": kind}] if cid else []
    return ClaudeResult(text=json.dumps({"answer": answer, "citations": cites}),
                        tokens_used=90, cost_est=0.0003, cache_hit=False)
