# Worker handles

Setup and teardown per process for blocking functions is a worker handle: `worker_handle(open, pools)` is an
`async with` block giving a `WorkerHandle`, and `using(handle, fn)` is an ordinary function of one input, so that no
leaf, interpreter or pass knows handles. The rules a user sees: user guide, Worker handles and Failures. What it means,
who shares a handle and how it works: the docstring of `strom._runtime.worker_handles.worker_handle`; the states of a
key: that of `strom._runtime.worker_handles.handle_table`; the close on `Processes`: that of
`strom._runtime.process_backend` and `docs/decisions/worker-pool.md`.

Decided with it:

- `WorkerHandle`, `worker_handle` and `using` live in `_runtime`, because they need `Pools` and `_stages` imports
  nothing of `_runtime`; `Using` is data in `_stages.model`.
- `using` is typed as what it gives, a function of one input, so the class behind it stays private.

Sources: Pekko `mapWithResource`, Beam `DoFn` setup/teardown and `Shared`, Dask worker plugins, Ray actors, SQLAlchemy
pooling guidance (one engine per process).

**Rejected**

- `Using` as a public name (until 2026-11-11: public only as the type `using` returned, which no caller has to name)
- a module-level declaration closed when the workers end (setup and teardown invisible; teardown only at the `Pools`'
  end)
- a key per `using` (two stages would hold two pools per worker)
- keying handles by the opener object (a `partial` or lambda is a new object after unpickling)
- a leaf member holding the opener (an arm in every `Leaf` dispatcher for what `__call__` says)
- `io_stage(fn, using=open)` (fn's arity depends on a keyword: overloads the checkers infer differently)
- a connection as the handle (inputs share it: transactions would mix)
- a handle per step task and run (a shared pool with a checkout per input does the same; flushing at a run's end is a
  separate task, B23 in `docs/todo.md`)
- a handle per thread closed on its own thread (what a handle is for, an engine, a client, a model, is shared by the
  threads of a process; a thread-bound object is opened per input in `fn`, whose iterator stays on its thread)
- opening on the event loop's thread (openers block)
- opening eagerly on every worker (opens where nothing uses it)
- closing a handle after an input's error (others share it)
- processes on a `ProcessPoolExecutor`, whose idle workers only a call or a signal reaches (2026-11-08 to 2026-11-11):
  the parent woke the processes holding a handle with `SIGUSR1`, and each closed it between two calls; that was the
  largest module of the runtime, POSIX only, with a reserved signal
- separate open/close callbacks or a setup/call/close class (a context manager is Python's bracket)
- a `check=` parameter, retrying openers, wrapping the user's pool (the pool's and the retry policy's jobs)
- as names of the worker-side closes of `strom.backends` (2026-11-09: `close_process_handle(key)` and
  `close_all_process_handles()`, told apart at a glance): `close_handle_here`/`close_worker` (`_here` names no scope;
  `close_worker` read as the pair of the unrelated `init_worker`)
- as names of the worker-side closes: `close_handle`/`close_handles` (`Backend.close_handle` has that name and calls the
  function in each process)
- as names of the worker-side closes: `close_handle_in_process`/`close_handles_in_process` (differ by one letter)
