# Law rewrites

A law serves as a rewrite only if it preserves the calls, because the laws equate output bags, not calls
(`ARCHITECTURE.md`, Semantics). `first(f) | first(g) -> first(f | g)` and `product(f, identity()) -> first(f)` do,
because they make the same calls on both interpreters (2026-11-01).

Decided with it:

- The candidates are the equations whose sides made the same calls on the reference semantics in an enumeration of small
  terms (2026-11-18; `docs/decisions/law-enumeration.md`, Measured), because that list is found, not thought of. They
  are the laws with `calls="same"` in `tests/term_laws.py`. The suite tests that a law keeps the calls and the failures
  (`docs/decisions/law-tests.md`).
- The calls decide whether a law serves as a rewrite. The most calls at one time, the order of the outputs and the
  inputs taken while the reader waits do not, because in runs of the enumerated equations the same calls held in every
  larger term, and each of the other three broke in a larger term for a third or more of the equations that kept it
  alone (2026-11-19; `docs/decisions/law-enumeration.md`, Measured). So a rewrite may change how far a pipeline runs
  ahead.
- A law that changes the calls has a direction where one side makes no more calls than the other in every test
  (2026-11-19; `docs/decisions/law-enumeration.md`, Measured). For example a filter moves to the front,
  `duplicate() | product(f, w) -> w | duplicate() | first(f)`. Such a rewrite needs to know that w is a filter, which
  `where` tells and a stage does not.
- A law states how the calls of its sides relate as one value, `Law.calls` (2026-11-22). Its values and which side may
  replace the other: the docstrings of `CallRelation` and `Law` in `tests/laws.py`.
- A direction is a claim for the kinds of a law's variables, as copying and dropping are, so a law for any stages and
  its variant for stages with at most one output are two laws with the same sides. The variants are those of
  `product(f, g) = first(f) | second(g)` and of interchange, because a filter in front rests on them (Measured, the
  directions). The variant of `first(f) | second(g) = second(g) | first(f)` is left out, because it needs two kinds and
  follows from the variant of `product(f, g) = first(f) | second(g)` and its mirror image. The two variants for stages
  with exactly one output, which keep the calls, are left out too.
- A law is no one-way rewrite yet, because nothing uses one before rewrites run on generated terms (B36 in
  `docs/todo.md`). `rewriting.rewrites` still runs a law both ways where both sides name the same variables.
- In the tests every law is data (`Law` in `tests/laws.py`, 2026-11-22), so that it can be matched, put into a context
  and used as a rewrite. What a law holds: the docstring of `tests/laws.py`; its terms:
  `docs/decisions/pipeline-terms.md`; the algebra of its equation: `docs/decisions/rewriting-algebra.md`.
- One test holds every law in a drawn context (`test_term_laws_hold_in_every_context` in
  `tests/stages/test_combinators.py`; what it checks: the docstring of `check_term_law`), so that no rewrite needs a
  separate test.
- The settings of a combinator in a pattern are None, which fits any settings, and a node that a rewrite makes has the
  library's defaults, because no law depends on a buffer size or a concurrency.
- The type checkers do not see a law that is data, so the check of a law builds both sides in every example, and a test
  holds wrong laws that the check must reject (`test_the_check_of_a_term_law_rejects_a_wrong_law`).

**Measured** (2026-11-21 and 2026-11-22, the 47 laws as data)

- Injected bugs, each with `bin/mutant.py` and a limit of 120 s: the 19 stored patches (`docs/decisions/law-tests.md`,
  Measured) and three bugs of lifting, a join that swaps its pair, a route that tags its right outputs as left, and a
  lifted stage that keeps the first element in place of the second. The laws as data catch ten and miss twelve; as
  functions of stages they caught six of the ten and hung on three.
- A loop that drops what it feeds back is missed by the laws of a loop in a loop, because both sides lose the feedback
  alike: a law compares two terms on one interpreter. The tests with expected values and the fixpoint law catch it.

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

**Rejected**

- a boolean for the same calls with an optional side of fewer calls beside it (a state that means nothing can be
  written: the same calls, fewer on the left)
- a law written with its cheaper side on the right, and a boolean that says so (the published laws would be turned
  around)
- a direction for the laws for any stages by the sum of all calls (the measurement has instances that break either
  direction)
- interchange and copy (common subexpressions) as rewrites (they change calls: `ARCHITECTURE.md`, Semantics)
- interchange and copy as rewrites of pure stages alone (telling a pure stage needs an effect marker in the public API)
- a rewrite as a function from a term to a term or to none (each rewrite is then code with a test of its own)
- a law as a function that builds two stages (the checkers verify it, but such a law cannot be matched, put into a
  context or used as a step, and is stated again as data where a rewrite needs it)
- a place for a law searched in a generated term (few terms have one; drawn around the law, every example has)
