---
paths:
  - "bin/mutant.py"
  - "docs/decisions/change-checks.md"
  - "Makefile"
---

# mutmut

Generated mutants, for an audit of the tests of one module when the user asks for one; why, and what two runs gave:
`docs/decisions/change-checks.md`.

1. Run `make mutants MODULE=src/strom/_runtime/pinning_pool.py TESTS=tests/runtime` in the background. A module took 3
   to 11 minutes (2026-11-29). It prints the diff of each mutant that survived; its comment in the `Makefile` says what
   the variables are.
2. Sort the survivors. One that may be false runs again with `ARGS=NAME` added to the command.
3. Confirm each that changes behaviour with `bin/mutant.py … -- -q -n auto` before it is reported as a gap of the tests.

A survivor is a gap of the tests in about one of ten (2026-11-29). Else it is, most often first:

- An equivalent mutant: a default arm that no stage reaches (`case _: raise TypeError`, `assert_never`), a counter of
  which only the order counts, a default that is only compared with None.
- A false survivor: a test of the selection catches the mutant in `bin/mutant.py` and in a second run of it alone. One
  was a Hypothesis test. Another starts an interpreter, which probably imports the code without the mutant.
- A type error (`name=None`): only `test_library_contains_no_any` fails. mutmut can drop these with mypy
  (`type_check_command`), which was not tried.

Besides:

- mutmut runs the selected tests several times in one process, so a test that leaves something behind in the process
  fails in its clean run ("Failed to run clean test") before any mutant runs. Reproduce it with two calls of
  `pytest.main` in one `python -c`, and fix the test: a key of the process-wide handle table is one of its run
  (`tmp_path`), because a closed key stays closed.
- A mutant of the pools that hangs ends by mutmut's timeout and counts as caught.
