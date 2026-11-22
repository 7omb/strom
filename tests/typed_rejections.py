"""Compositions of generated stages that the type checkers must reject: what the types of `strategies`,
`typed_stages` and the builder of terms (`term_stages`) are for. Nothing calls these functions.
Each wrong statement carries the ignore comments of the checkers that report it, and a checker fails on a
comment it does not need, so `make type` fails when one of them stops rejecting a statement, and when pyright
starts to reject one of those it misses today, which then gets its comment
(`.claude/rules/typing-generic-stages.md`)."""

from hash_leaves import HashLeaf
from hypothesis import strategies as st
from items import INT, Equal, TypeRep, list_of, pair_of
from strategies import (
    TypedTerm,
    chain_of,
    first_of,
    gather_of,
    loop_of,
    product_of,
    route_of,
    stage_of,
    via_pair,
    via_sum,
)
from term_stages import assoc_right
from typed_stages import cast_output, typed_stages

import strom as P

type OnInts = TypedTerm[int, int]


# ----------------------------------------------------------------------------- the pipelines on ints
def a_route_between_pairs(inner: OnInts) -> OnInts:
    return via_pair(route_of(inner, inner, 1))  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def a_lifting_between_tagged_items(inner: OnInts) -> OnInts:
    return via_sum(first_of(inner))  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def a_pair_into_a_stage_on_ints(pairs: TypedTerm[tuple[int, int], tuple[int, int]], inner: OnInts) -> object:
    return chain_of(pairs, inner)  # type: ignore[misc]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def a_loop_whose_body_changes_the_type(inner: OnInts) -> object:
    return loop_of(gather_of(inner, 1, 1), 1, 1)  # type: ignore[misc]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


# ----------------------------------------------------------------------------- the pipelines between drawn types
def the_branches_of_a_product_crossed[A, B, C, D](
    first: TypedTerm[A, C], second: TypedTerm[B, D]
) -> TypedTerm[tuple[A, B], tuple[C, D]]:
    return product_of(second, first, 1)  # type: ignore[arg-type]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]


def a_lifting_without_evidence[A, B, C, D](
    inner: TypedTerm[A, C], _: TypeRep[B], __: TypeRep[D]
) -> TypedTerm[tuple[A, B], tuple[C, D]]:
    return first_of(inner)  # type: ignore[return-value]  # ty: ignore[invalid-return-type]


def a_chain_through_two_types[A, B, C, D](head: TypedTerm[A, C], tail: TypedTerm[B, D]) -> TypedTerm[A, D]:
    return chain_of(head, tail)  # type: ignore[misc]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def evidence_the_wrong_way[A, B, C](equal: Equal[A, C], typed_term: TypedTerm[B, C]) -> TypedTerm[B, A]:
    return cast_output(equal, typed_term)  # type: ignore[misc, arg-type]  # pyright: ignore[reportReturnType, reportArgumentType]  # ty: ignore[invalid-return-type, invalid-argument-type]


def a_stage_of_other_types_than_its_representations() -> st.SearchStrategy[P.Stage[tuple[int, int], int]]:
    return typed_stages(pair_of(INT, INT), list_of(INT))  # type: ignore[arg-type]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]


# ----------------------------------------------------------------------------- the builder of terms
def a_nested_pair_regrouped_at_other_types[L, M, B]() -> P.Stage[tuple[tuple[L, M], B], tuple[L, tuple[B, M]]]:
    return P.stage(assoc_right)  # type: ignore[arg-type]  # pyright: ignore[reportReturnType]


def a_mapped_function_that_is_not_retyped_to_its_source[S, A, X, B](
    _: Equal[tuple[A, X], S], on_first: P.Stage[tuple[A, X], tuple[B, X]]
) -> P.Stage[S, tuple[B, X]]:
    return on_first  # type: ignore[return-value]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]


def a_function_on_each_item_as_one_on_the_list[A, B](leaf: HashLeaf[A, B]) -> P.Stage[list[A], list[B]]:
    return P.stage(leaf.on_loop)  # type: ignore[arg-type]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]


def a_term_at_types_that_it_does_not_state(typed_term: TypedTerm[int, tuple[int, int]]) -> P.Stage[int, int]:
    return stage_of(typed_term, INT, INT)  # type: ignore[arg-type]  # pyright: ignore[reportReturnType, reportArgumentType]  # ty: ignore[invalid-return-type, invalid-argument-type]


def a_built_chain_through_two_types[S, M, N, T](head: P.Stage[S, M], tail: P.Stage[N, T]) -> P.Stage[S, T]:
    return head | tail  # type: ignore[operator]  # ty: ignore[unsupported-operator]


def a_lifted_stage_that_is_not_retyped_to_its_source[S, A, X, B](
    _: Equal[tuple[A, X], S], stage: P.Stage[A, B]
) -> P.Stage[S, tuple[B, X]]:
    on_first: P.Stage[tuple[A, X], tuple[B, X]] = P.first(stage)
    return on_first  # type: ignore[return-value]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]


def a_built_loop_whose_body_feeds_another_type_back[S, A, B](body: P.Stage[S, P.Either[A, B]]) -> P.Stage[S, B]:
    return P.loop(body)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def a_built_stage_at_a_target_without_evidence[S, B, T](stage: P.Stage[S, B], _: TypeRep[T]) -> P.Stage[S, T]:
    return stage  # type: ignore[return-value]  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-return-type]
