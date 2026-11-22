"""Tests of the items of the generated pipelines (`items.py`): the items of a type, their digests, and the
representations of the types."""

from typing import override

import pytest
from hypothesis import given
from hypothesis import strategies as st
from items import (
    INT,
    Cases,
    Equal,
    SomeTypeRep,
    TypeRep,
    canonical,
    digest,
    list_of,
    pair_of,
    some_list,
    some_pair,
    some_sum,
    sum_of,
)
from typed_stages import TYPES

import strom as P

SEEDS = st.integers(0, 2**32 - 1)


@pytest.mark.parametrize("item_type", TYPES, ids=repr)
@given(SEEDS)
def test_an_inhabitant_has_its_type(item_type: SomeTypeRep, seed: int) -> None:
    def check[T](representation: TypeRep[T]) -> None:
        item = representation.inhabitant(seed)
        assert representation.holds(item)
        assert digest(item) == digest(canonical(item))

    item_type.opened_by(check)


@given(st.integers())
def test_an_int_is_its_digest_and_its_inhabitant(item: int) -> None:
    assert digest(item) == item == INT.inhabitant(item)


def test_a_type_holds_its_items_only() -> None:
    assert not pair_of(INT, INT).holds([1, 2])  # a list of two is no pair
    assert not list_of(INT).holds((1, 2))
    assert not sum_of(INT, INT).holds(P.Left((1, 2)))
    assert sum_of(INT, pair_of(INT, INT)).holds(P.Right((1, 2)))
    assert list_of(pair_of(INT, INT)).holds([])


def test_a_digest_tells_pairs_tags_and_lists_apart_and_ignores_the_order_of_a_list() -> None:
    assert digest((1, 2)) != digest((2, 1))
    assert digest(P.Left(1)) != digest(P.Right(1)) != digest(1)
    assert digest([1, 2]) == digest([2, 1]) != digest([1, 2, 2])
    assert digest([(1, 2), (3, 4)]) != digest([(1, 4), (3, 2)])
    assert canonical(([3, 1, 2], P.Left([2, 1]))) == ([1, 2, 3], P.Left([1, 2]))


# ----------------------------------------------------------------------------- representations
class Described[T](Cases[T, str]):
    """The shape of a type and its parts, in words."""

    @override
    def int_(self, equal: Equal[int, T]) -> str:
        return "an int"

    @override
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], T]) -> str:
        return f"a pair of {first} and {second}"

    @override
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], T]) -> str:
        return f"a sum of {left} and {right}"

    @override
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], T]) -> str:
        return f"a list of {item}"


def test_match_gives_the_case_of_a_shape_the_parts_of_the_type() -> None:
    assert INT.match(Described()) == "an int"
    assert pair_of(INT, list_of(INT)).match(Described()) == "a pair of int and [int]"
    assert sum_of(pair_of(INT, INT), INT).match(Described()) == "a sum of (int, int) and int"
    assert list_of(sum_of(INT, INT)).match(Described()) == "a list of (int + int)"


def test_equal_representations_are_one_type_and_others_have_no_evidence() -> None:
    pairs, built_again, swapped = pair_of(INT, list_of(INT)), pair_of(INT, list_of(INT)), pair_of(list_of(INT), INT)
    assert pairs.equal(built_again) is not None
    assert pairs.equal(swapped) is None
    assert INT.equal(list_of(INT)) is None
    with pytest.raises(ValueError, match="is not"):
        Equal(pairs, swapped)


def test_evidence_retypes_a_stage_and_leaves_it_as_it_is() -> None:
    lists: P.Stage[list[int], list[int]] = P.identity()
    equal = list_of(INT).equal(list_of(INT))
    assert equal is not None
    assert equal.cast_output(lists) is lists
    assert equal.cast_input(lists) is lists


def test_types_that_are_not_known_statically_make_the_types_of_their_representations() -> None:
    kinds: list[SomeTypeRep] = [INT, list_of(INT)]
    assert some_pair(kinds[0], kinds[1]) == pair_of(INT, list_of(INT))
    assert some_sum(kinds[1], kinds[0]) == sum_of(list_of(INT), INT)
    assert some_list(some_pair(kinds[0], kinds[0])) == list_of(pair_of(INT, INT))


def test_types_are_alike_by_their_shape() -> None:
    assert pair_of(INT, INT).alike(pair_of(list_of(INT), INT))
    assert not pair_of(INT, INT).alike(sum_of(INT, INT))
    assert [item_type for item_type in TYPES if item_type.alike(INT)] == [INT]
