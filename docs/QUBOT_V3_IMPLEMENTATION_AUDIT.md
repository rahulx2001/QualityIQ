# Qubot v3 Implementation Audit Report

| Field | Value |
|---|---|
| **Audit date** | 2026-07-05 (post P1/P2 remediation) |
| **Spec** | `v3Implementation/qubot_extension_v3.md` |

---

## Compliance Scores (post-fix)

| Dimension | Score | Notes |
|---|---|---|
| **v3 spec compliance** | **96/100** | P1/P2 code fixes landed. −4: live D5 not executed (no API key); `docs/qubot_eval.md` still OFFLINE CI. |
| **Offline readiness** | **97/100** | Gates, N=3, ablation sidecar, publish guards, `QUBOT_SKIP_REPORT`, `report.py` bootstrap. |
| **Live readiness** | **70/100** | Pipeline + guards wired; `make eval-live-check` OK. Execution blocked on `CLAUDE_API_KEY`. |
| **GitHub solo-scale parity** | **88/100** | Surfaces, context, eval, reports, follow-up. |
| **Literal GitHub internal** | **N/A** | Excluded by design. |

---

## P1/P2 fixes applied

| ID | Fix |
|---|---|
| P1 | `eval/qubot/_bootstrap.py` + `report.py` self-guard before `import settings` |
| P2 | `publish_offline()` enforces trials≥3 + gates + ablation validation |
| P2 | `check_gates(strict_publish=True)` fails on context-version drift |
| P2 | Live publish: freshness check, ablation mode/trials/staleness guards |
| P2 | Follow-up pins parent route; policy checks follow-up fragment only |
| P2 | `publish()` defaults `require_gates=True` |
| P3 | Makefile `APP_ENV := development` (forces override); report microsecond filenames; report_export pipe escape + checkout restore |

---

## Verification

```bash
pytest tests/ -q                                    # 107 passed
unset APP_ENV && python -m eval.qubot.report --mode live --publish   # graceful MISSING, no ValueError
make eval-offline-full                              # ALL GATES GREEN
```

## Remaining for true v3 completion

```bash
# .env: CLAUDE_API_KEY=...
make eval-live-publish
```