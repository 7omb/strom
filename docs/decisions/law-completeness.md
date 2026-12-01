# Law completeness

A test holds every equation that the enumerator of small terms finds up to size 3 against the laws and a list of
accepted laws, because a law that is missing shows nowhere else (`tests/stages/test_law_completeness.py`).

What the enumerator is: `docs/decisions/law-enumeration.md`. What to do when one of the tests fails is in the docstring
of the test module.

Decided with it:

- An accepted law is a `Law` as every other one, in `ACCEPTED_LAWS` beside `TERM_LAWS` in `tests/term_laws.py`, because
  it holds for all types and stages as the others do (2026-11-23). It is left out of `TERM_LAWS` because it is not
  fundamental or is a law of a helper of the tests; the comments at the groups of `ACCEPTED_LAWS` say which.
- The test of the laws in a drawn context runs the accepted laws too (`tests/stages/test_combinators.py`), so that an
  accepted law that is false fails there, also one that is false in the types of its variables or in what it says of its
  calls.
- The accepted laws are laws of the enumerator's run, not a list that the run's output is compared with. So each
  explains itself in one step, and the two searches that fail for an unexplained equation do not happen. An accepted law
  explains later equations as a found one does in the command.
- What each of the three tests checks, and what `LAWS` is, say their docstrings and names
  (`tests/stages/test_law_completeness.py`, `tests/term_laws.py`). The first test also fails for an accepted law that a
  change of the symbols leaves behind.
- The enumerator's command explains with the accepted laws too (2026-11-23), so that it prints only what is new. Up to
  size 3 with two steps it prints nothing and takes 10 s.
- The first test runs in `make test`, where it is the slowest test (its times: Measured, and
  `docs/decisions/rewriting-algebra.md`, Measured, the search).
- Size 4 is read by hand when a combinator or a pure stage is added, because a law of size 4 indicates no bug that the
  smaller laws miss (Rejected, the hints).

**Measured** (2026-11-22)

The runs were on 20 cores with four types, up to size 3 with two steps, each run once.

| Run | Without the unit | With the unit |
| -- | -- | -- |
| the first test, f and g | 13.7 s | 6.8 s |
| the first test under coverage | not measured | 9.8 s |
| the command, f, g and h | 34 s, 11 printed | 31 s, 10 printed |

- Without the unit, 46 of the 135 equations of the first test needed two steps, 35 of them with a law of an identity in
  a chain as one step. The first test without the unit and the numbers of this item are of a prototype.
- The second test takes about a second per accepted law.
- With one accepted law taken out the first test names its equation, and with one of size 4 added it names the law; the
  second test fails for one that the laws explain; the third fails when the run ignores its laws (each in a copy of the
  tests).
- An accepted law with a wrong side fails the test of the laws in a drawn context and the first test, and one that says
  of its calls that they are the same where a side saves some fails the test of the laws (2026-11-23, each in a copy of
  the tests).
- A search with the laws alone finds `first(f) | swap = swap | second(f)` in three steps (4 s) and
  `second(f) | snd = snd | f` in four (107 s); for the fuelled loop of an exit it finds nothing in three (2026-11-23).
- The suite takes 20 s, and its slowest test before took 4 s.

**Measured**, the rejected hints (2026-11-22, a prototype with the unit, f and g, two steps)

| What | Up to size 3 | Up to size 4 |
| -- | -- | -- |
| equations to explain | 135 | 911 |
| the enumeration and observations, no search | 1.7 s | 14.2 s |
| the test without hints | 6.4 s | 92 s |
| the check of all hints | 0.2 s | 2.3 s |
| the command with the laws alone | not measured | 250 s, 33 printed |
| the file of hints | 135 lines, 10 KB | 911 lines, 94 KB |

The 19 stored patches of injected bugs (`docs/decisions/law-tests.md`, Measured), each once with `bin/mutant.py`,
against three selections of the law tests:

| Selection | Caught | Missed |
| -- | -- | -- |
| the laws before the enumeration | 7 | 12 |
| the 18 laws of the enumerator's first run, sizes 2 to 4 | 6 | 13 |
| `left_and_right_commute` and `untag_is_natural`, of size 4 | 6 | 13 |

- The six are the same in both selections of found laws, and the laws before them catch each of the six. The patches are
  bugs of scheduling, so they say nothing of a bug in what a combinator means.

**Rejected**

- the test up to size 4 with stored hints (the hints): a file with a line per explained equation, which names the laws
  of its derivation (`docs/research/stored-derivations.md`). The test would take about 17 s where the search takes 92 s.
  It lost because a law of size 4 indicates no bug that the smaller laws miss. Each of the three laws of size 4,
  `right(f) | right(g) = right(f | g)`, `left(f) | right(g) = right(g) | left(f)` and `route(f, f) | untag = untag | f`,
  follows from laws of size 3 and less for an input of either tag, which is a case split that the rewriting cannot make.
  A test of a smaller law already runs stages of any size, with a drawn term for each variable and a drawn context. Two
  kinds of bug are left to a law of size 4. One is in code that looks at two neighbouring combinators, and fusion and
  the interpreters have no such code for routes. The other is a bug across items, and there the laws of size 4 caught no
  stored patch that the others miss (Measured). The price was the file, a run of the command after each change of the
  laws, and 23 more accepted laws to judge.
- hints up to size 3 alone (about 2 s in place of 7 s, which does not show in the wall time of the suite, for the price
  of the file)
- the printed lines of the command compared with a list of lines (the whole run of the command in one test, and nothing
  checks that a line is true or does not follow from the laws)
- one step and a longer list (3 s, but 13 accepted laws that follow from the laws in two steps and say nothing)
- an accepted equation as a separate type in the test module, two sides and the type of their inputs, and no `Law` (it
  was checked on the enumerator's inputs at one type only, and its list read unlike the laws, though each entry is one)
- one test per type of inputs, so that the explanations run in parallel (the enumerator would need a way to explain the
  equations of one source only, and most equations have a pair as their input)
- the test on a separate target (it would be found at the push, not at the change)
- lemmas, equations that follow from the laws with a checked derivation of any number of steps, in place of the accepted
  mirror images (until a second use: they would prove two laws)
