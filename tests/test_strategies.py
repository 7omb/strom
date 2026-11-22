"""Tests of the generated pipelines of `strategies`: the bounds of their outputs per input, and what `stages`
and `maps` draw."""

import re
from collections.abc import Callable
from contextlib import suppress

import pytest
from helpers import collect_inline, meaning
from hypothesis import given
from items import INT, list_of, pair_of, sum_of
from strategies import (
    DISTINCT_INPUTS,
    TypedTerm,
    back_to_int,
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
    maps,
    product_of,
    right_of,
    route_of,
    second_of,
    snd_of,
    stage_of,
    stages,
    swap_of,
    tag_by_digest_of,
    untag_of,
    via_pair,
    via_sum,
    where_of,
)
from term_stages import TermTypeError
from terms import MAX_OUTPUTS, Plumbing

import strom as P


def output_bound(stage: P.Stage[int, int]) -> int:
    # every input: a stage reaches its bound on a few only (`at_most_three` emits three for 3 mod 4)
    return max(len(meaning(stage, [item])) for item in range(-100, 101))


ONE_TO_THREE: TypedTerm[int, int] = TypedTerm(Plumbing("at_most_three"))  # `helpers.at_most_three`
PAIRS = via_pair(product_of(ONE_TO_THREE, ONE_TO_THREE, buffer_size=1))


# each case gives more outputs than a wrong rule would allow (the larger bound for a product or a chain, the
# smaller for a route, the loop's without the second application)
@pytest.mark.parametrize(
    ("typed_term", "expected"),
    [
        (PAIRS, 9),
        (chain_of(PAIRS, ONE_TO_THREE), 11),
        (via_pair(first_of(PAIRS)), 9),
        (via_pair(second_of(PAIRS)), 9),
        (via_sum(route_of(PAIRS, ONE_TO_THREE, buffer_size=1)), 9),
        (back_to_int(gather_of(PAIRS, concurrency=1, buffer_size=1)), 1),
        (loop_of(PAIRS, concurrency=1, buffer_size=1), 15),
    ],
    ids=["product", "chain", "first", "second", "route", "gather", "loop"],
)
def test_bounds_cover_the_outputs_of_each_combination(typed_term: TypedTerm[int, int], expected: int) -> None:
    assert output_bound(stage_of(typed_term, INT, INT)) == expected <= typed_term.max_outputs


# ------------------------------------------------------------------ the types that a constructor states
# The types of a `TypedTerm` are phantoms, so only a build shows that a constructor states those of its node:
# `stage_of` takes the representations of the stated types, which the checkers hold it to, and raises for a node of
# other types.
PAIR, SUM, LIST = pair_of(INT, INT), sum_of(INT, INT), list_of(INT)
TO_LIST = leaf_of(INT, LIST, 1, "some", "event loop", 1, 1)
TO_SUM = leaf_of(PAIR, SUM, 2, "one", "io list", 2, 1)
ON_PAIRS = leaf_of(PAIR, PAIR, 3, "one", "async", 2, 1)
# annotated: mypy infers no type for what passes a lifted stage from the representations of `stage_of`
type Tagged = P.Either[int, int]
ON_FIRST: TypedTerm[tuple[int, Tagged], tuple[list[int], Tagged]] = first_of(TO_LIST)
ON_SECOND: TypedTerm[tuple[Tagged, int], tuple[Tagged, list[int]]] = second_of(TO_LIST)
ON_LEFT: TypedTerm[P.Either[int, Tagged], P.Either[list[int], Tagged]] = left_of(TO_LIST)
ON_RIGHT: TypedTerm[P.Either[Tagged, int], P.Either[Tagged, list[int]]] = right_of(TO_LIST)

CONSTRUCTED: dict[str, Callable[[], object]] = {
    "leaf_of": lambda: stage_of(TO_SUM, PAIR, SUM),
    "where_of": lambda: stage_of(where_of(SUM, 4), SUM, SUM),
    "identity_of": lambda: stage_of(identity_of(PAIR), PAIR, PAIR),
    "duplicate_of": lambda: stage_of(duplicate_of(SUM), SUM, pair_of(SUM, SUM)),
    "tag_by_digest_of": lambda: stage_of(tag_by_digest_of(PAIR), PAIR, sum_of(PAIR, PAIR)),
    "untag_of": lambda: stage_of(untag_of(LIST), sum_of(LIST, LIST), LIST),
    "swap_of": lambda: stage_of(swap_of(INT, LIST), pair_of(INT, LIST), pair_of(LIST, INT)),
    "fst_of": lambda: stage_of(fst_of(INT, LIST), pair_of(INT, LIST), INT),
    "snd_of": lambda: stage_of(snd_of(INT, LIST), pair_of(INT, LIST), LIST),
    "flatten_of": lambda: stage_of(flatten_of(SUM), list_of(SUM), SUM),
    "chain_of": lambda: stage_of(chain_of(ON_PAIRS, TO_SUM), PAIR, SUM),
    "first_of": lambda: stage_of(ON_FIRST, pair_of(INT, SUM), pair_of(LIST, SUM)),
    "second_of": lambda: stage_of(ON_SECOND, pair_of(SUM, INT), pair_of(SUM, LIST)),
    "product_of": lambda: stage_of(product_of(TO_LIST, TO_SUM, 1), pair_of(INT, PAIR), pair_of(LIST, SUM)),
    "left_of": lambda: stage_of(ON_LEFT, sum_of(INT, SUM), sum_of(LIST, SUM)),
    "right_of": lambda: stage_of(ON_RIGHT, sum_of(SUM, INT), sum_of(SUM, LIST)),
    "route_of": lambda: stage_of(route_of(TO_LIST, TO_SUM, 1), sum_of(INT, PAIR), sum_of(LIST, SUM)),
    "gather_of": lambda: stage_of(gather_of(TO_SUM, 1, 1), PAIR, list_of(SUM)),
    "loop_of": lambda: stage_of(loop_of(ON_PAIRS, 1, 1), PAIR, PAIR),
    "back_to_int": lambda: stage_of(back_to_int(TO_SUM), PAIR, INT),
    "via_pair": lambda: stage_of(via_pair(TO_SUM), INT, INT),
    "via_sum": lambda: stage_of(via_sum(route_of(TO_LIST, TO_LIST, 1)), INT, INT),
}


@pytest.mark.parametrize("constructor", CONSTRUCTED)
def test_a_constructor_states_the_types_of_its_node(constructor: str) -> None:
    CONSTRUCTED[constructor]()  # a `TermTypeError` else


def test_a_term_of_other_types_than_it_states_is_rejected_when_it_is_built() -> None:
    forged: TypedTerm[int, int] = TypedTerm(Plumbing("duplicate"))
    with pytest.raises(TermTypeError, match=re.escape("`duplicate` gives (int, int) for int, not int")):
        stage_of(forged, INT, INT)


@given(stages())
def test_generated_stages_keep_the_bound_of_outputs(stage: P.Stage[int, int]) -> None:
    assert output_bound(stage) <= MAX_OUTPUTS


@given(stages(failing=True))
def test_generated_stages_with_failing_leaves_keep_the_bound_of_outputs(stage: P.Stage[int, int]) -> None:
    for item in range(16):
        with suppress(ExceptionGroup):  # a failing leaf
            assert len(meaning(stage, [item])) <= MAX_OUTPUTS


@given(maps(), DISTINCT_INPUTS)
def test_maps_give_one_output_per_input(stage: P.Stage[int, int], items: list[int]) -> None:
    assert len(meaning(stage, items)) == len(items)


@given(stages(), DISTINCT_INPUTS)
def test_stages_fail_only_when_asked_for_failing_leaves(stage: P.Stage[int, int], items: list[int]) -> None:
    meaning(stage, items)


@given(stages(ordered=True), DISTINCT_INPUTS)
def test_ordered_stages_give_the_reference_order_on_the_inline_backend(
    stage: P.Stage[int, int], items: list[int]
) -> None:
    assert collect_inline(stage, items) == meaning(stage, items)
