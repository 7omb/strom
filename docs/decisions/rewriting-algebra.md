# Rewriting algebra

The algebra of term rewriting in the tests knows a term language by a signature, a value of five functions, not by
strom's node classes, because it is to be a test library that is independent of strom (2026-11-22). How: the docstring
of `tests/rewriting.py`.

Decided with it:

- The algebra imports only the standard library, and its tests run on a language of arithmetic alone
  (`test_the_algebra_and_its_tests_know_no_strom`). strom's tests use the algebra on strom's terms
  (`tests/test_terms.py`, `check_term_law`).
- `Var` belongs to the algebra and a language names it in its union, so that a pattern is a term of the language and a
  node needs no second form for patterns.
- The algebra has a type for an equation, a name and two sides, so that it reads nothing in strom's words. `Law` in
  `tests/laws.py` is its subclass.
- The associative node is called a row in the algebra, because "chain" is strom's word. A language has one row, as
  strom's terms do.
- A language may name the unit of its row (`Signature.unit`, 2026-11-22), and the algebra then works up to the unit as
  it works up to the nesting of rows. strom's terms name `identity`. The unit is in the algebra because a rewrite such
  as `swap | swap = identity` left an `identity` in a chain that a second step had to take away, in 35 of the 46
  explanations of two steps up to size 3 (`docs/decisions/law-completeness.md`, Measured).
- A use of an equation that gives the term itself is no rewrite, because the law of a unit, whose sides have one flat
  form, would give one at every position.
- The search of steps, `num_steps`, asks whether a term is admitted only once the steps that are left lead from it to
  the goal, because that question is the expensive one for strom's terms, an observation of 40 runs, and most rewrites
  of a term lead nowhere (Measured, the search).
- A search flattens each equation and each term once, because the matcher flattened both for every position of every
  term (Measured, the search). `matches` still takes any pattern and term.
- The algebra stays in `tests/` until a package for such libraries is due (B38 in `docs/todo.md`).

**Measured** (2026-11-22, mypy 2.4.1, pyright 1.1.414, ty 0.0.91)

- A probe with the algebra in its generic form and two languages (`.checks/probes/p8_generic_rewriting.py`, not
  tracked): all three checkers accept `isinstance(pattern, Var)` on a value of the type parameter, and all three reject
  a term, a pattern, an equation and a substitution of one language with the signature of the other.
- The bugs injected into `tests/rewriting.py`, four and on 2026-11-28 four more into `num_steps`, are caught by its
  tests on arithmetic alone. A setting that fits any other, injected into `tests/terms.py`, is caught by the tests of
  the terms, and an import of `items` in the algebra by the test of its imports.

**Measured**, the search (2026-11-28)

The enumerator of small terms up to size 3 with the laws and the accepted laws (`docs/decisions/law-enumeration.md`),
each run once. Every run finds the same equations with the same explanations as the first of its row.

| Variables, steps | Every rewrite asked | Asked on a path | And flat once |
| -- | -- | -- | -- |
| f and g, two steps | 12.7 s | 7.6 s | 5.4 s |
| f, g, h and w, two steps | 51.5 s | 49.1 s | 23.5 s |
| f and g, one step | 5.3 s | 5.3 s | 4.6 s |

**Rejected**

- the unit as two laws that the search applies (three in four of the explanations of two steps spent a step on it)
- the flat form without the unit, and a variable that takes one part at least (a law does not match its instance with
  the unit for a variable: in a prototype the test of the laws in a drawn context failed for five laws)
- the algebra owning the terms, `Node(head, parts)`, `Row(parts)` and `Var`, with strom's settings as heads (the
  builder, `shown` and `output_bound` match a tuple of parts whose number no checker knows, so each needs an arm that
  raises for a wrong number)
- `variable_of: Callable[[T], str | None]` in the signature in place of a `Var` of the algebra (every language defines
  its own variable; the probe shows that the checkers need no such function)
- the operations bound to strom's signature in `tests/terms.py`, with shorter calls (two names for one operation)
- the properties of the algebra on strom's terms too (the tests of an independent library know one language of their
  own; strom's tests use the algebra in every example of a law)
- `rewrites` on two sides, without a type for an equation (the algebra then has no value for what it rewrites with:
  nothing to name a step by or to put into a list of rules)
- a law that holds an equation, `Law(equation=Equation(...), ...)` (every law gets a level more, and its uses read
  `law.equation`)
- `Law` and the types of a law in `tests/stages/test_combinators.py`, their only user (it is the longest test module
  already)
- a law with sorts in the algebra, `Law[T, S]`, which declares what may stand for each variable, with the check that a
  law holds (until the package, B38 in `docs/todo.md`: no operation of the algebra reads a sort, and the check and the
  kinds of a variable, `terms.StageKind`, are mostly strom's)
- the type expressions of a law as a second language of the algebra (it saves four small classes and adds a conversion
  to the type representations of the items)
- the algebra in `strom_tools` (the development tools are no test library)
- the package at once (it holds one module, and the split is the same work without the configuration of a third source
  root)
