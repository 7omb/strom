# Structural search

ast-grep searches code by its structure, rewrites a call shape across files, and checks in `make lint` the conventions
that ruff has no rule for, because the written conventions and the decisions held fifteen that are patterns of syntax.

The research with the options and the probe: `docs/research/ast-grep.md`. When to use the search: `CLAUDE.md`, Commands.
The rules are in `tools/ast-grep/rules`, a file each that names the convention it checks, and `sgconfig.yml` lists that
directory.

Decided with it:

- An identifier is renamed and a module moved with `bin/rename.py`, because ast-grep follows no references either and
  knows nothing of the docs (`docs/decisions/renames.md`).
- A ban by name is a rule of ruff, because ruff resolves an alias and reports at the edit
  (`docs/decisions/checker-rules.md`).
- The search runs through `make search` and `make rewrite`, because make and the shell each expand the `$` of a
  metavariable, and the targets hand a pattern on as it was typed.
- The scan is a part of `make lint-python`, so that the hooks report a broken convention at the edit, as they do for
  ruff (`docs/decisions/checks.md`).
- Each rule has cases that it passes and cases that it reports (`tools/ast-grep/tests`, run by `make lint`), because a
  pattern that no longer parses matches nothing and so looks like a clean scan.
- A sleep is explained by a comment on the line before it, so that the reason stands in one place where the sleep is
  read, and `asyncio.sleep(0)` is no exception, because a test that yields to other tasks depends on their order. The
  rule sees the comment, not what it says, and it takes a comment that ends the statement before for one, because the
  syntax tree has no lines.
- The naming rules hold in the tests too, so 13 tasks of the tests got their `_task` (2026-11-29).
- A convention that a rule checks is stated in the file of its rule, and the docs name the rule, because a second
  statement drifts from the one that is enforced.
- A line that a rule reports wrongly carries `# ast-grep-ignore: RULE` on the line before, with its reason above: the
  match on one shape of a leaf in `strom._stages.display` is the first one.
- Whether the search stays is decided by its use, which the task B39 in `docs/todo.md` looks at.

**Measured**

2026-11-29, ast-grep 0.51.0, each rule over `src`, `tests`, `tools`, `benchmarks` and `examples` before any fix; the
sleeps in `tests` and `benchmarks` only.

| Rule | Hits |
| -- | -- |
| `unexplained-sleep` | 56 |
| `task-name` | 13 |
| `run-in-async-test` | 0 |
| `async-hypothesis-test` | 0 |
| `queue-name` | 0 |
| `task-group-name` | 0 |
| `dispatcher-order` | 0 |
| `closed-match-default` | 1 |

The other seven rules, which came from a search of the decisions, had no hit: `package-init`, `private-all`,
`module-override`, `task-group-outside-start-tasks`, `dispatcher-default`, `metrics-clock` and `pytestmark`.

**Rejected**

- no rules in the checks, ast-grep for search only (until 2026-11-29: it rested on two known conventions of this kind,
  and a search of `ARCHITECTURE.md` and `.claude/rules` found seven)
- rules for the names of times and counts, for `asyncio.shield` and for a direct `aclose()` (each depends on what a
  value is, which syntax does not show: a trial rule for points in time needed a list of exceptions)
- rules for the shapes of single classes: the run events, the sum tags, the backends and their configs (each names a
  handful of classes, which change seldom and under review)
- snapshots of what each rule reports, which `ast-grep test` can keep (a second file per rule to update at every change
  of a message, for cases that already say which code is reported)
- the Python binding in `strom_tools` (the tools import the standard library only; it has no wheel for the free-threaded
  build and knows no more than `ast`, 2026-11-29)
- the structure tests as rules of ast-grep or as contracts of import-linter (the tests state each import contract once,
  with its reason, and run in a second)
- the command-line tool from PyPI (its binary expects the system's loader, which the jail lacks, 2026-11-29)
