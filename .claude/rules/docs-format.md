---
paths:
  - "**/*.md"
---

# Formatting and checking the docs

- Lines have at most 120 characters: mdformat (pre-commit) wraps paragraphs, not table rows. Tables only for cells of a
  few words, each row within 120 characters; longer content as a list or sections (`bin/check_docs.py` enforces it,
  except the tables of `docs/research/` until they are restructured, B27 in `docs/todo.md`).
- At the end of a turn the Stop hook (`strom_tools.hooks.docs_fixes`) formats the changed docs with mdformat and runs
  `bin/check_docs.py`; within a turn, `make fix FILES=FILE`. mdformat keeps a code span on one line, so split a span
  that is longer than a line; and a block inside one list item (a code fence) makes it put a blank line between all
  items of its list, so keep an item to one paragraph (2026-11-11).
- `bin/check_docs.py` (in `make lint`) fails on a cited path or `strom.` name that does not exist, and on one that is
  not tracked, because a clone would lack it. For a new file that a doc cites, leave the check failing (the message says
  untracked), because staging is the user's (`CLAUDE.md`; `docs/decisions/docs-check.md`). The Stop hook does not block
  for such a citation: it tells the user, once per set of them.
- The rules of wording are in the note `docs-style.md`. For a review of the docs, `bin/check_docs.py --style` prints the
  paragraphs and list items worth a look.
