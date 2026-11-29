# Checker rules

ruff and mypy run every rule set and error code beyond `--strict` that cost little on the day it was measured and that
names a class of bug or of rot. All of them are in `pyproject.toml`.

- ruff: the sets with no or a few hits then (`A`, `ASYNC`, `C4`, `DTZ`, `ERA`, `FA`, `FLY`, `FURB`, `G`, `ISC`, `LOG`,
  `PERF`, `PGH`, `PIE`, `PTH`, `Q`, `RET`, `RSE`, `RUF`, `SIM`, `SLOT`, `T10`, `TID`, `YTT`): 58 hits, among them
  `RUF043` (8 `pytest.raises(match=)` patterns with unescaped metacharacters) and `RUF100` (17 stale `noqa`).
- ruff, for a convention of the project: `T20`, `PLR1722` and the names banned with `TID251` hold below the entry points
  of the tools, so that printing or exiting there is reported at the edit, also through an alias. Per-file ignores
  exempt the entry points.
- ruff, for a name that a decision rejected: `TID251` bans it where the decision holds, with the decision in its
  message. The list of `pyproject.toml` holds everywhere; `src/ruff.toml` and `tools/ruff.toml` extend that file and
  state a longer list for their directory, because ruff reads the list of the nearest file only and a per-file ignore
  can only switch the whole rule off.
- ast-grep, for the conventions that are a pattern of syntax and have no rule of ruff
  (`docs/decisions/structural-search.md`).
- mypy: `ignore-without-code`, `possibly-undefined`, `exhaustive-match`, `redundant-expr`, `truthy-bool`,
  `unused-awaitable` and the others listed there, and `strict_bytes`: 8 diagnostics, 3 kept as ignores
  (`.claude/rules/typing.md`). `warn_unreachable` holds for the library and the tools only.
- pyright: `docs/decisions/pyright-strict.md`.

**Rejected**

- `PL`, `TRY`, `EM`, `FBT`, `PT018`, `COM`, `D`, `TC` (120 to 1,673 hits each, mostly style without a bug class; `TC`,
  261, moves imports into `TYPE_CHECKING` blocks: a second kind of import, for an import cost not measured)
- `RUF022`, `RUF023` (sorted `__all__` and `__slots__`: they follow the user guide and the fields)
- `warn_unreachable` in the tests (it flags the `raise` before the `yield` that makes an async generator, and attributes
  an awaited call changes after an `assert` narrowed them)
- `ASYNC110` in the tests (a poll of another thread's or process's state, which has no event to wait for)
- a test over `ast` for what only the entry points of the tools do (until 2026-11-29: it reported at a test run instead
  of at the edit, and it matched `sys.exit` by its text, so `from sys import exit` passed)
- the modules that start processes banned with `TID251` too, in place of their test in `tests/tools/test_structure.py`
  (a per-file ignore exempts a file from the whole rule, and the module that starts processes is no entry point)
