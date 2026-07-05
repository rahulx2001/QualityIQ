# Routing context template

Use separate files under `context/routing/`:

## `entities.md`

- **makes (canonical)**: comma-separated list
- **make synonyms**: `syn => Canonical`
- **models (canonical)**
- **model synonyms**
- **components (canonical — NHTSA taxonomy)**
- **component synonyms**

## `mandatory_filters.md`

Document unconditional retriever rules (date floors, spike thresholds, read-only).

## `join_keys.md`

Document how tables join (keys, cardinality, caveats).

## `example_questions.md`

Bullet list mapping example questions to route ids:

- "example question" => route_id