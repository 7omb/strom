# Law tests

Each law has its own test, not one test per family, so that a failure names the law and no single test bounds the
suite's wall time. The test of a family took 10.2 s. The laws are one list of data (`TERM_LAWS` in `tests/term_laws.py`,
`docs/decisions/law-rewrites.md`), and the tests are parametrised by it, so each law is named once. Each example opens
its own `Pools`. The suite got faster for about 35% more CPU time.

Decided with it:

- The laws are the published axioms of the structures that the stages form (the laws: `ARCHITECTURE.md`, Semantics),
  because a list of axioms says what is missing and no tool discovers laws for Python (2026-11-18): those of a category,
  of an arrow and of ArrowChoice (Hughes 2000), of a symmetric monoidal product, and of the iteration of an Elgot monad
  for `loop` (Goncharov, Shades of Iteration: from Elgot to Kleene, https://arxiv.org/pdf/2301.06202, read as a search
  summary).
- `gather` has no published set, so two of its laws are those that an enumeration of small terms found
  (`docs/decisions/law-enumeration.md`). Dinaturality of `loop`, which it found too, follows from the axioms and is
  tested as well.
- A law that is an instance of another one stays a law by name where it aims at one mechanism of lifting, because a
  failure then names the mechanism (2026-11-22): flattening a lifted gather, a mirrored one and one in a branch of a
  product, and a lifted loop against one in a branch, with `fst` and mirrored.
- Uniformity of `loop`, `loop(g) = h | loop(f)` for every pure h with `h | f = g | left(h)`, is tested for triples made
  by construction, because no generator of such triples exists (2026-11-21). For `fst()` as h, g is the body on the
  first element and a pure stage that moves what an item carries along into the feedback; for `untag()`, g is the route
  of f and f and a pure stage that feeds an item back with the tag it came with. A g made as `h | f | left(s)` for a
  section s of h is left out, because it follows from dinaturality.
- Every law of `loop` is tested with a drawn body whose items carry fuel, because a drawn body may feed back without end
  (2026-11-22): the body runs on the first element of a pair of an item and an int, and a pure stage after it feeds an
  item back once, where the int is odd, and drops it else (`term_stages.spend_fuel`). The body gives at most three
  outputs per input, because the feedback applies it again.
- Copying and dropping are tested for the stages they hold for, because a rewrite may use them only there
  (`docs/decisions/law-rewrites.md`): the variable of a law says which stages may stand for it (`laws.StageType`,
  `terms.StageKind`), and the generator draws such a stage.
- The arrow laws of a function, `first (arr f) = arr (first f)` and its like for `left` and for a gather, are tested for
  a hash leaf with one output in each kind of a leaf (2026-11-22). The side with the plain function is the node `Mapped`
  of `tests/terms.py`, which calls the function of the leaf on a part of an item in one step on the event loop, so that
  both sides count the same calls.
- Every law is tested with stages between drawn types (2026-11-22; the stages: `docs/decisions/generated-stages.md`), so
  that pairs with two types of elements, tagged items and lists pass through both sides.
- Every law but those that change the calls (`ARCHITECTURE.md`, Semantics; `Law.calls`) is tested to keep the calls of
  the generated leaves and, with a stage that fails for some of its outputs, to fail on both sides or on neither, on the
  reference semantics and in a run on the inline backend (2026-11-19), because a rewrite rests on it
  (`docs/decisions/law-rewrites.md`). Each variable of a law fails in turn, a test per law and variable, so that no rule
  picks the one that fails (2026-11-22). A function fails itself, as a hash leaf that fails for some of its inputs,
  because a function stays one leaf. A law with a side of no more calls is tested for that, and to succeed on that side
  wherever the other side does (`docs/decisions/law-rewrites.md`).
- A test pins that interchange keeps the outputs and not the failures, because the law tests draw stages that succeed
  and so cannot see it.
- The order of a chain on the reference semantics, either nesting and `identity()` on either side, is a test beside the
  laws, because a law compares bags.
- Two laws of runs are tested beside the laws of stages (2026-11-19): runs compose, also while the first one goes on and
  the second one holds it back, and a run on two lists of inputs gives the outputs of both.
- The laws are not run on the thread pools (2026-11-22), because the 37 tests that ran both sides of each law there and
  compared them with the reference semantics caught no injected bug that the suite without them misses (Measured, the
  laws in runs). Runs agree with the reference semantics by the properties of a run
  (`docs/decisions/run-properties.md`), and the laws hold in runs on the inline backend. The laws whose sides hold a
  `product` still run without shared memory, because no other test runs a join on a backend that pickles.

**Measured** (20 cores, 2026-11-04)

| Run | Before | After |
| -- | -- | -- |
| `make test` | 10.7 s | 4.8–7.7 s |
| the run-law tests, serial | 17–29 s | 29–37 s |

**Measured**, the laws in runs (20 cores, 2026-11-21 and 2026-11-22)

The 19 stored patches of injected bugs (`.checks/schedule-exploration-suite/`, not tracked; the twelve of
`docs/decisions/schedule-exploration.md` among them), each with `bin/mutant.py --patch` and a limit of 120 s, against
three selections of tests: the 37 tests of the laws in runs on the thread pools, the suite without them, and the laws as
data (`test_term_laws_hold_in_every_context`). The patches that a selection of laws caught or hung on:

| Patch | Laws in runs | Suite without them | Laws as data |
| -- | -- | -- | -- |
| check-then-act | hung | hung | caught |
| count-early | caught | caught | caught |
| double-call | hung | hung | caught |
| pending-late | hung | hung | caught |
| shutdown-early | caught | hung | caught |
| wake-first | caught | hung | missed |

- With a limit of 420 s the suite without the laws in runs catches shutdown-early and wake-first, whose tests end by
  their own limit of 120 s. So no patch is caught by the laws in runs and missed without them.
- The other 13 patches are missed by both selections of laws. The suite catches ten of them and hangs on idle-late,
  unbounded-join and unbounded-step (B35 in `docs/todo.md`). Of the ten, no-release was caught in one run, hung in one
  and gave no verdict in one.
- The laws as data run on the inline backend alone and take 10 to 30 s for a patch they catch.

**Rejected**

- a module-scoped `Pools` for all examples (27–33 s, one run 103 s: the pool tasks of a failed example finish and occupy
  the pool for the next)
