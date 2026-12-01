# Module structure

The private packages are split by role and import one way; inside a package the modules are split by feature, each named
after its one concept. A feature its consumers use is one module or sub-package with everything only it needs, and code
that several features share is a separate module. The rules are in `ARCHITECTURE.md`, Conventions (module layout,
Naming), and the layout they give is in its Packages.

Decided with it:

- Factories and combinators are separate modules. A factory makes a stage from a user function or from none, so `tag_by`
  and `duplicate` are factories too, and a combinator makes one from stages.
- Join, route, gather and loop stay in `streaming` with the dispatcher they recurse into, because a separate module
  would import it back. `Stage.__repr__` imports `display` when called, because `display` matches on the kinds.
- `RunFailed` and `run_failed` are in `_interpreters.failures`, because the runner and `strom.testing` both use them.
- How a run uses the pools (`offloaders`) is a module of `_interpreters`, so that `_runtime` imports nothing of
  `_metrics` and knows no runs, and the reference semantics imports nothing of `_runtime`.
- `_runtime` has a slice per backend, named after its backend class, with its config beside it. A backend is composed of
  parts, is final and implements the contract directly: none inherits from another.
- A sub-package's `__init__` holds only a docstring, so that a name has one import path and `_runtime.worker_handles`
  spans two levels of `_runtime` without a cycle.
- Privacy is by namespace (the rule: `ARCHITECTURE.md`, Conventions): a module exports a function for what others need
  from its internals (`check_open`, not the message constant), and tests import internals from their modules.
- Classes report their module: mypy's `reveal_type`, reprs, pickles and pydoc show `strom._stages.model.Stage` (mypy's
  error messages keep `Stage`).

Precedents for the slices:

- `concurrent.futures` has `_base` plus a module per executor, and `process` holds its whole machinery.
- asyncio has `base_events` plus a module per loop flavour.
- anyio has `_core` plus a module per backend. Its module for asyncio has 3300 lines in 4.16.0, which is why shared code
  stays out of the slices.

**Measured**

- Against the single module: interleaved medians of 1.00 and 1.00 (2026-11-03).
- The backends from parts (`bin/ab.py`, `BENCH_SCALE=0.5`, 9 interleaved runs each, 2026-11-09): every row is within
  noise but `run_overhead_new_pools[process]`, which follows where the processes land, and `gc.freeze()` in the workers
  changed nothing (2026-11-13).

**Rejected**

- `ExecutorBackend` as the base class of the thread and process backends (code sharing by inheritance: the cpu-only
  backends carried the thread backend's release code, `ProcessBackend` cleared its base's `_current`, `ThreadBackend`
  was a diamond over `Backend`)
- one configurable cpu backend with an injected teardown protocol (one real implementation and a null object:
  speculative)
- injecting every part through the constructors (over-injection: what never varies, a backend builds itself)
- an `ExecutorSlot` module shared by the three backends (2026-11-09 to 2026-11-11: with the worker pool only
  `FromExecutor` runs on an executor, so its lifetime is part of `executor_backend`, without retiring executors and
  without a hook for results nobody received)
- `offloaders` in `_runtime` (until 2026-11-11: the runtime imported the events for it, and the reference semantics the
  runtime)
- the backends in one module `executor_backends` (a backend in two places, its class there and the process teardown in
  `worker_handles`; it grew with every backend)
- slice modules named after the configs (`threads`, `processes`, `from_executor`)
- packages by audience (`contract`, `builtin`: the worker-handle feature in three places)
- a `streaming` slice of `iterator_registry` with the streamed half of `offloaders` (splits the `Offloader` family;
  every streaming backend needs the registry)
- each backend owning its share of the handle core (duplicates the table or makes one backend import another; remote
  backends need it too)
- names after where code runs or what it uses, such as `worker` and `executors` (a module is named after what it holds)
- `blocks` for the module of `WorkerHandle` (named after no class or concept the code uses)
- this process's handles in `handle_table` (a second concept beside the class; `iterator_registry` keeps its current
  registry, but there the registry is the concept)
- one flat module per section of the old file (the interpreter module also held lifting and fusion, the data module the
  run-time state of joins, and construction imported the interpreters)
- setting `__module__ = "strom"` (pydoc then notes `from strom._metrics.X` at every method; also on the methods: it
  would rewrite functions `dataclasses` and `typing` share with every class)
- every definition `_`-prefixed as well (two marks for one fact; `_` did not tell a name shared by five modules from a
  module-local helper; pyright's `reportPrivateUsage`, `reportUnusedClass`, `reportUnusedFunction` had to be off)
- `__all__` in each private module (a second list to keep in step)
- `TYPE_CHECKING` imports against cycles (moving `Sequenced` and `Resource` sufficed)
