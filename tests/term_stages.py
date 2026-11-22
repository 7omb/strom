"""The stages of terms: `built` gives the stage of a term (`terms`) for inputs of a type, the one place that
calls strom's combinators for a generated pipeline, and `stage_of` gives it at two types that are known.

A term has no types of its own, so the builder types it from its source: a chain passes the target of a part
on, a lifted stage takes the pair or the sum apart (`TypeRep.match`), and only a leaf names its target. What a
node takes is compared with the source by their representations (`TypeRep.equal`), and the evidence retypes the
stage, so the casts stay the two of `items.Equal` and the checkers verify each combination here. A term that
does not fit its source raises a `TermTypeError`.

The pure functions that the plumbing names are here too: those of the generators (`strategies`) and those of
the laws (`stages/test_combinators.py`)."""

import abc
from dataclasses import dataclass
from typing import Protocol, final, override

from hash_leaves import HashLeaf, leaf_stage, where_stage
from helpers import Failure, at_most_three
from items import INT, Cases, Equal, SomeTypeRep, TypeRep, digest, list_of, mix, pair_of, sum_of
from rewriting import Var
from terms import (
    Chain,
    Gather,
    Leaf,
    Lifted,
    Loop,
    Mapped,
    MappedPart,
    Plumbing,
    PlumbingName,
    Product,
    Route,
    Term,
    Where,
    shown,
)

import strom as P
from strom._stages.model import DEFAULT_BUFFER_SIZE, DEFAULT_IN_FLIGHT


class TermTypeError(Exception):
    """A term does not fit the type of its inputs, or ends in another type than the one it is asked for."""


# ----------------------------------------------------------------------------- a stage from a type that is known
class TargetOpener[S, R](Protocol):
    """A generic function of a stage from S and the representation of its outputs: what
    `SomeStageFrom.opened_by` takes."""

    def __call__[T](self, target: TypeRep[T], stage: P.Stage[S, T], /) -> R: ...


class SomeStageFrom[S](abc.ABC):
    """A stage from S to a type that is not known statically."""

    @abc.abstractmethod
    def opened_by[R](self, opener: TargetOpener[S, R]) -> R:
        """What `opener` gives for the stage and the representation of its outputs."""


@final
@dataclass(frozen=True)
class _StageTo[S, T](SomeStageFrom[S]):
    target: TypeRep[T]
    stage: P.Stage[S, T]

    @override
    def opened_by[R](self, opener: TargetOpener[S, R]) -> R:
        return opener(self.target, self.stage)


# ----------------------------------------------------------------------------- the shape of a source
class IntOpener[S, R](Protocol):
    def __call__(self, equal: Equal[int, S], /) -> R: ...


class PairOpener[S, R](Protocol):
    def __call__[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S], /) -> R: ...


class SumOpener[S, R](Protocol):
    def __call__[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], S], /) -> R: ...


class ListOpener[S, R](Protocol):
    def __call__[A](self, item: TypeRep[A], equal: Equal[list[A], S], /) -> R: ...


@dataclass(frozen=True)
class _Rejecting[S, R](Cases[S, R]):
    """Rejects `term` for every shape of `item_type`: the shape that `term` takes overrides its case."""

    term: Term
    item_type: TypeRep[S]
    wanted: str

    def _rejected(self) -> R:
        raise TermTypeError(f"`{shown(self.term)}` takes {self.wanted}, not {self.item_type!r}")

    @override
    def int_(self, equal: Equal[int, S]) -> R:
        return self._rejected()

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S]) -> R:
        return self._rejected()

    @override
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], S]) -> R:
        return self._rejected()

    @override
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], S]) -> R:
        return self._rejected()


@final
@dataclass(frozen=True)
class _OfInt[S, R](_Rejecting[S, R]):
    opener: IntOpener[S, R]

    @override
    def int_(self, equal: Equal[int, S]) -> R:
        return self.opener(equal)


@final
@dataclass(frozen=True)
class _OfPair[S, R](_Rejecting[S, R]):
    opener: PairOpener[S, R]

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S]) -> R:
        return self.opener(first, second, equal)


@final
@dataclass(frozen=True)
class _OfSum[S, R](_Rejecting[S, R]):
    opener: SumOpener[S, R]

    @override
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], S]) -> R:
        return self.opener(left, right, equal)


@final
@dataclass(frozen=True)
class _OfList[S, R](_Rejecting[S, R]):
    opener: ListOpener[S, R]

    @override
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], S]) -> R:
        return self.opener(item, equal)


def _as_int[S, R](term: Term, item_type: TypeRep[S], opener: IntOpener[S, R]) -> R:
    return item_type.match(_OfInt(term, item_type, "an int", opener))


def _as_pair[S, R](term: Term, item_type: TypeRep[S], opener: PairOpener[S, R]) -> R:
    return item_type.match(_OfPair(term, item_type, "a pair", opener))


def _as_sum[S, R](term: Term, item_type: TypeRep[S], opener: SumOpener[S, R]) -> R:
    return item_type.match(_OfSum(term, item_type, "a sum", opener))


def _as_list[S, R](term: Term, item_type: TypeRep[S], opener: ListOpener[S, R]) -> R:
    return item_type.match(_OfList(term, item_type, "a list", opener))


def _equal_types[A, S](term: Term, wanted: TypeRep[A], item_type: TypeRep[S]) -> Equal[A, S]:
    """The evidence that `term`, which takes items of `wanted`, takes the items of `item_type`."""
    equal = wanted.equal(item_type)
    if equal is None:
        raise TermTypeError(f"`{shown(term)}` takes {wanted!r}, not {item_type!r}")
    return equal


# ----------------------------------------------------------------------------- the pure functions of the plumbing
def skewed(item: int) -> list[int]:
    """Another int for the second element of a pair."""
    return [mix(item, 0x5EED)]


def is_odd_item(item: object) -> bool:
    return bool(digest(item) & 1)


def digested(item: object) -> list[int]:
    return [digest(item)]


def with_depth[A](item: A) -> list[tuple[A, int]]:
    """An item and how many more times a loop's body feeds it back: at most once, because each feedback applies
    the stage again and multiplies its outputs (two took minutes per example)."""
    return [(item, digest(item) % 2)]


def count_down[A](countdown: tuple[A, int]) -> list[P.Either[tuple[A, int], A]]:
    """Feeds the item back while its depth lasts, then emits it."""
    item, depth = countdown
    return [P.Left((item, depth - 1))] if depth > 0 else [P.Right(item)]


def spend_fuel[A, B](pair: tuple[P.Either[A, B], int]) -> list[P.Either[tuple[A, int], B]]:
    """The fuel of a loop whose body is drawn, and so may feed back without end: an item is fed back once where
    its fuel is odd, without fuel then, and dropped else; an exit passes."""
    tagged, fuel = pair
    match tagged:
        case P.Left(item):
            return [P.Left((item, 0))] if fuel & 1 else []
        case P.Right(out):
            return [P.Right(out)]


def spend_fuel_nested[A, B](
    pair: tuple[P.Either[A, P.Either[A, B]], int],
) -> list[P.Either[tuple[A, int], P.Either[tuple[A, int], B]]]:
    """`spend_fuel` for the body of a loop in a loop, which feeds back to either one."""
    tagged, fuel = pair
    match tagged:
        case P.Left(item):
            return [P.Left((item, 0))] if fuel & 1 else []
        case P.Right(inner):
            match inner:
                case P.Left(item):
                    return [P.Right(P.Left((item, 0)))] if fuel & 1 else []
                case P.Right(out):
                    return [P.Right(P.Right(out))]


def merge_feedbacks[A, B](tagged: P.Either[A, P.Either[A, B]]) -> list[P.Either[A, B]]:
    """The two feedbacks of a loop in a loop as one."""
    match tagged:
        case P.Left(item):
            return [P.Left(item)]
        case P.Right(inner):
            return [inner]


def carry_into_feedback[A, B, X](pair: tuple[P.Either[A, B], X]) -> list[P.Either[tuple[A, X], B]]:
    """What an item carries along goes with it into the feedback, and is dropped at the exit."""
    tagged, kept = pair
    match tagged:
        case P.Left(item):
            return [P.Left((item, kept))]
        case P.Right(out):
            return [P.Right(out)]


def regroup_tags[A, B](tagged: P.Either[P.Either[A, B], P.Either[A, B]]) -> list[P.Either[P.Either[A, A], B]]:
    """An item is fed back with the tag it came with, and its exit loses the tag."""
    match tagged:
        case P.Left(inner):
            match inner:
                case P.Left(item):
                    return [P.Left(P.Left(item))]
                case P.Right(out):
                    return [P.Right(out)]
        case P.Right(inner):
            match inner:
                case P.Left(item):
                    return [P.Left(P.Right(item))]
                case P.Right(out):
                    return [P.Right(out)]


def assoc_right[A, B, C](nested: tuple[tuple[A, B], C]) -> list[tuple[A, tuple[B, C]]]:
    (a, b), c = nested
    return [(a, (b, c))]


def assoc_left[A, B, C](nested: tuple[A, tuple[B, C]]) -> list[tuple[tuple[A, B], C]]:
    a, (b, c) = nested
    return [((a, b), c)]


def assoc_sum[A, B, C](tagged: P.Either[P.Either[A, B], C]) -> list[P.Either[A, P.Either[B, C]]]:
    """Left(Left(a)) -> Left(a), Left(Right(b)) -> Right(Left(b)), Right(c) -> Right(Right(c))."""
    match tagged:
        case P.Left(inner):
            match inner:
                case P.Left(a):
                    return [P.Left(a)]
                case P.Right(b):
                    return [P.Right(P.Left(b))]
        case P.Right(c):
            return [P.Right(P.Right(c))]


def dist[A, C, X](pair: tuple[P.Either[A, C], X]) -> list[P.Either[tuple[A, X], tuple[C, X]]]:
    """(Left(a), x) -> Left((a, x)), (Right(c), x) -> Right((c, x))."""
    tagged, kept = pair
    match tagged:
        case P.Left(a):
            return [P.Left((a, kept))]
        case P.Right(c):
            return [P.Right((c, kept))]


def undist[B, D, Y](tagged: P.Either[tuple[B, Y], tuple[D, Y]]) -> list[tuple[P.Either[B, D], Y]]:
    """Inverse of `dist`."""
    match tagged:
        case P.Left((b, kept)):
            return [(P.Left(b), kept)]
        case P.Right((d, kept)):
            return [(P.Right(d), kept)]


def to_left[T](item: T) -> list[P.Either[T, T]]:
    return [P.Left(item)]


def to_right[T](item: T) -> list[P.Either[T, T]]:
    return [P.Right(item)]


def singleton[T](item: T) -> list[list[T]]:
    return [[item]]


def cartesian[B, D](lists: tuple[list[B], list[D]]) -> list[list[tuple[B, D]]]:
    """Every pair of an item of the first list and one of the second, as one list."""
    return [[(b, d) for b in lists[0] for d in lists[1]]]


def spread[B, D](tagged: P.Either[list[B], list[D]]) -> list[list[P.Either[B, D]]]:
    """Left([b, ...]) -> [Left(b), ...], Right([d, ...]) -> [Right(d), ...]."""
    match tagged:
        case P.Left(items):
            return [[P.Left(item) for item in items]]
        case P.Right(items):
            return [[P.Right(item) for item in items]]


def fail_on_some[T](item: T) -> list[T]:
    """Fails for one item in ten, by its digest: behind a stage, it makes the stage fail for some of its
    outputs. With one in fifty, 8 of the 80 tests of the failures of a law had no failed run in 60 examples
    (2026-11-22)."""
    if digest(item) % 10 == 0:
        raise Failure(item)
    return [item]


# ----------------------------------------------------------------------------- the builder
def built[S](term: Term, source: TypeRep[S]) -> SomeStageFrom[S]:
    """The stage of `term` for inputs of `source`, with the representation of its outputs."""
    match term:
        case Leaf():
            leaf = term

            def to_target[T](target: TypeRep[T]) -> SomeStageFrom[S]:
                stage = leaf_stage(
                    leaf.number,
                    source,
                    target,
                    leaf.salt,
                    leaf.fan_out,
                    leaf.kind,
                    leaf.concurrency,
                    leaf.buffer_size,
                )
                return _StageTo(target, stage)

            return term.target.opened_by(to_target)
        case Where(number, salt):
            return _StageTo(source, where_stage(number, source, salt))
        case Plumbing(name):
            return _built_plumbing(term, name, source)
        case Chain(parts):
            if not parts:
                raise TermTypeError("a chain without parts")
            reached = built(parts[0], source)
            for part in parts[1:]:
                reached = _then(reached, part)
            return reached
        case Lifted(side, inner):
            match side:
                case "first" | "second":
                    return _built_on_pair(term, inner, side == "first", source)
                case "left" | "right":
                    return _built_on_sum(term, inner, side == "left", source)
        case Mapped(part, inner):
            return _built_mapped(term, part, inner, source)
        case Product(left, right, buffer_size):
            return _built_product(term, left, right, _or_default(buffer_size, DEFAULT_BUFFER_SIZE), source)
        case Route(left, right, buffer_size):
            return _built_route(term, left, right, _or_default(buffer_size, DEFAULT_BUFFER_SIZE), source)
        case Gather(inner, concurrency, buffer_size):
            in_flight, size = _or_default(concurrency, DEFAULT_IN_FLIGHT), _or_default(buffer_size, DEFAULT_BUFFER_SIZE)

            def gathered[B](target: TypeRep[B], stage: P.Stage[S, B]) -> SomeStageFrom[S]:
                return _StageTo(list_of(target), P.gather(stage, concurrency=in_flight, buffer_size=size))

            return built(inner, source).opened_by(gathered)
        case Loop(body, concurrency, buffer_size):
            in_flight, size = _or_default(concurrency, DEFAULT_IN_FLIGHT), _or_default(buffer_size, DEFAULT_BUFFER_SIZE)
            return _built_loop(term, body, in_flight, size, source)
        case Var(name):
            raise TermTypeError(f"the variable {name}: a pattern has no stage")


def _or_default(setting: int | None, default: int) -> int:
    return default if setting is None else setting


def _then[S](head: SomeStageFrom[S], part: Term) -> SomeStageFrom[S]:
    def with_head[M](middle: TypeRep[M], stage: P.Stage[S, M]) -> SomeStageFrom[S]:
        def with_tail[T](target: TypeRep[T], tail: P.Stage[M, T]) -> SomeStageFrom[S]:
            return _StageTo(target, stage | tail)

        return built(part, middle).opened_by(with_tail)

    return head.opened_by(with_head)


def _built_on_pair[S](term: Term, inner: Term, on_first: bool, source: TypeRep[S]) -> SomeStageFrom[S]:
    def of_pair[A, X](first: TypeRep[A], second: TypeRep[X], equal: Equal[tuple[A, X], S]) -> SomeStageFrom[S]:
        def lifted[B](target: TypeRep[B], stage: P.Stage[A, B]) -> SomeStageFrom[S]:
            on_first_element: P.Stage[tuple[A, X], tuple[B, X]] = P.first(stage)
            return _StageTo(pair_of(target, second), equal.cast_input(on_first_element))

        def mirrored[B](target: TypeRep[B], stage: P.Stage[X, B]) -> SomeStageFrom[S]:
            on_second_element: P.Stage[tuple[A, X], tuple[A, B]] = P.second(stage)
            return _StageTo(pair_of(first, target), equal.cast_input(on_second_element))

        return built(inner, first).opened_by(lifted) if on_first else built(inner, second).opened_by(mirrored)

    return _as_pair(term, source, of_pair)


def _built_on_sum[S](term: Term, inner: Term, on_left: bool, source: TypeRep[S]) -> SomeStageFrom[S]:
    def of_sum[A, X](left: TypeRep[A], right: TypeRep[X], equal: Equal[P.Either[A, X], S]) -> SomeStageFrom[S]:
        def lifted[B](target: TypeRep[B], stage: P.Stage[A, B]) -> SomeStageFrom[S]:
            on_left_items: P.Stage[P.Either[A, X], P.Either[B, X]] = P.left(stage)
            return _StageTo(sum_of(target, right), equal.cast_input(on_left_items))

        def mirrored[B](target: TypeRep[B], stage: P.Stage[X, B]) -> SomeStageFrom[S]:
            on_right_items: P.Stage[P.Either[A, X], P.Either[A, B]] = P.right(stage)
            return _StageTo(sum_of(left, target), equal.cast_input(on_right_items))

        return built(inner, left).opened_by(lifted) if on_left else built(inner, right).opened_by(mirrored)

    return _as_sum(term, source, of_sum)


def _built_mapped[S](term: Term, part: MappedPart, inner: Term, source: TypeRep[S]) -> SomeStageFrom[S]:
    """The function of the leaf `inner` on a part of each item, as one stage on the event loop. It is the
    leaf's own function, so its calls count with those of the leaf, and it fails where the leaf does."""
    if not isinstance(inner, Leaf) or inner.fan_out not in ("one", "fail"):
        raise TermTypeError(f"`{shown(term)}` takes a leaf with one output")
    leaf, name = inner, shown(term)

    def function[A, B](item_type: TypeRep[A], target: TypeRep[B]) -> HashLeaf[A, B]:
        return HashLeaf(leaf.number, leaf.salt, leaf.fan_out, 1, item_type, target)

    def of_pair[A, X](first: TypeRep[A], second: TypeRep[X], equal: Equal[tuple[A, X], S]) -> SomeStageFrom[S]:
        def to_target[B](target: TypeRep[B]) -> SomeStageFrom[S]:
            fn = function(first, target)

            def on_first(pair: tuple[A, X]) -> list[tuple[B, X]]:
                return [(out, pair[1]) for out in fn.on_loop(pair[0])]

            return _StageTo(pair_of(target, second), equal.cast_input(P.stage(on_first, name=name)))

        return leaf.target.opened_by(to_target)

    def of_sum[L, R](left: TypeRep[L], right: TypeRep[R], equal: Equal[P.Either[L, R], S]) -> SomeStageFrom[S]:
        def on_left_to[B](target: TypeRep[B]) -> SomeStageFrom[S]:
            fn = function(left, target)

            def on_left(tagged: P.Either[L, R]) -> list[P.Either[B, R]]:
                match tagged:
                    case P.Left(item):
                        return [P.Left(out) for out in fn.on_loop(item)]
                    case P.Right():
                        return [tagged]

            return _StageTo(sum_of(target, right), equal.cast_input(P.stage(on_left, name=name)))

        def on_right_to[B](target: TypeRep[B]) -> SomeStageFrom[S]:
            fn = function(right, target)

            def on_right(tagged: P.Either[L, R]) -> list[P.Either[L, B]]:
                match tagged:
                    case P.Left():
                        return [tagged]
                    case P.Right(item):
                        return [P.Right(out) for out in fn.on_loop(item)]

            return _StageTo(sum_of(left, target), equal.cast_input(P.stage(on_right, name=name)))

        return leaf.target.opened_by(on_left_to if part == "left" else on_right_to)

    def of_list[A](item_type: TypeRep[A], equal: Equal[list[A], S]) -> SomeStageFrom[S]:
        def to_target[B](target: TypeRep[B]) -> SomeStageFrom[S]:
            fn = function(item_type, target)

            def on_each(items: list[A]) -> list[list[B]]:
                return [[out for item in items for out in fn.on_loop(item)]]

            return _StageTo(list_of(target), equal.cast_input(P.stage(on_each, name=name)))

        return leaf.target.opened_by(to_target)

    match part:
        case "first":
            return _as_pair(term, source, of_pair)
        case "left" | "right":
            return _as_sum(term, source, of_sum)
        case "each":
            return _as_list(term, source, of_list)


def _built_product[S](term: Term, left: Term, right: Term, buffer_size: int, source: TypeRep[S]) -> SomeStageFrom[S]:
    def of_pair[A, C](first: TypeRep[A], second: TypeRep[C], equal: Equal[tuple[A, C], S]) -> SomeStageFrom[S]:
        def with_left[B](left_target: TypeRep[B], one: P.Stage[A, B]) -> SomeStageFrom[S]:
            def with_right[D](right_target: TypeRep[D], other: P.Stage[C, D]) -> SomeStageFrom[S]:
                product = P.product(one, other, buffer_size=buffer_size)
                return _StageTo(pair_of(left_target, right_target), equal.cast_input(product))

            return built(right, second).opened_by(with_right)

        return built(left, first).opened_by(with_left)

    return _as_pair(term, source, of_pair)


def _built_route[S](term: Term, left: Term, right: Term, buffer_size: int, source: TypeRep[S]) -> SomeStageFrom[S]:
    def of_sum[A, C](first: TypeRep[A], second: TypeRep[C], equal: Equal[P.Either[A, C], S]) -> SomeStageFrom[S]:
        def with_left[B](left_target: TypeRep[B], one: P.Stage[A, B]) -> SomeStageFrom[S]:
            def with_right[D](right_target: TypeRep[D], other: P.Stage[C, D]) -> SomeStageFrom[S]:
                route = P.route(one, other, buffer_size=buffer_size)
                return _StageTo(sum_of(left_target, right_target), equal.cast_input(route))

            return built(right, second).opened_by(with_right)

        return built(left, first).opened_by(with_left)

    return _as_sum(term, source, of_sum)


def _built_loop[S](term: Term, body: Term, concurrency: int, buffer_size: int, source: TypeRep[S]) -> SomeStageFrom[S]:
    def with_body[E](target: TypeRep[E], stage: P.Stage[S, E]) -> SomeStageFrom[S]:
        def of_sum[A, B](left: TypeRep[A], right: TypeRep[B], _: Equal[P.Either[A, B], E]) -> SomeStageFrom[S]:
            # the body's target is a sum whose left part is the source: what is fed back is an input again
            feeding_back = target.equal(sum_of(source, right))
            if feeding_back is None:
                raise TermTypeError(f"`{shown(term)}` feeds {left!r} back, not {source!r}")
            looped = P.loop(feeding_back.cast_output(stage), concurrency=concurrency, buffer_size=buffer_size)
            return _StageTo(right, looped)

        return _as_sum(term, target, of_sum)

    return built(body, source).opened_by(with_body)


def _built_plumbing[S](term: Term, name: PlumbingName, source: TypeRep[S]) -> SomeStageFrom[S]:
    """The stage of the plumbing `name`, by what it takes. The name is matched apart from its node: a class
    pattern with a literal field (`case Plumbing("swap")`) narrows no union for mypy and pyright, which then
    take the `match` of `built` for not exhaustive (2026-11-21)."""
    match name:
        # ------------------------------------------------- of any item
        case "identity":
            unchanged: P.Stage[S, S] = P.identity()
            return _StageTo(source, unchanged)
        case "duplicate":
            duplicated: P.Stage[S, tuple[S, S]] = P.duplicate()
            return _StageTo(pair_of(source, source), duplicated)
        case "tag_by_digest":
            tagged: P.Stage[S, P.Either[S, S]] = P.tag_by(is_odd_item)  # ty: ignore[invalid-assignment]
            return _StageTo(sum_of(source, source), tagged)
        case "digested":
            to_digest: P.Stage[S, int] = P.stage(digested)
            return _StageTo(INT, to_digest)
        case "with_depth":
            adding_depth: P.Stage[S, tuple[S, int]] = P.stage(with_depth)
            return _StageTo(pair_of(source, INT), adding_depth)
        case "to_left":
            as_left: P.Stage[S, P.Either[S, S]] = P.stage(to_left)  # ty: ignore[invalid-assignment]
            return _StageTo(sum_of(source, source), as_left)
        case "to_right":
            as_right: P.Stage[S, P.Either[S, S]] = P.stage(to_right)  # ty: ignore[invalid-assignment]
            return _StageTo(sum_of(source, source), as_right)
        case "singleton":
            wrapping: P.Stage[S, list[S]] = P.stage(singleton)
            return _StageTo(list_of(source), wrapping)
        case "fail_on_some":
            failing: P.Stage[S, S] = P.stage(fail_on_some)  # ty: ignore[invalid-assignment]
            return _StageTo(source, failing)
        # ------------------------------------------------- of an int
        case "skewed" | "at_most_three":
            on_ints = P.stage(skewed if name == "skewed" else at_most_three)

            def of_int(equal: Equal[int, S]) -> SomeStageFrom[S]:
                return _StageTo(INT, equal.cast_input(on_ints))

            return _as_int(term, source, of_int)
        # ------------------------------------------------- of a pair
        case (
            "swap"
            | "fst"
            | "snd"
            | "count_down"
            | "spend_fuel"
            | "spend_fuel_nested"
            | "carry_into_feedback"
            | "assoc_right"
            | "assoc_left"
            | "dist"
            | "cartesian"
        ):

            def of_pair[A, B](first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], S]) -> SomeStageFrom[S]:
                match name:
                    case "assoc_right":

                        def of_nested_first[L, M](
                            left: TypeRep[L], middle: TypeRep[M], _: Equal[tuple[L, M], A]
                        ) -> SomeStageFrom[S]:
                            to_right_nesting: P.Stage[tuple[tuple[L, M], B], tuple[L, tuple[M, B]]] = P.stage(
                                assoc_right
                            )
                            taken = pair_of(pair_of(left, middle), second)
                            target = pair_of(left, pair_of(middle, second))
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(to_right_nesting))

                        return _as_pair(term, first, of_nested_first)
                    case "assoc_left":

                        def of_nested_second[M, R](
                            middle: TypeRep[M], right: TypeRep[R], _: Equal[tuple[M, R], B]
                        ) -> SomeStageFrom[S]:
                            to_left_nesting: P.Stage[tuple[A, tuple[M, R]], tuple[tuple[A, M], R]] = P.stage(assoc_left)
                            taken = pair_of(first, pair_of(middle, right))
                            target = pair_of(pair_of(first, middle), right)
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(to_left_nesting))

                        return _as_pair(term, second, of_nested_second)
                    case "dist":

                        def distributing[L, R](
                            left: TypeRep[L], right: TypeRep[R], _: Equal[P.Either[L, R], A]
                        ) -> SomeStageFrom[S]:
                            distributes: P.Stage[tuple[P.Either[L, R], B], P.Either[tuple[L, B], tuple[R, B]]] = (
                                P.stage(dist)
                            )  # ty: ignore[invalid-assignment]
                            taken = pair_of(sum_of(left, right), second)
                            target = sum_of(pair_of(left, second), pair_of(right, second))
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(distributes))

                        return _as_sum(term, first, distributing)
                    case "cartesian":

                        def of_first_list[L](item: TypeRep[L], _: Equal[list[L], A]) -> SomeStageFrom[S]:
                            def of_second_list[R](other: TypeRep[R], __: Equal[list[R], B]) -> SomeStageFrom[S]:
                                pairing: P.Stage[tuple[list[L], list[R]], list[tuple[L, R]]] = P.stage(cartesian)
                                taken = pair_of(list_of(item), list_of(other))
                                target = list_of(pair_of(item, other))
                                return _StageTo(target, _equal_types(term, taken, source).cast_input(pairing))

                            return _as_list(term, second, of_second_list)

                        return _as_list(term, first, of_first_list)
                    case "swap":
                        swapped: P.Stage[tuple[A, B], tuple[B, A]] = P.swap()
                        return _StageTo(pair_of(second, first), equal.cast_input(swapped))
                    case "fst":
                        to_first: P.Stage[tuple[A, B], A] = P.fst()
                        return _StageTo(first, equal.cast_input(to_first))
                    case "snd":
                        to_second: P.Stage[tuple[A, B], B] = P.snd()
                        return _StageTo(second, equal.cast_input(to_second))
                    case "count_down":
                        counting: P.Stage[tuple[A, int], P.Either[tuple[A, int], A]] = P.stage(count_down)  # ty: ignore[invalid-assignment]
                        countdown = pair_of(first, INT)
                        return _StageTo(
                            sum_of(countdown, first), _equal_types(term, countdown, source).cast_input(counting)
                        )
                    case "carry_into_feedback":

                        def carrying[L, R](
                            left: TypeRep[L], right: TypeRep[R], _: Equal[P.Either[L, R], A]
                        ) -> SomeStageFrom[S]:
                            keeps: P.Stage[tuple[P.Either[L, R], B], P.Either[tuple[L, B], R]] = P.stage(
                                carry_into_feedback
                            )  # ty: ignore[invalid-assignment]
                            taken = pair_of(sum_of(left, right), second)
                            target = sum_of(pair_of(left, second), right)
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(keeps))

                        return _as_sum(term, first, carrying)
                    case "spend_fuel":

                        def spending[L, R](
                            left: TypeRep[L], right: TypeRep[R], _: Equal[P.Either[L, R], A]
                        ) -> SomeStageFrom[S]:
                            spends: P.Stage[tuple[P.Either[L, R], int], P.Either[tuple[L, int], R]] = P.stage(
                                spend_fuel
                            )  # ty: ignore[invalid-assignment]
                            taken = pair_of(sum_of(left, right), INT)
                            target = sum_of(pair_of(left, INT), right)
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(spends))

                        return _as_sum(term, first, spending)
                    case _:  # "spend_fuel_nested"

                        def outer[L, E](
                            left: TypeRep[L], exits: TypeRep[E], _: Equal[P.Either[L, E], A]
                        ) -> SomeStageFrom[S]:
                            def inner[M, R](
                                again: TypeRep[M], right: TypeRep[R], __: Equal[P.Either[M, R], E]
                            ) -> SomeStageFrom[S]:
                                fuelled = pair_of(left, INT)
                                spends: P.Stage[
                                    tuple[P.Either[L, P.Either[L, R]], int],
                                    P.Either[tuple[L, int], P.Either[tuple[L, int], R]],
                                ] = P.stage(spend_fuel_nested)  # ty: ignore[invalid-assignment]
                                taken = pair_of(sum_of(left, sum_of(left, right)), INT)
                                target = sum_of(fuelled, sum_of(fuelled, right))
                                return _StageTo(target, _equal_types(term, taken, source).cast_input(spends))

                            return _as_sum(term, exits, inner)

                        return _as_sum(term, first, outer)

            return _as_pair(term, source, of_pair)
        # ------------------------------------------------- of a sum
        case "untag" | "merge_feedbacks" | "regroup_tags" | "assoc_sum" | "undist" | "spread":

            def of_sum[A, B](left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], S]) -> SomeStageFrom[S]:
                match name:
                    case "assoc_sum":

                        def of_nested_left[L, M](
                            inner_left: TypeRep[L], middle: TypeRep[M], _: Equal[P.Either[L, M], A]
                        ) -> SomeStageFrom[S]:
                            nesting: P.Stage[P.Either[P.Either[L, M], B], P.Either[L, P.Either[M, B]]] = P.stage(
                                assoc_sum
                            )  # ty: ignore[invalid-assignment]
                            taken = sum_of(sum_of(inner_left, middle), right)
                            target = sum_of(inner_left, sum_of(middle, right))
                            return _StageTo(target, _equal_types(term, taken, source).cast_input(nesting))

                        return _as_sum(term, left, of_nested_left)
                    case "undist":

                        def of_left_pair[L, Y](
                            item: TypeRep[L], kept: TypeRep[Y], _: Equal[tuple[L, Y], A]
                        ) -> SomeStageFrom[S]:
                            def of_right_pair[R, Z](
                                other: TypeRep[R], __: TypeRep[Z], ___: Equal[tuple[R, Z], B]
                            ) -> SomeStageFrom[S]:
                                gathers: P.Stage[P.Either[tuple[L, Y], tuple[R, Y]], tuple[P.Either[L, R], Y]] = (
                                    P.stage(undist)
                                )  # ty: ignore[invalid-assignment]
                                taken = sum_of(pair_of(item, kept), pair_of(other, kept))
                                target = pair_of(sum_of(item, other), kept)
                                return _StageTo(target, _equal_types(term, taken, source).cast_input(gathers))

                            return _as_pair(term, right, of_right_pair)

                        return _as_pair(term, left, of_left_pair)
                    case "spread":

                        def of_left_list[L](item: TypeRep[L], _: Equal[list[L], A]) -> SomeStageFrom[S]:
                            def of_right_list[R](other: TypeRep[R], __: Equal[list[R], B]) -> SomeStageFrom[S]:
                                spreads: P.Stage[P.Either[list[L], list[R]], list[P.Either[L, R]]] = P.stage(spread)  # ty: ignore[invalid-assignment]
                                taken = sum_of(list_of(item), list_of(other))
                                target = list_of(sum_of(item, other))
                                return _StageTo(target, _equal_types(term, taken, source).cast_input(spreads))

                            return _as_list(term, right, of_right_list)

                        return _as_list(term, left, of_left_list)
                    case "untag":
                        untagged: P.Stage[P.Either[A, A], A] = P.untag()
                        return _StageTo(left, _equal_types(term, sum_of(left, left), source).cast_input(untagged))
                    case "merge_feedbacks":

                        def merging[M, R](
                            again: TypeRep[M], exits: TypeRep[R], _: Equal[P.Either[M, R], B]
                        ) -> SomeStageFrom[S]:
                            merges: P.Stage[P.Either[A, P.Either[A, R]], P.Either[A, R]] = P.stage(merge_feedbacks)  # ty: ignore[invalid-assignment]
                            taken = sum_of(left, sum_of(left, exits))
                            return _StageTo(sum_of(left, exits), _equal_types(term, taken, source).cast_input(merges))

                        return _as_sum(term, right, merging)
                    case _:  # "regroup_tags"

                        def regrouping[L, R](
                            item: TypeRep[L], exits: TypeRep[R], _: Equal[P.Either[L, R], A]
                        ) -> SomeStageFrom[S]:
                            regroups: P.Stage[P.Either[P.Either[L, R], P.Either[L, R]], P.Either[P.Either[L, L], R]] = (
                                P.stage(regroup_tags)
                            )  # ty: ignore[invalid-assignment]
                            both = sum_of(item, exits)
                            target = sum_of(sum_of(item, item), exits)
                            return _StageTo(target, _equal_types(term, sum_of(both, both), source).cast_input(regroups))

                        return _as_sum(term, left, regrouping)

            return _as_sum(term, source, of_sum)
        # ------------------------------------------------- of a list
        case "flatten":

            def of_list[A](item: TypeRep[A], equal: Equal[list[A], S]) -> SomeStageFrom[S]:
                unpacked: P.Stage[list[A], A] = P.flatten()
                return _StageTo(item, equal.cast_input(unpacked))

            return _as_list(term, source, of_list)


# ----------------------------------------------------------------------------- at two types that are known
def stage_at[S, T](term: Term, source: TypeRep[S], target: TypeRep[T]) -> P.Stage[S, T]:
    """The stage of `term` from `source` to `target`; a `TermTypeError` where it ends in another type."""

    def checked[B](reached: TypeRep[B], stage: P.Stage[S, B]) -> P.Stage[S, T]:
        equal = reached.equal(target)
        if equal is None:
            raise TermTypeError(f"`{shown(term)}` gives {reached!r} for {source!r}, not {target!r}")
        return equal.cast_output(stage)

    return built(term, source).opened_by(checked)


def target_of(term: Term, source: SomeTypeRep) -> SomeTypeRep:
    """The type of the outputs of `term` for inputs of `source`."""

    def from_source[S](item_type: TypeRep[S]) -> SomeTypeRep:
        def reached[T](target: TypeRep[T], _: P.Stage[S, T]) -> SomeTypeRep:
            return target

        return built(term, item_type).opened_by(reached)

    return source.opened_by(from_source)
