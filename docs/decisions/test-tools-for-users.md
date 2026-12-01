# Test tools for users

`strom.testing` is a public module of test tools for users: plain functions, no pytest plugin, because a plugin would be
a dependency.

- What each tool does: its docstring.
- `strom.testing.__all__` lists exactly the tools, because pydoc and star imports had shown the module's imports.
- `RunFailed` is the `ExceptionGroup` subclass a failed run raises; `derive` keeps it through `except*` (a plain
  `BaseExceptionGroup` only if an error is no `Exception`).
- `bag` and `check_against_reference` compare each item as a whole. The list of a `gather`, which comes in no particular
  order, is sorted by a stage after the gather, as the docstrings of `gather`, `bag` and `check_against_reference` say
  (2026-11-11: the check failed on a correct `gather` with a concurrent body).

**Rejected**

- a `key` parameter for `bag` and `check_against_reference`, to compare such lists (a public addition for what a stage
  in the pipeline under test does)
- a lambda as the sorting stage in the docs (pyright does not infer its parameter: a named function)
- `same_bag(a, b) -> bool` and `agrees_with_reference -> bool` (no difference shown)
- the message string as the only mark of a run's group (the tests imported the private constant)
- `ManualClock` (2026-11-07: the run's clocks are fixed, see `docs/decisions/recorder.md`)
