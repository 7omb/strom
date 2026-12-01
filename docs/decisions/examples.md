# Examples

The examples are reference code for users, kept correct and apart from the tests: each `examples/*.py` checks its own
results and exits 0 or 1, reporting each wrong result on stderr. `bin/run_examples.py` runs them one at a time in their
own process groups, with a timeout per example, from `make check` and tox. The tests cover the library on their own.

Each example is a uv script with its own lock, so that the dev environment carries no example's dependencies and
examples may pin different versions of one package. What an example has to be, and how it is run and type-checked: the
docstring of `strom_tools.commands.run_examples`.

The example of `README.md`, which needs only strom and checks no results, is run and checked with mypy strict by the
tests (`test_the_readme_example_runs` in `tests/test_init.py`, 2026-11-11), because nothing kept it in step with the API
before.

**Rejected**

- example dependencies in the dev group (one version per package for all examples, and the dev environment grows with
  every example)
- a uv workspace member per example (a `pyproject.toml` and directory for each one-file script)
- `ignore_missing_imports` for example dependencies (their API unchecked)
- a copy of the example's pipelines in `tests/` (`pipelines_under_test.py`: nothing kept it in step with the example,
  and the tests named after the example checked the copy)
- tests importing the examples (tests depend on reference code)
- `tests/test_examples.py`, also behind a deselected marker (reference code in the suite; nothing runs it by default)
- running them in-process (`__main__` would be pytest: the process backend could not import their functions)
- a pytest plugin for the README's block (2026-11-12): `pytest-markdown-docs` 0.9.2 and `pytest-examples` 0.0.18 run it
  in pytest's process, where the process backend cannot unpickle the block's function
- a plain make loop (no timeout, no killing the pool workers)
