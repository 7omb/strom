# Law rewrites

A law serves as a rewrite only if it preserves the calls, because the laws equate output bags, not calls
(`ARCHITECTURE.md`, Semantics). `first(f) | first(g) -> first(f | g)` and `product(f, identity()) -> first(f)` do: they
make the same calls on both interpreters (2026-11-01).

Decided with it:

- The candidates are the equations whose sides made the same calls on the reference semantics in an enumeration of small
  terms (2026-11-18; `docs/decisions/law-enumeration.md`, Measured), because that list is found, not thought of: every
  law of `route`, `left` and `right`, the interchange `route(f, g) | route(h, k) -> route(f | h, g | k)` among them, the
  laws of `gather`, and `first(f) | swap() -> swap() | second(f)`. The suite tests that a law keeps the calls and the
  failures (`docs/decisions/law-tests.md`).
- The calls decide, and the most calls at one time, the order of the outputs and the inputs taken while the reader waits
  do not, because in runs of the enumerated equations the same calls held in every larger term, and each of the other
  three broke in a larger term for a third or more of the equations that kept it alone (2026-11-19;
  `docs/decisions/law-enumeration.md`, Measured). So a rewrite may change how far a pipeline runs ahead.
- A law that changes the calls has a direction where one side makes no more calls than the other in every test
  (2026-11-19; `docs/decisions/law-enumeration.md`, Measured): a filter moves to the front,
  `duplicate() | product(f, w) -> w | duplicate() | first(f)`. Such a rewrite needs to know that w is a filter, which
  `where` tells and a stage does not.
- A law states how the calls of its sides relate as one value, `Law.calls` (`CallRelation` in `tests/laws.py`,
  2026-11-22): the same calls, no more on one side, or unrelated. A side with no more calls may replace the other one
  and not the other way round, because it succeeds wherever the other side does, with the same outputs, and may succeed
  alone where a call that it leaves out fails. The suite tests both for every such law, with a failing stage in place of
  each variable in turn.
- A direction is a claim for the kinds of a law's variables, as copying and dropping are, so a law for any stages and
  its variant for stages with at most one output are two laws with the same sides. The variants are those of
  `product(f, g) = first(f) | second(g)` and of interchange, because a filter in front rests on them (Measured, the
  directions). The variant of `first(f) | second(g) = second(g) | first(f)` is left out, because it needs two kinds and
  follows from the first one and its mirror image, and so are the two for stages with exactly one output, which keep the
  calls.
- A law is no one-way rewrite yet, because nothing uses one before rewrites run on generated terms (B36 in
  `docs/todo.md`): `rewriting.rewrites` still runs a law both ways where both sides name the same variables.
- `first(f) | second(g) -> product(f, g)` and what follows from it are no candidates, because their sides made different
  calls there.
- In the tests every law is data (`Law` in `tests/laws.py`, 2026-11-22), so that it can be matched, put into a context
  and used as a rewrite: two patterns of terms (`docs/decisions/pipeline-terms.md`) with the types of their variables
  and how its calls relate. It is an equation of the algebra of rewriting (`docs/decisions/rewriting-algebra.md`).
- One test holds every law in a drawn context (`test_term_laws_hold_in_every_context` in
  `tests/stages/test_combinators.py`): types for its parameters, a generated term for each variable and a term around
  both sides, so that every example has a place where the law fits. The two sides have one type and the same outputs,
  they make the same calls where the law keeps them, and matching finds the step from one to the other. A law that holds
  in every context keeps the meaning of a term over any number of steps, so no rewrite needs a test of its own.
- The settings of a combinator in a pattern are None: they fit any settings, and a node that a rewrite makes has the
  library's defaults, because no law depends on a buffer size or a concurrency.
- The type checkers do not see a law that is data, so the check of a law builds both sides in every example: a law whose
  sides do not fit their types fails its first example with the types it has. A test holds three wrong laws, of the
  types, of the outputs and of the calls, that the check must reject.

**Measured** (2026-11-21 and 2026-11-22, the 47 laws as data)

- Injected bugs, each with `bin/mutant.py` and a limit of 120 s: the 19 stored patches (`docs/decisions/law-tests.md`,
  Measured) and three bugs of lifting, a join that swaps its pair, a route that tags its right outputs as left, and a
  lifted stage that keeps the first element in place of the second. The laws as data catch ten and miss twelve; as
  functions of stages they caught six of the ten and hung on three.
- A loop that drops what it feeds back is missed by the laws of a loop in a loop, because both sides lose the feedback
  alike: a law compares two terms on one interpreter. The tests with expected values and the fixpoint law catch it.
- Of the drawn cases 2 to 47 % were rejected by the bound of the outputs, the most for a chain of three stages, and of
  the examples 60 to 100 % had an output, the fewest for the laws of `loop` (60 examples per law).
- The two laws of one function alone, with a leaf that fails for one input in sixteen (2026-11-22): 22 to 37 % of the
  examples of the law of `first` had a failed run and 3 to 6 % of those of `left`, where half of the items reach the
  function. A focused step that swallows the failure of its leaf on the reference semantics, injected with
  `bin/mutant.py`, is caught by the law of `first`; the tests of the failures that name a function missed it before.
- With each variable failing in turn (2026-11-22), every one of the 124 tests of the failures had a failed run in a run
  of the suite. The fewest had a function behind a `left` or a `right` and a stage in a nested sum, with 1 to 3 % of
  their examples.
- A stage that fails for one item in fifty left 8 of the 80 tests of the failures without a failed run in 60 examples;
  with one item in ten every test has failed runs, 3 to 62 % of its examples.

**Measured**, the directions (2026-11-22, `.checks/probes/c2_call_directions.py`, not tracked)

150 instances per law in drawn contexts on the reference semantics, with the calls of a leaf counted by its input in the
runs where both sides succeed; the inline backend gave the same picture. The instances in which a side made more of some
call than the other side:

| Law, and the kinds of its variables | The left made more | The right made more |
| -- | -- | -- |
| copy, f at most one output | 0 | 147 |
| discard, g exactly one output | 139 | 0 |
| product is first then second, any f | 54 | 33 |
| the same, f at most one output | 123 | 0 |
| the same, f exactly one output | 0 | 0 |
| first and second commute, any f and g | 74 | 85 |
| the same, f at most one, g exactly one | 0 | 121 |
| interchange, any stages | 48 | 93 |
| the same, f and g at most one output | 0 | 132 |
| the same, f and g exactly one output | 0 | 0 |

- With a failing stage in place of each variable in turn, the side with no more calls never failed alone in a law with a
  direction: a failing g of the discard law failed the left side alone in 42 of 150 instances.
- A direction of a law that is stated the wrong way round fails the check of the law and the test of its failures, and
  that test fails when it takes the side with more calls for the other one (`bin/mutant.py` on the tests).

**Rejected**

- a boolean for the same calls with an optional side of fewer calls beside it (a state that means nothing can be
  written: the same calls, fewer on the left)
- a law written with its cheaper side on the right, and a boolean that says so (the published laws would be turned
  around)
- a direction for the laws for any stages by the sum of all calls (the measurement has instances that break either
  direction)
- interchange and copy (common subexpressions): they change calls (see Semantics)
- allowing them for pure stages needs an effect marker (public API)
- a rewrite as a function from a term to a term or to none (each rewrite is then code with a test of its own)
- a law as a function that builds two stages (the checkers verify it, but such a law cannot be matched, put into a
  context or used as a step, and is stated again as data where a rewrite needs it)
- a place for a law searched in a generated term (few terms have one; drawn around the law, every example has)
