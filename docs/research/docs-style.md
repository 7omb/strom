# Concise docs: style rules, skills and revision by an agent – strom

Research of 2026-11-29: which published skills, instructions and procedures make a coding agent write concise, clear
docs, and how an existing doc is shortened without losing what it holds. For: the choice of what strom adds to its
wording rules and tools, because the user finds the docs verbose. Searched: published Claude Code skills and Vale
packages, Anthropic's prompting guides, the style canon (Strunk, Williams, Lanham, plain-language and vendor style
guides) and 2023–2026 studies of language models that shorten text. Two subagents read the sources, one per topic; the
session checked the passages of seven sources (Sources says which). It builds on `docs/research/docs-writing.md` (4.1 to
4.10 on sentences, 5.1 to 5.9 on docs that agents read) and repeats none of it.

## Answer

- **Rules.** The canon agrees on a short list: the doer is the subject and the action a verb, words that carry no
  meaning or repeat one go, a statement has the positive form, and the main point comes first. Strunk's own rule asks
  that "every word tell", not that a text be short, and it keeps the detail.
- **Skills.** Published style skills exist, and none comes with a measurement that it improves docs. The best known
  loads Strunk's whole text, about 12,000 tokens. Anthropic's guides give one sentence against padded documents and
  advise to say what to do, with an example, over what to avoid.
- **Delivery.** In the one measurement, of code tasks, a skill was not loaded in 56% of the cases while an instruction
  that is always loaded was used in all. So a rule of style probably belongs where it loads without a decision of the
  model, and a procedure in a skill that the user names.
- **Revision.** A model that shortens a text probably loses information often and detects the loss poorly itself. The
  guard is a list of the facts before and after, compared, and a reader without context who answers questions from the
  new text. Both are imperfect.
- **Left open.** No study compares deliveries for prose style, none covers models editing technical prose, and none says
  what expert readers skip in design docs. The criteria for what a doc may drop are inference.

## What strom has today

- **Rules.** The wording rules of `.claude/rules/docs-format.md` load with every Markdown file. They concern structure:
  where a reason stands, lists, tables, references. None says what a doc leaves out, and most say what to avoid.
- **Checks.** `bin/check_docs.py` enforces line length, citations and the form of a decision; its `--style` option
  prints 75 paragraphs today, all for structure. `docs/decisions/decision-form.md` rejected a limit on sentence length
  and the style counts in `make lint`.
- **Size.** The tracked Markdown holds about 79,000 words. No tool reports the words of a doc before and after a change.
- **Procedure.** No skill revises a doc; the skill `review` lists findings.

## Findings

### 1. The canon's rules against wordiness are few, and each has a limit

- **Every word tells.** "A sentence should contain no unnecessary words, a paragraph no unnecessary sentences … This
  requires not that the writer make all his sentences short, or that he avoid all detail … but that every word tell"
  \[12 r.13\].
- **Six cuts.** Williams names them: delete words that mean little ("actually", "basically", "various"), words that
  repeat another ("final outcome", "period of time") and words the reader infers; replace a phrase by a word; turn a
  negative into an affirmative; delete idle adjectives and adverbs. He adds that no principle says when a phrase becomes
  a word [13 L9].
- **The verb carries the action.** "We conduct an analysis of the data" becomes "We analyze data" [16]; Williams
  diagnoses a dense style by its subjects and its nominalizations [13].
- **Positive form.** "Not" is for denial and antithesis, "never as a means of evasion" [12 r.12], and a negative stays
  where it is the point [13 L9].
- **The passive.** Strunk keeps it: "frequently convenient and sometimes necessary" [12 r.11]. Pullum found that three
  of Strunk's four examples are not passives [14, summary]. What carries over is the dropped doer: "Passive voice
  obscures who handles what" [16].
- **Order.** The takeaway comes first [17], and a sentence opens with what the one before introduced [15, summary].

For strom: these fit one bullet of rules in the positive form. "Name who acts" (the hook, the user, the session)
replaces a rule on the passive, and no check counts passives.

### 2. Concise is not short

Carroll's minimal manual cut text and added support for errors; practitioners misread minimalism "simply as a
prescription for brevity" [23, summary]. With length fixed, readers preferred summaries denser than a plain prompt gives
and "almost as dense as human written summaries", with "a tradeoff between informativeness and readability" [20]. The
earlier note found the same for sentences (4.6, 4.7).

For strom: the aim is content that serves the reader's question, not a word count. Reasons, connectives and defined
terms stay.

### 3. Anthropic's guides give the instruction against padding

Files that Claude Opus 5 writes "are often longer than on prior models"; the suggested text is "Match the length of
written documents to what the task needs: cover the substance, but do not pad with filler sections, redundant summaries,
or boilerplate" [1]. For Fable 5.1 an instruction that defines the unwanted pattern helps: "The fix is to say what you
mean. When a literal phrase is available, use it" [2]. Both advise positive instructions and examples of the wanted
style over prohibitions [3, sections].

For strom: one sentence for the wording rules, and a reason to give each rule its example.

### 4. Published skills ship the canon or a list of tells, unmeasured

| Artifact | Holds | Delivery |
| -- | -- | -- |
| obra/the-elements-of-style [4] | Strunk's 18 rules, the full text | skill, subagent as copy editor |
| anthropics doc-coauthoring [9] | drafting procedure, reader test | skill |
| blader/humanizer [5] | 26 patterns of AI writing | skill |
| jdkato/voices [6] | Vale rules, a brief per voice | hook and instruction |
| krishnasunkam/vale-ai-tells [8] | 17 Vale rules | skill and linter |
| continuedev docs-style [10] | 15 principles for docs | skill |

- obra's skill warns that its reference "consumes ~12,000 tokens" and advises to "dispatch a subagent with your draft"
  as copy editor [4]. Seven of its rules are comma rules.
- doc-coauthoring tests a doc "with a fresh Claude (no context bleed)" on readers' questions, and asks "if anything can
  be removed without losing important information" [9].
- The Vale packages flag throat-clearing, recap endings, puffery and inflated words [6]; they target marks of AI
  writing, not needless content. `voices` states each rule twice, as a lint rule and as a brief for the model [6].
- No artifact reports a measured effect; humanizer cites its own blind test without a method [5, extract].

For strom: none fits as it is. Three ideas carry over: the copy editor with a fresh context, the reader test, and one
rule in two forms.

### 5. A rule that must hold loads without the model's choice

Vercel, on code tasks: "In 56% of eval cases, the skill was never invoked"; pass rates were 53% without docs, 53% with
the skill, 79% with an explicit instruction to use it and 100% with an index that is always loaded [11]. The earlier
note found that adherence falls with the number of rules (5.3).

For strom: the wording rules already load with every Markdown file. The rules stay few, and the procedure of a revision
goes into a skill.

### 6. A model that shortens loses facts, so the facts are listed and compared

- Loss in simplified text "occurs frequently", and models "struggle to reliably identify loss the way human experts do"
  [21, summary].
- Checks extract the facts of both versions and compare them, or ask questions of both [21] [22, abstract]; no set of
  facts is complete [summary].
- Self-correction works when the place of an error is given, and style improves with a second pass \[24, abstracts and
  summaries\].
- Lanham's Paramedic Method gives steps per sentence: find the prepositions and the "is" forms, find the action, make it
  the verb, move the doer into the subject, cut the wind-up and the redundancy [18].
- Wikipedia's list of AI writing names patterns that add words: "serves as" for "is", a closing "-ing" phrase
  ("highlighting …"), "not just X, but Y", threes, a summary that ends a section. It warns that fixing the surface does
  not fix the content [19].

For strom: a revision works on one section at a time, lists what the section claims before it cuts, and has a second
reader compare. The patterns are a list for the editor and for `--style`, not a detector.

## Options for strom

1. **The wording rules, rewritten** (`.claude/rules/docs-format.md`). One bullet with the rules of finding 1 in the
   positive form, an example each, and the sentence of finding 3. It also needs criteria for content, which are
   inference: a fact stands in one place, a doc leaves out what the code or a docstring shows, and every reason,
   rejected alternative, number and pointer stays. Fit: good, because it loads where docs are edited and costs no tool.
2. **A skill for revising a doc.** Its steps per section: list the claims, cut by the criteria, edit the sentences by
   Lanham's and Williams' steps, compare the claims, report the words before and after. For a large revision the
   subagent `reviewer` answers questions from the new text alone. Fit: good, because the loss is the risk and nothing
   else guards against it.
3. **Further patterns under `--style`.** Filler words, hidden verbs and the patterns of finding 6, printed for a review.
   Fit: fair, because the earlier note found no evidence for linters (4.10) and the counts stay out of `make lint`.
4. **obra's skill as published.** Fit: poor. It costs 12,000 tokens per use, a third of its rules concern commas, and
   its active-voice rule is the disputed one.
5. **Vale with a package against AI tells.** Fit: poor. It is a new tool for a job `--style` has, and it does not find
   needless content.

A trial comes first with either 1 or 2: one decision and one design note revised, with the words and the claims
compared, because no source measured the effect.

## Not found, not checked

- A comparison of deliveries for prose style, and reports of over-compression by style skills.
- Studies of models editing technical prose, and of what experts skip in reference or design docs.
- The text of Pullum's essay (403) and of Gopen and Swan's article; Williams' lesson on old before new.
- The page of InfoLossQA: the link the search gave leads to another paper [22], so its claims are a search summary.
- Whether the Vale hook blocks an edit: its README does not say [7]. OpenAI's guides on verbosity.
- Licences and commit dates of most repositories.

## Sources

Read: "sections" (those named), "abstract", "extract" (the fetch tool's summary and quotes), "summary" (a search result
or another author's description). "Checked" means that the session asked the page for the passages quoted here.

01. Anthropic. Prompting Claude Opus 5.
    https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5 — checked.
02. Anthropic. Prompting Claude Fable 5.1.
    https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-1 — checked.
03. Anthropic. Prompting best practices.
    https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices — sections
    on verbosity and format.
04. obra. the-elements-of-style. https://github.com/obra/the-elements-of-style — the skill file, checked.
05. blader. humanizer. https://github.com/blader/humanizer — extract of the README.
06. jdkato. voices. https://github.com/jdkato/voices — README, checked.
07. vale-cli. agent-tools. https://github.com/vale-cli/agent-tools — README, checked.
08. krishnasunkam. vale-ai-tells. https://github.com/krishnasunkam/vale-ai-tells — extract of the README.
09. Anthropic. Skill doc-coauthoring. https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md —
    checked.
10. continuedev. Skill docs-style. https://www.skills.sh/continuedev/continue/docs-style — extract.
11. Vercel. AGENTS.md outperforms skills in our agent evals. 2026.
    https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals — checked.
12. Strunk. The Elements of Style. 1918. https://cs.adelaide.edu.au/~wzhang/doc/Elements_Of_Style.pdf — rules 11 to 13.
13. Williams, Bizup. Style: Lessons in Clarity and Grace. Lesson 9 and the diagnosis of Lesson 3, from a copy on the
    web.
14. Pullum. 50 Years of Stupid Grammar Advice. 2009.
    https://www.chronicle.com/article/50-years-of-stupid-grammar-advice/ — summary, through
    https://mleddy.blogspot.com/2009/04/pullum-on-strunk-and-white.html.
15. Gopen, Swan. The Science of Scientific Writing. 1990.
    https://www.win.tue.nl/~wstomv/quotes/science-of-scientific-writing.html — summary.
16. Plain language guide: writing. https://digital.gov/guides/plain-language/writing — sections.
17. Microsoft Writing Style Guide: brand voice.
    https://learn.microsoft.com/en-us/style-guide/brand-voice-above-all-simple-human — sections.
18. Purdue OWL. Paramedic Method. https://owl.purdue.edu/owl/general_writing/academic_writing/paramedic_method.html —
    sections.
19. Wikipedia. Signs of AI writing. https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing — the first two fifths.
20. Adams et al. From Sparse to Dense: GPT-4 Summarization with Chain of Density Prompting. 2023.
    https://arxiv.org/abs/2309.04269 — abstract, checked.
21. Trienes et al. InfoLossQA: Characterizing and Recovering Information Loss in Text Simplification. ACL 2024 —
    summary; no page reached.
22. Song et al. FineSurE: Fine-grained Summarization Evaluation using LLMs. 2024.
    https://aclanthology.org/2024.acl-long.51/ — abstract.
23. Carroll et al. The Minimal Manual. 1987. https://pure.psu.edu/en/publications/the-minimal-manual/ — summary;
    Williams, Farkas. Minimalism Reconsidered — summary.
24. Madaan et al. Self-Refine. 2023. https://arxiv.org/abs/2303.17651 — abstract; Huang et al. Large Language Models
    Cannot Self-Correct Reasoning Yet. 2023. https://arxiv.org/abs/2310.01798 — summary.
