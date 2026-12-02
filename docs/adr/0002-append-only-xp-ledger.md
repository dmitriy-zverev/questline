# ADR-0002: Append-only XP ledger

- **Status:** accepted
- **Date:** 2026-11-30

## Context

XP can be modelled as a mutable `users.xp` counter or as a table of immutable facts. Levels,
attributes, streaks and boss damage all need XP, and the LLM judge means XP arrives through a path
that can be retried, duplicated, or corrected.

## Decision

XP lives in `xp_event`: one row per awarded event, never updated or deleted.

```
xp_event(id, owner_id, delta, reason, source_type, source_id, local_date, created_at)
```

Balances, level, attribute levels, streaks and boss damage are derived by query:

```sql
SELECT sum(delta) FROM xp_event WHERE owner_id = $1;            -- total XP
SELECT sum(delta) FROM xp_event WHERE owner_id = $1 AND local_date = $2;
```

Corrections are new rows with a negative `delta`, referencing the row they correct.

## Consequences

- Idempotency is enforceable: `UNIQUE (source_type, source_id, reason)` makes double-award on retry
  impossible.
- Every number on screen is explainable by replaying the ledger, which is what makes corrections
  safe: nothing is overwritten.
- Reads are more expensive than a counter; mitigated by an index on `(owner_id, local_date)` and,
  if needed later, a materialized projection. Not before it hurts.
- The boss has no `hp` column: its HP is a rule (`7 × daily_target_xp`), its damage is
  `sum(delta) WHERE local_date BETWEEN week_start AND week_end`.
