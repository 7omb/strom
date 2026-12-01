# Law tests

Each law has its own test, not one test per family, so that a failure names the law and no single test bounds the
suite's wall time. The laws are one list of data (`TERM_LAWS` in `tests/term_laws.py`,
`docs/decisions/law-rewrites.md`), and the tests are parametrised by it, so each law is named once. Each example opens
its own `Pools`.

Decided with it:

- The laws are the published axioms of the structures that the stages form (the structures: the comments of the groups
  in `tests/term_laws.py`), because a list of axioms says what is missing and no tool discovers laws for Python
  (2026-11-18). The source of the axioms of `loop`, the iteration of an Elgot monad, is Goncharov, Shades of Iteration:
  from Elgot to Kleene, https://arxiv.org/pdf/2301.06202, read as a search summary.
- `gather` has no published set, so two of its laws are those that an enumeration of small terms found
  (`docs/decisions/law-enumeration.md`). Dinaturality of `loop`, which it found too, follows from the axioms and is
  tested as well.
- A law that is an instance of another one stays a law by name where it aims at one mechanism of lifting, because a
  failure then names the mechanism (2026-11-22; which ones: the comments of `GATHER_LAWS` and `LOOP_LAWS` in
  `tests/term_laws.py`).
- Uniformity of `loop` is tested for triples made by construction, with `fst()` and with `untag()` as its h, because no
  generator of such triples exists (2026-11-21; the triples: the comments in `LOOP_LAWS`). A g made as `h | f | left(s)`
  for a section s of h is left out, because it follows from dinaturality.
- Every law of `loop` is tested with a drawn body whose items carry fuel, because a drawn body may feed back without end
  (2026-11-22; how: the docstring of `term_stages.spend_fuel`). The body gives at most three outputs per input, because
  the feedback applies it again.
- Copying and dropping are tested for the stages they hold for, because a rewrite may use them only there
  (`docs/decisions/law-rewrites.md`). The variable of a law says which stages may stand for it (`laws.StageType`,
  `terms.StageKind`), and the generator draws such a stage.
- The arrow laws of a function, `first (arr f) = arr (first f)` and its like for `left` and for a gather, are tested for
  a hash leaf with one output in each kind of a leaf (2026-11-22). The side with the plain function is the node `Mapped`
  of `tests/terms.py` (how: its docstring), so that both sides count the same calls.
- Every law is tested with stages between drawn types (2026-11-22; the stages: `docs/decisions/generated-stages.md`), so
  that pairs with two types of elements, tagged items and lists pass through both sides.
- Every law but those that change the calls (`ARCHITECTURE.md`, Semantics; `Law.calls`) is tested for what a rewrite
  rests on (`docs/decisions/law-rewrites.md`): it keeps the calls of the generated leaves, and with a stage that fails
  for some of its outputs it fails on both sides or on neither. Both are tested on the reference semantics and in a run
  on the inline backend (2026-11-19). Each variable of a law fails in turn, a test per law and variable, so that no rule
  picks the one that fails (2026-11-22). A function fails itself, as a hash leaf that fails for some of its inputs,
  because a function stays one leaf.
- The laws are not run on the thread pools (2026-11-22), because the 37 tests that ran both sides of each law there and
  compared them with the reference semantics caught no injected bug that the suite without them misses (Measured, the
  laws in runs). Runs agree with the reference semantics by the properties of a run
  (`docs/decisions/run-properties.md`), and the laws hold in runs on the inline backend. The laws whose sides hold a
  `product` still run without shared memory, because no other test runs a join on a backend that pickles.

**Measured** (20 cores, 2026-11-04)

| Run | Before | After |
| -- | -- | -- |
| `make test` | 10.7 s | 4.8–7.7 s |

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
- The suite hangs on the patches idle-late, unbounded-join and unbounded-step (B35 in `docs/todo.md`).

**Rejected**

- a module-scoped `Pools` for all examples (27–33 s, one run 103 s: the pool tasks of a failed example finish and occupy
  the pool for the next)
