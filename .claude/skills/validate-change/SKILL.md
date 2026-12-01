---
name: validate-change
description: The checks a change to strom needs before it is reported done - reproduce first, then the suite, A/B benchmarks, typing and test-ID diffs, an injected bug for changed tests and a read of the whole diff. Use when starting a change to src/, tests/, benchmarks/, examples/, bin/ or tools/, and before reporting it done.
allowed-tools: Bash(git status:*), Bash(git diff:*)
---

# Validating a change

The scripts in `bin/` do the mechanical parts; usage and contract: each one's docstring
(`uv run --frozen python bin/<script>.py --help`).

Uncommitted changes now:

!`git status --short`

## Which steps

| Change | Steps |
| -- | -- |
| Library (`src/`) | 1, 2, 3, 4, 7; 6 if tests changed |
| Tests only | 1, 2, 4, 6, 7; 5 if they were moved, renamed or split |
| Benchmarks | 2, 4, 7; their results with `make bench-results` |
| Tools (`tools/`, `bin/`, hooks) | 1, 2, 4, 7; 6 if tests changed; a real run of the changed command |
| Examples, config | 2, 4, 7, plus running what changed on a case it must handle |
| Docs only (`*.md`, docstrings) | `make lint` (`bin/check_docs.py`: the paths and names they cite are tracked) |

`REV` below is the revision the change starts from: `HEAD` while it is uncommitted, else e.g. `main~2`; `:index` is the
state the user staged (compare with it). For a change that starts from an uncommitted tree (the second change of a
session), run `bin/baseline.py` before its first edit: it prints the REV (`.claude/rules/baselines.md`).

## Steps

1. **Reproduce** before the first edit: a failing test, or a measurement (step 3 measures it against the change).

2. **Suite**: `make check` (lint, type, tests, examples), or `uv run --frozen python bin/check.py` for one line per
   target and the full output of failures only. A test that fails or newly skips is part of the report, with its output.

3. **Benchmarks**: `uv run --frozen python bin/ab.py REV . -- -k "<affected benchmarks>"` in the background
   (`CLAUDE.md`, Process), with `--cpus` where the cores differ in speed (`.claude/rules/ab-comparisons.md`). Report the
   ratios with their p-values, because timing claims need repeated, interleaved runs: a single run is no evidence.

4. **Typing**: `uv run --frozen python bin/typing_snapshot.py diff --against REV`. Every added diagnostic is a finding;
   `tests/` must get no new ty diagnostics.

5. **Restructured tests**: `uv run --frozen python bin/collect_ids.py diff --against REV`; explain every removed and
   added ID.

6. **Changed or new tests**: inject the bug they target into a copy of the library and check that the new tests catch it
   and, if they replace old ones, what the old ones did:

   - `uv run --frozen python bin/mutant.py --replace src/strom/<module>.py "<old>" "<new>" -- -x -q -k <tests>`
   - `... --tests-from REV` for the old tests.
   - a tool: `--replace tools/strom_tools/<module>.py ...`, with its test module instead of `-k`.

   The outcomes and their exit codes: its `--help`. Typical bugs: a concurrency limit ±1, an end of stream or a close
   left out, a count off by one. A failure flag shared by all runs hangs and says nothing: inject a bug that a narrow
   `-k` can catch.

7. **Read the whole diff** once as its reviewer (`git diff REV`, and the new files), before the user has to ask for it,
   with the criteria Structure, Simplicity, Consistency, Tests and Docs of the skill `review`. A change to `src/` is
   then read by the subagent `reviewer` too (a separate context, which the author's read does not replace), once per
   change: give it REV, the purpose of the change and the files to read whole. Docs that were only reworded are no scope
   for it (`bin/check_docs.py --style` and the read above cover them). Fix what both find, then repeat the steps the
   fixes touch; what needs the user's decision goes into the report.

## Report

State each step's outcome: done and passed, done with findings (quote them), or skipped and why.
