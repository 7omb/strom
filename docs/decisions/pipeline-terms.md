# Pipeline terms

A generated pipeline is a term, plain data with a node per combinator, and one builder makes its stage, because a built
stage no longer shows `first` or `product`, so no law could rewrite a generated pipeline (2026-11-21). How: the
docstrings of `tests/terms.py` and `tests/term_stages.py`.

Decided with it:

- The generators give terms only: a constructor of `tests/strategies.py` makes a node, and `stage_of` builds the stage
  at the end, so that a stage has one origin and what a pipeline is made of, how it is drawn, how it is built and how it
  is rewritten are apart.
- The types of a generated term are phantoms of `TypedTerm`, so that the checkers verify each composition of the
  generators (`docs/decisions/typed-generated-stages.md`). A constructor that states other types than its node has is
  rejected when the term is built, in every example that draws it.
- A node holds no type but the target of a leaf, and the builder types a term from the type of its inputs, because the
  source decides every type after it. So a pattern needs no type variables.
- The builder is the one place that calls strom's combinators for a generated pipeline: it compares what a node takes
  with the source by their type representations, and the evidence that they are equal retypes the stage (`items.Equal`).
- A chain keeps the nesting it was made with, because `|` builds `a | (b | c)` and `(a | b) | c` as two stages and the
  generators draw both. `terms.flat` is the term without that nesting, which matching works on.
- A leaf keeps its number in the term, so that two stages built of one term count their calls together and a term
  compares with a rewritten one by its calls.
- The bound of the outputs is a function of the term, `terms.output_bound`. A loop counts as its body applied twice,
  because the loops of the generators and of the laws feed an item back at most once.
- A node stands for a combinator of the library, so that a law of terms is a law of the library, and a stage without
  parts is plumbing with a name. The loop of the generators is a `Loop` between two such stages. One node stands for no
  combinator (2026-11-22): `Mapped`, the plain function of the arrow laws (`docs/decisions/law-tests.md`), because as
  plumbing it would be a name for each function in each place.

**Measured** (2026-11-21)

- A built stage: `P.first(f) | P.first(g)` and `P.first(f | g)` are the same `Chain` with the repr `inc | inc`, and
  `P.first(f)` alone is a `FocusedStep` with the repr `inc`.
- A term and its rewritten term gave the same outputs and different calls while each build numbered its leaves anew
  (`.checks/probes/t1_terms_probe.py`, not tracked).

**Rejected**

- the term recorded beside a stage that each combination builds (a stage then has two origins, and a test exists only to
  show that they agree)
- a generator that gives terms without phantom types, with the builder as the only check (the checkers no longer verify
  the compositions of the generator, which `docs/decisions/typed-generated-stages.md` rejected for the erased
  generators)
- term classes with the types of their items as parameters, `Term[S, T]` (a rewrite needs the evidence of every pair of
  nodes it looks at, because no checker refines a type variable from `isinstance` or `match`)
- nodes that hold the types of their parts, the type that passes a lifted stage and the types of the plumbing (a pattern
  then needs type variables and a substitution of types; the type of the inputs decides them)
- a flat chain as the only chain (the generators would no longer draw the two nestings of three parts, which lifting and
  fusion treat as two stages)
- one interface of the combinations with a stage and a term as its two implementations (it needs a variable for a type
  constructor, python/typing#548)
- the term read off the built stage (lifting and fusion have rewritten it: the repr of `P.first(f)` is that of f)
- a bound of the outputs kept beside the term by each constructor (the rules stood twice, in the constructors and in
  what a law makes of its patterns)
