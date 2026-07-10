"""Lightweight rule-based symptom extraction.

`// ML-DEFERRABLE`: a sentence-transformer classifier will replace this
in v2.1. Today: keyword + regex lookup over the complaint text. The
output is the same shape (`symptom`, `component_hint`, `severity_hint`)
so the agent contracts don't change.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Symptom → keyword map. The keys are canonical symptom names. The values
# are regex patterns; the first match wins.
SYMPTOM_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "loud_noise",
        re.compile(
            r"\b(loud|grinding|clicking|whining|buzzing|knocking|banging|rattling|squealing|thumping)\b",
            re.I,
        ),
    ),
    (
        "leaking",
        re.compile(r"\b(leak|leaking|drip|puddle|fluid|oil|water under)\b", re.I),
    ),
    (
        "no_power",
        re.compile(
            r"\b(won'?t (turn|start|power on)|dead|no power|completely dead|not responding|won'?t switch on)\b",
            re.I,
        ),
    ),
    (
        "overheating",
        re.compile(
            r"\b(overheat|hot to (the )?touch|burning smell|smoke|fire risk|too hot)\b",
            re.I,
        ),
    ),
    (
        "not_cooling",
        re.compile(
            r"\b(not cooling|won'?t cool|warm instead|not cold|not freezing|cooling failure)\b",
            re.I,
        ),
    ),
    (
        "intermittent",
        re.compile(
            r"\b(intermittent|sometimes|randomly|works (sometimes|fine)|starts? and stops?)\b",
            re.I,
        ),
    ),
    (
        "display_error",
        re.compile(
            r"\b(error code|error f\d|error e\d|garbled|flickering display|dead zone|unresponsive panel|touchscreen)\b",
            re.I,
        ),
    ),
    (
        "connectivity",
        re.compile(
            r"\b(can'?t connect|wi-?fi|wifi|bluetooth|network|app (won'?t|doesn'?t|not)|pair|disconnect)\b",
            re.I,
        ),
    ),
    (
        "battery_drain",
        re.compile(
            r"\b(battery (drains?|dies|dead|swelling|swollen)|won'?t (charge|past \d+%)|charge (to|until))\b",
            re.I,
        ),
    ),
    (
        "noise_vibration",
        re.compile(r"\b(vibration|shak(e|ing)|rattle|bouncing)\b", re.I),
    ),
    ("smoke_burn", re.compile(r"\b(smoke|burning smell|fire|sparking)\b", re.I)),
    (
        "physical_damage",
        re.compile(
            r"\b(crack|broken|shattered|chip|screen damage|back cover popping)\b", re.I
        ),
    ),
]

# Component → symptom affinity. Used to score the component guess.
COMPONENT_HINTS: dict[str, list[str]] = {
    "Compressor": [
        "not_cooling",
        "loud_noise",
        "intermittent",
        "overheating",
        "leaking",
    ],
    "Motor": [
        "loud_noise",
        "noise_vibration",
        "intermittent",
        "no_power",
        "overheating",
    ],
    "PCB": ["display_error", "no_power", "intermittent", "connectivity"],
    "Thermostat": ["not_cooling", "intermittent"],
    "Condenser Coil": ["not_cooling", "leaking"],
    "Fan Motor": ["loud_noise", "noise_vibration"],
    "Drum": ["loud_noise", "noise_vibration"],
    "Door Lock": ["no_power"],
    "Door Switch": ["no_power"],
    "Door Seal": ["leaking"],
    "Drain Pump": ["leaking", "loud_noise"],
    "Water Inlet Valve": ["leaking", "no_power"],
    "Heating Element": ["overheating", "no_power"],
    "Spray Arm": ["loud_noise"],
    "Magnetron": ["no_power", "loud_noise"],
    "Transformer": ["no_power", "overheating"],
    "Display Panel": ["display_error", "physical_damage"],
    "LED Backlight": ["display_error"],
    "Power Supply": ["no_power", "intermittent"],
    "Speaker": ["loud_noise", "no_power"],
    "Wi-Fi Module": ["connectivity"],
    "Battery": ["battery_drain", "physical_damage", "overheating"],
    "Display": ["display_error", "physical_damage"],
    "Charging Port": ["battery_drain", "no_power"],
    "Camera Module": ["display_error"],
    "Motherboard": ["no_power", "intermittent"],
    "Ice Maker": ["not_cooling", "leaking"],
    "Water Dispenser": ["leaking", "no_power"],
    "Steam Unit": ["leaking", "no_power"],
    "Refrigerant Line": ["leaking", "not_cooling"],
    "Inverter Compressor": ["not_cooling", "loud_noise"],
    "Turntable Motor": ["loud_noise", "no_power"],
}


@dataclass(frozen=True)
class SymptomExtraction:
    symptoms: list[str] = field(default_factory=list)
    component_hint: str | None = None
    confidence: float = 0.0

    def to_dict(self) -> dict:
        return {
            "symptoms": self.symptoms,
            "component_hint": self.component_hint,
            "confidence": round(self.confidence, 2),
        }


def extract_symptoms(
    text: str, known_component: str | None = None
) -> SymptomExtraction:
    """Extract canonical symptoms and a component hint from free text.

    The component hint is biased by the *known* component on the ticket
    (if any) so the agent stays consistent with the structured field.
    """
    if not text:
        return SymptomExtraction()
    found: list[str] = []
    for name, pat in SYMPTOM_PATTERNS:
        if pat.search(text):
            found.append(name)
    if not found:
        return SymptomExtraction(symptoms=["unspecified"], confidence=0.2)
    component_hint = _best_component(found, known_component)
    confidence = min(1.0, 0.4 + 0.15 * len(found))
    return SymptomExtraction(
        symptoms=found, component_hint=component_hint, confidence=confidence
    )


def _best_component(symptoms: list[str], known_component: str | None) -> str | None:
    if known_component and known_component in COMPONENT_HINTS:
        return known_component
    # Score each component by how many extracted symptoms it explains.
    best: tuple[int, str | None] = (0, None)
    for component, affinity in COMPONENT_HINTS.items():
        overlap = sum(1 for s in symptoms if s in affinity)
        if overlap > best[0]:
            best = (overlap, component)
    return best[1]
