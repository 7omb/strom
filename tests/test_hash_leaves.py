"""Tests of the hash leaves (`hash_leaves.py`): their items at a target type, in every kind of step, the check
of their inputs against their source type, and the record of their calls."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import cast

import pytest
from hash_leaves import (
    LEAF_KINDS,
    AboveLimit,
    CallEnded,
    CallEvent,
    CallStarted,
    CallTotals,
    FanOut,
    HashLeaf,
    LeafCall,
    LeafKind,
    LeafNumber,
    leaf_stage,
    recorded,
    totals_of,
    where_stage,
)
from helpers import Failure, meaning
from items import INT, Digest, SomeTypeRep, TypeRep, digest, list_of, mix, pair_of, sum_of
from term_stages import is_odd_item, with_depth

import strom as P

NESTED = list_of(sum_of(INT, pair_of(INT, INT)))  # a type with a part of every kind
TARGETS: list[SomeTypeRep] = [INT, NESTED]
LEAF, OTHER_LEAF = LeafNumber(0), LeafNumber(1)


def outcome[I](stage: P.Stage[I, object], item: I) -> str:
    """The outputs of `stage` for `item`, or its failure."""
    try:
        return repr(sorted(map(repr, meaning(stage, [item]))))
    except ExceptionGroup as failed:
        return repr(failed.exceptions)


@pytest.mark.parametrize("target", TARGETS, ids=repr)
@pytest.mark.parametrize("fan_out", ["one", "some", "keep", "fail"])
def test_a_hash_leaf_gives_the_same_items_in_every_kind(fan_out: FanOut, target: SomeTypeRep) -> None:
    def outcomes_by_kind[T](target_type: TypeRep[T]) -> dict[LeafKind, list[str]]:
        def outcomes(leaf_kind: LeafKind) -> list[str]:
            stage = leaf_stage(LEAF, INT, target_type, 7, fan_out, leaf_kind, concurrency=2, buffer_size=1)
            return [outcome(stage, item) for item in range(64)]

        return {leaf_kind: outcomes(leaf_kind) for leaf_kind in LEAF_KINDS}

    by_kind = target.opened_by(outcomes_by_kind)
    assert all(outcomes == by_kind["event loop"] for outcomes in by_kind.values())
    assert len(set(by_kind["event loop"])) > 2  # the items differ: a hash of each


def test_the_fan_outs_of_a_hash_leaf() -> None:
    num_outputs = {
        fan_out: {len(HashLeaf(LEAF, 7, fan_out, 1, INT, INT).outputs(item)) for item in range(64) if mix(item, 7) % 16}
        for fan_out in ("one", "some", "keep", "fail")
    }
    assert num_outputs == {"one": {1}, "some": {0, 1, 2, 3}, "keep": {0, 1}, "fail": {1}}
    failing = [item for item in range(64) if mix(item, 7) % 16 == 0]
    assert failing
    with pytest.raises(Failure):
        HashLeaf(LEAF, 7, "fail", 1, INT, INT).outputs(failing[0])


@pytest.mark.parametrize("fan_out", ["one", "some", "keep", "fail"])
def test_the_items_of_a_hash_leaf_do_not_show_what_its_hash_decided(fan_out: FanOut) -> None:
    """Both tags follow a leaf of every fan-out, so that a route behind it takes both branches: at an int, which
    `tag_by_digest` tags by its parity and a generated loop feeds back by it, and at a sum, whose tag the leaf
    gives."""
    items = [item for item in range(64) if mix(item, 7) % 16]  # those that a failing leaf gives an item for
    ints = [out for item in items for out in HashLeaf(LEAF, 7, fan_out, 1, INT, INT).outputs(item)]
    tagged = [out for item in items for out in HashLeaf(LEAF, 7, fan_out, 1, INT, sum_of(INT, INT)).outputs(item)]
    assert {is_odd_item(out) for out in ints} == {False, True}
    assert {depth for out in ints for _, depth in with_depth(out)} == {0, 1}
    assert {isinstance(out, P.Left) for out in tagged} == {False, True}


def test_a_hash_leaf_takes_an_item_of_its_source_by_its_digest_and_gives_items_of_its_target() -> None:
    target = pair_of(INT, list_of(INT))
    from_ints = HashLeaf(LEAF, 7, "some", 1, INT, target)
    from_lists = HashLeaf(LEAF, 7, "some", 1, list_of(INT), target)
    from_pairs = HashLeaf(LEAF, 7, "some", 1, pair_of(INT, INT), target)
    from_sums = HashLeaf(LEAF, 7, "some", 1, list_of(sum_of(INT, INT)), target)
    outputs = [
        from_ints.outputs(3),
        from_pairs.outputs((1, 2)),
        from_lists.outputs([1, 2]),
        from_sums.outputs([P.Right(1), P.Left(2)]),
    ]
    assert all(target.holds(out) for outs in outputs for out in outs)
    assert any(outputs)
    # the digest alone decides: an int that is the digest of a list gives what the list gives
    assert from_lists.outputs([1, 2]) == from_ints.outputs(digest([1, 2]))
    assert from_lists.outputs([2, 1]) == from_lists.outputs([1, 2]) != from_pairs.outputs((1, 2))  # a list is a bag


def not_of[S](item_type: TypeRep[S], item: object) -> S:
    """`item`, which is no item of `item_type`, typed as one: what a wrong stage before a leaf gives it."""
    assert not item_type.holds(item)
    return cast("S", item)


def test_a_hash_leaf_fails_for_an_input_that_is_not_of_its_source_type() -> None:
    source = sum_of(INT, pair_of(INT, INT))
    leaf = HashLeaf(LEAF, 7, "one", 1, source, INT)
    wrong = not_of(source, P.Left((1, 2)))  # a pair under the tag of the ints
    for call in (leaf.outputs, leaf.on_loop, leaf.in_pool, leaf.as_one_item, leaf.keeps, leaf.lazily):
        with pytest.raises(TypeError, match="leaf 0 of"):
            call(wrong)
    with pytest.raises(TypeError, match="leaf 0 of"):
        leaf.asynchronously(wrong)
    assert leaf.outputs(P.Right((1, 2))) == leaf.outputs(P.Right((1, 2)))  # an item of the source passes


@pytest.mark.parametrize("kind", LEAF_KINDS)
def test_a_stage_of_a_hash_leaf_fails_with_a_type_error_for_a_wrong_input(kind: LeafKind) -> None:
    """Not with the user's `Failure`: the properties of a run take a `TypeError` for a bug."""
    source = pair_of(INT, INT)
    stage = leaf_stage(LEAF, source, INT, 7, "one", kind, concurrency=2, buffer_size=1)
    with pytest.raises(ExceptionGroup) as failed:
        meaning(stage, [(1, 2), not_of(source, [1, 2])])
    assert [type(error) for error in failed.value.exceptions] == [TypeError]
    with pytest.raises(ExceptionGroup):
        meaning(where_stage(LEAF, source, 7), [not_of(source, 3)])


def test_two_stages_of_one_leaf_number_count_their_calls_together() -> None:
    """A term that is built twice gives one leaf, so that the calls of its two stages compare."""
    one = leaf_stage(LEAF, INT, INT, 7, "one", "event loop", concurrency=1, buffer_size=1)
    same = leaf_stage(LEAF, INT, INT, 7, "one", "io list", concurrency=2, buffer_size=1)
    other = leaf_stage(OTHER_LEAF, INT, INT, 7, "one", "event loop", concurrency=1, buffer_size=1)
    with recorded() as calls:
        meaning(one, [5])
        meaning(same, [5])
        meaning(other, [5])
    assert calls.counts == {LeafCall(LEAF, digest(5)): 2, LeafCall(OTHER_LEAF, digest(5)): 1}


def test_a_hash_leaf_records_each_call_under_the_digest_of_its_input() -> None:
    leaf = HashLeaf(LeafNumber(3), 7, "some", 1, pair_of(sum_of(INT, INT), list_of(INT)), sum_of(INT, INT))
    item: tuple[P.Either[int, int], list[int]] = (P.Left(1), [2, 3])
    other: tuple[P.Either[int, int], list[int]] = (P.Right(4), [])
    with recorded() as calls:
        leaf.on_loop(item)
        leaf.in_pool(item)
        leaf.keeps(item)
        list(leaf.lazily(item))
        leaf.on_loop(other)
    assert calls.counts == {LeafCall(leaf.number, digest(item)): 4, LeafCall(leaf.number, digest(other)): 1}


def test_call_events_add_up_to_the_counts_the_running_calls_and_the_most_at_one_time() -> None:
    one, other, third = Digest(10), Digest(11), Digest(12)
    events: list[CallEvent] = [
        CallStarted(one),
        CallStarted(other),
        CallStarted(one),
        CallEnded(),
        CallEnded(),
        CallStarted(third),
    ]
    assert totals_of(events) == CallTotals(Counter({one: 2, other: 1, third: 1}), num_running=2, peak_running=3)
    assert totals_of([]) == CallTotals(Counter(), num_running=0, peak_running=0)


def test_calls_count_by_leaf_and_input_and_name_the_leaves_above_their_concurrency() -> None:
    one, other = Digest(10), Digest(11)
    with recorded() as calls:
        for leaf, concurrency in ((LEAF, 1), (OTHER_LEAF, 2)):
            with calls.call(leaf, concurrency, one), calls.call(leaf, concurrency, other):  # two calls at one time
                pass
            with calls.call(leaf, concurrency, one):
                pass
    assert calls.counts == {
        LeafCall(LEAF, one): 2,
        LeafCall(LEAF, other): 1,
        LeafCall(OTHER_LEAF, one): 2,
        LeafCall(OTHER_LEAF, other): 1,
    }
    assert calls.above_limit() == [AboveLimit(LEAF, concurrency=1, peak_running=2)]


def test_a_call_runs_until_its_block_ends() -> None:
    with recorded() as calls:
        with calls.call(LEAF, 1, Digest(10)):
            assert calls.num_running() == 1
        assert calls.num_running() == 0


def test_calls_from_several_threads_are_all_recorded() -> None:
    keys = [Digest(input_digest) for input_digest in range(4)]

    def call_repeatedly(input_digest: Digest) -> None:
        for _ in range(500):
            with calls.call(LEAF, 4, input_digest):
                pass

    with recorded() as calls, ThreadPoolExecutor(4) as executor:
        list(executor.map(call_repeatedly, keys))
    assert calls.counts == {LeafCall(LEAF, input_digest): 500 for input_digest in keys}
    assert calls.num_running() == 0
    assert calls.above_limit() == []


def test_a_leaf_records_into_the_calls_of_its_block() -> None:
    leaf = HashLeaf(LEAF, 7, "some", 1, INT, INT)
    with recorded() as outer:
        leaf.on_loop(1)
        with recorded() as inner:
            list(leaf.lazily(2))
        leaf.in_pool(3)
    assert sorted(outer.counts) == [LeafCall(LEAF, digest(1)), LeafCall(LEAF, digest(3))]
    assert sorted(inner.counts) == [LeafCall(LEAF, digest(2))]
