"""Rule-based severity scorer (v2 default).

`// ML-DEFERRABLE`: replaced by `xgboost.py` once `models/severity_xgb.joblib`
is on disk. The output shape (SeverityScore) is identical.
"""

from __future__ import annotations

from src.ml_runtime.interfaces import SeverityScore, SeverityScorer

CRITICAL_TRIGGERS = {
    "smoke",
    "fire",
    "sparking",
    "burning smell",
    "shock",
    "safety",
    "won't turn on",
    "completely dead",
    "food is spoiling",
    "urgent",
    "safety concern",
    "fire risk",
    "swelling",
    "back cover is popping",
    "seized",
    "tripped the breaker",
    "leaking oil",
    "escalated",
}
UP_TRIGGERS = {
    "broken",
    "stopped working",
    "doesn't work",
    "fails",
    "failed",
    "noisy",
    "loud",
    "leaking",
    "overheating",
    "won't cool",
    "intermittent",
    "flickering",
    "draining",
    "warranty",
    "refund",
    "disappointed",
    "third time",
    "fourth time",
    "5th time",
    "third complaint",
    "fourth complaint",
    "multiple issues",
}
DOWN_TRIGGERS = {
    "reset",
    "minor",
    "small",
    "intermittent but works",
    "instructions",
    "how to",
    "question about",
    "curious",
    "want to know",
    "remote",
    "pairing",
    "won't pair",
    "app",
    "wifi",
    "bluetooth",
}


class RuleBasedSeverityScorer:
    name = "severity.rules.v1"

    def score(
        self,
        text: str,
        *,
        word_count: int | None = None,
        repeat_count: int = 0,
        age_months: int | None = None,
    ) -> SeverityScore:
        if not text:
            return SeverityScore("Low", 0.1, 0.2, ["empty_text"])
        text_l = text.lower()
        signals: list[str] = []
        crit = up = down = 0
        for t in CRITICAL_TRIGGERS:
            if t in text_l:
                crit += 2
                signals.append(f"crit:{t}")
        for t in UP_TRIGGERS:
            if t in text_l:
                up += 1
                signals.append(f"up:{t}")
        for t in DOWN_TRIGGERS:
            if t in text_l:
                down += 1
                signals.append(f"down:{t}")
        if repeat_count >= 2:
            up += 2
            signals.append(f"repeat:{repeat_count}")
        if age_months is not None and age_months < 6:
            up += 1
            signals.append(f"new_unit:{age_months}mo")
        wc = word_count if word_count is not None else len(text.split())
        if wc > 60:
            up += 1
            signals.append(f"length:{wc}")
        raw = max(0.0, min(1.0, 0.15 + 0.18 * crit + 0.06 * up - 0.08 * down))
        sev = "Critical" if raw >= 0.7 else "Medium" if raw >= 0.35 else "Low"
        confidence = min(1.0, 0.3 + 0.1 * len(signals))
        return SeverityScore(
            severity=sev, score=raw, confidence=confidence, signals=signals
        )
