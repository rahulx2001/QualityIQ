# Semantic context template

Use separate files under `context/semantics/`:

## `metric_definitions.md`

Every metric line must be formula-shaped:

```
metric_name = expression or definition
```

## `domain_glossary.md`

Terms the narrator may use, tied to schema columns.

## `caveats.md`

Known data quality limits, stale windows, and interpretation traps.

## `refusal_policy.md`

## MUST refuse (reason_code in parentheses)

Numbered rules with triggers and `reason_code` values consumed by `policy.py`.