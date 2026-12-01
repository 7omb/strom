# Worker pool

The built-in thread and process backends run on their own pool with addressable workers, not on executors, because an
executor needed a separate mechanism for each kind of call that must run on one worker. Queued calls wait in this
process, so a cancelled one never starts on either backend. How it works: `ARCHITECTURE.md`, Concurrency and pools, and
the docstrings of `strom._runtime.pinning_pool` and `strom._runtime.process_backend`.

Decided with it:

- An unpinned call prefers an idle thread that holds no iterator, so that the calls pinned to a holder rarely wait
  behind an unrelated one. A busy thread takes its calls, pinned and unpinned, in the order they arrived.
- One child starts at a time (the reason: the docstring of `_starting` in `strom._runtime.process_backend`). A probe on
  3.14t with 8 workers left 3 of 63 deaths unnoticed without the lock and 0 of 42 with it.
- The pool thread hands a call's result or error to the caller's event loop, which sets it on the caller's asyncio
  future, because a `concurrent.futures.Future` and `asyncio.wrap_future` between them cost a lock, a condition and two
  callbacks per pool task. Cleanups keep their `concurrent.futures.Future`s, because they are rare: a release, the close
  of a worker handle.
- A pool thread asks whether a call's caller still waits by reading the state of that future, which asyncio does not
  promise to be safe from another thread. It is one read, and four threads reading `done()` while the loop completed
  200,000 futures saw no error on 3.14, with and without the GIL (a probe, no proof).

**Measured against the executors** (`bin/ab.py`, `BENCH_SCALE=0.3`, 7 interleaved runs pinned to the P-cores of a hybrid
CPU, 2026-11-11; the pool's time over the executor's): no row is slower, and `run_overhead_new_pools[process]` is at
0.95 (p 0.002). In a probe of 6000 items, the items of one `io_stage` iterator were at 1.06 free-threaded (p 0.002).

**Measured, the result handed to the event loop** (2026-11-13; a probe of 20,000 items of a cheap function, 5 workers
and 5 callers, 9 interleaved rounds pinned to the P-cores; µs per item, medians)

| Probe | GIL, before | GIL, after | Free-threaded, before | Free-threaded, after |
| -- | -- | -- | -- | -- |
| awaiting `ThreadBackend.run` | 48.8 | 34.2 | 13.1 | 7.2 |
| `io_stage(inc, concurrency=5)` in a run | 67.8 | 44.4 | 19.2 | 11.8 |

For comparison, asyncio tasks awaiting `loop.run_in_executor` took 48.9 µs with the GIL and 14.0 free-threaded, in
separate rounds. With the GIL the probe's runs are bimodal: about 20 or about 50 µs for those tasks, with the same
ratios in both modes.

**Rejected**

- cancelling the caller of a call the shutdown drops (until 2026-11-13, as `wrap_future` did): a `CancelledError` in a
  task nobody cancelled, which a `TaskGroup` takes for a child that ended; a run that outlived its pools ended without
  an error, with one of four outputs (a probe; it now fails with the `RuntimeError` of a closed backend)
- a flag that the caller's task sets when it stops waiting, for the thread that takes its call (the task sets it when it
  resumes, an event-loop iteration or more after `task.cancel()`: a call taken in between ran, in a probe with the loop
  busy for 50 ms)
- `ThreadPoolExecutor` and `ProcessPoolExecutor` behind the two backends (until 2026-11-11): they hand a call to any
  worker. The thread backend ignored `affinity` (a sqlite3 cursor in an `io_stage` generator raised `ProgrammingError`
  as soon as more iterators were open than threads) and ordered a release behind the running tasks by done callbacks of
  the tasks whose callers had left; the process backend reached its workers' main threads by signal
  (`docs/decisions/worker-handles.md`); a queued task of a failed run could still start in a process (up to workers + 1
  were dispatched ahead)
- one single-thread `ThreadPoolExecutor` per thread (unpinned calls queue per thread ahead of time: a call waits behind
  a long one while another thread idles)
- one single-process `ProcessPoolExecutor` per worker behind a dispatcher (a manager and a feeder thread per executor:
  550–685 against 249 µs per pool task, a probe with 8 workers and 16 callers, 2026-11-10)
- a thread taking the calls pinned to it before any unpinned one (a thread with several open iterators would never take
  an unpinned call: starvation)
- closing silently what a pool thread still holds at its end (a missed release would pass the tests that check when an
  iterator is closed)
- the failure flag checked by the forwarding thread of a process worker (the backend would need the flag again, see
  `docs/decisions/pools-api.md`; the copy pickled at dispatch does it)
- `check_same_thread=False` as the answer for sqlite3 (sqlite only)
- a pool that knows only asyncio callers (`run` without the private `_submit` and `_Caller`): its tests, which hold
  threads by events and wait on futures from the test's thread, would all have to become async
- `_Promise` or `_Waiter` as the name of `_Caller` (Python has no promises; "waiter" is asyncio's word in its own
  sources only)
- `close` for the pool's `shutdown` (the standard library's word for a pool is `Executor.shutdown`; what a user closes
  is the backend)
- `sequence` for a queued call's `arrival` (the glossary's sequence number is a join's and identifies an input)
- `_reap_child` for `_ProcessWorker._drop` (`ExecutorBackend._drop` does the same with a broken executor, and one
  concept would get two verbs)
- worker processes that are daemons for themselves too (a function could not start a process: "daemonic processes are
  not allowed to have children")
- worker processes that are no daemons, ended by our own exit function (a registry of the children, a flag against
  starts during the exit, state a forked child inherits)
- failing the next pool task of a worker that ended while idle (after an interrupt in a notebook, one failed run per
  worker)
- asking whether the child lives before each call (under forkserver a selector per call)
