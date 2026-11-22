# Law completeness

A test holds every equation that the enumerator of small terms finds up to size 3 against the laws and a list of
accepted laws, because a law that is missing shows nowhere else (`tests/stages/test_law_completeness.py`).

What the enumerator is: `docs/decisions/law-enumeration.md`. What to do when a test of it fails is in the docstring of
the test module.

Decided with it:

- An accepted law is a `Law` as every other one, in `ACCEPTED_LAWS` beside `TERM_LAWS` in `tests/term_laws.py`, because
  it holds for all types and stages as they do (2026-11-23). It is left out of `TERM_LAWS` because it is not fundamental
  or is a law of a helper of the tests. The groups say which: the mirror images through `swap`, which follow from the
  laws in three and in four steps; the laws of the fuel of a drawn loop; and what a stage without outputs absorbs, which
  that fuel makes.
- The test of the laws in a drawn context runs the accepted laws too (`tests/stages/test_combinators.py`), so that one
  that is false fails there, also in the types of its variables and in what it says of its calls.
- The accepted laws are laws of the run, not a list that its output is compared with, so that each explains itself in
  one step and the two searches that fail for an unexplained equation do not happen. An accepted law explains later
  equations as a found one does in the command.
- Each accepted law is an equation that the enumeration states with ints for its type parameters, a term and the first
  term of its class, so that one that a change of the symbols leaves behind fails.
- A second test checks each accepted law apart: no two rewrites with the laws alone lead from one side to the other. So
  one that a new law explains fails.
- `LAWS` in `tests/term_laws.py` is both lists, the one definition of every law for the law tests, the first test and
  the enumerator's command.
- The enumerator's command explains with the accepted laws too (2026-11-23), so that it prints only what is new: up to
  size 3 with two steps nothing, in 10 s where it took 31 s and printed the ten.
- A third test checks the first one: with `swap | swap = identity` taken out of the laws, that equation is unexplained.
- The run has the variables f and g, so that a `product` or a `route` of two different stages is among its terms, and
  two steps, because with one step 13 equations up to size 3 need an entry though the laws explain them.
- The algebra works up to the unit of a chain, `identity`, so that the test takes 7 s where it took 14 s
  (`docs/decisions/rewriting-algebra.md`). The test runs in `make test`, where it is the slowest test. With a leaf per
  seed for each variable it took 13 s (2026-11-25, `docs/decisions/law-enumeration.md`), and with a search that asks for
  an observation only on a path to the goal it takes 5 s (2026-11-28, `docs/decisions/rewriting-algebra.md`).
- Size 4 is read by hand when a combinator or a pure stage is added, because a law of size 4 indicates no bug that the
  smaller laws miss (Rejected, the hints).

**Measured** (2026-11-22, 20 cores, four types, up to size 3 with two steps; each run once)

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

- the test up to size 4 with stored hints (the hints): a file with a line per explained equation, the equation as the
  command prints it and the names of its laws behind it, which the test checks by the search with those laws alone, an
  unused hint being an error, and which an option of the command writes (`docs/research/stored-derivations.md`). The
  test would take about 17 s where the search takes 92 s. It lost because a law of size 4 indicates no bug that the
  smaller laws miss. Each of the three laws of size 4, `right(f) | right(g) = right(f | g)`,
  `left(f) | right(g) = right(g) | left(f)` and `route(f, f) | untag = untag | f`, follows from laws of size 3 and less
  for an input of either tag, a case split that the rewriting cannot make; and a test of a smaller law already runs
  stages of any size, with a drawn term for each variable and a drawn context. What is left to a law of size 4 is code
  that looks at two neighbouring combinators, of which fusion and the interpreters have none for routes, and bugs across
  items, where the laws of size 4 caught no stored patch that the others miss (Measured). The price was a file of 911
  lines, a run of the command of about 92 s after each change of the laws, the slowest test by a factor of four, and 23
  more accepted laws to judge.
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
