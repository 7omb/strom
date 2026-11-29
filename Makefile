# The one definition of the checks and the fixers: tox (tox.toml), the git hooks (.pre-commit-config.yaml) and the
# Claude Code hooks (.claude/hooks) run these targets. Python tools run in the locked venv, whatever venv is active
# (in a tox env: its own); ruff, pyright and ty come from the dev shell. A tox env that brings its own interpreter
# and packages passes `RUN=`; `ARGS` are further arguments (pytest's, the examples to run, options of `ruff check`).
RUN := uv run --frozen --no-active
ARGS :=
# Tests in parallel; not in addopts: pytest-xdist would disable the benchmarks (and slows single tests).
PYTEST := $(RUN) pytest -n auto
# FILES narrows `fix` and `lint-python` to some files (names without spaces), each tool taking those of its kind:
# the hooks pass the files of a commit, or those Claude changed. Without FILES, every file.
FILES :=
python_files := $(if $(FILES),$(filter %.py %.pyi,$(FILES)),.)
# the Markdown files as pre-commit takes them (nothing: FILES without any)
markdown_files := $(if $(FILES),$(if $(filter %.md,$(FILES)),--files $(filter %.md,$(FILES))),--all-files)

# cov, not test: the same tests with a coverage floor (pyproject.toml), about a second longer.
.PHONY: check
check: lint type cov examples

.PHONY: test
test:
	$(PYTEST) $(ARGS)

.PHONY: cov
cov:
	$(PYTEST) --cov $(ARGS)

# entr comes from the dev shell; the jail of Claude Code has none.
.PHONY: test-watch
test-watch:
	find . -name '*.py' | entr $(PYTEST) $(ARGS)

.PHONY: examples
examples:
	$(RUN) python bin/run_examples.py $(ARGS)

.PHONY: lint
lint: lint-python lint-rules lint-docs

# ruff, then the conventions that ruff has no rule for: ast-grep with the rules of sgconfig.yml, each with the
# files it holds for. A line it reports wrongly gets `# ast-grep-ignore: RULE-ID` on it or on the line before.
.PHONY: lint-python
lint-python:
	$(if $(python_files),ruff check $(ARGS) $(python_files))
	$(if $(python_files),ruff format --check $(python_files))
	$(if $(python_files),ast-grep scan $(python_files))

# The test cases of those rules (tools/ast-grep/tests): code each must pass and code each must report.
.PHONY: lint-rules
lint-rules:
	ast-grep test --skip-snapshot-tests

.PHONY: lint-docs
lint-docs:
	$(RUN) python bin/check_docs.py

# The fixers: what ruff can fix and its formatter, and mdformat as the commit hook has it (.pre-commit-config.yaml:
# in pre-commit's venv; pre-commit also fails when the hook changed a file, so a second run tells that from an error
# of mdformat). What they leave is `lint`'s to report.
mdformat := pre-commit run mdformat $(markdown_files)
.PHONY: fix
fix:
	$(if $(python_files),ruff check --fix-only --quiet $(ARGS) $(python_files))
	$(if $(python_files),ruff format --quiet $(python_files))
	$(if $(markdown_files),$(mdformat) > /dev/null || $(mdformat))

.PHONY: type
type:
	$(RUN) mypy
	pyright
	ty check
	$(RUN) python bin/run_examples.py --type

# The benchmarks in the order they are defined, the same in every run (no pytest-randomly).
.PHONY: bench
bench:
	$(RUN) pytest benchmarks/benchmark.py -p no:randomly $(ARGS)

# Each benchmark once, without timing: checks that their results are right.
.PHONY: bench-results
bench-results:
	$(RUN) pytest benchmarks/benchmark.py -p no:randomly --benchmark-disable $(ARGS)

# Generated mutants of one module against some tests (mutmut; reading its survivors: .claude/rules/mutmut.md):
# `make mutants MODULE=src/strom/_runtime/pinning_pool.py TESTS=tests/runtime` runs them and prints the diff of each
# that survived. MODULE may be a pattern, TESTS is what selects the tests for pytest, ARGS go to `mutmut run` (names
# of mutants to run only those, `--max-children N`). mutmut writes its mutants beside the pyproject.toml it reads and
# takes the module and the tests from that file only, so it runs in a copy of the working tree.
.PHONY: mutants
mutants: MODULE :=
mutants: TESTS :=
mutants: copy := .checks/mutmut
mutants: mutmut := $(CURDIR)/.venv/bin/mutmut
mutants:
	$(if $(and $(MODULE),$(TESTS)),,$(error usage: make mutants MODULE=src/strom/... TESTS=tests/...))
	rm -rf $(copy) && mkdir -p $(copy)
	git ls-files -z -co --exclude-standard -- src tests tools pyproject.toml | xargs -0 cp --parents -t $(copy)
	printf '%s\n' '' '[tool.mutmut]' 'source_paths = ["src/"]' 'only_mutate = ["$(MODULE)"]' 'also_copy = ["tools/"]' \
		'pytest_add_cli_args_test_selection = [$(foreach test,$(TESTS),"$(test)",)]' \
		'pytest_add_cli_args = ["-p", "no:randomly", "-p", "no:cacheprovider", "-p", "no:benchmark"]' \
		>> $(copy)/pyproject.toml
	cd $(copy) && $(mutmut) run $(ARGS)
	cd $(copy) && $(mutmut) results | sed -n 's/^ *\(.*\): survived$$/\1/p' \
		| while read -r name; do $(mutmut) show "$$name"; done

# Searching code by its structure (ast-grep; when to use it: docs/decisions/structural-search.md).
# `make search PATTERN='print($$$A)'` lists the matches in the Python files, with REWRITE='log($$$A)' the diff of
# replacing each; `make rewrite` with both writes it (then `make fix`). In a pattern `$A` is one node and `$$$A` are
# several. FILES narrows both to files or directories, ARGS go to `ast-grep run`. `quoted` hands a variable to the
# shell as it was typed: make would expand the `$` of a metavariable, and so would the shell in double quotes.
# ast-grep ends with exit code 1 both for no match and for a path that does not exist, so the targets say which.
.PHONY: search rewrite
search rewrite: PATTERN :=
search rewrite: REWRITE :=
search rewrite: quoted = '$(subst ','\'',$(value $1))'
search rewrite: structural_search = ast-grep run --lang python --pattern $(call quoted,PATTERN) \
	$(if $(value REWRITE),--rewrite $(call quoted,REWRITE)) $(ARGS) $(if $(FILES),$(FILES),.)
search rewrite: or_no_match = || { echo "no match, unless ast-grep reports an error above"; exit 1; }
search:
	$(if $(value PATTERN),,$(error usage: make search PATTERN='print($$$$$$A)' [REWRITE=...] [FILES=...]))
	@$(structural_search) $(or_no_match)

rewrite:
	$(if $(and $(value PATTERN),$(value REWRITE)),,$(error usage: make rewrite PATTERN=... REWRITE=... [FILES=...]))
	@$(structural_search) --update-all $(or_no_match)

.PHONY: build
build:
	uv build
