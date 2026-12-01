# Law enumeration

The enumerator of small terms is a module of the tests on their terms, `tests/enumeration.py`, run as a script, because
a clone then has it and it knows the laws of the suite; its output is read by hand.

How it works is in its docstring: the candidates of a size, the variables, the fuelled loop, the observation of a term
and what explains an equation. A test holds its equations up to size 3 against the laws:
`docs/decisions/law-completeness.md`.

Decided with it:

- A variable is a different hash leaf for each seed, because an equation speaks of every stage (the docstring of
  `tests/enumeration.py`; Measured, with a leaf per seed). Within the run of a seed a variable is one leaf, so that a
  law which names it twice holds.
- Two terms are equal where their outputs are the same for the item of each seed. The bag of all outputs is weaker,
  because it tells two terms that give the same outputs for different items apart only by how many outputs there are:
  `gather(x) | w` and `w | gather(x)`, for an x without outputs, then differ only in how many of 40 filters keep an
  item.
- Pruning is an operation of the algebra, `num_steps` in `tests/rewriting.py`. It asks the enumerator whether a term
  between two others builds at the same types with the same outputs, so that a law used outside the types of its
  variables explains nothing. A law used outside the kind of a variable still explains an equation where the term
  between has the outputs of both ends: that way two steps counted the one false equation as explained (Measured). The
  check of the kind is B36 in `docs/todo.md`.
- The laws as data are a module, `tests/term_laws.py`, because a script in `tests/` cannot import a test module of a
  sub-directory by its name.
- No test rewrites generated terms, because the probe's rewrites found no more bugs than the terms they came from
  (Measured, the probe), and a sound rewrite needs the check of types and kinds that B36 in `docs/todo.md` leaves open.
- A printed equation becomes a law where it is an axiom that the laws lack, or the only law that says what a combinator
  does, because a list of axioms says what is missing (`docs/decisions/law-tests.md`). An equation that follows from the
  laws in a few steps becomes none.
- Of the 31 equations that the first run printed up to size 3 with two steps, 18 became laws (2026-11-22): the comments
  at the groups of `tests/term_laws.py` name those of `right`, of the pure stages and of `gather`, and the others are
  `product` and `route` of identities and `left` and `right` as a `route` with an identity.
- Of the equations of size 4, two became laws: `left(f) | right(g) = right(g) | left(f)`, which the laws had for a pure
  g only and which the interchange of `route` needs, and `route(f, f) | untag = untag | f`, because no law said what
  `untag` does behind a stage.
- What it still prints up to size 3 stays out of `TERM_LAWS` (Measured). These equations are the accepted laws, tested
  as the others are (`docs/decisions/law-completeness.md`; why each is left out: the comments at the groups of
  `ACCEPTED_LAWS` in `tests/term_laws.py`).
- What it still prints at size 4 with two steps becomes no law either: each equation follows from the laws in three or
  more steps, needs a variable for a predicate, or is a fact of the fuel or of a loop that never exits (Measured).
- The enumerator takes its laws as a parameter, so that its tests state the laws they need and stay as they are when a
  found equation becomes a law, and so that the test of the laws' completeness adds the accepted laws.

**Measured** (2026-11-22)

`tests/enumeration.py` with the variables f, g and h, four types and one leaf per variable, each term on the items of 40
seeds; an observation takes about 2 ms. The laws include the 20 that the first runs found, and `identity` is the unit of
a chain in the algebra (`docs/decisions/rewriting-algebra.md`). The runs explain without the accepted laws.

| Size, steps | Terms | Equal to a smaller | By the laws | By found ones | Printed | Time |
| -- | -- | -- | -- | -- | -- | -- |
| 3, one step | 1136 | 156 | 127 | 12 | 17 | 6 s |
| 3, two steps | 1136 | 156 | 137 | 10 | 9 | 30 s |
| 4, one step | 8491 | 1368 | 1016 | 301 | 51 | 73 s |
| 4, two steps | 8491 | 1368 | 1130 | 218 | 20 | 458 s |

- Up to size 3 with two steps it prints ten equations. They are the accepted laws, `ACCEPTED_LAWS` in
  `tests/term_laws.py` (`docs/decisions/law-completeness.md`). The command explains with them since then and prints none
  of them.
- The 20 equations of size 4 with two steps are not judged. Before `identity` was the unit of a chain, two steps left
  31, which were judged. Of them, 17 follow from the laws in three or more steps. Three are of a predicate that `tag_by`
  asks twice, which a law cannot state without a variable for the predicate. Two are of the fuel and nine of a loop that
  never exits.
- One equation of size 4 is false, `gather(loop(first(to_left) | spend_fuel)) | h` as that loop alone: the gather of a
  stage without outputs gives the empty list for every input, and the one leaf h gives nothing for it. It is printed
  with one step and counted as explained with two, which use the laws and the equations found up to size 3 (how: the
  bullet on pruning).
- Injected with `bin/mutant.py`: a gather on the reference semantics that gives nothing for a body without outputs is
  caught by `gather(flatten) = identity` and was missed by the laws before it; the comparisons of runs with the
  reference semantics caught it then.

**Measured**, with a leaf per seed (2026-11-23 to 2026-11-25)

The command up to size 4 with one step, which explains with the laws and the accepted laws: with one leaf per variable
in one run of the 40 items, and with a leaf per seed, the item of each seed in a separate run and the outputs compared
for each item.

| Variables, leaves | Terms | Equal to a smaller | Printed | Time |
| -- | -- | -- | -- | -- |
| f, g, h, one | 8491 | 1368 | 51 | 68 s |
| f, g, h, per seed | 8491 | 1367 | 50 | 110 s |
| f, g, h, w, one, four terms left out | 14916 | 2264 | 116 | 130 s |
| f, g, h, w, per seed | 14920 | 2228 | 113 | 207 s |

- The lines of the two runs with f, g and h differ in the false equation alone, which the leaves per seed no longer
  print: `gather(loop(first(to_left) | spend_fuel)) | h` is a term apart from that loop.
- With the filter w and one leaf the run left out the four terms that give a variable one input only (Rejected) and
  still printed three false equations at size 4, each true only because w drops the empty list or h gives nothing for
  it: `w | gather(w) | h = gather(w) | h`, `gather(w | flatten) | h = w | h` and `gather(w | flatten) | w = w`. There
  `gather` gives the empty list for the inputs that w drops, and the variable behind it gets other inputs too. The
  leaves per seed print none of the three. They do not print `loop(first(f | tag_by_digest) | spend_fuel) | w` as that
  loop with w behind f either, which is false too: a filter in the body also drops what an item that is fed back would
  give.
- The test of the laws' completeness took 13 s with them where it took 7 s (its time now:
  `docs/decisions/rewriting-algebra.md`, Measured, the search).

**Measured** (2026-11-18 to 2026-11-19), the probe

The probe `.checks/probes/c1_law_enumerator.py`, which is not tracked, builds typed terms up to size 7 from three
variables, which are stages from int to int, the constants and the combinators of one family. It tests each term on 60
cases on the reference semantics and prints the terms with equal output bags.

- `product` and `route` have no law in common that these terms can state: distributivity needs a pair of a sum.
- Of 764 equations of `product`, `route` and `gather`, run on the inline backend alone and inside larger terms, what the
  sides have in common in a run:

| Observation | Same alone and in every larger term | Same alone only |
| -- | -- | -- |
| the calls of each variable | 426 | 0 |
| whether a run fails with a variable that raises | 715 | 29 |
| the order of the outputs | 133 | 94 |
| the most calls of a variable at one time | 108 | 78 |
| the inputs taken while the reader waits | 21 | 13 |

- With a filter w as a variable, 34 equations have a side that makes no more calls in every test: the filter is cheaper
  in front, `first(w) | product(f, g)` against `product(w | f, g)`.
- As a test generator, 3635 rewrites of larger terms with the found equations, run on the thread pools, proved no
  equation false, and the rewritten terms caught two injected bugs about as often as the terms they came from.

**Rejected**

- the enumerator stays a probe (the next search for the laws of a new combinator starts from an untracked file that
  knows none of the suite's laws)
- the enumerator in `strom_tools` or as a script in `bin/` (the development tools may not import `strom`,
  `docs/decisions/tool-package.md`)
- the enumerator as a module that knows no strom, with the terms behind callbacks (its two general parts are the classes
  by observation, a dictionary, and the search of steps, which is an operation of the algebra; the rest is strom's
  symbols and types)
- one hash leaf per variable for all seeds, in one run of the 40 items (until 2026-11-25): a hash leaf on many inputs
  gives as many behaviours, but a term that makes the input of its variable gives it one, and the run printed a false
  equation of size 4 with f, g and h and three more with a filter (Measured, with a leaf per seed)
- a term that gives a variable one input only is left out, by the calls of its observation (it took the false equation
  of f, g and h away and left the three of a filter, where the variable gets the empty list among other inputs; and it
  mends the observation after the fact)
- pruning before the observation, by skipping a term that a rule matches, as the probe does (it saves observations of 2
  ms each and hides an equation that a rule used outside its types would explain)
- a stage with one output for every input is no part of larger terms (it takes the true equations of the plumbing behind
  such a stage away, and names the stage where the variable behind it is what lacks inputs)
- variables that give at least one output for every input (a filter cannot, and what a stage without outputs absorbs
  needs the variable that gives none)
- a count of steps as fuel for loops that do not end (a loop of plumbing alone makes no call that could count, and the
  reference semantics does not yield to a timeout)
- the loop of the generators, which applies its body once or twice (a prototype printed eight equations of a body that
  gives the same when applied twice)
- the laws imported from the test module by a path added to `sys.path` (a tool that imports a test module runs its
  decorators and depends on where pytest finds it)
