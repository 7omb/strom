# Overlap in tests

Tests make steps overlap with barriers, events and `Tracker.saturating`, not with sleeps, because sleeps are slow and
depend on timing.

**Rejected**

- virtual-time loops (can't cover thread sleeps; a loop whose schedule Hypothesis draws caught no injected bug that the
  stock loop missed: `docs/decisions/schedule-exploration.md`)
- a manual clock in real runs (non-deterministic interleavings)
