---
paths:
  - "src/**/*.py"
  - "tests/**/*.py"
  - "tools/**/*.py"
---

# Typing – probes of the checkers

- pyright skips a file in a hidden directory, also one named on its command line, and prints "0 errors" (2026-11-22):
  check a copy of a probe outside `.checks/`, `pyright -p pyproject.toml COPY`, with what it imports in the same file.
  mypy and ty check the file where it is.
- A probe is linted when it is written (the PostToolUse hook): `assert` is reported there (S101), so a probe that checks
  values raises through a small function.
