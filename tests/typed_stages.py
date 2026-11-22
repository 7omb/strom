"""Generated pipelines at more types than int (Hypothesis): a stage is drawn for a source and a target type
(`typed_stages`; the types and their items: `items`) from the leaves and the combinations of `strategies`
that fit the two. So pairs with different elements, tagged items and lists pass through further stages, which
the pipelines on ints bring back to an int at once.

A generated term has its types for the checkers: for the representations `TypeRep[S]` and `TypeRep[T]` it is a
`TypedTerm[S, T]`, the checkers verify each combination, and its stage is a `Stage[S, T]` (`strategies.stage_of`).
What fits two types is found by the cases of their shapes (`TypeRep.match`) and by comparing representations
(`TypeRep.equal`); the evidence either gives retypes the term (`cast_input`, `cast_output`). A pipeline
between drawn types has no static type: a `SomeStageWithInputs`, which a generic function opens. What stands
for a variable of a law is a term between two such types (`typed_terms`)."""

import abc
import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol, final, override

from hash_leaves import FAN_OUTS, LEAF_KINDS, FanOut
from hypothesis import assume
from hypothesis import strategies as st
from items import INT, Cases, Equal, SomeTypeRep, TypeRep, list_of, pair_of, sum_of
from strategies import (
    BUFFER,
    IN_FLIGHT,
    TypedTerm,
    chain_of,
    duplicate_of,
    first_of,
    flatten_of,
    fst_of,
    gather_of,
    identity_of,
    leaf_of,
    left_of,
    loop_of,
    product_of,
    right_of,
    route_of,
    second_of,
    snd_of,
    stage_of,
    swap_of,
    tag_by_digest_of,
    untag_of,
    where_of,
)
from terms import MAX_OUTPUTS, Chain, Plumbing, StageKind, Term, output_bound

import strom as P

TYPES: list[SomeTypeRep] = [
    INT,
    pair_of(INT, INT),
    sum_of(INT, INT),
    list_of(INT),
    pair_of(sum_of(INT, INT), INT),
    sum_of(INT, pair_of(INT, INT)),
    list_of(pair_of(INT, INT)),
]
"""The types that a generated stage starts from, ends in and passes through."""

type Candidate[S, T] = Callable[[], TypedTerm[S, T]]
"""Draws a stage from S to T: a candidate that is drawn only when it is chosen."""


def values[T](item_type: TypeRep[T]) -> st.SearchStrategy[T]:
    return st.integers(0, 2**32 - 1).map(item_type.inhabitant)


def inputs_of[T](item_type: TypeRep[T], min_size: int = 1) -> st.SearchStrategy[list[T]]:
    return st.lists(values(item_type), min_size=min_size, max_size=12)


# ----------------------------------------------------------------------------- a term at a type that is the same
# The term stays as it is: the two representations are equal, and a term has its types for the checkers only.
def cast_input[A, S, T](equal: Equal[A, S], typed_term: TypedTerm[A, T]) -> TypedTerm[S, T]:
    """`typed_term`, which takes items of A, as a term from S."""
    return TypedTerm(typed_term.term)


def cast_output[S, B, T](equal: Equal[B, T], typed_term: TypedTerm[S, B]) -> TypedTerm[S, T]:
    """`typed_term`, which gives items of B, as a term to T."""
    return TypedTerm(typed_term.term)


def _casting_input[A, S, T](equal: Equal[A, S], make: Candidate[A, T]) -> Candidate[S, T]:
    return lambda: cast_input(equal, make())


def _casting_output[S, B, T](equal: Equal[B, T], make: Candidate[S, B]) -> Candidate[S, T]:
    return lambda: cast_output(equal, make())


class _NoCandidates[T, E](Cases[T, list[E]]):
    """No candidate for any shape of T: the cases that fit override theirs."""

    @override
    def int_(self, equal: Equal[int, T]) -> list[E]:
        return []

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], T]) -> list[E]:
        return []

    @override
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], T]) -> list[E]:
        return []

    @override
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], T]) -> list[E]:
        return []


# ----------------------------------------------------------------------------- the generator
@dataclass(frozen=True)
class _Generator:
    """Draws stages with `draw`: combinations while `depth` lasts, leaves with one of `fan_outs`.
    `one_to_one`: without the plumbing that gives another number of outputs than one, `where` and `flatten`."""

    draw: st.DrawFn
    depth: int
    fan_outs: list[FanOut]
    one_to_one: bool = False

    def part[S, T](self, source: TypeRep[S], target: TypeRep[T]) -> TypedTerm[S, T]:
        """A stage of less depth, for a part of a combination."""
        return dataclasses.replace(self, depth=self.depth - 1).stage(source, target)

    def stage[S, T](self, source: TypeRep[S], target: TypeRep[T]) -> TypedTerm[S, T]:
        """A stage from `source` to `target`: a leaf, plumbing that fits the two types, or, while the depth
        lasts, a combination that fits them around stages of less depth."""
        draw = self.draw

        def leaf() -> TypedTerm[S, T]:
            return leaf_of(
                source,
                target,
                draw(st.integers(0, 2**20)),
                draw(st.sampled_from(self.fan_outs)),
                draw(st.sampled_from(LEAF_KINDS)),
                draw(st.sampled_from([1, 2, 4])),
                draw(BUFFER),
            )

        def chain() -> TypedTerm[S, T]:
            def through[M](middle: TypeRep[M]) -> TypedTerm[S, T]:
                return chain_of(self.part(source, middle), self.part(middle, target))

            return draw(st.sampled_from(TYPES)).opened_by(through)

        plumbing = _plumbing(draw, source, target, self.one_to_one)
        simple: list[Candidate[S, T]] = [leaf, leaf, *plumbing]
        # the combinations that the two types allow
        fitting = [*source.match(_CombinatorsBySource(self, target)), *target.match(_GatherCombinator(self, source))]
        looped = source.equal(target)
        if looped is not None:
            fitting.append(
                lambda: cast_output(looped, loop_of(self.part(source, source), draw(IN_FLIGHT), draw(BUFFER)))
            )
        # While the depth lasts, three stages of four are a combination, and one that fits the types before a chain:
        # of stages drawn evenly, 85 of 100 had no combinator (2026-11-19).
        if self.depth > 0 and draw(st.integers(0, 3)) > 0:
            drawn = draw(st.sampled_from([chain, *fitting, *fitting]))()
        else:
            drawn = draw(st.sampled_from(simple))()
        assume(drawn.max_outputs <= MAX_OUTPUTS)
        return drawn


def _plumbing[S, T](draw: st.DrawFn, source: TypeRep[S], target: TypeRep[T], one_to_one: bool) -> list[Candidate[S, T]]:
    """The stages without a function of their own that lead from `source` to `target`; `one_to_one`: those
    with one output per input. A `where` draws its salt when it is chosen."""
    found: list[Candidate[S, T]] = []
    kept = source.equal(target)
    if kept is not None:
        found.append(lambda: cast_output(kept, identity_of(source)))
        if not one_to_one:
            found.append(lambda: cast_output(kept, where_of(source, draw(st.integers(0, 2**20)))))
    duplicated = pair_of(source, source).equal(target)
    if duplicated is not None:
        found.append(lambda: cast_output(duplicated, duplicate_of(source)))
    tagged = sum_of(source, source).equal(target)
    if tagged is not None:
        found.append(lambda: cast_output(tagged, tag_by_digest_of(source)))
    found += source.match(_PairPlumbing[S, T](target))
    untagged = sum_of(target, target).equal(source)
    if untagged is not None:
        found.append(lambda: cast_input(untagged, untag_of(target)))
    flattened = list_of(target).equal(source)
    if flattened is not None and not one_to_one:
        found.append(lambda: cast_input(flattened, flatten_of(target)))
    return found


@final
@dataclass(frozen=True)
class _PairPlumbing[S, T](_NoCandidates[S, Candidate[S, T]]):
    """The plumbing that needs the elements of a pair: `swap`, `fst` and `snd`, where the target is their type."""

    target: TypeRep[T]

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S]) -> list[Candidate[S, T]]:
        found: list[Candidate[S, T]] = []
        swapped = pair_of(second, first).equal(self.target)
        if swapped is not None:
            found.append(lambda: cast_input(equal, cast_output(swapped, swap_of(first, second))))
        to_first = first.equal(self.target)
        if to_first is not None:
            found.append(lambda: cast_input(equal, cast_output(to_first, fst_of(first, second))))
        to_second = second.equal(self.target)
        if to_second is not None:
            found.append(lambda: cast_input(equal, cast_output(to_second, snd_of(first, second))))
        return found


@final
@dataclass(frozen=True)
class _CombinatorsBySource[S, T](_NoCandidates[S, Candidate[S, T]]):
    """The combinations for the shape of the source: those of pairs, where the target is a pair too, and those
    of sums likewise."""

    generator: _Generator
    target: TypeRep[T]

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S]) -> list[Candidate[S, T]]:
        between_pairs = self.target.match(_PairCombinators[A, B, T](self.generator, first, second))
        return [_casting_input(equal, make) for make in between_pairs]

    @override
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], S]) -> list[Candidate[S, T]]:
        between_sums = self.target.match(_SumCombinators[A, B, T](self.generator, left, right))
        return [_casting_input(equal, make) for make in between_sums]


@final
@dataclass(frozen=True)
class _PairCombinators[A, B, T](_NoCandidates[T, Candidate[tuple[A, B], T]]):
    """`product`, and `first` or `second` where the other element keeps its type, from a pair of `first` and
    `second` to a target that is a pair."""

    generator: _Generator
    first: TypeRep[A]
    second: TypeRep[B]

    @override
    def pair[C, D](
        self, first: TypeRep[C], second: TypeRep[D], equal: Equal[tuple[C, D], T]
    ) -> list[Candidate[tuple[A, B], T]]:
        generator, draw = self.generator, self.generator.draw

        def product() -> TypedTerm[tuple[A, B], tuple[C, D]]:
            return product_of(generator.part(self.first, first), generator.part(self.second, second), draw(BUFFER))

        found: list[Candidate[tuple[A, B], tuple[C, D]]] = [product]
        second_passes = pair_of(first, self.second).equal(pair_of(first, second))
        if second_passes is not None:

            def on_first() -> TypedTerm[tuple[A, B], tuple[C, D]]:
                lifted: TypedTerm[tuple[A, B], tuple[C, B]] = first_of(generator.part(self.first, first))
                return cast_output(second_passes, lifted)

            found.append(on_first)
        first_passes = pair_of(self.first, second).equal(pair_of(first, second))
        if first_passes is not None:

            def on_second() -> TypedTerm[tuple[A, B], tuple[C, D]]:
                lifted: TypedTerm[tuple[A, B], tuple[A, D]] = second_of(generator.part(self.second, second))
                return cast_output(first_passes, lifted)

            found.append(on_second)
        return [_casting_output(equal, make) for make in found]


@final
@dataclass(frozen=True)
class _SumCombinators[A, B, T](_NoCandidates[T, Candidate[P.Either[A, B], T]]):
    """`route`, and `left` or `right` where the other tag keeps its type, from a sum of `left` and `right` to a
    target that is a sum."""

    generator: _Generator
    left: TypeRep[A]
    right: TypeRep[B]

    @override
    def sum[C, D](
        self, left: TypeRep[C], right: TypeRep[D], equal: Equal[P.Either[C, D], T]
    ) -> list[Candidate[P.Either[A, B], T]]:
        generator, draw = self.generator, self.generator.draw

        def route() -> TypedTerm[P.Either[A, B], P.Either[C, D]]:
            return route_of(generator.part(self.left, left), generator.part(self.right, right), draw(BUFFER))

        found: list[Candidate[P.Either[A, B], P.Either[C, D]]] = [route]
        right_passes = sum_of(left, self.right).equal(sum_of(left, right))
        if right_passes is not None:

            def on_left() -> TypedTerm[P.Either[A, B], P.Either[C, D]]:
                lifted: TypedTerm[P.Either[A, B], P.Either[C, B]] = left_of(generator.part(self.left, left))
                return cast_output(right_passes, lifted)

            found.append(on_left)
        left_passes = sum_of(self.left, right).equal(sum_of(left, right))
        if left_passes is not None:

            def on_right() -> TypedTerm[P.Either[A, B], P.Either[C, D]]:
                lifted: TypedTerm[P.Either[A, B], P.Either[A, D]] = right_of(generator.part(self.right, right))
                return cast_output(left_passes, lifted)

            found.append(on_right)
        return [_casting_output(equal, make) for make in found]


@final
@dataclass(frozen=True)
class _GatherCombinator[S, T](_NoCandidates[T, Candidate[S, T]]):
    """`gather`, where the target is a list."""

    generator: _Generator
    source: TypeRep[S]

    @override
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], T]) -> list[Candidate[S, T]]:
        generator, draw = self.generator, self.generator.draw
        return [lambda: cast_output(equal, gather_of(generator.part(self.source, item), draw(IN_FLIGHT), draw(BUFFER)))]


@st.composite
def _terms_between[S, T](
    draw: st.DrawFn,
    source: TypeRep[S],
    target: TypeRep[T],
    fan_outs: list[FanOut],
    depth: int,
    one_to_one: bool = False,
) -> TypedTerm[S, T]:
    return _Generator(draw, depth, fan_outs, one_to_one).stage(source, target)


def typed_stages[S, T](
    source: TypeRep[S], target: TypeRep[T], failing: bool = False, depth: int = 3
) -> st.SearchStrategy[P.Stage[S, T]]:
    """1:0..n pipelines from items of `source` to items of `target`, with at most `terms.MAX_OUTPUTS` per
    input: leaves of every kind, plumbing, chains through the `TYPES`, and `first`, `second`, `product`, `left`,
    `right`, `route`, `gather` and `loop` where the two types allow them. `failing`: with leaves that fail."""
    fan_outs: list[FanOut] = FAN_OUTS if failing else [fan_out for fan_out in FAN_OUTS if fan_out != "fail"]
    # mapped: `map` draws a stage over the bound again, where a composite would reject its whole pipeline
    return _terms_between(source, target, fan_outs, depth).map(lambda typed_term: stage_of(typed_term, source, target))


@st.composite
def typed_terms(
    draw: st.DrawFn,
    source: SomeTypeRep,
    target: SomeTypeRep,
    depth: int = 2,
    max_outputs: int = MAX_OUTPUTS,
    kind: StageKind = "any",
    failing: bool = False,
) -> Term:
    """A term of `typed_stages` between two types that are not known statically, with at most `max_outputs` per
    input: what stands in place of a variable of a law (`laws.Law`). `kind`: a stage with exactly one output per
    input has leaves with one output and no `where` or `flatten`; one with at most one is such a stage with a
    `where` behind it; a function is one leaf with one output. `failing`: the stage fails where it would give
    some of its outputs, and is of its kind elsewhere: a function is a leaf that fails for some of its inputs,
    because it stays one leaf, and any other stage has a function behind it that fails for some of its items
    (`term_stages.fail_on_some`). No other leaf fails."""
    one_to_one = kind != "any"
    fan_outs: list[FanOut] = ["one"] if one_to_one else [fan_out for fan_out in FAN_OUTS if fan_out != "fail"]
    salts = st.integers(0, 2**20)

    def from_source[S](source_type: TypeRep[S]) -> Term:
        def to_target[T](target_type: TypeRep[T]) -> Term:
            if kind == "function":
                kinds, concurrency = st.sampled_from(LEAF_KINDS), st.sampled_from([1, 2, 4])
                fan_out: FanOut = "fail" if failing else "one"
                function = leaf_of(
                    source_type, target_type, draw(salts), fan_out, draw(kinds), draw(concurrency), draw(BUFFER)
                )
                return function.term
            stage = draw(_terms_between(source_type, target_type, fan_outs, depth, one_to_one)).term
            if kind == "at most one output":
                stage = Chain((stage, where_of(target_type, draw(salts)).term))
            return Chain((stage, Plumbing("fail_on_some"))) if failing else stage

        return target.opened_by(to_target)

    term = source.opened_by(from_source)
    assume(output_bound(term) <= max_outputs)
    return term


# ----------------------------------------------------------------------------- between drawn types
class StageWithInputsOpener[R](Protocol):
    """A generic function of a pipeline and its inputs: what `SomeStageWithInputs.opened_by` takes."""

    def __call__[I](self, stage: P.Stage[I, object], inputs: list[I], /) -> R: ...


class SomeStageWithInputs(abc.ABC):
    """A pipeline and inputs for it, whose type is not known statically."""

    @abc.abstractmethod
    def opened_by[R](self, opener: StageWithInputsOpener[R]) -> R:
        """What `opener` gives for the pipeline and its inputs."""


@final
@dataclass(frozen=True)
class _StageWithInputs[I](SomeStageWithInputs):
    stage: P.Stage[I, object]
    inputs: list[I]

    @override
    def opened_by[R](self, opener: StageWithInputsOpener[R]) -> R:
        return opener(self.stage, self.inputs)


@st.composite
def typed_pipelines(draw: st.DrawFn, failing: bool = False) -> SomeStageWithInputs:
    """A pipeline between two of the `TYPES` and inputs for it; the two are of one shape in most pipelines, so
    that a combination fits them."""
    some_source = draw(st.sampled_from(TYPES))
    alike = [item_type for item_type in TYPES if item_type.alike(some_source)]
    some_target = draw(st.sampled_from([*TYPES, *alike, *alike, some_source]))

    def from_source[S](source: TypeRep[S]) -> SomeStageWithInputs:
        def to_target[T](target: TypeRep[T]) -> SomeStageWithInputs:
            stage = draw(typed_stages(source, target, failing))  # a variable: mypy takes T from `_StageWithInputs` else
            return _StageWithInputs(stage, draw(inputs_of(source)))

        return some_target.opened_by(to_target)

    return some_source.opened_by(from_source)
