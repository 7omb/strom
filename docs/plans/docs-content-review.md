# Review of the docs for content that can go: what is left

The review of 2026-11-29 listed content that a doc does not need for its purpose, in 137 findings by batch. Its
recommended fixes are implemented (2026-11-30). This file holds what is left for the user: the findings that were left
open, the facts that went with a cut and stand nowhere else now, and what the work found wrong beside the findings.

## Open findings

- **A1-10.** `docs/decisions/law-completeness.md`, **Measured**, "With one accepted law taken out" and "The second test
  takes about a second": a record of validation that no decision rests on, about 55 words. Left, because other decisions
  keep such records and the fact stands nowhere else.
- **E9.** `docs/decisions/subagents.md`, **Measured**: the two rows of the first table on the author's own diff and on
  the user's review, and "316 KB read, 7 KB answered", which repeats the lead. Left, because each row supports the lead
  or a subagent.
- **E12.** `docs/decisions/tool-package.md`, the last two bullets under **Rejected** (memos as JSON, bytes): small
  choices of the implementation, about 45 words. Left, because no docstring holds their reasons.
- **E15.** `docs/decisions/pyright-strict.md`, the first bullet: left, because the rules `dispatcher-default` and
  `closed-match-default` cite this decision for the reason.
- **G6.** `GLOSSARY.md`, the two sentences that open each group, about 280 words: they restate the definitions under
  them, and `.claude/rules/docs.md` prescribes them. They go only together with that sentence of the rule.
- **G10.** `ARCHITECTURE.md`, Process backend, observed: "about 0.3 s" and "about 10 ms" have no date and stand in no
  decision.
  - G10A: date them.
  - G10B: delete the two numbers.
- **H8.** `CLAUDE.md`, "A background command notifies when it ends: wait for that, never beside it with a `sleep` loop":
  the description of the Bash tool says it. Left, because that text is not the project's and may change.
- **R7.** `.claude/rules/ab-comparisons.md`, "Stopping `bin/ab.py` leaves its pytest run alive": a run of the tools'
  `run_process` kills the group on an interrupt, so it may hold only for SIGTERM and SIGKILL. A test run would settle
  it.
- **U11.** User guide, Worker handles, the sentence on what a SQLAlchemy `Connection` does: SQLAlchemy's documentation,
  but the decision on the guide keeps the advice on connection pools.
- **U12.** User guide, Failures, "One that ended while idle … fails nothing": a rare case; the guide is its only place
  for a user (the docstrings of `strom._runtime.process_backend` hold it for a maintainer).
- **U13.** User guide, Fusion, the sentence on a group whose steps drop many items: internal, but it promises that a
  filter does not starve the event loop.
- **Skill `revise-docs`**, its first check (`make fix`, then `bin/check_docs.py`): the Stop hook runs both, but only
  after the reader test of the skill.

Rejected by what the other fixes rely on: G1B (the note Laws and calls shrinks too), because
`docs/decisions/law-rewrites.md` and `docs/decisions/law-tests.md` now point to that note for the five laws that change
the calls.

## Facts that went with a cut

Each stood only in the passage that a finding removed. Say which should come back, and where.

- User guide: `pytest.RaisesGroup` for the errors of a run (U9); that on threads the pool tasks of a failed run are
  skipped from the moment the failing function raised (U12); the text of the error of a closed handle (U4).
- `.claude/rules/mutmut.md`: that one false survivor was a Hypothesis test and another starts an interpreter, and that
  mutmut's `type_check_command` was not tried (R4).
- `docs/decisions/change-checks.md`: the counts of the survivors that were no gaps (4 false, 2 type errors, 1 unread)
  (E8).
- `docs/decisions/law-tests.md`: that the suite got faster for about 35% more CPU time (A2-4).
- `docs/decisions/law-rewrites.md`: that the test of the failures fails when it takes the side with more calls for the
  other one (A2-12).
- `docs/decisions/runners.md`: the row of the event made by the first consumer that waits, 0.998 and 0.987 (C7).
- `docs/decisions/subagents.md`: that `reviewer` reads a change once (E2).
- `docs/decisions/checker-rules.md`: which 24 rule sets of ruff were added on the measured day; git has them (E11).
- `docs/decisions/io-stage-items.md`: that `open_iterator` dispatches on what the function returned as the feeder does
  on `AsyncIterable` (D10).
- The decision on test refactoring, deleted whole (B7): its two open items, a `tracker` fixture and a shared helper that
  fails on two.

## Wrong beside the findings

Seen by the agents while they worked, and not changed.

- `docs/decisions/law-tests.md` says that every law of `loop` is tested with a drawn body whose items carry fuel, but
  the law `loop_without_feedback` in `tests/term_laws.py` has no fuel.
- `docs/decisions/git-index.md` names only the deny rule of `.claude/settings.json` as what enforces the rule; the
  command guard (`strom_tools.hooks.command_guards`) does so too.
- Whether `make type` checks the examples: the docstring of `strom_tools.commands.run_examples` says that the checks of
  `make type` leave `examples/` out, and `CLAUDE.md` lists the examples under `make type`. One of the two is stale.
- The Commands block of `CLAUDE.md` lists neither `make search` nor `make rewrite`.
- `docs/decisions/agent-docs.md` has "Measured before:" as a plain line without a date, and
  `docs/decisions/markdown-formatter.md` has its further decisions without "Decided with it:".
- `docs/decisions/offloading.md` names `close_unreceived` and `Pooled` under **Rejected**; the bullets that introduced
  the names went.
