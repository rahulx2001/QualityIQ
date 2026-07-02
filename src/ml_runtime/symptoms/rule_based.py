"""Rule-based symptom extractor (v2 default).

`// ML-DEFERRABLE`: replaced by `transformer_classifier.py` once
`models/symptom_classifier/` is on disk.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.ml_runtime.interfaces import SymptomExtraction, SymptomExtractor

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


class RuleBasedSymptomExtractor:
    name = "symptoms.rules.v1"

    def extract(
        self, text: str, known_component: str | None = None
    ) -> SymptomExtraction:
        if not text:
            return SymptomExtraction()
        found: list[str] = []
        for name, pat in SYMPTOM_PATTERNS:
            if pat.search(text):
                found.append(name)
        if not found:
            return SymptomExtraction(symptoms=["unspecified"], confidence=0.2)
        # Bias by the known component (from the structured ticket field).
        component_hint = known_component if known_component in COMPONENT_HINTS else None
        if component_hint is None:
            best: tuple[int, str | None] = (0, None)
            for component, affinity in COMPONENT_HINTS.items():
                overlap = sum(1 for s in found if s in affinity)
                if overlap > best[0]:
                    best = (overlap, component)
            component_hint = best[1]
        confidence = min(1.0, 0.4 + 0.15 * len(found))
        return SymptomExtraction(
            symptoms=found, component_hint=component_hint, confidence=confidence
        )
