# Law enumeration

The enumerator of small terms is a module of the tests on their terms, `tests/enumeration.py`, run as a script, because
a clone then has it and it knows the laws of the suite; its output is read by hand.

How it works is in its docstring: the candidates of a size, the variables, the observation of a term and what explains
an equation. A test holds its equations up to size 3 against the laws: `docs/decisions/law-completeness.md`.

Decided with it:

- Its place is `tests/`, the tracked code that may import `strom` and that holds the terms, because a script in `bin/`
  is a wrapper of `strom_tools`, which may not import `strom` (`docs/decisions/tool-package.md`).
- A variable is another hash leaf for each seed, and the item of a seed runs alone with the leaves of that seed, because
  an equation speaks of every stage: a term then asks 40 stages also where it gives its variable one input for every
  seed, as the gather of a stage without outputs does with the empty list (Measured, with a leaf per seed). Within the
  run of a seed a variable is one leaf, so that a law which names it twice holds.
- Two terms are equal where their outputs are the same for the item of each seed, because the bag of all outputs tells
  two terms with the same outputs for different items apart by their number alone: `gather(x) | w` and `w | gather(x)`
  for an x without outputs then differ only in how many of 40 filters keep an item.
- A loop is the fuelled loop of the laws, `loop(first(x) | spend_fuel)`, so that every term ends and the laws of `loop`
  match the enumerated terms.
- Pruning is an operation of the algebra, `num_steps` in `tests/rewriting.py`, which asks the enumerator whether a term
  between two others builds at the same types with the same outputs, so that a law used outside the types of its
  variables explains nothing. A law used outside the kind of a variable still explains an equation where the term
  between has the outputs of both ends, which made two steps count the one false equation as explained (Measured, with
  the laws added); the check of the kind is B36 in `docs/todo.md`.
- The laws as data are a module, `tests/term_laws.py`, because a script in `tests/` cannot import a test module of a
  sub-directory by its name.
- No test rewrites generated terms, because the rewrites of the probe found no more bugs than the terms they came from
  (Measured, the probe) and a sound rewrite needs the check of types and kinds that B36 in `docs/todo.md` leaves open.
- An equation that the enumerator prints becomes a law where it is an axiom that the laws lack, or the only law that
  says what a combinator does, because a list of axioms says what is missing (`docs/decisions/law-tests.md`); one that
  follows from the laws in a few steps does not. Of the 31 equations of its first run, 18 became laws (2026-11-22,
  `tests/term_laws.py`): the laws of `right` and of the other tag, because no pure stage mirrors a tag; `product` and
  `route` of identities, and `left` and `right` as a `route` with an identity; nine of the pure stages alone; and
  `gather(flatten) = identity`. A law of the pure stages has no variable. Of the equations of size 4, two became laws:
  `left(f) | right(g) = right(g) | left(f)`, which the laws had for a pure g only and which the interchange of `route`
  needs, and `route(f, f) | untag = untag | f`, because no law said what `untag` does behind a stage.
- What it still prints up to size 3 is a law that stays out of `TERM_LAWS` (Measured, with the laws added): the mirror
  images through `swap` follow from `second(f) = swap | first(f) | swap` in three or four steps, the fuelled loop
  without feedback is the law of a loop without feedback seen through the fuel, and the rest is what a loop that never
  exits absorbs. They are the accepted laws, tested as the others are (`docs/decisions/law-completeness.md`).
- What it still prints at size 4 with two steps is no law either (Measured, with the laws added): consequences in three
  or more steps, among them the injections of `route`, `to_left | route(f, g) = f | to_left`, and
  `product(f, g) | fst = second(g) | fst | f`; a predicate that `tag_by` asks twice, which a law cannot state without a
  variable for the predicate; the fuel; and the loop that never exits.
- The enumerator takes its laws as a parameter, so that its tests state the laws they need and stay as they are when a
  found equation becomes a law, and so that the test of the laws' completeness adds the accepted laws. What explains an
  equation is a function beside it, `explains`, which that test uses for one equation.
- What the probe found is tested by hand-written laws (`docs/decisions/law-tests.md`): two laws of `gather` and
  dinaturality of `loop`. The equations whose sides make the same calls are the candidates for rewrites
  (`docs/decisions/law-rewrites.md`).

**Measured** (2026-11-22)

`tests/enumeration.py` with the variables f, g and h and four types, each term on the items of 40 seeds; an observation
takes about 2 ms.

| Size, steps | Terms | Equal to a smaller | By the laws | By found ones | Printed | Time |
| -- | -- | -- | -- | -- | -- | -- |
| 3, one step | 1136 | 156 | 52 | 51 | 53 | 6 s |
| 3, two steps | 1136 | 156 | 55 | 85 | 16 | 55 s |
| 4, one step | 8491 | 1368 | 569 | 740 | 59 | 69 s |

- The 31 equations that it prints up to size 3 with two steps are true: mirror images of laws, lifted identities, facts
  of the plumbing, and what a loop that never exits absorbs.
- Of the 59 equations of size 4 one is false, `gather(loop(first(to_left) | spend_fuel)) | h` as that loop alone: the
  gather of a stage without outputs gives the empty list for every input, and the one leaf h gives nothing for it.
- The probe at size 4 (28 s) printed 54 equations of terms without a loop. The enumerator printed each of them that its
  terms state or counted it as explained, and it printed `right(f) | right(g) = right(f | g)` and its like, which the
  probe did not have as its own line.

**Measured**, with the laws added (2026-11-22)

The same runs with the 18 laws that the first run found, and those of size 4 with the two laws of size 4 as well.

| Size, steps | Laws added | Terms | Equal to a smaller | By the laws | By found ones | Printed | Time |
| -- | -- | -- | -- | -- | -- | -- | -- |
| 3, two steps | 18 | 1136 | 156 | 134 | 12 | 10 | 33 s |
| 3, one step | 18 | 1136 | 156 | 86 | 24 | 46 | 5 s |
| 4, one step | 18 | 8491 | 1368 | 804 | 507 | 57 | 68 s |
| 4, two steps | 18 | 8491 | 1368 | 1061 | 273 | 34 | 493 s |
| 4, one step | 20 | 8491 | 1368 | 807 | 505 | 56 | 73 s |
| 4, two steps | 20 | 8491 | 1368 | 1073 | 264 | 31 | 505 s |

- Up to size 3 with two steps it prints 11 equations, one of them of size 2: `first(f) | swap = swap | second(f)` and
  its mirror image, `second(f) | snd = snd | f`, `loop(first(f | to_right) | spend_fuel) = fst | f` with f and without,
  five of a loop that never exits and one of a loop that lets the items of one tag out. The lifted identities,
  `first(identity) = identity` and its like, are explained in two steps.
- The 31 equations of size 4 that two steps leave with the 20 laws: 17 that follow from the laws in three or more steps,
  three of a predicate that `tag_by` asks twice, two of the fuel and nine of a loop that never exits.
- The false equation of size 4 is printed with one step and counted as explained with two. The path, with the laws and
  the equations found up to size 3: `gather(g) = g | singleton`, the law for a g with exactly one output, turns the
  gather of the loop that never exits into that loop and `singleton`, and the found equation of what such a loop absorbs
  takes `singleton | h` away. The term between them has the outputs of both ends, none, because h gives nothing for the
  empty list: so the check of the outputs lets a law pass that is used outside the kind of its variable.
- Injected with `bin/mutant.py`: a gather on the reference semantics that gives nothing for a body without outputs is
  caught by `gather(flatten) = identity` and was missed by the laws before it; the comparisons of runs with the
  reference semantics caught it then. A route that tags its right outputs as left is caught by
  `f | to_right = to_right | right(f)`, and was caught by a law of `loop` before; the law of `left` and `right` that
  commute catches it too. An `untag` that drops the items of the right tag is caught by the law that it is natural.

**Measured**, with the unit of a chain (2026-11-22)

The same runs with the 20 laws and `identity` as the unit of a chain in the algebra
(`docs/decisions/rewriting-algebra.md`).

| Size, steps | Terms | Equal to a smaller | By the laws | By found ones | Printed | Time |
| -- | -- | -- | -- | -- | -- | -- |
| 3, one step | 1136 | 156 | 127 | 12 | 17 | 6 s |
| 3, two steps | 1136 | 156 | 137 | 10 | 9 | 30 s |
| 4, one step | 8491 | 1368 | 1016 | 301 | 51 | 73 s |
| 4, two steps | 8491 | 1368 | 1130 | 218 | 20 | 458 s |

- Up to size 3 with two steps it prints ten equations: those before but `second(f) | swap = swap | first(f)`, which two
  steps explain now. They are the accepted laws, `ACCEPTED_LAWS` in `tests/term_laws.py`
  (`docs/decisions/law-completeness.md`), which the command explains with since then: it prints none of them, and the
  runs of this note are those without them.
- The 20 equations of size 4 with two steps are not judged anew. The false equation is still printed with one step and
  counted as explained with two.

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
- With one leaf, that gather in front of u, w and x gives nothing too, as in front of h; f gives three outputs for the
  empty list and g two. It is the one term up to size 3 with outputs that are all the same.
- With the filter w and one leaf the run printed three false equations at size 4, each true only because w drops the
  empty list or h gives nothing for it: `w | gather(w) | h = gather(w) | h`, `gather(w | flatten) | h = w | h` and
  `gather(w | flatten) | w = w`. There `gather` gives the empty list for the inputs that w drops, and the variable
  behind it gets other inputs too. The leaves per seed print none of them, and neither
  `loop(first(f | tag_by_digest) | spend_fuel) | w` as that loop with w behind f, which is false too: a filter in the
  body also drops what an item that is fed back would give.
- The run with w and one leaf left out the four terms that give a variable one input only (Rejected), and printed the
  three false equations of w.
- The test of the laws' completeness took 13 s with them where it took 7 s, and takes 5 s since the search asks for
  fewer observations (`docs/decisions/rewriting-algebra.md`, Measured, the search).

**Measured** (2026-11-18 to 2026-11-19), the probe

The probe `.checks/probes/c1_law_enumerator.py`, which is not tracked, builds typed terms up to size 7 from three
variables, which are stages from int to int, the constants and the combinators of one family. It tests each term on 60
cases on the reference semantics and prints the terms with equal output bags.

- It found the tested laws that its terms can state, and the conditional ones once its variables had classes: a stage
  with at most one output can be copied, one with exactly one dropped, and one with exactly one moves into a gather.
- It printed false equations until the drawn leaves always gave two outputs, because the outputs of a long chain of
  mixed leaves die out.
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

- `first(f) | first(g) = first(f | g)` keeps all five. `product(f, identity()) = first(f)` keeps all but the inputs
  taken, `left(f) | left(g) = left(f | g)` the calls and the failures only, and interchange of `product` none.
- With a filter w as a variable, 34 equations have a side that makes no more calls in every test: the filter is cheaper
  in front, `first(w) | product(f, g)` against `product(w | f, g)`.
- As a test generator, 3635 rewrites of larger terms with the found equations, run on the thread pools, proved no
  equation false, and the rewritten terms caught two injected bugs about as often as the terms they came from.
- With drawn kinds, concurrencies and buffers, every run gave the bag and the calls of the reference semantics. Its
  order held in all 695 terms of chains, `first` and `second` with every concurrency 1; each other combinator breaks it
  at a concurrency of 1 too.
- What a pipeline takes while its reader waits is what its queues and tasks hold (`docs/decisions/buffer-size.md`,
  Measured).

**Rejected**

- the enumerator stays a probe (the next search for the laws of a new combinator starts from an untracked file that
  knows none of the suite's laws)
- the enumerator in `strom_tools` or as a script in `bin/` (the development tools may not import `strom`)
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
