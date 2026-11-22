# Typed generated stages

A generated stage is built at the types of its items, not erased to a stage on `object`, because the checkers then
verify each composition of the generators and of the builder of terms (2026-11-21). How: the docstrings of
`tests/items.py` and `tests/typed_stages.py`.

Decided with it:

- The evidence that two types are one (`Equal` in `tests/items.py`) holds the only two casts, and its constructor raises
  for two different type representations (`TypeRep`), so that the unchecked step is one class which a test covers.
- The generator between drawn types is given its target, so that typing it changed no draw and the measurements of
  `docs/decisions/generated-stages.md` stay valid.
- The shape of a type is found by one method, `TypeRep.match`, whose cases get the evidence of what the type is, so that
  the rules of the generator stay in `tests/typed_stages.py`.
- A type, a pipeline or a stage whose type is drawn has a class without type parameters, and a generic function opens it
  (`opened_by`), because a list of drawn types has one element type.
- The types of `TypedTerm` are phantoms that the builder of the stage holds the term to
  (`docs/decisions/pipeline-terms.md`): the generators compose terms at their types, and the builder composes the
  stages. A law is data, which the checkers do not see (`docs/decisions/law-rewrites.md`).
- `tests/typed_rejections.py` holds wrong compositions with the ignore comments of the checkers that report them, so
  that a checker that stops reporting one fails `make type`. What each checker accepts and infers in such code, and
  where a line carries ty's ignore comment: `.claude/rules/typing-generic-stages.md`.
- A leaf is built for its source type too and checks its input against it (`HashLeaf` in `tests/hash_leaves.py`),
  because a leaf that takes any item lets a wrong item pass, which both interpreters give alike. The `TypeError` is no
  `Failure`, so the properties of a run take it for a bug.

**Measured** (2026-11-20 and 2026-11-21, mypy 2.4.1, pyright 1.1.414, ty 0.0.91, Hypothesis 6.170.14)

- The draws: 2000 draws from each of two seeds gave the same kinds, names, settings and inputs with the erased and the
  typed generators (`.checks/probes/typed/draws.py`, not tracked; each draw from a random generator of its own, because
  `given` mutates examples by the labels of the strategies).
- Of the twelve statements of `tests/typed_rejections.py`, mypy and ty report twelve and pyright eleven.
- The check of a leaf's input: a route that tags the outputs of its right branch as left is caught in 8 of 10 runs with
  the check and in 1 of 10 without it, because both interpreters run the same wrong stage and only a later stage that
  fails on the wrong item shows it. That holds for the comparison of a run with the reference semantics; the suite as a
  whole catches the bug in every run (2026-11-22, `bin/mutant.py` against the whole suite, one run each): the wrong tag
  in `route` failed 99 tests and in the lifting of a route on the first element, on the second and with a sequence
  number 75, 50 and 73, each time a test with expected values among them and laws as data whose two sides build the
  route in two ways. So no test of the tags of a route on generated stages was added.

**Rejected**

- two laws that state the tags of a route against functions written by hand, `to_left | route(f, f) = f | to_left` and
  its mirror image with `to_right` (eight more tests for a bug that 50 tests catch)
- a meaning of terms written in the tests, which every generated stage is compared with (it would catch a wrong tag in
  any nesting, but it is a second specification beside the reference interpreter)
- the erased generators, with a run-time test of the target type alone (six wrong compositions passed the checkers)
- typed combinations with a generator between drawn types that erases where it calls them (its compositions, the ones
  with the most types, stay unchecked)
- a generator that draws forward, to a type that the stage chooses (a probe had no cast and passed the three checkers;
  but every combination is nested generic functions, a stage for a given target and the test of the target type go, and
  the draws differ, so the measurements would be run again)
- evidence that rebuilds each item, a pair from its converted elements (no cast, but it adds a step that nobody drew to
  the pipeline under test; converting the type alone needs a variable for a type constructor, python/typing#548)
- the shape of a type by methods of the representation classes, one per pair of shapes (the rules of the generator would
  be in `tests/items.py`)
- `match` or `isinstance` on a representation (no checker refines a type variable from it:
  `.claude/rules/typing-generic-stages.md`)
- `TypeGuard` on the stage as the evidence (a cast in another form)
- functions wrapped around a predicate or a generic function for ty (code shaped around one checker's limit: an ignore
  comment expires with it)
