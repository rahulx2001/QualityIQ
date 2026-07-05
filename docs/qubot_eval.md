# Qubot eval results (OFFLINE CI)

> **Note:** Ship gates below are from the deterministic offline harness (fixture DB, stub narrator).
> Re-run with `python -m eval.qubot.run_eval --live --trials 3` and
> `python -m eval.qubot.report --mode live --publish` to replace this table with live Claude numbers.

_Run: 2026-07-05T10:07:03.059590+00:00 · context_version `093403f0f193` ·
trials 3 · n=72_

## Ship gates

_8 v3 gates + 1 policy gate = 9 ship gates._

| metric | value | gate |
|--------|-------|------|
| routing accuracy | 1.000 | >= 0.85 |
| citation-valid rate | 1.000 | >= 0.95 |
| answer accuracy | 1.000 | >= 0.80 |
| refusal precision | 1.000 | >= 0.90 |
| over-refusal | 0.000 | <= 0.05 |
| fast-path correctness | 1.000 | == 1.00 |
| policy-decision accuracy | 1.000 | == 1.00 |
| latency p50 (ms) | 5.000 | <= 3000 |
| latency fast (ms) | 4 | <= 1500 |

## Routing accuracy by tier

| tier | correct |
|------|---------|
| confusion | 6/6 |
| easy | 15/15 |
| hard | 12/12 |
| medium | 18/18 |
| vague | 6/6 |
| refuse | 12/12 |

## Context ON/OFF ablation (PRD G5)

_Run: 2026-07-05T10:07:06.683087+00:00 · mode: offline · trials: 3_

| variant | routing | answer | refusal | latency p50 (ms) | context_version |
|---------|---------|--------|---------|------------------|-----------------|
| ON | 1.0 | 1.0 | 1.0 | 5 | `093403f0f193` |
| OFF | 1.0 | 1.0 | 1.0 | 5 | `e3b0c44298fc` |

> Offline ablation uses the deterministic narrator stub; live ablation (`make eval-live` with
> `--context-ablation`) is required to measure real narration impact.

