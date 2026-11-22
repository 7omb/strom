# Run properties

Tests state what holds for every run of a generated pipeline beside its outputs: its calls, its concurrency and what its
consumer sees, because their aim is the bugs nobody wrote a test for; the dedicated tests stay.

Decided with it:

- The leaves record their calls (`Calls` in `tests/hash_leaves.py`), so that a test can state three laws
  (`tests/interpreters/test_streaming.py`): a run makes the calls of the reference semantics, a leaf has at most
  `concurrency` calls at a time, and a pipeline stops taking inputs while its consumer waits.
- The record is a log of call events per leaf that a call only appends to, added up when it is read (`totals_of` in
  `tests/hash_leaves.py`), so that recording holds no lock and makes no call wait for a call of another leaf. The order
  of the events of a leaf is the order of its calls, so the most calls at one time is exact.
- These tests run on `helpers.InlineBackend` too, which runs a pool task on the event loop, because a run without
  threads is a function of its example and a failing one fails again when Hypothesis shrinks it. Only the thread pools
  let the calls of a pool leaf overlap, so the laws of the outputs, the calls and the concurrency run on both.
- The consumer of a run follows a script that Hypothesis draws (`ConsumerScript` in
  `tests/interpreters/test_streaming.py`): it takes outputs and waits, then reads to the end, leaves the block or fails,
  or is cancelled from outside, because the fixed consumers of the dedicated tests are cancelled only where their author
  thought of it.
- What a script checks is stated at the end of the block of `stream`, before the pools are closed, because closing the
  pools closes what a run left.
- The law of the calls holds for runs that succeed, because the reference semantics stops at the first failure, and a
  failing run has made calls for other inputs and branches by then.

**Measured** (2026-11-15 to 2026-11-18; the injected bugs: `docs/decisions/schedule-exploration.md`)

- Each law broke on a bug of its kind in 34 to 88 % of 5000 examples, and none failed on the unchanged code.
- The first run of the consumer's scripts found a bug that no test had: a consumer cancelled one step of the loop after
  it entered the block of `stream` got a `RunFailed`, not its cancellation.
- Of six bugs injected into the paths of leaving, the scripts caught three, and dedicated tests catch the other three.

**Rejected**

- a law that no call of a leaf runs and no iterator of one is open when the pools are closed (closing the pools closes
  what a run left, and on the inline backend the fixture `_no_iterator_left_registered` fails the test already)
- a law that bounds the calls that start after the first failure (its bound, the sum of the leaves' `concurrency`,
  failed on the unchanged code in 3 of 5000 examples)
- the law of the consumer on the thread pools (20 ms of real time per example to tell that a pipeline has stopped)
- a task group in `src/` that cancels in a fixed order (a change of the runtime for the tests' sake)
- counters of the calls under one lock (every call of every leaf passes the same lock, on the event loop too, which the
  code under test does not do; on the free-threaded build it takes interleavings away)
- a log of call events per thread (no call shares a list, but the order across threads needs a clock or a shared
  sequence, and an overlap at the edge of a call is missed)
- the events of `strom.metrics` as the record of the calls (the run under test reports them, on the event loop and per
  step of the fused stage, so they show neither a call that outlives its task nor the calls of the reference semantics)
