# Architecture – strom

How strom is built and the conventions for working on it: the starting point for contributors and coding agents.
Elsewhere, each once:

- The quick start is in `README.md`.
- The user guide (the public API and its semantics) is the docstring of `src/strom/__init__.py`
  (`python -m pydoc strom`).
- The terms are in `GLOSSARY.md`.
- Decisions and rejected alternatives are in `docs/decisions/`, a file per topic.
- Open tasks are in `docs/todo.md`.
- The working agreements and commands are in `CLAUDE.md`.

## Overview

A pipeline is a value. Stages are pure, typed data: factories build them from user functions, combinators build them
from stages, and `|` composes them. Interpreters give that data its meaning:

```
factories, combinators ──> Stage (data) ──> reference interpreter   evaluate: sequential, the specification
  (_stages)                                └─> streaming interpreter  runs: fused, concurrent, on asyncio
                                                (_interpreters)          ──> Pools: a backend per resource
                                                                             (_runtime; threads, processes,
                                                                             executors, your own)
```

The tests compare runs of the streaming interpreter with the reference semantics. Metrics (`_metrics`) are events that a
run passes to an optional recorder.

The public API is exactly `__all__` of `strom` (building and running pipelines) and of the public modules beside it,
each for the users who need it: `strom.metrics`, `strom.testing` and `strom.backends`. A name is public in one of them
only; apart from `strom.testing`, they only re-export from the private packages.

## Repository

| Path | What |
| -- | -- |
| `src/strom/` | the library (packages below); `__init__.py` holds the user guide and re-exports `__all__` |
| `tests/` | one test module per library module (layout: the docstring of `tests/conftest.py`) |
| `benchmarks/benchmark.py` | pytest-benchmark benchmarks, each against a reference |
| `examples/` | runnable examples, each a uv script with its own lock that checks its results (`bin/run_examples.py`) |
| `tools/` | `strom_tools`, the development tools (Tools, below), tested in `tests/tools/`; the rules of ast-grep |
| `bin/` | a script per command of the tools: checks of a change and the docs, A/B benchmarks, renames, sessions |
| `docs/` | `decisions/`, `todo.md`, `plans/`, `research/` |

## Packages

The list holds the private packages of `src/strom` by role, bottom-up: each imports only from those above it
(`docs/decisions/module-structure.md`), and `tests/test_packages.py` checks that. Terms: `GLOSSARY.md`. Where new code
goes: Conventions, Code (module layout).

- `_validation`: value constraints
- `_closing`: closing iterators that may be closable
- `_metrics`: the events of a run and the statistics from them
- `_stages`: stages as data and what builds them: the model, the focuses, lifting, the factories and the combinators.
  `Using` is data in `_stages.model`, which the repr reads.
- `_runtime`: where blocking functions run; it knows no runs, steps or metrics.
  - shared: the contract of a backend (`backends`), the `iterator_registry`, the `pinning_pool`, and the lower level of
    `worker_handles`, the handle core (`handle_table`, `process_handles`)
  - a slice per backend, each with its config, composed of the shared parts (no backend inherits from another):
    `executor_backend`, `thread_backend`, `process_backend`
  - on top: `pools`, and the upper level of `worker_handles` (`worker_handle`)
- `_interpreters`: what stages mean and how they run: how a run uses the pools (`offloaders`), the reference semantics,
  fusion and the streaming interpreter
- `_runners`: `stream`: the feeder, the run task, the outputs

What a module holds: its docstring, and `bin/outline.py` for its definitions. The runner only feeds the queue that
`start_streaming` returns.

## Tools

The development tools are a separate package, `strom_tools` in `tools/`. The scripts in `bin/` and the Claude Code hooks
run it: each script and `.claude/hooks/dispatch.py` is a wrapper of a few lines. The package ships in no wheel. It
imports only the standard library, never `strom`, because the hooks run without the venv and a tool has to work while
the library is broken. It follows the conventions below, with the library's checker settings. Its guide is the package's
docstring (`tools/strom_tools/__init__.py`): the layers (foundations, `workspace`, the tools, the entry points) and
their import order, what only the entry points do, and how a tool or a hook is added.

`tests/tools/test_structure.py` checks the imports, the layers and the wrappers (`docs/decisions/tool-package.md`); ruff
checks what only the entry points do, by the names banned in `tools/ruff.toml` (`docs/decisions/checker-rules.md`).

## Design notes

What the code doesn't show at a glance. The decisions in `docs/decisions/` refer to these sections by name.

**Semantics**

- **Stages and runs.** A stage maps one input to an effectful bag of outputs. Every leaf is 1:0..n: a 1:1 function
  returns a 1-item iterable. A run applies a stage to each item of its inputs and gives the union of the bags. So a run
  on two lists of inputs gives the outputs of both, and a run of `f | g` gives what a run of g gives on the outputs of a
  run of f (both tested). `|` is Kleisli composition: it is associative, and `identity()` is neutral (both
  property-tested).
- **Product.** `product(f, g)` is Haskell's `***`, the monoidal product: it pairs every output of f with every output of
  g for the same input. Its laws: `PRODUCT_LAWS` in `tests/term_laws.py`.
- **Lifted stages commute.** A Kleisli category is only premonoidal; it is monoidal iff the effect is commutative (Power
  & Robinson 1997). Runs promise a bag, so `first(a) | second(b) = second(b) | first(a)` holds for all stages, as output
  bags (tested).
- **Copying and dropping.** Two laws hold for some stages only (tested): a stage with at most one output per input can
  be copied, and one with exactly one can be dropped. The equations: `COPY_AND_DISCARD_LAWS` in `tests/term_laws.py`.
- **Laws and calls.** Laws equate the output bags of stages that succeed, not their calls (user guide). With a g that
  drops everything, `product(f, g) | product(h, k)` never calls h and `product(f | h, g | k)` does, so with an h that
  raises only the second one fails (tested on both interpreters). Five laws change the calls: interchange,
  `product(f, g) = first(f) | second(g)`, `first(f) | second(g) = second(g) | first(f)`, and the two laws of the item
  before, copying and dropping. Every other law of the combinators keeps the calls, and with them the failures (tested).
  Copying and dropping have a side that makes no more calls than the other one. So have interchange and
  `product(f, g) = first(f) | second(g)` for stages with at most one output: there it is the side that does not call
  what follows a stage without an output. The side with no more calls succeeds wherever the other one does (tested).
- **Loop.** `loop` is an iteration as of an Elgot monad, with `Left` to continue. Its axioms and dinaturality, which
  follows from them, are tested (`docs/decisions/law-tests.md`): `LOOP_LAWS` in `tests/term_laws.py`.
- **Gather.** The laws of `gather` say that flattening undoes it, that gathers compose, and what the list of each other
  combinator is, with the lists compared as bags (tested): `GATHER_LAWS` in `tests/term_laws.py`.
- **Route over product.** A route distributes over a product, between the two rearrangements of a pair of a tagged item
  (tested): `product_of_route_distributes` in `CHOICE_LAWS` of `tests/term_laws.py`.
- **Laws found by enumeration.** The enumeration of small terms found further laws
  (`docs/decisions/law-enumeration.md`); all are tested. They are the laws of `right` and of the other tag
  (`CHOICE_LAWS` in `tests/term_laws.py`), the laws of the pure stages without a stage (`PLUMBING_LAWS`), that `untag()`
  is natural, and that `product` and `route` of identities are `identity()`, as is `gather(flatten())`.

**Concurrency and pools**

- **Capacity.** A step task receives its input before it takes pool capacity (user guide) and releases the capacity
  before it puts its outputs. So steps cannot deadlock each other, because a graph is linear apart from the bounded
  join.
- **Runs and backends.** A run reaches its pools only through `RunBackends` (in `RunContext`, from
  `backends_of(pools)`), and its offloader knows backends only through their interface (`strom.backends`). A backend
  knows nothing of runs; how a run wraps the function of a pool task: the docstring of `strom._interpreters.offloaders`.
  Of `concurrent.futures`, only `executor_backend` runs on an executor.
- **Offloader.** What the streaming interpreter sees of it (`listed`, `streamed`): the docstring of
  `strom._interpreters.offloaders`.
- **Iterators and scopes.** `streamed` keeps an iterator in its pool worker (`strom._runtime.iterator_registry`) under
  the run's scope (`RunScope`). The runner releases the scope at the run's end (`StreamingBackend.release`); what that
  one release covers: the docstring of that module. A registry holds its iterators strongly, so a missed release would
  leak, and two checks find one: a pool thread checks at its end that its registry is empty, else the close of the pools
  fails, and a test fixture checks the registry of the process.
- **Addressable workers.** The built-in workers are addressable, so "on that worker, after what it runs now" is an
  ordinary call (how: the docstring of `strom._runtime.pinning_pool`). The release of a scope and the close of a worker
  handle are cleanups, which are pinned to every thread and never dropped: the shutdown runs those still queued. A
  process worker is such a thread, which forwards its calls to its child process over a pipe; the calls wait in this
  process, and a crash breaks one worker.
- **Worker handles.** They add no leaf: `using` returns an ordinary function (`Using`), so fusion, lifting, both
  interpreters and the offloader run it unchanged. Only the backends know handles (`init_handles`,
  `Backend.close_handle`). Who shares a handle and the two phases of the close, refuse and then drain: the docstring of
  `strom._runtime.worker_handles.worker_handle`. On `Processes` the close is the cleanup `close_process_handle`. A call
  is pickled when its thread takes it, so one that uses the handle after the refusal fails in this process, and one
  pickled before runs ahead of the close.
- **Process backend, observed.** The start method is forkserver. The first use costs about 0.3 s once per interpreter, a
  later `Pools` about 10 ms. A worker process starts at the first call of its pool thread and imports the module of the
  function it runs: in tests a test module or `helpers`, with pytest and hypothesis.

**Failures**

- Fail-fast follows Akka "Stop". The `in stage` note is added once per stage: a lifted join is one join.

## Conventions

**Code**

- Everything is clean in mypy, pyright, ty and ruff, with the settings in `pyproject.toml`; pyright is strict except the
  rules in `docs/decisions/pyright-strict.md`. Checker limitations: `.claude/rules/typing.md`.
- A convention that is a pattern of syntax is a rule of ast-grep, which `make lint` checks with ruff's rules. Each rule
  is a file in `tools/ast-grep/rules`, which states the rule and names its decision; this document only names such a
  rule.
- A false positive of one checker gets that checker's ignore comment on its line, with a dated entry in
  `.claude/rules/typing.md`; the code keeps the shape the other two accept. No code is shaped around a checker's bug,
  because a shape stays when the bug is fixed, whereas an ignore then fails the check.
- No `Any`. Describe the used part of an untyped third-party API as a small `Protocol` (`Benchmark` in
  `benchmarks/benchmark.py`).
- No runtime type checks, because they are the type checker's job; only value constraints that types can't express.
- A name for a simple type, an `int` or a `str` that identifies something, is a `NewType`, so that the checkers tell it
  apart from other values of that type (`LeafNumber` and `Digest` in the tests); a type alias names a compound type
  (`Either`, `CallEvent`).
- A value with several fields is a record with named fields, a frozen dataclass or a `NamedTuple` (`LeafCall` in the
  tests), so that a use names the field it reads. A tuple is for the pairs of the API (`duplicate`, `first`) and for a
  sequence of one type.
- Privacy by namespace (PEP 8): the private packages carry the `_`. The tools are no API, so none of their packages
  does. Inside the private packages, a name that another library module imports has no `_`, and a name used only in its
  own module (or class) keeps it, also if tests use it. A definition that only one other module uses lives in that
  module, unless it is its module's entry point or belongs to a family defined together (e.g. the focus algebra, the
  events). pyright's `reportPrivateUsage` checks the privacy in `src/` and `tools/`.
- Functional style: stages are pure data, and behaviour lives in module-level interpreter functions and in functions
  stored in the stages. A stage kind's only method rebuilds it (`Focused.with_focus`) and runs nothing.
- Module layout: packages by role (the layers of Packages), modules inside a package by feature. A feature its consumers
  use is one module, or one sub-package, holding everything only it needs. Code several features share is a separate
  module, named after its concept, never a "common" or "utils" grab-bag (examples of both: `_runtime` in Packages). New
  code goes into the feature it serves; when a second feature needs it, it moves out into a separate module. A
  sub-package's docstring states the import order of its modules (a slice may span several levels of its package).
  Module names: Naming.
- An optional feature must cost nothing when it is off.
- Terms follow `GLOSSARY.md` (one term per concept; new terms go there).
- No numbers that go stale with ordinary edits in docs, docstrings or comments (counts of lines, tests or exports;
  versions of tools or libraries). Required versions (Python) are fine, and so are measurements that say what they
  measured and when (date or commit).
- Lenses for new code and reviews: Hickey's simplicity, Elliott's denotational design; Parse don't validate; Haskell
  conduit/pipes/arrows/streamly as inspiration.

**Tests**

- Tests may test internals (`run_reference`, `run_errors`, `fused`, `pools._backends`, …); users get the small public
  API. A backend's contract is tested on every backend (`tests/runtime/test_backends.py`), with the test-only
  `PicklingBackend` standing in for a backend without shared memory.
- Never weaken an assertion to make a test pass or fast.
- A generated stage has the types of its items, source and target, not `object`:
  `docs/decisions/typed-generated-stages.md`.
- Testing notes and benchmark conventions: `.claude/rules/tests.md`, `.claude/rules/benchmarks.md` and the notes of the
  areas beside them.

**Naming** (factories: see the table in the user guide)

- Modules: one concept each (a class, or closely related functions), named after it. A module built around one class has
  the class's name in snake case (`HandleTable` in `handle_table`, `Pools` in `pools`). A module of a family of classes
  or functions defined together has the family's name in the plural (`events`, `backends`, `combinators`). A module of
  the functions of one operation has the operation's name (`fusion`, `lifting`). A sub-package groups the modules of one
  feature and is named after it.
- Functions: the name says what the function returns or does, in the terms of `GLOSSARY.md`, so that a call reads
  without its body. A helper stands for a concept that has such a name and holds for more than the case it was written
  for; the body of one that has neither stays at its only use.
- Leaf classes are verbs (`Expand`, `AsyncExpand`). A function building the ItemFn of a leaf is the leaf's gerund plus
  where it runs: nothing for the event loop, `_streamed` (one pool task per item) or `_listed` (all items in one pool
  task), e.g. `_expanding_streamed`. A focus is named after what it does (`first_focus`, `counting_focus`), and a focus
  that wraps another one after what it makes of it (`first_of`, `counted`).
- Per-kind helpers of a dispatcher: `_<dispatcher>_<kind>` with kind `step`, `focused`, `chain`, `join`, `route`,
  `gather` or `loop` (e.g. `_run_streaming_join` of `_run_streaming`). They are module-local, so they have a `_`.
  Dispatchers match the kinds as the rules `dispatcher-order` and `dispatcher-default` say; the liftings match every
  kind that holds a focus in one arm (`Focused`: `_lift_first_focused`). Private stage constructors are `_make_<thing>`.
- Closures:
  - `item_fn`: an ItemFn; `inner_item_fn`: the ItemFn it wraps; `leaf_item_fn`: that of a focused step's leaf;
  - `run_<part>`: in the reference interpreter, the evaluator of a part; `evaluate`: its per-item function.
- Variables:
  - `out`: one output;
  - `outs`: the async generator of a step's outputs for one input;
  - `outputs`: a list of them, or a run's outputs (the async iterator of `stream`);
  - `stage`: a stage (descriptive names such as `pairs` stay);
  - `inputs`: a run's inputs;
  - `step`: a `Step`; `step_id`: a `StepId`; `step_stats`: a `StepStats`;
  - `pools`: a `Pools`;
  - `fn`: the user's function;
  - queues, task groups and asyncio tasks: the rules `queue-name`, `task-group-name` and `task-name`.
- Times: a point in time ends in `_at` (`started_at`), a duration in seconds in `_time` (`busy_time`). Counts start with
  `num_` (`num_items_in`); configured sizes and limits are not counts (`cpu_workers`, `concurrency`, `buffer_size`).
- Notation: `1:1` and `1:0..n` for outputs per input.
- Type parameters:
  - `I`, `O`: input and output of a stage (`_I`, `_O` with declared variance in `Stage`; `_R`: the output of the stage
    after `|`);
  - `M`: a chain's middle;
  - `A`, `B`: input and output of a leaf or wrapped ItemFn; `A -> B` is the left branch of a join or a route, and the
    body of a gather or a loop (a loop's body emits `Either[A, B]`);
  - `C`, `D`: `C -> D` is the right branch of a join or a route;
  - `T`: a join's kept value; otherwise an element of any type;
  - `K`: the kept value of a focus, also of the stages holding one;
  - `I2`, `O2`, `K2`: those of the focus a stage is rebuilt with (`with_focus`);
  - `X`: a passed-through element.
