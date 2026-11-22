# Stored derivations for the test of the laws' completeness

2026-11-22. The question: can the test that the laws explain every equation of small terms
(`docs/decisions/law-completeness.md`) check a stored derivation per equation in place of a search, what should a stored
derivation hold, and how do established tools keep such evidence from going stale. It is for the decision whether the
plan gets stored derivations. Searched: the documentation and sources of egg, QuickSpec, F\*, Lean and mathlib, Why3,
Jest and insta, by one subagent `researcher`; the passages of four sources that the answer rests on were read again by a
second agent. The measurements are probes of this session on strom's enumerator.

## Answer

Stored evidence does replace the search: every tool read that stores it checks it first and searches again where it
fails, and for strom a check takes 0.2 to 0.5 s where the search takes 4 to 13 s. For strom the names of the laws of a
derivation are enough, without the terms between: they check as fast as the full path, need no stored terms, and survive
a change of the algebra. At size 3 the gain is probably not worth a generated file, because the test takes 6 s with the
unit of a chain; at size 4 it is what brings a run of minutes down to about the 14 s of the enumeration itself. Left
open by the sources: no measurement of hints against full certificates, and no report of the churn of generated hint
files in a repository.

## What strom has today

- The enumerator (`tests/enumeration.py`) explains an equation by a search of at most two rewrites with the laws, each
  run anew, and keeps nothing between runs. Its command prints what the laws do not explain.
- The planned test gives the enumerator the laws and the accepted equations and asserts that all is explained. Up to
  size 3 with f and g it has 135 equations to explain.
- Measured (2026-11-22, 20 cores, each run once; "the unit" is the prototype of the plan, `identity` as the neutral
  element of a chain):

| What, up to size 3 with f and g | Today | With the unit |
| -- | -- | -- |
| the enumeration and observations, no search | 1.7 s | 1.7 s |
| the search of all 135 equations | 12.8 s | 4.1 s |
| equations that need two steps | 46 | 13 |
| the check of stored full paths | 0.22 s | 0.21 s |
| the check of stored names of laws | 0.38 s | 0.18 s |

- A full path is the law of each step and the term after it; its check is one law at one term per step. The names of the
  laws alone are checked by the same search with one or two laws in place of 80.
- As text, the names are 135 lines of 10 KB, such as `int: to_left | untag | duplicate = duplicate` with its laws; the
  full paths are 22 KB as the reprs of their terms, and need a way to read a term back.
- A law that is taken out makes the hints stale that name it: 3 of 135 for `swap_undoes_swap`, 32 for
  `identity_in_front`, 2 for `first_then_fst`. The other hints still check.
- Hints written with today's algebra and checked with the unit: 133 of 135 check. The two that do not are explained
  today by an accepted equation that two steps explain with the unit.
- The enumeration and observations up to size 4 take 14.2 s with f and g (911 equations) and 32.9 s with f, g and h
  (1539 equations); the search with two steps takes 8 minutes with f, g and h.

## Findings

### A stored proof of a rewrite is the rule and its direction per step, with the term after it

- egg's `FlatTerm` has four fields: `node`, `children`, `forward_rule` ("A rule rewriting the last FlatTerm to this
  FlatTerm") and `backward_rule` ("A rule rewriting this FlatTerm back to the last FlatTerm"). No field holds a
  substitution or a position: the place of a step is where the rule stands in the nested term [2, Fields].
- The proof behind it is a spanning tree per class whose edges are justified by an input equality or by congruence \[1
  §II, read by the researcher from the extracted text\]. The paper's subject is the size of a proof: a smallest one is
  NP-complete to find, and a greedy algorithm gave smaller ones than Z3 [1, abstract].
- For strom: the full path of the measurements has this form, and its checker finds position and binding by matching.
  egg does not keep the proof between runs.

### A tool for theory exploration keeps no reason for an equation it prunes

- QuickSpec's pruner with Twee adds an equation as an axiom whose only label is its text, computes the normal forms of
  both sides and answers whether they meet; it imports Twee's proofs and extracts none \[3, `add`\]. Nothing is stored
  across runs.
- For strom: the enumerator does what QuickSpec does, a decision per run without a kept reason. Stored derivations would
  go beyond the tool it is modelled on.

### Evidence that is a set of facts is checked first, and the search runs again where it fails

- F\* writes with `--record_hints` "an unsat-core for every proof obligation that was successfully verified", and with
  `--use_hints` it "first tries to use the hints (if any)"; where a hint fails, "the verification condition is fed again
  to Z3, without any hints" [4, "The mechanism works as follows"].
- A core is no proof: the solver may fail to replay it, "since such a proof may depend on heuristics triggered by facts
  that are not strictly part of the unsat core" [4, introduction]. `--hint_info` tells whether the hints were successful
  [4]. The page does not say what is reported without that flag.
- Regeneration is a run of its own: "If the hints file is too stale, then it is time to regenerate it", usually with
  `make OTHERFLAGS=--record_hints` [4]. The page is of 2017 (a mirror of the wiki) and was not compared with the current
  documentation.
- For strom: this is the design in question, check, then search, then regenerate by a command. Unlike a core, the names
  of strom's laws are checked by the same search with fewer laws, so a hint that checks is a derivation, and one that
  fails loses time only.

### A recorded list of names breaks where a name changes

- mathlib's style: a terminal `simp` "should not be squeezed (replaced by the output of `simp?`)", unless "performance
  is particularly poor or the proof breaks otherwise", because "a squeezed `simp` call refers to many lemmas by name,
  meaning that it will break when one such lemma gets renamed", and because the longer call can drown the useful
  information [6, "Squeezing simp calls"].
- Lean's reference advises a `simp` with `only` where it does not close the goal, because additions to the default set
  may make it "select a different sequence of rewrites" [5, read by the researcher].
- For strom: a renamed law makes its hints miss, which costs a search and no failure, and a rename tool can carry the
  names. The advice of mathlib carries over as: store evidence where the search is expensive, not everywhere.

### Stale evidence is a state that the tool shows

- Why3 keeps the proof attempts of an edited goal marked as obsolete, replays them on request and reports a difference;
  removing failed attempts is a separate act [7 §2.2.3 to 2.3, read by the researcher].
- For strom: the number of equations that fell back to the search is such a state. A test can print it or bound it.

### A generated expectation is committed, reviewed, and never written by the checking run

- Jest: "snapshots in Jest are not automatically written when Jest is run in a CI system without explicitly passing
  `--updateSnapshot`"; "all snapshot files should be committed alongside the modules they are covering and their tests";
  "Commit snapshots and review them as part of your regular code review process" [8, FAQ and "Treat snapshots as code"].
  It warns to judge "whether or not an outdated snapshot is the correct behavior before updating" [8].
- insta writes a change as a new file beside the old one, which a review command accepts, and writes nothing under CI
  [9, read by the researcher].
- For strom: the test reads the file and a command writes it. A hint is no expectation, though: it is checked, so a
  wrong hint cannot make the test pass, and regenerating without looking does no harm.

## Comparison

| Tool | What is stored | When it no longer checks | Regenerated |
| -- | -- | -- | -- |
| egg explanation | rule, direction, terms | not kept between runs | every run |
| QuickSpec with Twee | nothing | not applicable | every run |
| F\* hints | unsat core per obligation | the full query again | `--record_hints` |
| Lean `simp?` | list of lemma names | the proof breaks | by hand, `simp?` |
| Why3 session | proof attempts per goal | marked obsolete, replay | replay |
| Jest, insta | expected output | the test fails | update command |

## Options for strom

- **No stored derivations, the unit alone** (the plan as it is). The test takes about 6 s up to size 3; size 4 stays a
  run by hand. Nothing is generated and nothing goes stale.
- **Hints up to size 3.** The test takes about 2 s in place of 6 s. The suite runs in parallel and takes 20 s, so the
  gain does not show in its wall time, and the price is a generated file with its command.
- **Hints up to size 4.** The test would take about the 14 s of the enumeration with f and g, plus the check, where the
  search takes minutes: it is the one way found to hold the equations of size 4 in a test. Writing the hints costs that
  search once per change of the laws or symbols. Not measured: the check at size 4, and the search with f and g.
- **Full paths in place of hints.** The check is as fast, but the file is twice as large, needs a format for terms, and
  breaks with a change of the algebra that leaves the hints valid.
- **When a hint is stale**: the search runs for that equation, and the test stays right. Three ways to keep the file
  from decaying unseen: the test prints how many equations fell back; it fails above a number of them; or the file is a
  fixer's output, written by `make fix` and compared by `make lint`. The sources have the first (F\*, Why3) and the last
  (Jest).

## Not found, not checked

- The proof output of Twee and Waldmeister, Dafny, the fact lists of Sledgehammer, `exact?` and `aesop?`, Hipster and
  TheSy: no source read.
- The QuickSpec paper: its PDF did not decode; the finding rests on the source of the pruner.
- Reports of churn, merge conflicts or a slow CI from stale hint files: looked for, not found.
- A measurement of hints against full certificates in any tool: none found.
- The check for obsolete snapshots in Jest and insta: not on the pages read.

## Sources

1. Flatt, Coward, Willsey, Tatlock, Panchekha, "Small Proofs from Congruence Closure", FMCAD 2022,
   https://arxiv.org/pdf/2209.03398 (the researcher: abstract, introduction and §II from the extracted text)
2. egg 0.11.0, `FlatTerm`, https://docs.rs/egg/latest/egg/struct.FlatTerm.html (the researcher by a question; the fields
   and their texts read again in full)
3. QuickSpec 2, `QuickSpec.Pruning.UntypedTwee`,
   https://hackage.haskell.org/package/quickspec-2/docs/src/QuickSpec-Pruning-UntypedTwee.html (the researcher: the
   source of `add`)
4. F\* wiki, "Robust, replayable proofs using unsat cores", a mirror last modified 2017-08-13,
   https://github-wiki-see.page/m/FStarLang/FStar/wiki/Robust,-replayable-proofs-using-unsat-cores,-(aka,-hints,-or-how-to-replay-verification-in-milliseconds-instead-of-minutes)
   (the researcher by a question; the quoted passages read again in full)
5. The Lean Language Reference 4.36.0, "Terminal vs. Non-Terminal Positions",
   https://lean-lang.org/doc/reference/4.36.0/The-Simplifier/Terminal-vs-Non-Terminal-Positions/ (the researcher by a
   question)
6. mathlib, style guide, "Squeezing simp calls", https://mathlib.org/contribute/style.html (the researcher by a
   question; the section read again in full)
7. Why3, "Starting", https://www.why3.org/doc/starting.html (the researcher: §2.2.3 to 2.3 by a question)
8. Jest 30.5, "Snapshot Testing", https://jestjs.io/docs/snapshot-testing (the researcher by a question; the quoted
   passages read again in full)
9. insta, "Quickstart", https://insta.rs/docs/quickstart/ (the researcher by a question)
