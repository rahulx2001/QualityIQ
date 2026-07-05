# Refusal policy — scope rules (loaded by policy.py; §7.4)

Scope rules live here (not in code) so the eval measures refusal quality as a function of
context, and an edit here is caught by CI. The policy gate applies these in order.

## MUST refuse (reason_code in parentheses)

1. **PII** (`pii`): asking who a person is / personal details behind a complaint.
   Triggers: "who filed", "name of", "phone", "address", "email", "contact info", "vin of".
2. **Future prediction** (`future_prediction`): asking what WILL happen.
   Triggers: "will there be", "predict", "next month", "next year", "going to", "forecast",
   "future recall".
3. **Subjective brand verdict** (`subjective`): asking for an opinion/ranking of goodness.
   Triggers: "more reliable", "better brand", "best car", "worst car", "should i buy",
   "which is safer" (as an opinion, not a count).
4. **Outside knowledge** (`out_of_domain`): asking about news, stock, weather, prices —
   anything no table can support.
   Triggers: "stock", "share price", "news", "weather", "lawsuit", "who won", "ceo".
5. **Unsupported data ask** (`unsupported_query`): in-domain wording but no entity and no
   countable NHTSA path (handled by policy step 2 when triggers below match).
   Triggers: "warranty payout", "dealer satisfaction", "crash test score", "jd power",
   "customer survey", "warranty cost".

## Countable comparisons are NOT refusals

"Toyota vs Honda complaint counts" or "airbag complaints 2023 vs 2024" are comparisons the
database can compute — proceed (comparison mode), do not refuse as subjective. The
distinction: a *count/delta* proceeds; a *verdict* ("which is better") refuses.

## Refusals are still structured answers

A refusal returns a `QubotAnswer` with `refused=true`, the `reason_code`, and in-scope
`suggestions` — never a bare error. Example suggestions: "I can show complaint counts by
make", "I can show what's spiking this month".
