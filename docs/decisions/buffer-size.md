# Buffer size

The default `buffer_size` of the steps that wait (`io_stage`, `cpu_stage`, `async_stage`) stays 10, because a larger
queue gains a few percent at most, also at concurrency 16, less than the spread of the runs. It is the size of the
step's output queue (`DEFAULT_BUFFER_SIZE` in `strom._stages.model`). Event-loop steps size theirs from the consumer's
concurrency (`docs/decisions/fusion.md`). At concurrency 4 every kind is at its plateau by 10.

Measured 2026-11-13 (Python 3.14.8 with the GIL, pinned to the P-cores, 5 rounds with the sizes interleaved; µs per
item, medians; cpu on threads). Cheap: the step on 10,000 items, then `stage(neg)`. Jittered: the step and an `io_stage`
after it, both sleeping 0–2 ms per item in a fixed pattern, 400 items.

| Concurrency 4 | 1 | 2 | 4 | 10 | 20 | 50 |
| -- | -- | -- | -- | -- | -- | -- |
| cheap `io_stage` | 88.8 | 80.2 | 73.9 | 71.7 | 73.9 | 73.7 |
| cheap `cpu_stage` | 85.9 | 76.8 | 73.2 | 72.4 | 73.2 | 75.1 |
| cheap `async_stage` | 17.3 | 13.8 | 12.8 | 11.3 | 11.5 | 11.1 |
| jittered `io_stage` | 447 | 424 | 401 | 392 | 409 | 406 |
| jittered `cpu_stage` | 437 | 426 | 397 | 399 | 399 | 390 |
| jittered `async_stage` | 448 | 422 | 386 | 378 | 373 | 375 |

| Concurrency 16 | 4 | 10 | 16 | 32 | 64 |
| -- | -- | -- | -- | -- | -- |
| cheap `io_stage` | 68.3 | 64.9 | 60.0 | 62.8 | 61.6 |
| cheap `cpu_stage` | 66.8 | 63.0 | 61.3 | 61.3 | 61.4 |
| cheap `async_stage` | 13.4 | 12.9 | 12.8 | 12.6 | 11.4 |
| jittered `io_stage` | 155 | 154 | 153 | 153 | 147 |
| jittered `cpu_stage` | 153 | 150 | 154 | 151 | 148 |
| jittered `async_stage` | 108 | 107 | 111 | 107 | 96 |

The minimums scatter between two modes of the thread scheduling (about 2× apart, as in `docs/decisions/worker-pool.md`),
so the medians are the reading; differences of a few percent need `bin/ab.py`.

**Measured** (2026-11-19; the inline backend, async leaves with one output per input, inputs without end)

What a run has taken when its reader holds one output and the run has gone quiet.

- A chain takes the sum of what its queues and tasks hold:
  `test_a_waiting_chain_has_taken_what_its_queues_and_tasks_hold` in `tests/interpreters/test_streaming.py` states it,
  and the docstring of `inferred_queue_size` in `strom._interpreters.steps` gives the size of a queue that an event-loop
  step or the run's inputs fill. The bound of 2000 inputs for generated pipelines misses an output queue of twice its
  size.
- A route takes its inputs up to the first one whose branch is full, so what `left(f)` takes depends on the order of the
  inputs, and a larger buffer of f may take fewer of them: with two `Right` then a `Left` in turn, 71 inputs at a buffer
  of 1 and 68 at 4 and at 20; with inputs of one side only, the same or more.

**Rejected**

- a bound of the inputs taken for every generated 1:1 pipeline, the sum of what the queues and tasks of its term hold
  (it is loose by the branches that an input does not take, and it needs a rule per combinator that no measurement has
  confirmed: a route takes by the order of its inputs)
- a default that grows with the step's concurrency, as the event-loop queues do (`max(10, 2 × concurrency)`): it gains
  up to 8% for cheap io tasks at concurrency 16 by the medians, which is within the spread; not measured with
  `bin/ab.py`
