# ast-grep: guardrails beside ruff, structural rewrites – strom

Research of 2026-11-29: what ast-grep can do for strom as project-specific lint rules beside ruff, as a tool for
refactorings, and as a search tool for the coding agent. For: the decision whether it joins the checks and the dev
shell. Searched: ast-grep's documentation, changelog and packages (0.51.3), ruff's plugin issue and settings, the tools
that compete with it for custom rules and codemods, and reports of teams that use it around coding agents. Two subagents
read the sources, one on the tool and one on the alternatives; the session checked six passages in the sources (Sources
says which) and ran a probe of the Python binding on strom's files.

## Answer

- **What it is.** ast-grep matches and rewrites syntax trees, with rules in YAML, and knows nothing beyond the syntax of
  one file: no scopes, imports, types or data flow. Its documentation says so. It parses all of strom's Python files
  today (probe), is released every one to three weeks and has not reached 1.0.
- **Guardrails.** Ruff has no custom rules and no plan for them that a maintainer has stated since 2022, so a
  project-specific rule needs another tool. ast-grep does the conventions that are visible in the syntax of one file,
  with tests per rule and a fix. Of the conventions strom checks by tests today, most are import contracts, which
  ast-grep expresses worse than the tests do, and one, printing and exiting outside the entry points, ruff's own
  configurable rules cover (measured). The rules that remain for ast-grep are few.
- **Refactoring.** A rewrite replaces the text of one matched node. That fits a migration of a call shape over many
  files, which neither ruff nor `bin/rename.py` does. It follows no references and moves no modules, so it does not
  replace `bin/rename.py`.
- **For the agent.** One team's use in an agent harness is reported, without numbers; the rest is blog advice. The
  documented pitfalls are a model that writes wrong rules and one that goes on using text search.
- **Left open.** How fast the command-line tool scans, whether nixpkgs of strom's flake has the current version, and
  what adopting projects ran into: no named Python project with rules in its checks was found.

## What strom has today

- **Rules of the checkers.** Ruff's rule sets, mypy with further error codes, pyright and ty (`pyproject.toml`,
  `docs/decisions/checker-rules.md`).
- **Conventions as tests over `ast`.** The import order of the library's packages (`tests/test_packages.py`) and of the
  tools, with "only the entry points read arguments, print and exit" and "only one module starts processes"
  (`tests/tools/test_structure.py`); no `Any` in the library (`tests/test_typing.py`).
- **Conventions as prose.** The rest of `ARCHITECTURE.md` (Conventions) and the notes in `.claude/rules/`, for example
  that every sleep in a test has a docstring that says why, and that an async test never calls `asyncio.run`
  (`.claude/rules/tests.md`).
- **Where a check runs.** `make lint`, by the commit hook and by the Claude Code hooks after each edit and at the end of
  a turn (`docs/decisions/checks.md`).
- **Renames.** `bin/rename.py` renames an identifier by its tokens, in every scope alike, and moves a module with its
  imports and with what the docs say of it (`docs/decisions/renames.md`).
- **Tools.** `strom_tools` imports the standard library only, because the hooks run without the venv. The agent runs in
  a jail with the packages that `flake.nix` names.

## Findings

**1. ast-grep has no semantic information.** Its FAQ asks "Does ast-grep support some advanced static analysis?" and
answers "Short answer: **NO**", then lists scope analysis, type information, control flow, data flow, taint analysis and
constant propagation as unsupported [1]. Its own comparison says it "only operates on the syntactic level of the code,
which may miss some matches" [2]. Rules across files and import resolution are not mentioned anywhere in the rule
reference [3], so they count as absent. The author of a comparable matcher names the consequence: "unlike Semgrep you
might get caught out by aliases" [21]. For strom: a rule on `time.sleep` misses `from time import sleep`; the tests over
`ast` have the same limit, ruff's banned-api rule probably has not [20, from memory].

**2. The rule language covers what the syntax of one file shows.** A rule combines patterns of code with metavariables,
node kinds, regular expressions, the relations inside, has, precedes and follows, and all, any and not; shared parts are
utility rules, and a rule is limited to paths by `files` and `ignores` [3][8]. Pitfalls the docs name: a metavariable is
a whole node, a pattern that is no complete statement needs its context given, and a relation looks only at the
neighbour unless told to search to the end [1][18]. For strom: "a sleep inside a test function without a docstring" and
"`asyncio.run` inside an `async def`" are of this kind; a layer order of packages is a table of imports, which a test
states in fewer lines than a rule per pair.

**3. Ruff has no custom rules, and its maintainer named ast-grep for them.** The issue "Meta issue: plugin system" is
open; the last comments are users asking for news and a prototype on a fork (October 2026) [19]. The maintainer's
statements there date from 2022: "we could build a plug-in system atop" ast-grep, and most checks custom to a codebase
"could be built atop something like ast-grep, but more complex checks … would be limited by that approach" [19]. The
page showed part of the thread, so a later statement may exist. What ruff has are configurable rules: banned modules and
members ("Checks for banned imports", TID251), import aliases and banned `from` imports [20]. For strom: these cover
bans by name, with per-file ignores for the exceptions.

**4. Ruff's own rules already cover the print-and-exit convention (probe).** `T201` and `TID251` with `sys.exit` banned,
run over `src` and `tools`, report 46 lines, all of them in `tools/strom_tools/commands/`, which are the entry points
[26]. For strom: that test could become two entries in `pyproject.toml`, reported at the line after an edit instead of
by a test run; ast-grep is not needed for it.

**5. The lint workflow is complete: project file, severities, tests, suppressions.** A project has a configuration file
with rule directories; `scan` reports as text, JSON, SARIF or GitHub annotations [8][10]. The default severity is hint,
and "If an `error` rule is triggered, `ast-grep scan` will exit with a non-zero status code" [9], so a guardrail has to
say `error`. A rule has test cases, valid and invalid code with snapshots, and since 0.51.0 the test command fails when
no test ran [11][12]. A comment `ast-grep-ignore` suppresses the next line, for all rules or the named ones [8]. No
official pre-commit hook was found; community mirrors exist [25, search results]. For strom: it fits as one more part of
`make lint`. An unused suppression is not reported as far as the docs read go, unlike the ignores of the three type
checkers.

**6. A rewrite replaces one node's text and knows nothing of names.** "ast-grep rule can only fix one target node at one
time by replacing the target node text with a new string", and "the indentation level of a meta-variable in the fix
string is preserved in the rewritten code" [13]. Only the outermost of overlapping matches is rewritten [6]. A rewrite
re-indents the lines of a string over several lines and so changes its value; the issue was closed as not to be fixed
[7, title only]. The docs describe no insertion or removal of imports and no move of a module. For strom: it fits
changing the shape of a call or a decorator across `tests/`, interactively or all at once, followed by `make fix`. A
rename by it hits every node of that text, as `bin/rename.py` does by tokens, and has neither its collision check nor
the docs.

**7. The scope-aware alternatives for refactoring are rope and language servers.** rope is still released (1.15, 2026)
and renames by references; Bowler is stale; ty has a rename in its language server behind an experimental setting, and
no command-line rename was found for any checker [25, search results, not read]. LibCST codemods are syntactic too, with
scopes through metadata providers [from memory]. For strom: none of them is needed while renames go through
`bin/rename.py`; they are the place to look when a rename has to tell two scopes apart.

**8. The alternatives for custom rules are heavier or narrower.**

| Tool | Fix | Knows | State in 2026 |
| -- | -- | -- | -- |
| ruff's configurable rules | some | resolved names | active |
| ast-grep | yes | syntax of one file | active, 0.51 |
| Semgrep CE, Opengrep | yes | aliases, constants in a file | active |
| Fixit 2 on LibCST | yes | scopes by providers | last release 2025-11 |
| import-linter | no | the import graph | active |
| tests over `ast` | no | syntax, any Python logic | strom's own |

Semgrep is "relatively slow when used as command line tools" by the account of ast-grep's author [2]; its rules licence
changed in 2024 and Opengrep forked, both engines LGPL [22, search summaries]. Fixit rules are Python classes on LibCST,
tested for 3.14 [23]. import-linter has contracts for layers, forbidden and independent packages \[25, search
snippets\]. For strom: import-linter states what `tests/test_packages.py` checks, as configuration instead of a test;
the test exists and names the reason of each rule in a docstring.

**9. Python 3.14 syntax parses, with one exception found.** ast-grep ships tree-sitter-python 0.25.0 [4], which probably
includes template strings [5]. The probe with the Python binding 0.51.3 parsed the 196 Python files of `src`, `tools`,
`tests`, `benchmarks` and `examples` without an error node, in 0.18 s, and a pattern over all of them took 0.03 s [26].
Type parameters, `type` aliases, `match`, a template string and `except A, B:` parse; a type parameter with a default
(`class C[T = int]`) gives an error node, and strom has none [26]. The node kind `type_parameter` also matched the
brackets of a subscript such as `list[int]`, so a rule by kind needs a test [26]. For strom: a file that the grammar
cannot parse would be matched in part and silently; a rule test with the newest syntax in use guards against that.

**10. Packaging: the command-line tool from nixpkgs; the Python binding does not fit the tools.** nixpkgs master has
0.51.3, with the binary `ast-grep` [16]. The binary of the PyPI package did not start in the jail, because it expects
the system's loader [26]. The Python binding is typed in its documentation, alpha by its classifier, and has wheels for
CPython 3.10 to 3.15 but none for 3.14t, where uv tried to build it and failed without Rust [14][15][26]. For strom: the
binding would be a dependency of `strom_tools`, which has none, and gives no more than `ast` knows; the command-line
tool belongs in the dev shell and in the jail's packages.

**11. Around agents: one report of use, documented pitfalls, no measurements.** Thoughtworks' Radar of November 2026
puts ast-grep in Trial: "One of our teams used these rules as part of the harness around a coding agent, checking the
agent's code against a set of custom rules and feeding the results back to the agent" [24]. ast-grep's page on AI tools
offers a skill, a line for the instructions file, the full docs as one text file and an experimental MCP server with a
tool that tests a rule against a snippet; it warns that "Discovered is not the same as preferred" and that models "may
generate incorrect ast-grep rules" [17][18]. Blog posts add that an agent may suppress or reconfigure a linter instead
of fixing the code [25, search snippets, opinion]. For strom: the feedback loop exists already, the edit hook runs
`make lint` parts on the file. New would be the rules, and a guard on the rule files and on suppression comments.

**12. Rule files break now and then on an update.** Releases came every one to three weeks in autumn 2026; 0.50.0
rejects null relation fields and 0.51.1 unknown top-level keys in a rule [12]. For strom: the version is pinned by the
flake's lock, and the rule tests show a break at the update.

## Not found, not checked

- Named Python projects with ast-grep rules in their checks, and reports of false positives or of grammar lag.
- Timings of `ast-grep scan`; the probe timed the Python binding. The command-line tool did not run here.
- The version of ast-grep in the nixpkgs revision that strom's flake locks.
- Whether ruff's banned-api rule resolves aliases: its page does not say, and the settings page was cut off.
- Whether ast-grep reports an unused suppression comment.
- flake8 and pylint plugins, GritQL for Python, Comby beyond ast-grep's own comparison.

## Options for strom

1. **No ast-grep; ruff's configurable rules for bans by name.** The print-and-exit test becomes `T201` and `TID251` with
   per-file ignores, and the ban of process-starting calls outside one module likewise. It needs no new tool and reports
   at the edit. It covers no structural convention.
2. **ast-grep as a search and rewrite tool only.** The binary joins the dev shell and the jail, with a line in the agent
   docs on when to use it: a migration of a call shape, a search by structure. No rules, nothing in the checks. The cost
   is the package and the risk of finding 11, a tool that is there and unused.
3. **A small rule set in `make lint`, on top of option 2.** Rules for the conventions that are prose today and visible
   in the syntax: a sleep in a test without a docstring, `asyncio.run` in an async test, and what a retrospective finds
   next. Each rule has test cases, severity error, and runs in the edit hook. The cost is a second rule language, a
   second kind of ignore comment and rules that may stop loading at an update.
4. **Moving the structure tests to ast-grep or import-linter.** A poor fit: the import contracts are tables that the
   tests state once, with their reasons, and they run in a second.

Fit: option 1 stands by itself and is measured. Option 3 pays only if there are enough conventions of that kind; two are
known. Option 2 is the cheapest way to learn whether the agent uses the tool before rules are written for it.

## Sources

Read by the first subagent unless said; "checked" marks a passage the session had quoted from the page again.

01. ast-grep, FAQ, <https://ast-grep.github.io/advanced/faq.html>: the sections quoted; checked.
02. ast-grep, Comparison with other tools, <https://ast-grep.github.io/advanced/tool-comparison.html>: in full (second
    subagent).
03. ast-grep, Rule reference, <https://ast-grep.github.io/reference/rule.html>: a summary.
04. ast-grep, the manifest of its language crate on main,
    <https://raw.githubusercontent.com/ast-grep/ast-grep/main/crates/language/Cargo.toml>: one line.
05. tree-sitter-python, pull request 305 and the releases, <https://github.com/tree-sitter/tree-sitter-python>: the
    listing; that 0.25.0 holds the pull request was not verified.
06. ast-grep, Python catalog, <https://ast-grep.github.io/catalog/python/>: a summary.
07. ast-grep, issue 3077, <https://github.com/ast-grep/ast-grep/issues>: the title in a listing.
08. ast-grep, Lint rule, <https://ast-grep.github.io/guide/project/lint-rule.html>.
09. ast-grep, Severity, <https://ast-grep.github.io/guide/project/severity.html>: checked.
10. ast-grep, `scan` reference, <https://ast-grep.github.io/reference/cli/scan.html>.
11. ast-grep, Test your rule, <https://ast-grep.github.io/guide/test-rule.html>.
12. ast-grep, releases and CHANGELOG to 0.51.3 (2026-11-16), <https://github.com/ast-grep/ast-grep/releases>: the first
    100,000 characters.
13. ast-grep, Rewrite code, <https://ast-grep.github.io/guide/rewrite-code.html>: checked.
14. PyPI, ast-grep-py 0.51.3, <https://pypi.org/pypi/ast-grep-py/0.51.3/json>.
15. ast-grep, Python API, <https://ast-grep.github.io/guide/api-usage/py-api.html>.
16. nixpkgs, the package of ast-grep on master,
    <https://raw.githubusercontent.com/NixOS/nixpkgs/master/pkgs/by-name/as/ast-grep/package.nix>.
17. ast-grep, Using ast-grep with AI tools, <https://ast-grep.github.io/advanced/prompting.html>.
18. ast-grep-mcp, README, <https://github.com/ast-grep/ast-grep-mcp>.
19. astral-sh/ruff, issue 283, <https://github.com/astral-sh/ruff/issues/283>: the visible part of the thread, 77
    comments not loaded (second subagent); checked.
20. Ruff, banned-api (TID251) and the settings of flake8-import-conventions,
    <https://docs.astral.sh/ruff/rules/banned-api/>: the rule page (second subagent); checked. The settings of
    flake8-tidy-imports were not read.
21. Luke Plant, pyastgrep and custom linting, <https://lukeplant.me.uk/blog/posts/pyastgrep-and-custom-linting>: in full
    (second subagent).
22. Semgrep and Opengrep, licences and editions, <https://semgrep.dev/docs/faq/comparisons/opengrep>: search summaries
    only (second subagent).
23. Fixit, changelog to 2.2.0 (2025-11-04), <https://fixit.readthedocs.io/en/latest/changelog.html> (second subagent).
24. Thoughtworks Technology Radar, ast-grep, 2026-11-04, <https://www.thoughtworks.com/radar/tools/ast-grep> (second
    subagent); checked.
25. Search results only, pages not opened (second subagent): import-linter's contract types, rope's releases, Bowler,
    ty's rename, <https://github.com/boidolr/ast-grep-pre-commit>,
    <https://github.com/joshuadavidthomas/ast-grep-rules>, posts on linters in agent hooks.
26. The session's probe, 2026-11-29: ast-grep-py 0.51.3 on CPython 3.14.8 over strom's Python files, and ruff 0.17.2
    with `--select T201,TID251` over `src` and `tools`. The script was not kept.
