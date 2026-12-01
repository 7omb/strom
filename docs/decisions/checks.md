# Checks

Each check is defined once, as a make target, because the commands spelled out again per tool drifted. `make check` is
lint, type, cov (the tests with `fail_under` of coverage, about a second longer than `test`) and examples.

- tox runs the targets. The envs of a Python version and the env of the benchmarks' results run their target on their
  own interpreter, against the installed package.
- The git hooks run the targets too. The commit hook runs `make lint` and `make type`, beside the fixers on the changed
  files. The push hook runs `make check`, so that the tests run without anyone asking. `.envrc` installs both hooks.
- The fixers are a target as well, `make fix`, which runs on every file or on `FILES`: ruff's fixes and its formatter,
  and mdformat as the commit hook installs it.
- The commit hook, the Claude Code hooks and `bin/rename.py` run `make fix` and the parts of `lint` instead of the
  tools. The parts are `lint-python`, which takes `FILES` and ruff's options and also scans with ast-grep's rules, and
  `lint-docs`.

**Rejected**

- the commands spelled out again per tool, in `tox.toml` and as hooks (until 2026-11-11: they drifted, as
  `bin/check_docs.py` ran in `make lint` only, and none of them ran the tests by itself)
- the Claude Code hooks and `bin/rename.py` calling ruff, pre-commit and `bin/check_docs.py` themselves (until
  2026-11-11: a third spelling of the fixers beside the commit hook's, and of parts of lint)
- `fix` also reporting what it could not fix (a failing `ruff check` would end the recipe before mdformat ran, and the
  commit hook showed every leftover twice: the report is `lint`'s)
- nixpkgs-fmt in `fix` (it has one definition, the commit hook, and no hook of Claude Code formats nix files)
- checks in `flake.nix` as one more, hermetic gate (`nix flake check` with the venv from `uv.lock` via uv2nix,
  2026-11-04 to 2026-11-10): a fourth definition, which the jail could not run (no `nix`), and whose sandbox has neither
  uv nor network for the examples, which are uv scripts with their own locks
