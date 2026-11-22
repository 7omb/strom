"""Generated pipelines (Hypothesis) on ints: 1:1 stages (`maps`) and 1:0..n stages (`stages`, at most
`MAX_OUTPUTS` per input), nested arbitrarily, with generated concurrency and buffer sizes. Their leaves are hash
leaves (`hash_leaves`). Shrinking reduces a failure to a minimal pipeline.

A generator makes a term (`terms`), and the stage of the term is built at the end (`stage_of`). The term has
the types of its items for the checkers only (`TypedTerm`), and the constructors of such terms stand here once
(`chain_of`, `first_of`, ...): the pipelines of more types (`typed_stages`) are made of them too. A pipeline on
ints goes through a pair, a sum or a list and back to an int at once (`via_pair`, `via_sum`, `back_to_int`)."""

from dataclasses import dataclass
from typing import Generic, TypeVar

from hash_leaves import FAN_OUTS, LEAF_KINDS, FanOut, LeafKind, next_leaf_number
from hypothesis import assume
from hypothesis import strategies as st
from items import INT, TypeRep
from term_stages import stage_at
from terms import MAX_OUTPUTS, Chain, Gather, Leaf, Lifted, Loop, Plumbing, Product, Route, Term, Where, output_bound

import strom as P

BUFFER = st.sampled_from([1, 2, 10])
IN_FLIGHT = st.sampled_from([1, 2, 10])

# Explicit variance, that of a stage: mypy takes a generic NamedTuple for invariant, pyright and ty a frozen
# dataclass with PEP 695 parameters.
_S = TypeVar("_S", contravariant=True)
_T = TypeVar("_T", covariant=True)


@dataclass(frozen=True)
class TypedTerm(Generic[_S, _T]):
    """The term of a generated stage from `_S` to `_T`. The two types are phantoms, which only the checkers
    see: a constructor below states them for the node it makes, and `stage_of` holds the term to them when it
    builds the stage."""

    term: Term

    @property
    def max_outputs(self) -> int:
        """The most outputs that the stage gives per input."""
        return output_bound(self.term)


def stage_of[S, T](typed_term: TypedTerm[S, T], source: TypeRep[S], target: TypeRep[T]) -> P.Stage[S, T]:
    """The stage of a generated term, at the types that it states; a `term_stages.TermTypeError` where the
    term has other ones."""
    return stage_at(typed_term.term, source, target)


# ------------------------------------------------------------------ the constructors, with the types of their items
# Each makes a node and nothing else; a representation that a constructor takes is there for the checkers.
def leaf_of[S, T](
    source: TypeRep[S],
    target: TypeRep[T],
    salt: int,
    fan_out: FanOut,
    kind: LeafKind,
    concurrency: int,
    buffer_size: int,
) -> TypedTerm[S, T]:
    """A new hash leaf from items of `source`, which the term gets from what is in front of it."""
    return TypedTerm(Leaf(next_leaf_number(), target, salt, fan_out, kind, concurrency, buffer_size))


def where_of[T](item_type: TypeRep[T], salt: int) -> TypedTerm[T, T]:
    return TypedTerm(Where(next_leaf_number(), salt))


def identity_of[T](item_type: TypeRep[T]) -> TypedTerm[T, T]:
    return TypedTerm(Plumbing("identity"))


def duplicate_of[T](item_type: TypeRep[T]) -> TypedTerm[T, tuple[T, T]]:
    return TypedTerm(Plumbing("duplicate"))


def tag_by_digest_of[T](item_type: TypeRep[T]) -> TypedTerm[T, P.Either[T, T]]:
    """Tags an item of any type by the parity of its digest."""
    return TypedTerm(Plumbing("tag_by_digest"))


def untag_of[T](item_type: TypeRep[T]) -> TypedTerm[P.Either[T, T], T]:
    return TypedTerm(Plumbing("untag"))


def swap_of[A, B](first: TypeRep[A], second: TypeRep[B]) -> TypedTerm[tuple[A, B], tuple[B, A]]:
    return TypedTerm(Plumbing("swap"))


def fst_of[A, B](first: TypeRep[A], second: TypeRep[B]) -> TypedTerm[tuple[A, B], A]:
    return TypedTerm(Plumbing("fst"))


def snd_of[A, B](first: TypeRep[A], second: TypeRep[B]) -> TypedTerm[tuple[A, B], B]:
    return TypedTerm(Plumbing("snd"))


def flatten_of[T](item: TypeRep[T]) -> TypedTerm[list[T], T]:
    return TypedTerm(Plumbing("flatten"))


def chain_of[A, M, B](head: TypedTerm[A, M], tail: TypedTerm[M, B]) -> TypedTerm[A, B]:
    """A chain of the two as `|` builds it: a head or a tail that is a chain stays a nested one."""
    return TypedTerm(Chain((head.term, tail.term)))


def first_of[A, B, X](inner: TypedTerm[A, B]) -> TypedTerm[tuple[A, X], tuple[B, X]]:
    return TypedTerm(Lifted("first", inner.term))


def second_of[A, B, X](inner: TypedTerm[A, B]) -> TypedTerm[tuple[X, A], tuple[X, B]]:
    return TypedTerm(Lifted("second", inner.term))


def product_of[A, B, C, D](
    left: TypedTerm[A, B], right: TypedTerm[C, D], buffer_size: int
) -> TypedTerm[tuple[A, C], tuple[B, D]]:
    """Every output of `left` paired with every one of `right`."""
    return TypedTerm(Product(left.term, right.term, buffer_size))


def left_of[A, B, X](inner: TypedTerm[A, B]) -> TypedTerm[P.Either[A, X], P.Either[B, X]]:
    return TypedTerm(Lifted("left", inner.term))


def right_of[A, B, X](inner: TypedTerm[A, B]) -> TypedTerm[P.Either[X, A], P.Either[X, B]]:
    return TypedTerm(Lifted("right", inner.term))


def route_of[A, B, C, D](
    left: TypedTerm[A, B], right: TypedTerm[C, D], buffer_size: int
) -> TypedTerm[P.Either[A, C], P.Either[B, D]]:
    return TypedTerm(Route(left.term, right.term, buffer_size))


def gather_of[A, B](inner: TypedTerm[A, B], concurrency: int, buffer_size: int) -> TypedTerm[A, list[B]]:
    return TypedTerm(Gather(inner.term, concurrency, buffer_size))


def loop_of[A](inner: TypedTerm[A, A], concurrency: int, buffer_size: int) -> TypedTerm[A, A]:
    """A loop whose body applies `inner`, which keeps the type of its items, and feeds the item back at most
    once: the body applies the stage again to each output it feeds back. An item gets the number of its
    feedbacks in front of the loop (`term_stages.with_depth`), and the body counts it down
    (`term_stages.count_down`)."""
    body = Chain((Lifted("first", inner.term), Plumbing("count_down")))
    return TypedTerm(Chain((Plumbing("with_depth"), Loop(body, concurrency, buffer_size))))


@st.composite
def within_bound[I, O](draw: st.DrawFn, generated: st.SearchStrategy[TypedTerm[I, O]]) -> TypedTerm[I, O]:
    typed_term = draw(generated)
    # not `filter`: its retries raise a HypothesisWarning (docs/decisions/generated-stages.md)
    assume(typed_term.max_outputs <= MAX_OUTPUTS)
    return typed_term


# ------------------------------------------------------------------ from an int and back
# What leads into a combinator and back to an int tells apart what the combinator must not mix up: the pair has
# two different elements, and the digest differs for a pair swapped, for the other tag, and for other items or
# another length of a list (`docs/decisions/generated-stages.md`).
type OnInts = TypedTerm[int, int]

_SKEWED: OnInts = TypedTerm(Plumbing("skewed"))
# each int with another one made of it: a pair whose elements differ
_PAIRED: TypedTerm[int, tuple[int, int]] = chain_of(duplicate_of(INT), second_of(_SKEWED))
_TAGGED = tag_by_digest_of(INT)
_DIGESTED: TypedTerm[object, int] = TypedTerm(Plumbing("digested"))


def back_to_int[I](inner: TypedTerm[I, object]) -> TypedTerm[I, int]:
    """`inner` with each output as one int, its digest."""
    return chain_of(inner, _DIGESTED)


def via_pair(inner: TypedTerm[tuple[int, int], object]) -> OnInts:
    """`inner`, a stage between pairs of ints, as a stage on ints."""
    return back_to_int(chain_of(_PAIRED, inner))


def via_sum(inner: TypedTerm[P.Either[int, int], object]) -> OnInts:
    """`inner`, a stage between tagged ints, as a stage on ints, which are tagged by parity."""
    return back_to_int(chain_of(_TAGGED, inner))


def hash_leaf(salt: int, fan_out: FanOut, kind: LeafKind, concurrency: int, buffer_size: int) -> P.Stage[int, int]:
    return stage_of(_leaf(salt, fan_out, kind, concurrency, buffer_size), INT, INT)


# ------------------------------------------------------------------ the pipelines on ints
# `st.builds` takes these functions on ints, which call the constructors at their types.
def _leaf(salt: int, fan_out: FanOut, kind: LeafKind, concurrency: int, buffer_size: int) -> OnInts:
    return leaf_of(INT, INT, salt, fan_out, kind, concurrency, buffer_size)


def _where(salt: int) -> OnInts:
    return where_of(INT, salt)


def _chain(head: OnInts, tail: OnInts) -> OnInts:
    return chain_of(head, tail)


def _first(inner: OnInts) -> OnInts:
    return via_pair(first_of(inner))


def _second(inner: OnInts) -> OnInts:
    return via_pair(second_of(inner))


def _product(left: OnInts, right: OnInts, buffer_size: int) -> OnInts:
    return via_pair(product_of(left, right, buffer_size))


def _route(left: OnInts, right: OnInts, buffer_size: int) -> OnInts:
    return via_sum(route_of(left, right, buffer_size))


def _gather(inner: OnInts, concurrency: int, buffer_size: int) -> OnInts:
    return back_to_int(gather_of(inner, concurrency, buffer_size))


def _loop(inner: OnInts, concurrency: int, buffer_size: int) -> OnInts:
    return loop_of(inner, concurrency, buffer_size)


def _terms(fan_outs: list[FanOut], ordered: bool, one_to_one: bool) -> st.SearchStrategy[OnInts]:
    salts = st.integers(0, 2**20)
    leaf = st.builds(
        _leaf,
        salts,
        st.sampled_from(fan_outs),
        st.sampled_from(LEAF_KINDS),
        st.just(1) if ordered else st.sampled_from([1, 2, 4]),
        BUFFER,
    )
    plumbing = [st.just(identity_of(INT))]
    if not one_to_one:
        plumbing.append(st.builds(_where, salts))
        if ordered:  # the products of an ordered pipeline are those of its 1:1 parts
            plumbing.append(_terms(["one"], ordered=True, one_to_one=True))

    def combined(inner: st.SearchStrategy[OnInts]) -> st.SearchStrategy[OnInts]:
        options = [st.builds(_chain, inner, inner), st.builds(_first, inner), st.builds(_second, inner)]
        if one_to_one or not ordered:  # a product of 1:1 branches at a concurrency of 1 keeps the order
            options.append(st.builds(_product, inner, inner, BUFFER))
        if not ordered:  # route, gather and loop emit as their parts deliver
            options.append(st.builds(_route, inner, inner, BUFFER))
            # 1:1 for a 1:1 part: a gather gives one list, a loop feeds an item back at most once
            options.append(st.builds(_gather, inner, IN_FLIGHT, BUFFER))
            options.append(st.builds(_loop, inner, IN_FLIGHT, BUFFER))
        return within_bound(st.one_of(*options))

    # eight leaves of ten are hash leaves
    leaves = st.one_of(*[leaf] * 8, *plumbing)
    return st.recursive(leaves, combined, max_leaves=6)


def _stages(fan_outs: list[FanOut], ordered: bool, one_to_one: bool) -> st.SearchStrategy[P.Stage[int, int]]:
    return _terms(fan_outs, ordered, one_to_one).map(lambda typed_term: stage_of(typed_term, INT, INT))


def stages(ordered: bool = False, failing: bool = False) -> st.SearchStrategy[P.Stage[int, int]]:
    """1:0..n pipelines: hash leaves, `P.where` and `P.identity`, chained and nested in `first`, `second`,
    `product`, `route`, `gather` and `loop`, with at most `MAX_OUTPUTS` per input.

    `ordered`: every step has a concurrency of 1 and no part emits as its parts deliver, so a run gives the
    reference order. `failing`: with leaves that fail; about one example in 50 on `DISTINCT_INPUTS` fails then."""
    return _stages(FAN_OUTS if failing else [fan_out for fan_out in FAN_OUTS if fan_out != "fail"], ordered, False)


def maps(ordered: bool = False) -> st.SearchStrategy[P.Stage[int, int]]:
    """1:1 pipelines: one output per input, and none fails. They are made as those of `stages`, of leaves with
    one output and without `P.where`."""
    return _stages(["one"], ordered, True)


# for the tests of what holds for every pipeline: many distinct inputs, so that the leaves' hashes differ
DISTINCT_INPUTS = st.lists(st.integers(0, 2**32 - 1), min_size=1, max_size=20, unique=True)

INPUTS = st.lists(st.integers(-20, 20), max_size=40)
# for runs: about a third of the generated INPUTS were empty, and a run without inputs agrees trivially
# (`test_runs_without_inputs` in `interpreters/test_streaming.py` covers that case)
NONEMPTY_INPUTS = st.lists(st.integers(-20, 20), min_size=1, max_size=40)
