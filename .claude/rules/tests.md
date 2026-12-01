---
paths:
  - "tests/**"
  - "benchmarks/**"
---

# Tests

How a change to tests is checked (collected IDs, injected bugs): skill `validate-change`.

- After a failing run, rerun only the failures: `make test ARGS="--lf"`; `--sw` (stepwise) stops at the first and starts
  there next time.
- Async tests run on pytest-asyncio (`asyncio_mode = "auto"`, a loop per test): a test that uses the `pools` fixture or
  `outputs_of` is `async def` (the reference semantics there: `helpers.meaning_async`). Hypothesis tests are sync, on
  `helpers.collect`/`meaning`/`stats_of`, each an `asyncio.run` with its own pools. What neither may do: the rules
  `run-in-async-test` and `async-hypothesis-test`.
- CPython closes unreferenced generators by garbage collection and the event loop closes async generators at shutdown;
  closing through a wrapper generator is masked by reference counting (an unreferenced wrapper closes what it delegates
  to). Tests of closing keep references, use closable non-generator iterators, inspect the generator state
  (`endless_stage`) and check inside the running loop; otherwise a missing `close()` goes unnoticed.
- The tests have no packages (no `__init__.py`), so the base name of a test module is unique in `tests/` (the docstring
  of `tests/conftest.py`). mypy takes a second `conftest.py` as a duplicate module, so fixtures of a sub-directory go
  into `tests/conftest.py`. Helpers go into a module beside `helpers.py`, which all three checkers find (2026-11-11).
