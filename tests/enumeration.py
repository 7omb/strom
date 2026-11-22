"""The enumerator of small terms: it builds every term up to a size from a set of symbols, finds the terms
that mean the same on the reference semantics, and tells which of these equations the laws of the suite
explain: `term_laws.LAWS`, which is `TERM_LAWS` and the accepted laws. What is left is a candidate for
a law, or a fact of the plumbing: its output is read by hand (`docs/decisions/law-enumeration.md`), and up to
size 3 a test holds that nothing is left (`stages/test_law_completeness.py`).

Run:  uv run --frozen python tests/enumeration.py MAX_SIZE [--variables f,g,h] [--types 4|7] [--steps 1|2]

It prints each equation that the laws do not explain, with the types of its sides and how their calls relate
(`laws.CallRelation`), and a line of counts per size.

- A term is a `terms.Term` that `term_stages.built` builds at a source type. The candidates of a size are the
  plumbing, the variables, and the combinators around the representatives of smaller sizes; a candidate counts
  where it builds and ends in a type of the set. The size of a term is the number of its plumbing, variables
  and combinators: a chain adds none, and a loop one for all that its fuel takes.
- A variable is a hash leaf to an int, which takes an item of any type, and its name says how many outputs it
  gives per input (`VARIABLES`). It is another leaf for each seed (`with_leaves_of`), because an equation
  speaks of every stage: so a term that gives its variable the same input for every seed, as the gather of a
  stage without outputs does with the empty list, still asks as many stages as there are seeds.
- An observation of a term is the bag of its outputs for each item of `SEEDS` at its source type, the item of
  a seed in a run with the leaves of that seed, and its calls by variable and input. Two terms with one
  source, one target and the same outputs for each item are equal: the first one is the representative of its
  class, and only representatives become parts of larger terms.
- A loop is the fuelled loop of the laws, `loop(first(x) | spend_fuel)` on pairs of an item and its fuel, which
  feeds an item back at most once: so every term ends.
- An equation of a term and its representative is explained where at most `max_steps` rewrites lead from the
  term to the representative (`rewriting.num_steps`) through terms with the same types and outputs: with the
  laws, or with the laws and the unexplained equations found before it, a variable in place of each leaf."""

import argparse
import asyncio
import time
from collections import Counter
from collections.abc import Awaitable, Callable, Collection, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Literal, NamedTuple, final, get_args

from hash_leaves import FanOut, LeafCall, next_leaf_number, recorded
from helpers import meaning_async
from items import INT, SomeTypeRep, TypeRep, bag_of, list_of, mix, pair_of, some_pair, some_sum, sum_of
from laws import CallRelation
from rewriting import Equation, Var, num_steps
from term_laws import LAWS, TERM_LAWS
from term_stages import TermTypeError, built, target_of
from terms import (
    TERMS,
    Chain,
    Gather,
    Leaf,
    Lifted,
    Loop,
    Plumbing,
    PlumbingName,
    Product,
    Route,
    Term,
    Where,
    chain,
    flat,
    parts_of,
    shown,
    with_parts,
)
from typed_stages import TYPES

import strom as P

SEEDS = [seed * 7919 + 13 for seed in range(40)]
"""The seeds of the inputs of every term: an item of its source type for each (`TypeRep.inhabitant`)."""

FEW_TYPES: list[SomeTypeRep] = [INT, pair_of(INT, INT), sum_of(INT, INT), list_of(INT)]
"""An int, and a pair, a sum and a list of ints; the larger set is `typed_stages.TYPES`."""

PLUMBING: list[PlumbingName] = [
    "duplicate",
    "swap",
    "fst",
    "snd",
    "untag",
    "flatten",
    "to_left",
    "to_right",
    "tag_by_digest",
]
"""The plumbing of the library, with `to_left`, `to_right` and `tag_by_digest` for `tag_by`; `identity` is a term
of every set of symbols."""

type Combinator = Literal["first", "second", "left", "right", "product", "route", "gather", "loop"]
COMBINATORS: frozenset[Combinator] = frozenset(get_args(Combinator.__value__))

_FAN_OUTS: dict[str, FanOut] = {"f": "some", "g": "some", "h": "some", "p": "one", "q": "one", "u": "keep", "v": "keep"}
_FILTERS = "wx"


def _variables() -> dict[str, Leaf | Where]:
    variables: dict[str, Leaf | Where] = {}
    for salt, (name, fan_out) in enumerate(_FAN_OUTS.items(), start=11):
        variables[name] = Leaf(next_leaf_number(), INT, salt, fan_out, "event loop", 1, 1)
    for salt, name in enumerate(_FILTERS, start=31):
        variables[name] = Where(next_leaf_number(), salt)
    return variables


VARIABLES = _variables()
"""The variables by name, each a class of stages: f, g and h give 0 to 3 outputs per input, p and q exactly
one, u and v at most one, and w and x are a `where`, which keeps an item or drops it."""

_IDENTITY, _SPEND_FUEL = Plumbing("identity"), Plumbing("spend_fuel")


@final
@dataclass(frozen=True, kw_only=True)
class Symbols:
    """What the enumerated terms are made of: the types that a term starts from, ends in and passes through,
    the names of its variables (`VARIABLES`), its plumbing beside `identity`, and its combinators."""

    types: Sequence[SomeTypeRep]
    variables: Sequence[str]
    plumbing: Sequence[PlumbingName] = tuple(PLUMBING)
    combinators: Collection[Combinator] = COMBINATORS


type Bag = frozenset[tuple[str, int]]
"""A bag of outputs (`items.bag_of`), as a value that is a key."""
type Outputs = tuple[Bag, ...]
"""The bag of the outputs for the item of each seed, in the order of `SEEDS`."""


class Observation(NamedTuple):
    """What the stage of a term did on the items of `SEEDS`: the type of its outputs, their bag for each item,
    and its calls by variable and input."""

    target: SomeTypeRep
    outputs: Outputs
    calls: Counter[LeafCall]


def with_leaves_of(seed: int, term: Term) -> Term:
    """`term` with the leaves that its variables are for `seed`. Each has the number of its variable, so that
    the calls of a variable count together."""
    match term:
        case Leaf():
            return replace(term, salt=mix(term.salt, seed))
        case Where():
            return replace(term, salt=mix(term.salt, seed))
        case _:
            return with_parts(term, tuple(with_leaves_of(seed, part) for part in parts_of(term)))


def target_at(term: Term, source: SomeTypeRep) -> SomeTypeRep | None:
    """The type of the outputs of `term` for inputs of `source`; None for a term that does not build there."""
    try:
        return target_of(term, source)
    except TermTypeError:
        return None


def observation_of(term: Term, source: SomeTypeRep) -> Observation | None:
    """The observation of `term` for inputs of `source`; None for a term that does not build there."""
    target = target_at(term, source)
    if target is None:
        return None

    def from_source[S](item_type: TypeRep[S]) -> Observation:
        def run_of(seed: int) -> Awaitable[Sequence[object]]:
            def of_stage[T](_: TypeRep[T], stage: P.Stage[S, T]) -> Awaitable[Sequence[object]]:
                return meaning_async(stage, [item_type.inhabitant(seed)])

            return built(with_leaves_of(seed, term), item_type).opened_by(of_stage)

        async def outputs_by_seed() -> Outputs:
            return tuple([frozenset(bag_of(await run_of(seed)).items()) for seed in SEEDS])

        with recorded() as calls:
            outputs = asyncio.run(outputs_by_seed())
        return Observation(target, outputs, calls.counts)

    return source.opened_by(from_source)


def call_relation(lhs: Counter[LeafCall], rhs: Counter[LeafCall]) -> CallRelation:
    """How the calls of two sides relate on the tested items: the strongest relation that holds there."""
    if lhs == rhs:
        return "same"
    if lhs <= rhs:
        return "no more on the left"
    if rhs <= lhs:
        return "no more on the right"
    return "unrelated"


def explains(
    equations: Sequence[Equation[Term]],
    source: SomeTypeRep,
    term: Term,
    goal: Term,
    max_steps: int,
    observe: Callable[[Term, SomeTypeRep], Observation | None] = observation_of,
) -> bool:
    """Whether at most `max_steps` rewrites with `equations` lead from `term` to `goal`, through terms that
    build at `source` with the target and the outputs of `term`: so an equation used outside its types, or one
    that changes the outputs, explains nothing. `observe` is `observation_of`, or a function that keeps what it
    observed."""
    wanted = observe(term, source)

    def admits(step: Term) -> bool:
        observation = observe(step, source)
        return observation is not None and wanted is not None and observation[:2] == wanted[:2]

    return num_steps(TERMS, equations, term, goal, max_steps, admits) is not None


type Explanation = Literal["the laws", "equations above", "none"]


@final
@dataclass(frozen=True, kw_only=True)
class FoundEquation:
    """`lhs = rhs` on every tested item, for stages from `source` to `target`: a term of `size` and the
    representative of its class, each with a variable in place of each leaf. `calls` is how their calls relate
    there, and `explained_by` what leads from the term to its representative."""

    size: int
    source: SomeTypeRep
    target: SomeTypeRep
    lhs: Term
    rhs: Term
    calls: CallRelation
    explained_by: Explanation


class Representative(NamedTuple):
    """The first term of its class, with the type of its outputs."""

    target: SomeTypeRep
    term: Term


class SizeReport(NamedTuple):
    """The terms of one size: how many of them build and end in a type of the set, and the equation of each
    one that equals a term found before it."""

    size: int
    num_terms: int
    equations: list[FoundEquation]


@final
class Enumerator:
    """The terms of `symbols` by size, from size 1: each call of `next_size` enumerates the next one.
    `max_steps` is the most rewrites that explain an equation, and `laws` what explains one."""

    def __init__(self, symbols: Symbols, max_steps: int = 1, laws: Sequence[Equation[Term]] = TERM_LAWS) -> None:
        self._symbols = symbols
        self._max_steps = max_steps
        self._laws = laws
        self._names: dict[Term, str] = {VARIABLES[name]: name for name in symbols.variables}
        types = symbols.types
        self._pairs = {some_pair(first, second): (first, second) for first in types for second in types}
        self._sums = {some_sum(left, right): (left, right) for left in types for right in types}
        self._observations: dict[tuple[Term, SomeTypeRep], Observation | None] = {}
        self._classes: dict[tuple[SomeTypeRep, SomeTypeRep, Outputs], Term] = {}
        self._found: list[Equation[Term]] = []
        self.representatives: list[dict[SomeTypeRep, list[Representative]]] = []
        """The representatives of each size by the type of their inputs; those of size 1 come first."""

    def next_size(self) -> SizeReport:
        size = len(self.representatives) + 1
        new: dict[SomeTypeRep, list[Representative]] = {source: [] for source in self._symbols.types}
        num_terms = 0
        equations: list[FoundEquation] = []
        for source in self._symbols.types:
            for term in self._candidates(size, source):
                if target_at(term, source) not in self._symbols.types:  # before the runs of an observation
                    continue
                observation = self._observation_of(term, source)
                assert observation is not None
                key = (source, observation.target, observation.outputs)
                representative = self._classes.setdefault(key, term)
                if representative is term:
                    num_terms += 1
                    new[source].append(Representative(observation.target, term))
                elif flat(representative) != flat(term):  # else the same term again
                    num_terms += 1
                    equations.append(self._equation(size, source, term, representative))
        self.representatives.append(new)
        return SizeReport(size, num_terms, equations)

    def _observation_of(self, term: Term, source: SomeTypeRep) -> Observation | None:
        key = (flat(term), source)
        if key not in self._observations:
            self._observations[key] = observation_of(term, source)
        return self._observations[key]

    # ------------------------------------------------------------------------- the candidates of a size
    def _of_size(self, size: int, source: SomeTypeRep) -> list[Representative]:
        return self.representatives[size - 1].get(source, [])

    def _candidates(self, size: int, source: SomeTypeRep) -> Iterator[Term]:
        """The terms of `size` that may build at `source`, each up to the nesting of chains once. `identity`
        is no part of a chain, where it adds nothing."""
        if size == 1:
            yield _IDENTITY
            yield from map(Plumbing, self._symbols.plumbing)
            yield from self._names
        else:
            yield from self._combined(size, source)
        for head_size in range(1, size):
            for middle, head in self._of_size(head_size, source):
                if isinstance(head, Chain) or head == _IDENTITY:
                    continue
                for _, tail in self._of_size(size - head_size, middle):
                    if tail != _IDENTITY:
                        yield chain(head, tail)

    def _combined(self, size: int, source: SomeTypeRep) -> Iterator[Term]:
        """A combinator around representatives that have `size` with it."""
        combinators = self._symbols.combinators
        if "gather" in combinators:
            for _, body in self._of_size(size - 1, source):
                yield Gather(body)
        pair, tagged = self._pairs.get(source), self._sums.get(source)
        if pair is not None:
            if "loop" in combinators:  # the loop of the laws: the second element of its items is their fuel
                for _, body in self._of_size(size - 1, pair[0]):
                    yield Loop(Chain((Lifted("first", body), _SPEND_FUEL)))
            if "first" in combinators:
                for _, inner in self._of_size(size - 1, pair[0]):
                    yield Lifted("first", inner)
            if "second" in combinators:
                for _, inner in self._of_size(size - 1, pair[1]):
                    yield Lifted("second", inner)
            if "product" in combinators:
                for left, right in self._branches(size, pair):
                    yield Product(left, right)
        if tagged is not None:
            if "left" in combinators:
                for _, inner in self._of_size(size - 1, tagged[0]):
                    yield Lifted("left", inner)
            if "right" in combinators:
                for _, inner in self._of_size(size - 1, tagged[1]):
                    yield Lifted("right", inner)
            if "route" in combinators:
                for left, right in self._branches(size, tagged):
                    yield Route(left, right)

    def _branches(self, size: int, sources: tuple[SomeTypeRep, SomeTypeRep]) -> Iterator[tuple[Term, Term]]:
        for left_size in range(1, size - 1):
            for _, left in self._of_size(left_size, sources[0]):
                for _, right in self._of_size(size - 1 - left_size, sources[1]):
                    yield left, right

    # ------------------------------------------------------------------------- what explains an equation
    def _equation(self, size: int, source: SomeTypeRep, term: Term, representative: Term) -> FoundEquation:
        one, other = self._observation_of(term, source), self._observation_of(representative, source)
        assert one is not None
        assert other is not None
        lhs, rhs = self._pattern(term), self._pattern(representative)
        explained_by: Explanation
        if self._explain(self._laws, source, term, representative):
            explained_by = "the laws"
        elif self._explain([*self._laws, *self._found], source, term, representative):
            explained_by = "equations above"
        else:
            explained_by = "none"
            self._found.append(Equation[Term](name=f"found_{len(self._found)}", lhs=lhs, rhs=rhs))
        return FoundEquation(
            size=size,
            source=source,
            target=one.target,
            lhs=lhs,
            rhs=rhs,
            calls=call_relation(one.calls, other.calls),
            explained_by=explained_by,
        )

    def _explain(
        self, equations: Sequence[Equation[Term]], source: SomeTypeRep, term: Term, representative: Term
    ) -> bool:
        """`explains`, with the observations that the enumerator keeps."""
        return explains(equations, source, term, representative, self._max_steps, self._observation_of)

    def _pattern(self, term: Term) -> Term:
        """`term` with a variable in place of each leaf."""
        if term in self._names:
            return Var(self._names[term])
        return with_parts(term, tuple(map(self._pattern, parts_of(term))))


# ----------------------------------------------------------------------------- the command
_CALLS: dict[CallRelation, str] = {
    "same": "the same calls",
    "no more on the left": "no more calls on the left",
    "no more on the right": "no more calls on the right",
    "unrelated": "unrelated calls",
}


def equation_line(equation: FoundEquation) -> str:
    sides = f"{shown(equation.lhs)}  =  {shown(equation.rhs)}"
    return f"  {equation.size} {equation.source!r} -> {equation.target!r}:  {sides}   ({_CALLS[equation.calls]})"


def summary_line(report: SizeReport, seconds: float) -> str:
    by = Counter(equation.explained_by for equation in report.equations)
    explained = f"{by['the laws']} by the laws, {by['equations above']} by equations above, {by['none']} printed"
    equal = f"{len(report.equations)} equal to a smaller one: {explained}"
    return f"size {report.size}: {report.num_terms} terms, {equal}; {seconds:.0f} s"


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Prints the equations of small terms that the laws do not explain.")
    parser.add_argument("max_size", type=int, help="the size of the largest terms")
    parser.add_argument("--variables", default="f,g,h", help=f"of {','.join(VARIABLES)} (default: f,g,h)")
    parser.add_argument("--types", type=int, choices=[4, 7], default=4, help="the number of types (default: 4)")
    parser.add_argument("--steps", type=int, choices=[1, 2], default=1, help="the most rewrites (default: 1)")
    options = parser.parse_args(arguments)
    max_size: int = options.max_size
    names: str = options.variables
    num_types: int = options.types
    max_steps: int = options.steps
    variables = names.split(",")
    unknown = sorted(set(variables) - set(VARIABLES))
    if unknown:
        parser.error(f"no variables: {', '.join(unknown)}")
    symbols = Symbols(types=FEW_TYPES if num_types == len(FEW_TYPES) else TYPES, variables=variables)
    enumerator = Enumerator(symbols, max_steps, LAWS)
    started_at = time.perf_counter()
    for _ in range(max_size):
        report = enumerator.next_size()
        for equation in report.equations:
            if equation.explained_by == "none":
                print(equation_line(equation))
        print(summary_line(report, time.perf_counter() - started_at), flush=True)


if __name__ == "__main__":
    main()
