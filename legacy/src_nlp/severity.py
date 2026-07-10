"""Rule-based severity scoring.

`// ML-DEFERRABLE`: an XGBoost classifier replaces this in v2.1 once we
have 5k labeled tickets. The output shape is the same so the agent
contracts don't change.
"""

from __future__ import annotations

from dataclasses import dataclass

# Words / phrases that push severity upward.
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


@dataclass(frozen=True)
class SeverityScore:
    severity: str  # 'Low' | 'Medium' | 'Critical'
    score: float  # 0..1 raw score
    confidence: float  # 0..1 how confident we are
    signals: list[str]  # which triggers fired

    def to_dict(self) -> dict:
        return {
            "severity": self.severity,
            "score": round(self.score, 2),
            "confidence": round(self.confidence, 2),
            "signals": self.signals,
        }


def score_severity(
    text: str,
    *,
    word_count: int | None = None,
    repeat_count: int = 0,
    age_months: int | None = None,
) -> SeverityScore:
    """Score severity from free text and a few structured hints.

    The model is intentionally simple so it is auditable per the
    architecture's "click-to-verify" contract — every signal is
    surfaced in `signals`.
    """
    if not text:
        return SeverityScore("Low", 0.1, 0.2, ["empty_text"])
    text_l = text.lower()
    signals: list[str] = []
    crit = 0
    up = 0
    down = 0

    for trigger in CRITICAL_TRIGGERS:
        if trigger in text_l:
            crit += 2
            signals.append(f"crit:{trigger}")
    for trigger in UP_TRIGGERS:
        if trigger in text_l:
            up += 1
            signals.append(f"up:{trigger}")
    for trigger in DOWN_TRIGGERS:
        if trigger in text_l:
            down += 1
            signals.append(f"down:{trigger}")

    if repeat_count >= 2:
        up += 2
        signals.append(f"repeat:{repeat_count}")
    if age_months is not None and age_months < 6:
        up += 1
        signals.append(f"new_unit:{age_months}mo")

    wc = word_count if word_count is not None else len(text.split())
    # Long rants escalate by 1 signal of UP.
    if wc > 60:
        up += 1
        signals.append(f"length:{wc}")

    raw = 0.15 + 0.18 * crit + 0.06 * up - 0.08 * down
    raw = max(0.0, min(1.0, raw))

    if raw >= 0.7:
        sev = "Critical"
    elif raw >= 0.35:
        sev = "Medium"
    else:
        sev = "Low"

    # Confidence: high if multiple strong signals, low if only one weak one.
    confidence = min(1.0, 0.3 + 0.1 * len(signals))

    return SeverityScore(
        severity=sev, score=raw, confidence=confidence, signals=signals
    )
