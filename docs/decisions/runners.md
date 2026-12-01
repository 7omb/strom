# Runners

There is one runner, and it is async only, `async with stream(stage, inputs, pools) as outputs`, because a loop driven
from sync code costs 24 µs per resume. Its name pairs with `run_reference`.

Decided with it:

- The inputs belong to the caller and are not closed. An error of the inputs ends the run like a step's (failure flag
  set), without a stage note.
- The outputs are a class (`_Outputs`), so that several consumers may share it. A consumer outside the block gets
  `RuntimeError`.
- What a consumer that waits gets after a failure: the module docstring of `strom._runners`.
- Folds over a whole run are the consumer's code.
- The costs of the runner: `docs/decisions/runner-costs.md`.

**Rejected**

- a sync runner on a thread (it changes where event-loop functions run)
- an async generator as the outputs (no two consumers; PEP 789's hazard when iterated directly)
- a waiting consumer giving the block's cancellation one loop iteration before it takes itself for one outside the block
  (until 2026-11-11: the cancellation takes an iteration per task group around the consumer, so from three groups on the
  consumer raised the `RuntimeError`, which the block then raised beside the run's error)
- an `asyncio.Event` made per run for a consumer's wait for the end of the block (about 1% of a run of one item:
  `run_overhead_one_item` at 1.012 and 1.005, p 0.044 and 0.007; `bin/ab.py`, `BENCH_SCALE=0.5`, 15 interleaved runs
  pinned to the P-cores, 2026-11-11)
