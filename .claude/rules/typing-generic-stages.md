---
paths:
  - "src/strom/**/*.py"
  - "tests/**/*.py"
---

# Typing – code that is generic over the types of stages

Observed 2026-11-20 with mypy 2.4.1, pyright 1.1.414 and ty 0.0.91, in the generated pipelines of the tests
(`docs/decisions/typed-generated-stages.md`).

- pyright accepts one type variable for another in a contravariant position: `Stage[D, int]` as `Stage[C, int]`, a chain
  through two different type variables, crossed branches of a `product`. With concrete types it rejects them. mypy and
  ty report these, so a pass of pyright alone proves no input type in generic code. `tests/typed_rejections.py` holds
  such statements with the ignore comments of the checkers that report them: when pyright reports one, `make type` fails
  there, and the statement gets pyright's comment too.
- A generic class that holds a stage needs `Stage`'s declared variance, with old-style `TypeVar`s, because mypy takes a
  generic `NamedTuple` for invariant, and pyright and ty a frozen dataclass with PEP 695 parameters (`TypedTerm` in
  `tests/strategies.py`).
- mypy takes the type parameters of a generic call from the parameter it is an argument of
  (`outcome(leaf_stage(target, ...), item)` gave "expected `TypeRep[object]`"): assign the call to a variable.
- A type that is not known statically (a drawn one) is opened by a generic function, nested or a lambda, which a
  `Protocol` with a generic `__call__` types; all three accept both.
- No checker refines a type variable from `isinstance` or `match` on a value whose type holds it, and `TypeIs` does not
  either, because it needs a subtype of the input type: the evidence that two types are one is a cast in one class
  (`Equal` in `tests/items.py`).

Ignored now in `tests/term_stages.py`, each with `# ty: ignore[invalid-assignment]` on its line (`typing.md`):

- ty takes the type of `where` and `tag_by` from the predicate alone, so a predicate of `object` gives a stage on
  `object` whatever the annotation says: `tag_by(is_odd_item)`.
- ty binds no type variable of a generic function from a union parameter: `stage(dist)`, `stage(spend_fuel)` and their
  like.
- ty binds no type variable of a generic function that returns the alias `Either` and is passed to a generic call; the
  spelled-out union it binds (2026-11-21, `.checks/probes/p7_ty_alias_generic.py`, not tracked): `stage(count_down)` and
  `stage(to_left)`. Nor that of `fail_on_some`, from T to a list of T (2026-11-22).
