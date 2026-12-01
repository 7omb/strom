# Change checks

The mechanical parts of validating a change are scripts in `bin/`, and its steps are the project skill
`validate-change`. The scripts cover A/B benchmarks, typing and test-ID snapshots, and injected bugs in a temporary
copy, run detached with a timeout.

Decided with it:

- Typing and test-ID diffs run against a revision (`--against REV`, checked in a temporary copy) besides saved
  snapshots, so that nothing has to be saved before the first edit.
- `:index`, the state the user staged, is a revision beside commits (`docs/decisions/git-index.md`).
- The edit hook leaves the rules that a half-done edit breaks to the end of the turn (which rules, and why: the
  docstring of `strom_tools.hooks.python_fixes`).
- mutmut audits the tests of one module now and then, beside `bin/mutant.py`, because its generated mutants named gaps
  that no one had thought of, at the price of survivors to read (Measured). It is no step of a change, because there the
  bug is the one that the new test targets. It runs as `make mutants`, in a copy of the working tree that the target
  makes, so that one command takes the module and the tests. Reading its survivors: `.claude/rules/mutmut.md`.

**Measured** (2026-11-29)

mutmut 3.9.0 with 8 workers, in a copy of the tree, on two modules of `src/strom`, each survivor read and the ones that
change behaviour run against the whole suite with `bin/mutant.py`.

| Module, tests | Mutants | Killed | Timed out | Survived | Wall time |
| -- | -- | -- | -- | -- | -- |
| `_stages` (`lifting`, `focus`), `tests/stages` | 309 | 293 | 0 | 16 | 10 min 42 s |
| `_runtime.pinning_pool`, `tests/runtime` | 214 | 160 | 38 | 16 | 3 min 13 s |

Of the 32 survivors 3 were gaps of the tests, all in the pinning pool, and 22 were equivalent or sat in a default arm
that no stage reaches. The other kinds of survivors: `.claude/rules/mutmut.md`.

**Rejected**

- the library's rules for every Python file a session edits (probe scripts in the scratchpad, which the skill `plan`
  asks for, were reformatted and blocked: S101, E501)
- a baseline that must be saved before the first edit as the only way (the step most easily forgotten)
- mutmut as a step of validating a change (generated mutants instead of the bug a test targets; minutes per module, and
  each survivor needs a read)
- mutmut run in the working tree (it writes a directory of mutants there, which `ruff check .` would lint, and its
  options for the module and the tests are in `pyproject.toml` only)
- pyperf for A/B (a second benchmark harness next to pytest-benchmark)
- make targets for the scripts of `bin/` (arguments are awkward to pass)
- injecting into `src/` itself (a hang or an interrupted run leaves the bug in the working tree; the Hypothesis database
  and caches would record mutant runs)
- fixing F401 in the hook (it deletes an import added before its use)
- `bin/ab.py` pinned to the fast cores by default (the jail has no `/sys`, and `/proc/cpuinfo` tells the cores apart
  only where the fast ones have two threads each)
