# Schedule exploration

Tests leave the schedule to the event loop and the pool threads and vary the pipelines, not the schedule, because no
order, pause or gate that Hypothesis drew caught an injected bug that the stock schedule missed.

Decided with it:

- A race between a pool thread and the loop gets a test at the pool that states its property, because the laws of a run
  cannot see it: a call that runs for nobody changes neither the outputs nor the errors.
- A window of a few bytecodes is widened in such a test by a lock that holds its thread after giving the lock up
  (`HoldingLock` in `tests/runtime/test_pinning_pool.py`), because no generated run hit the two wake-up windows of the
  pinning pool.
- What makes a failing example repeat is a backend without threads, `helpers.InlineBackend`:
  `docs/decisions/run-properties.md`.

**Measured** (2026-11-15 to 2026-11-17)

Twelve bugs were injected into copies of `src/strom` where the code names an order that must hold: in the join, the
admission of `gather` and `loop`, the steps, the handling of a skipped pool task and the pinning pool. An experiment
counts the Hypothesis seeds in which 300 examples of the law "a run agrees with the reference semantics" found a bug.

- No drawn schedule found a bug that the stock one missed, and the gate lost three bugs of the join that the stock
  schedule found in 3 to 5 of 5 seeds.
- In a scenario that asserts "a cancelled call never runs", pauses of the loop found the race of the commit 3305de5 in 5
  of 5 seeds, and the stock loop found it in 2 of 5.
- On the thread pools 81 of 128 failing examples failed again in all of 10 repetitions; on backends without threads all
  of 275 did.
- The whole suite caught every injected bug that an experiment caught, by a dedicated test.

**Rejected**

- an event loop for tests whose ready queue picks the next callback by a draw of Hypothesis (no detection gained; it
  relies on private attributes of the loop)
- pauses of the loop at drawn callbacks in the generated law tests (no detection gained; they help where a test asserts
  the property of the race, which the tests of the pool do with events)
- sleeps in the leaves that a hash of the input decides (no detection gained)
- a gate that orders the calls of the leaves (one result at a time reaches a quiet loop, so the overlaps that the bugs
  of the join need are gone)
- a law that no leaf is called after the stream is left (closing the pools cancels the calls that wait, so it saw
  neither race)
