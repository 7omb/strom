# Runner costs

An event-loop step, or a fused group of them, pays about 0.8 µs per input for an async generator around its outputs,
which is accepted, because the way around it is a second inner loop on the hottest path. The generators are `expanding`
in `strom._interpreters.item_fns` and `_fair` in `strom._interpreters.fusion`. They are there because the task loop
(`_run_step_tasks` in `strom._interpreters.steps`) iterates every step's outputs as an `ItemFn`, one async interface for
the leaves that wait and those that don't.

- The cost is visible only in runs of cheap event-loop steps on many inputs. Next to a pool step the 0.8 µs are 2–3%,
  less than the difference between two runs of the same pool step (Measured).
- Reconsider the choice when a use needs the throughput of runs made only of event-loop steps.
- `stream` adds 1–3% per input for the cheap rows (async iteration of the outputs) and about 42 µs per run (its task
  group, run task and future).

Measured 2026-11-13 (Python 3.14.8 with the GIL, pinned to the P-cores, minimum of 15 interleaved runs, the medians
within 3%; probes in `.checks/probes/`, `b2_*`), µs per item:

| Stage | 50,000 inputs | one input making them |
| -- | -- | -- |
| `identity()` | 2.31 | 1.39 |
| `stage(neg)` | 2.37 | 1.41 |
| `identity() \| stage(neg)` (a group of 2) | 3.81 | 1.81 |
| `stage(neg)` three times (a group of 3) | 4.18 | 2.18 |

| Per input, outside a run | µs |
| -- | -- |
| an async generator iterated with `async for` (`expanding`) | 0.78 |
| the same through `_fair` | 0.80 |
| iterating `fn(item)` directly | 0.05 |
| a `get_nowait` from the input queue | 0.13 |

| Next to pool steps (20,000 inputs, minimum of 9), µs per item | Alone | With the two event-loop steps after it |
| -- | -- | -- |
| `stage(neg) \| where(is_odd)`, the two event-loop steps | 3.37 |  |
| `io_stage(inc, concurrency=8)` | 53.1 | 31.4 |
| `cpu_stage(inc, concurrency=4)` on threads | 25.1 | 29.1 |

**Rejected**

- an internal source-like step in the runner fused with the stage's first steps (fixes only the first step of a run; its
  name in group names and stage notes)
- a sync ItemFn for event-loop leaves, iterated by a second inner loop of the task loop, with a group's sync function
  carried by a callable class on its `AsyncExpand` leaf, told apart by a generic `TypeIs` guard (a class pattern loses
  the type parameters in all three checkers): it gains 0.8 µs per input of event-loop steps and costs a second code path
  of closing, cancellation, fairness (SKIPs) and blocked time on the hottest path
- a sync ItemFn and a second inner loop of the task loop for single event-loop steps only, without the carrier for
  groups (it costs the same second code path of closing, cancellation, fairness and blocked time, for single steps
  alone)
- a group as an `Expand(resource=None)` leaf whose function emits SKIPs (a group would be an event-loop step again:
  fusion idempotent only through a marker check in `_event_loop_fn`)
- a private leaf kind for groups (an arm in every `match` on `Leaf` for what `AsyncExpand` carries already)
- separate task loops per leaf kind (duplicated code, `docs/decisions/metrics-check.md`)
