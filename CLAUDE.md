# strom – Project Notes

Typed, declarative stream processing on asyncio with shared pools. No runtime dependencies; Python 3.14, also the
free-threaded 3.14t.

**Read `ARCHITECTURE.md` before changing, reviewing or proposing code**: its Conventions (code, tests, naming) apply to
every change, its design notes tell what the code of an area doesn't show, and its Packages where a module goes. The
user guide is the package docstring (`src/strom/__init__.py`).

Notes of one topic each are in `.claude/rules/`, and each loads with the files of its topic (other agents: read those of
the files they work on). Where each kind of fact lives and how the docs are maintained: `docs.md` there.

## Working agreements

**Process**

- Additions to the public API need the user's go-ahead.
- If the repository is not in the state the user describes (a commit, a branch, a tag), say so first and wait, also with
  the parts of the request that seem independent of it.
- "The docs" of a component are its files under `docs/` (decisions, plans, research), and its docstrings when the
  request names them.
- Every change: reproduce the problem before (test or measurement), validate after. Which checks a kind of change needs
  and how to run them: skill `validate-change`.
- Edit files with Edit/Write, not with scripts in Bash, because only those edits show the user a diff and run the
  PostToolUse hook. Scripts only for generated or mechanical changes across many files (renames and moved modules:
  `bin/rename.py`).
- The index is the user's (`docs/decisions/git-index.md`): never stage or unstage. What needs staging (a new file that a
  doc cites, `.claude/rules/docs-format.md`) is a command for the user at the end of the report.
- IDE diagnostics that arrive after edits lag behind multi-file changes; only `make type` counts.
- Long runs (`make bench`, the suite run serially) only when the user asks. Otherwise `make test` (parallel), benchmarks
  with `bin/ab.py -- -k …` and `BENCH_SCALE`, in the background. A background command notifies when it ends: wait for
  that, never beside it with a `sleep` loop; to wait for anything else, the Monitor tool.
- A revised plan is self-contained and never mentions earlier versions (skill `plan`). A run of a subagent
  (`researcher`, `reviewer`) costs about as much as a small session: more than two for one task only when the user asks.
- A report ends with what is left: the open findings or tasks by ID, and the commands the user has to run (staging,
  commit, push, copying a prepared file).

**Improving this setup**

- A gotcha a later session would hit too (tool quirk, checker limitation, jail gap): in the same change, make a tool say
  it or enforce it where it can; else add it, dated, to the note of its topic in `.claude/rules` (`docs.md` there). A
  user correction of how you work: propose the line for `CLAUDE.md`, a rule or a skill, and add it when the user agrees.
- Work done twice by hand (a throwaway script, the same command sequence): propose a script in `bin/`.
- Prefer enforcing (hook, check in `make lint`) over another instruction. Hooks: `.claude/hooks/dispatch.py` runs
  `strom_tools.hooks.dispatcher` for every event, so change its table and the handler modules, not
  `.claude/settings.json` (Claude can't write it).

## Commands

Environment: the dev shell (`README.md`, Development; what direnv does in it: `.envrc`). Tool options and paths are in
`pyproject.toml`. The checks and the fixers are defined once, as make targets: tox, the git hooks and the Claude Code
hooks run those.

```
make check                     # lint, type, cov (the tests with a coverage floor), examples
make test | cov | test-watch   # pytest -n auto tests/ (cov: branch coverage of strom); more options: ARGS="-k …"
uv run pytest -n auto tests/ …  # options e.g. --hypothesis-profile=ci, -k "static or no_any", --durations=15
make lint | type               # ruff, ast-grep's rules (sgconfig.yml), bin/check_docs.py | mypy, pyright, ty, examples
make fix [FILES="…"]           # the fixers: ruff's fixes and format, mdformat; on every file, or on the given ones
make examples                  # bin/run_examples.py [NAME ...]: every example (a uv script), or the named ones
make bench | bench-results     # benchmarks/benchmark.py (no xdist) | each once, results only (rules/benchmarks.md)
make mutants MODULE=… TESTS=…  # mutmut on one module, in a copy; a long run (rules/mutmut.md)
make build                     # sdist and wheel in dist/
tox [-e 3.14t] [-- ARGS]       # the make targets; test on 3.14 and 3.14t (ARGS: pytest's), bench-results at scale 0.2
pre-commit run --all-files     # the commit hook: standard hooks, mdformat, make fix, nixpkgs-fmt, make lint | type
git push                       # the pre-push hook: make check
```

The scripts in `bin/`: `ab.py`, `typing_snapshot.py`, `collect_ids.py`, `mutant.py`, `baseline.py`, `run_examples.py`,
`check.py`, `check_docs.py`, `rename.py`, `sessions.py`, and `outline.py` (the definitions of modules with their lines;
run it before reading one). Usage and contract: `--help`. The scripts run with the venv's Python
(`uv run --frozen python`, or the activated venv) and keep snapshots in `.checks/`. A revision `:index` is the staged
state. Exit code 4 means the script did not run (wrong arguments, an error), never an outcome. Each is a wrapper of its
command in `strom_tools`, the package of the development tools, which also holds the Claude Code hooks
(`ARCHITECTURE.md`, Tools).

Use `make search` and `make rewrite` (ast-grep; usage: their comment in the `Makefile`) for a call shape across files;
they know no scopes, so rename an identifier with `bin/rename.py` (`docs/decisions/structural-search.md`).

## Docs

Before proposing or reviewing a design, an alternative or a refactoring, read the decisions it touches: a file per topic
in `docs/decisions/` (`ls`; a file's first sentence is the decision); record each new decision there. Open tasks:
`docs/todo.md`.
