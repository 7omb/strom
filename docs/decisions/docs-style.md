# Docs style

The rules of wording are a note that loads with every Markdown file, and the skill `revise-docs` shortens a doc with its
claims compared before and after, because a skill may stay unloaded and a model that shortens loses facts. The rules are
in `.claude/rules/docs-style.md`, the evidence in `docs/research/docs-style.md`; the rules on reasons, lists and
references were decided with `docs/decisions/decision-form.md`.

Decided with it:

- The rules say what to write, each with an example where one helps, because the vendor's guides found positive
  instructions and examples followed better than prohibitions.
- The rules name what a doc leaves out and what it keeps, because the rules before concerned only the structure of
  sentences, and the docs grew by content that stood elsewhere.
- The aim is that every word tells, not a number of words, because cut reasons and connectives cost the reader more than
  they save.
- "Name who acts" stands for a rule on the passive, because the passive harms only where it drops the one who acts.
- The reader test of a revision is one run of the subagent `reviewer`, because a reader with the writer's context does
  not miss what the text lost.

**Rejected**

- the published skill `writing-clearly-and-concisely` of obra (it loads Strunk's whole text, about 12,000 tokens per
  use, and seven of its rules concern commas)
- Vale with a package against the marks of AI writing (a second tool for the job of `bin/check_docs.py --style`, and it
  finds no needless content)
- the rules in `CLAUDE.md` (only work on the docs needs them)
- the rules inside the skill (a session that edits a doc without the skill would not see them)
- a limit on the words of a doc (no count says that a text holds too much)
