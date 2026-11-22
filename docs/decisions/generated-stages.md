# Generated stages

A generated stage gives at most `terms.MAX_OUTPUTS` outputs per input, because the laws compose a generated stage with
itself, and its outputs multiplied (2026-11-12; how: its docstring in `tests/terms.py` and `terms.output_bound`).

Decided with it:

- A leaf is drawn part by part, its salt, its fan-out, the kind of its step, its concurrency and its buffer, and it
  gives hashes of its input (`HashLeaf` in `tests/hash_leaves.py`), because leaves chosen from a list of functions reach
  few combinations of kind and fan-out.
- The hash of a leaf's input decides how many items the leaf gives, or that it fails, and each item is made of a hash of
  that hash (`HashLeaf._hashes`, 2026-11-22), because an item that is the hash itself shows what its bits decided: a
  leaf that kept the inputs with an odd hash gave odd items only, so a route behind it took one branch.
- A generator draws what a node needs when the node is chosen, the salt of a `where` too (2026-11-22), because a draw
  that the chosen node does not use is one more choice to shrink.
- The 1:1 pipelines on ints hold `gather` and `loop` like the other ones (`maps`, 2026-11-22), because both are 1:1 for
  a 1:1 part: a gather gives one list, and the generated loop feeds an item back at most once.
- An item is an int, a pair, a tagged item or a list (`tests/items.py`), and a leaf takes an item by its digest, so that
  one function serves every type. The digest differs for a pair swapped, for the other tag, and for other items or
  another length of a list, so that a join that swaps a pair and a route that tags an output wrongly change the outputs
  (2026-11-19). A list is a bag in the digest and in the comparison of outputs, because a gather fills its list in no
  particular order.
- Pipelines of pairs, sums and lists are generated beside those on ints (`tests/typed_stages.py`): a stage is drawn for
  a source and a target type, because on ints a tagged item and a list pass no further stage. The pipelines on ints stay
  a separate generator, because between ints the typed one draws few combinators but `loop`, and it has no ordered
  pipelines, no 1:1 ones and no budget of leaves. The two share the leaf, the items and the constructors of terms
  (`tests/strategies.py`).
- While the depth of a typed stage lasts, three stages of four are a combinator, because of stages drawn evenly between
  two types 85 of 100 had no combinator.
- A generator makes a term, and the stage of the term is built at the end: `docs/decisions/pipeline-terms.md`.
- A stage is built at the types of its items, and a leaf checks its input against its source type:
  `docs/decisions/typed-generated-stages.md`.

**Measured**

- The bound (2026-11-12): all law tests, run 30 times, had a slowest test of 48 s without it and of 2.9 s with it.
- The leaves (2026-11-17): 300 examples found each of the two rare bugs of the join in 1 of 5 seeds with leaves from a
  list and in 10 and 11 of 20 seeds with leaves drawn part by part. The suite caught the same injected bugs with either
  (the bugs: `docs/decisions/schedule-exploration.md`).
- What `stages(failing=True)` draws (2026-11-18, 3000 examples): each of `product`, `route`, `gather` and `loop` is in
  about a fifth of the examples, 2 % fail, and the bound rejects 7 of 5666 combinations.
- Injected bugs (2026-11-19): the properties of a run caught four of five on ints and at more types alike; the fifth is
  in the stage that both interpreters run, so only a law sees it. Of five others, the laws on ints missed one that the
  laws at more types caught, and those missed two that the laws on ints caught.
- What `typed_stages(INT, INT)` draws (2026-11-20, 1000 examples), beside `stages()`:

| Example | Typed, from int to int | `stages()` |
| -- | -- | -- |
| a `product` | 1 % | 22 % |
| a `route` | 1 % | 22 % |
| a `gather` | 9 % | 19 % |
| a `loop` | 59 % | 21 % |

- The tags behind a leaf (2026-11-22, 400 inputs, salt 7, `.checks/probes/b37_keep_tags.py`, not tracked), at the type
  int and at a sum alike, with items that are the hash and with items made of a hash of it:

| Fan-out | Left and Right, the hash | Left and Right, a hash of it |
| -- | -- | -- |
| one | 220 and 180 | 194 and 206 |
| some | 311 and 301 | 311 and 301 |
| keep | 220 and 0 | 105 and 115 |
| fail | 220 and 148 | 178 and 190 |

- The salt of a `where` (2026-11-22, `.checks/probes/b37_where_salt.py`, not tracked): `hypothesis.find` on typed terms
  of depth 3, ten seeds per term to find, with the salt drawn at every node and drawn for a `where` alone. The calls of
  the predicate, generation and shrinking together, summed over the seeds; a second run of the first column gave 593,
  1698, 981 and 1788:

| Term to find | Salt at every node | Salt of a `where` |
| -- | -- | -- |
| a route | 660 | 458 |
| a product in a gather | 1839 | 1036 |
| a `where` in a loop | 856 | 1106 |
| two leaves of some outputs | 1965 | 1572 |

- The terms found had the same median length either way, and of 1000 typed examples from int to int the same shares held
  a `gather`, a `loop` and a `where`, within two points.
- What `maps()` draws (2026-11-22, 1000 examples with distinct inputs, `.checks/probes/b37_maps.py`, not tracked): no
  example gave another number of outputs than inputs, without and with `gather` and `loop`.

| Example | Without them | With them |
| -- | -- | -- |
| a `product` | 33 % | 21 % |
| a `route` | 30 % | 24 % |
| a `gather` | 0 % | 18 % |
| a `loop` | 0 % | 19 % |

**Rejected**

- a leaf that keeps some inputs and gives another hash for them, with the other leaves as they were (the leaf that fails
  stays skewed, and a later fan-out can show its decision again)
- readers that take another bit of an item, the tag of an int, the tag of a sum and the feedbacks of a loop (three
  places for one cause, and a fourth reader brings the bug back)
- `maps` with `gather` and `loop` behind an option (no caller wants 1:1 pipelines without them)
- leaves from a fixed list of functions beside the leaves drawn part by part (until 2026-11-17): two generators that
  catch the same
- one generator, `stages()` as `typed_stages(INT, INT)` with options for a detour through another type, ordered
  pipelines and 1:1 ones (not tried: the laws on ints caught two bugs that the laws at more types missed)
- a bound by measurement, `assume` on the outputs of a generated stage (it rejects examples only after they were built)
- fewer `max_leaves` (a nest of 1:3 leaves stays possible)
- `filter` for the bound (a retried draw puts the strategy's repr into an event: a `HypothesisWarning`, an error here)
