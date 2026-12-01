---
name: revise-docs
description: Revising existing docs of strom so that they are shorter and clearer and lose nothing a reader needs - the claims of each section listed before and compared after, a reader test, the words before and after. Use when asked to shorten, tighten, simplify or improve the style of docs; not for finding problems in them (skill review) or for writing a new doc.
---

# Revising a doc

A model that shortens a text loses facts and does not notice, so each section's claims are listed before the cut and
compared after it (`docs/decisions/docs-style.md`). The rules of wording load with the doc
(`.claude/rules/docs-style.md`), the form of a decision with `.claude/rules/decisions.md`.

## Scope

- Take the files from the request. When it names many, propose an order and a group of files per session, and start with
  the first group.
- Research notes are snapshots: revise one only when the request names it.
- Leave as they are: quotes, the names and numbers of a claim, the table of a measurement in its latest state, and what
  a check prescribes (the lead of a decision, the reasons under **Rejected**). A measurement that a newer run replaced
  goes (`.claude/rules/decisions.md`); the report names it.
- Note the words of each file before: `wc -w FILE`.

## Steps, one section at a time

1. **List the claims** of the section in a file in the scratchpad, a line each: what was decided, a reason, a rejected
   alternative, a number, a date, a condition or exception, a name, a pointer.
2. **Sort** each claim:
   - *keep*: a reader of this doc needs it and finds it nowhere else;
   - *elsewhere*: its place is another doc (`.claude/rules/docs.md`). Confirm that it stands there, or move it there,
     and leave a pointer when the reader needs one;
   - *shown*: the code, a docstring or a tool's message shows it. Confirm that by reading them;
   - *drop*: it restates, summarises or tells history outside `docs/decisions/`. A claim that you are unsure of is kept
     and named in the report.
3. **Rewrite** the section from the claims to keep, the main point first. Then edit each sentence: find the action and
   make it the verb, make the one who acts the subject, cut the wind-up ("it should be noted that"), and cut the words
   that the rules of wording name. Keep reasons, connectives and defined terms: the aim is that every word tells, not a
   word count.
4. **Compare**: every claim to keep stands in the new text, with its names, numbers and conditions unchanged. Mark each
   line of the list with the result.

## Checks

1. Format and check: `make fix FILES="FILE ..."`, then `uv run --frozen python bin/check_docs.py FILE ...`, and with
   `--style` for the passages worth a look.
2. Search the docs for citations of a heading or a term that the revision removed (`grep -rn`), and update them.
3. **Reader test**, for a doc that agents load (`CLAUDE.md`, a rules note, a skill, a subagent) and for a revision of
   more than one section: one run of the subagent `reviewer` for all files of the session. Its prompt names the old
   version (`git show HEAD:FILE`), the new one and the criterion: what a reader of the new text alone can no longer
   learn or do, and what reads ambiguously now. Restore what it finds missing.

## Report

- A table of the files with their words before and after.
- The claims dropped or moved, each with its reason or its new place, so that the user can restore one.
- The claims kept in doubt, and what was not checked.
