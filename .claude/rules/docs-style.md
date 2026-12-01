---
paths:
  - "**/*.md"
---

# Wording of the docs

Why these rules: `docs/decisions/docs-style.md`. To shorten a doc that exists: the skill `revise-docs`.

**Content**

- Match the length of a doc to what its reader needs: cover the substance, without filler sections, summaries of what
  was just said, or boilerplate.
- The main point opens a doc, a section and a paragraph.
- A fact stands in one place (`docs.md`), and other docs point there. Leave out what the code, a docstring or a tool's
  message shows.
- Keep what only its writer knew: a reason, a rejected alternative, a number, a date, a condition, a pointer.

**Sentences**

- Every word tells. Delete a word that means little ("basically", "various"), that repeats another ("final outcome") or
  that the reader infers.
- The one who acts is the subject, and the action is a verb: "the hook formats the file", not "formatting of the file is
  performed".
- Use the literal, common phrase: "is", not "serves as"; "separate", or nothing, not "of its own".
- Say what a thing is, not what it is not; "not" stays for a denial and "never" for a prohibition.
- A sentence has a verb and opens with what the sentence before introduced. A reference names what it refers to unless
  that stands in the sentence before.
- A reason is a clause with "because" or "so that". A parenthesis holds names, dates, pointers and units; only a
  rejected alternative ends with its reason in parentheses.
- Write "because", "so" or "then" where one of them is meant; a colon stands before a pointer or an example.

**Form**

- A run of independent items is a list, and its items have one form, sentences.
- Numbers that are compared are a table.
- Commands that run in order are a numbered list.
