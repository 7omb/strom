"""Tests of the builder of terms (`term_stages.py`): each node builds the stage of its combinator, at the types
that its source gives, and a term that does not fit its source is rejected."""

import re
from collections import Counter
from collections.abc import Callable

import pytest
from hash_leaves import LEAF_KINDS, HashLeaf, LeafCall, LeafKind, LeafNumber, leaf_stage, recorded, where_stage
from helpers import Failure, at_most_three, meaning
from items import INT, SomeTypeRep, TypeRep, bag_of, digest, list_of, pair_of, sum_of
from rewriting import Var
from term_stages import (
    TermTypeError,
    assoc_left,
    assoc_right,
    assoc_sum,
    built,
    carry_into_feedback,
    cartesian,
    count_down,
    digested,
    dist,
    fail_on_some,
    is_odd_item,
    merge_feedbacks,
    regroup_tags,
    skewed,
    spend_fuel,
    spend_fuel_nested,
    spread,
    stage_at,
    target_of,
    undist,
    with_depth,
)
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
from strom._stages import model as M

SEEDS = range(40)
PAIR = pair_of(INT, INT)
SUM = sum_of(INT, INT)
LIST = list_of(INT)


def shape(stage: object) -> object:
    """What a stage is made of: its kinds, names, settings and the nesting of its chains."""
    match stage:
        case M.Step():
            return ("step", stage.name, type(stage.leaf).__name__, stage.concurrency, stage.buffer_size)
        case M.FocusedStep():
            return ("focused", shape(stage.step))
        case M.Chain():
            return ("chain", shape(stage.head), shape(stage.tail))
        case M.Join():
            return ("product", shape(stage.left), shape(stage.right), stage.buffer_size)
        case M.Route():
            return ("route", shape(stage.left), shape(stage.right), stage.buffer_size)
        case M.Gather():
            return ("gather", shape(stage.body), stage.concurrency, stage.buffer_size)
        case M.Loop():
            return ("loop", shape(stage.body), stage.concurrency, stage.buffer_size)
        case _:
            raise TypeError(stage)


def observed[I](stage: P.Stage[I, object], inputs: list[I]) -> tuple[Counter[str], Counter[LeafCall]]:
    with recorded() as calls:
        outputs = bag_of(meaning(stage, inputs))
    return outputs, calls.counts


def check_built[S](term: Term, source: TypeRep[S], by_hand: P.Stage[S, object]) -> None:
    """The stage of `term` is the stage written by hand: made of the same, with the same outputs and calls, and
    its outputs are of the type that the builder gives for them."""

    def check[T](target: TypeRep[T], stage: P.Stage[S, T]) -> None:
        inputs = [source.inhabitant(seed) for seed in SEEDS]
        assert shape(stage) == shape(by_hand)
        assert observed(stage, inputs) == observed(by_hand, inputs)
        assert all(target.holds(out) for out in meaning(stage, inputs))

    built(term, source).opened_by(check)


def int_leaf(number: int, kind: LeafKind = "event loop") -> tuple[Term, P.Stage[int, int]]:
    """A leaf on ints with up to three outputs, as a term and as the stage of the same leaf."""
    leaf = LeafNumber(number)
    return Leaf(leaf, INT, number, "some", kind, 2, 1), leaf_stage(leaf, INT, INT, number, "some", kind, 2, 1)


A, STAGE_A = int_leaf(101)
B, STAGE_B = int_leaf(102, "io list")
C, STAGE_C = int_leaf(103, "async")


# ----------------------------------------------------------------------------- each node
@pytest.mark.parametrize("kind", LEAF_KINDS)
def test_a_leaf_builds_the_stage_of_its_hash_leaf(kind: LeafKind) -> None:
    term, by_hand = int_leaf(110, kind)
    check_built(term, INT, by_hand)


def test_a_leaf_takes_its_source_from_what_is_in_front_of_it() -> None:
    leaf = LeafNumber(111)
    term = Leaf(leaf, SUM, 5, "one", "event loop", 1, 1)
    # variables: mypy takes the types of a generic call from the parameter it is an argument of
    of_pairs = leaf_stage(leaf, PAIR, SUM, 5, "one", "event loop", 1, 1)
    of_lists = leaf_stage(leaf, LIST, SUM, 5, "one", "event loop", 1, 1)
    check_built(term, PAIR, of_pairs)
    check_built(term, LIST, of_lists)


def test_a_where_builds_the_filter_of_its_leaf() -> None:
    leaf = LeafNumber(112)
    check_built(Where(leaf, 6), PAIR, where_stage(leaf, PAIR, 6))


def test_a_chain_builds_its_parts_from_the_left_and_keeps_its_nesting() -> None:
    check_built(Chain((A, B, C)), INT, (STAGE_A | STAGE_B) | STAGE_C)
    check_built(Chain((Chain((A, B)), C)), INT, (STAGE_A | STAGE_B) | STAGE_C)
    check_built(Chain((A, Chain((B, C)))), INT, STAGE_A | (STAGE_B | STAGE_C))
    assert shape((STAGE_A | STAGE_B) | STAGE_C) != shape(STAGE_A | (STAGE_B | STAGE_C))


def test_a_lifted_stage_builds_on_the_element_or_the_tag_it_names() -> None:
    first: P.Stage[tuple[int, int], tuple[int, int]] = P.first(STAGE_A)
    second: P.Stage[tuple[int, int], tuple[int, int]] = P.second(STAGE_A)
    left: P.Stage[P.Either[int, int], P.Either[int, int]] = P.left(STAGE_A)
    right: P.Stage[P.Either[int, int], P.Either[int, int]] = P.right(STAGE_A)
    check_built(Lifted("first", A), PAIR, first)
    check_built(Lifted("second", A), PAIR, second)
    check_built(Lifted("left", A), SUM, left)
    check_built(Lifted("right", A), SUM, right)


def test_a_lifted_stage_passes_an_element_of_any_type() -> None:
    kept = pair_of(INT, LIST)
    by_hand: P.Stage[tuple[int, list[int]], tuple[int, list[int]]] = P.first(STAGE_A)
    check_built(Lifted("first", A), kept, by_hand)
    assert target_of(Lifted("first", A), kept) == kept


FUNCTION = Leaf(LeafNumber(120), LIST, 9, "one", "cpu", 2, 1)
"""A leaf with one output, from an int to a list: a function."""


@pytest.mark.parametrize(
    ("part", "lifted", "source"),
    [
        ("first", Lifted("first", FUNCTION), pair_of(INT, PAIR)),
        ("left", Lifted("left", FUNCTION), sum_of(INT, PAIR)),
        ("right", Lifted("right", FUNCTION), sum_of(PAIR, INT)),
    ],
    ids=lambda case: case if isinstance(case, str) else "",
)
def test_a_mapped_function_gives_what_the_lifted_leaf_gives_in_one_step(
    part: MappedPart, lifted: Term, source: SomeTypeRep
) -> None:
    """The outputs and the calls of the leaf lifted by the library, as one step on the event loop."""

    def from_source[S](source_type: TypeRep[S]) -> None:
        inputs = [source_type.inhabitant(seed) for seed in SEEDS]

        def mapped_and_lifted[T](target: TypeRep[T], mapped: P.Stage[S, T]) -> None:
            assert shape(mapped) == ("step", f"mapped_{part}(one_9)", "Expand", 1, None)
            by_the_library = stage_at(lifted, source_type, target)
            assert observed(mapped, inputs) == observed(by_the_library, inputs)
            assert all(target.holds(out) for out in meaning(mapped, inputs))

        built(Mapped(part, FUNCTION), source_type).opened_by(mapped_and_lifted)

    source.opened_by(from_source)
    assert target_of(Mapped(part, FUNCTION), source) == target_of(lifted, source)


def test_a_function_mapped_on_each_item_of_a_list_gives_the_list_of_its_outputs() -> None:
    function = HashLeaf(FUNCTION.number, FUNCTION.salt, "one", 1, INT, LIST)
    each = stage_at(Mapped("each", FUNCTION), LIST, list_of(LIST))
    inputs = [LIST.inhabitant(seed) for seed in SEEDS]
    with recorded() as calls:
        outputs = meaning(each, inputs)
    assert outputs == [[out for item in items for out in function.outputs(item)] for items in inputs]
    assert sum(calls.counts.values()) == sum(map(len, inputs)) > 0


def test_a_product_and_a_route_build_with_their_buffer_or_the_default() -> None:
    check_built(Product(A, B, 2), PAIR, P.product(STAGE_A, STAGE_B, buffer_size=2))
    check_built(Product(A, B), PAIR, P.product(STAGE_A, STAGE_B))
    check_built(Route(A, B, 2), SUM, P.route(STAGE_A, STAGE_B, buffer_size=2))
    check_built(Route(A, B), SUM, P.route(STAGE_A, STAGE_B))


def test_a_gather_builds_with_its_settings_or_the_defaults() -> None:
    check_built(Gather(A, 2, 1), INT, P.gather(STAGE_A, concurrency=2, buffer_size=1))
    check_built(Gather(A), INT, P.gather(STAGE_A))
    assert target_of(Gather(A), INT) == LIST


def test_a_loop_builds_around_a_body_that_feeds_its_source_back() -> None:
    lifted: P.Stage[tuple[int, int], tuple[int, int]] = P.first(STAGE_A)
    counting: P.Stage[tuple[int, int], P.Either[tuple[int, int], int]] = P.stage(count_down)  # ty: ignore[invalid-assignment]
    counted: P.Stage[int, tuple[int, int]] = P.stage(with_depth)  # a depth of 0 or 1: the loop ends
    body = Chain((Lifted("first", A), Plumbing("count_down")))
    by_hand = counted | P.loop(lifted | counting, concurrency=2, buffer_size=1)
    check_built(Chain((Plumbing("with_depth"), Loop(body, 2, 1))), INT, by_hand)
    check_built(Chain((Plumbing("with_depth"), Loop(body))), INT, counted | P.loop(lifted | counting))
    assert target_of(Loop(body), PAIR) == INT


def test_the_plumbing_of_the_library_builds_at_the_types_of_its_source() -> None:
    same: P.Stage[tuple[int, int], tuple[int, int]] = P.identity()
    duplicated: P.Stage[int, tuple[int, int]] = P.duplicate()
    swapped: P.Stage[tuple[int, list[int]], tuple[list[int], int]] = P.swap()
    to_first: P.Stage[tuple[int, list[int]], int] = P.fst()
    to_second: P.Stage[tuple[int, list[int]], list[int]] = P.snd()
    untagged: P.Stage[P.Either[int, int], int] = P.untag()
    unpacked: P.Stage[list[int], int] = P.flatten()
    mixed = pair_of(INT, LIST)
    check_built(Plumbing("identity"), PAIR, same)
    check_built(Plumbing("duplicate"), INT, duplicated)
    check_built(Plumbing("swap"), mixed, swapped)
    check_built(Plumbing("fst"), mixed, to_first)
    check_built(Plumbing("snd"), mixed, to_second)
    check_built(Plumbing("untag"), SUM, untagged)
    check_built(Plumbing("flatten"), LIST, unpacked)
    assert target_of(Plumbing("swap"), mixed) == pair_of(LIST, INT)


# The pure functions: the type that each takes, the type that it gives, and its outputs for the item of a seed.
FUELLED = pair_of(SUM, INT)
NESTED = pair_of(sum_of(INT, SUM), INT)
CARRYING = pair_of(SUM, LIST)
TWICE_TAGGED = sum_of(SUM, SUM)
NESTED_FIRST = pair_of(PAIR, LIST)
NESTED_SECOND = pair_of(LIST, PAIR)
NESTED_LEFT = sum_of(SUM, LIST)
TAGGED_WITH_KEPT = pair_of(sum_of(INT, PAIR), LIST)
EITHER_WITH_KEPT = sum_of(pair_of(INT, LIST), pair_of(PAIR, LIST))
TWO_LISTS = pair_of(LIST, list_of(PAIR))
EITHER_LIST = sum_of(LIST, list_of(PAIR))
PURE: dict[PlumbingName, tuple[SomeTypeRep, SomeTypeRep, Callable[[int], list[object]]]] = {
    "tag_by_digest": (
        PAIR,
        sum_of(PAIR, PAIR),
        lambda seed: [
            P.Left(PAIR.inhabitant(seed)) if is_odd_item(PAIR.inhabitant(seed)) else P.Right(PAIR.inhabitant(seed))
        ],
    ),
    "digested": (PAIR, INT, lambda seed: [*digested(PAIR.inhabitant(seed))]),
    "skewed": (INT, INT, lambda seed: [*skewed(seed)]),
    "with_depth": (PAIR, pair_of(PAIR, INT), lambda seed: [*with_depth(PAIR.inhabitant(seed))]),
    "count_down": (PAIR, sum_of(PAIR, INT), lambda seed: [*count_down(PAIR.inhabitant(seed))]),
    "at_most_three": (INT, INT, lambda seed: [*at_most_three(seed)]),
    "spend_fuel": (FUELLED, sum_of(PAIR, INT), lambda seed: [*spend_fuel(FUELLED.inhabitant(seed))]),
    "spend_fuel_nested": (
        NESTED,
        sum_of(PAIR, sum_of(PAIR, INT)),
        lambda seed: [*spend_fuel_nested(NESTED.inhabitant(seed))],
    ),
    "merge_feedbacks": (sum_of(INT, SUM), SUM, lambda seed: [*merge_feedbacks(sum_of(INT, SUM).inhabitant(seed))]),
    "carry_into_feedback": (
        CARRYING,
        sum_of(pair_of(INT, LIST), INT),
        lambda seed: [*carry_into_feedback(CARRYING.inhabitant(seed))],
    ),
    "regroup_tags": (TWICE_TAGGED, sum_of(SUM, INT), lambda seed: [*regroup_tags(TWICE_TAGGED.inhabitant(seed))]),
    "assoc_right": (
        NESTED_FIRST,
        pair_of(INT, pair_of(INT, LIST)),
        lambda seed: [*assoc_right(NESTED_FIRST.inhabitant(seed))],
    ),
    "assoc_left": (
        NESTED_SECOND,
        pair_of(pair_of(LIST, INT), INT),
        lambda seed: [*assoc_left(NESTED_SECOND.inhabitant(seed))],
    ),
    "assoc_sum": (
        NESTED_LEFT,
        sum_of(INT, sum_of(INT, LIST)),
        lambda seed: [*assoc_sum(NESTED_LEFT.inhabitant(seed))],
    ),
    "dist": (
        TAGGED_WITH_KEPT,
        EITHER_WITH_KEPT,
        lambda seed: [*dist(TAGGED_WITH_KEPT.inhabitant(seed))],
    ),
    "undist": (
        EITHER_WITH_KEPT,
        TAGGED_WITH_KEPT,
        lambda seed: [*undist(EITHER_WITH_KEPT.inhabitant(seed))],
    ),
    "to_left": (PAIR, sum_of(PAIR, PAIR), lambda seed: [P.Left(PAIR.inhabitant(seed))]),
    "to_right": (PAIR, sum_of(PAIR, PAIR), lambda seed: [P.Right(PAIR.inhabitant(seed))]),
    "singleton": (PAIR, list_of(PAIR), lambda seed: [[PAIR.inhabitant(seed)]]),
    "cartesian": (
        TWO_LISTS,
        list_of(pair_of(INT, PAIR)),
        lambda seed: [*cartesian(TWO_LISTS.inhabitant(seed))],
    ),
    "spread": (
        EITHER_LIST,
        list_of(sum_of(INT, PAIR)),
        lambda seed: [*spread(EITHER_LIST.inhabitant(seed))],
    ),
}


@pytest.mark.parametrize("name", PURE)
def test_the_plumbing_of_a_pure_function_gives_what_the_function_gives(name: PlumbingName) -> None:
    source, target, function = PURE[name]

    def outputs_from[S](source_type: TypeRep[S]) -> list[object]:
        def outputs[T](_: TypeRep[T], stage: P.Stage[S, T]) -> list[object]:
            return [*meaning(stage, [source_type.inhabitant(seed) for seed in SEEDS])]

        return built(Plumbing(name), source_type).opened_by(outputs)

    assert target_of(Plumbing(name), source) == target
    outputs = source.opened_by(outputs_from)
    assert outputs == [out for seed in SEEDS for out in function(seed)]
    assert all(target.holds(out) for out in outputs)
    assert outputs  # no function drops every item


def test_the_fuel_of_a_loop_feeds_an_item_back_once() -> None:
    fed_back: P.Left[int] = P.Left(7)
    assert spend_fuel((fed_back, 1)) == [P.Left((7, 0))]  # an odd fuel: once more, without fuel
    assert spend_fuel((fed_back, 0)) == []
    assert spend_fuel((P.Right(7), 0)) == [P.Right(7)]
    to_the_outer_loop: P.Right[P.Either[int, int]] = P.Right(P.Left(7))
    assert spend_fuel_nested((to_the_outer_loop, 3)) == [P.Right(P.Left((7, 0)))]
    assert spend_fuel_nested((to_the_outer_loop, 2)) == []


def test_the_plumbing_that_fails_does_so_for_some_items_of_any_type() -> None:
    assert fail_on_some(7) == [7]
    with pytest.raises(Failure):
        fail_on_some(50)
    failing = stage_at(Plumbing("fail_on_some"), PAIR, PAIR)
    pairs = [PAIR.inhabitant(seed) for seed in range(400)]
    passed = [pair for pair in pairs if digest(pair) % 10]
    assert 0 < len(passed) < len(pairs)
    assert meaning(failing, passed) == passed
    with pytest.raises(ExceptionGroup):
        meaning(failing, pairs)


# ----------------------------------------------------------------------------- terms that do not fit
@pytest.mark.parametrize(
    ("term", "source", "message"),
    [
        (Lifted("first", A), INT, "`first(some_101)` takes a pair, not int"),
        (Lifted("left", A), PAIR, "takes a sum"),
        (Product(A, B), SUM, "takes a pair"),
        (Route(A, B), PAIR, "takes a sum"),
        (Plumbing("flatten"), INT, "`flatten` takes a list, not int"),
        (Plumbing("skewed"), PAIR, "takes an int"),
        (Plumbing("untag"), sum_of(INT, PAIR), "`untag` takes (int + int), not (int + (int, int))"),
        (Plumbing("count_down"), pair_of(INT, LIST), "`count_down` takes (int, int), not (int, [int])"),
        (Plumbing("spend_fuel"), PAIR, "takes a sum, not int"),
        (Chain((Plumbing("duplicate"), Plumbing("untag"))), INT, "`untag` takes a sum, not (int, int)"),
        (Chain(()), INT, "a chain without parts"),
        (Loop(A), INT, "takes a sum, not int"),  # a body that feeds nothing back
        (Loop(Chain((Plumbing("fst"), Plumbing("tag_by_digest")))), PAIR, "feeds int back, not (int, int)"),
        (Mapped("first", A), PAIR, "`mapped_first(some_101)` takes a leaf with one output"),
        (Mapped("first", Chain((FUNCTION, FUNCTION))), PAIR, "takes a leaf with one output"),
        (Mapped("each", FUNCTION), PAIR, "takes a list"),
        (Mapped("left", FUNCTION), PAIR, "takes a sum"),
        (Plumbing("assoc_right"), PAIR, "`assoc_right` takes a pair, not int"),
        (Plumbing("undist"), sum_of(PAIR, pair_of(INT, LIST)), "`undist` takes"),
        (Plumbing("cartesian"), PAIR, "`cartesian` takes a list, not int"),
        (Var("f"), INT, "the variable f: a pattern has no stage"),
        (Lifted("first", Var("f")), PAIR, "the variable f"),
    ],
    ids=lambda case: (
        shown(case)
        if isinstance(case, Leaf | Chain | Lifted | Mapped | Product | Route | Plumbing | Loop | Var)
        else ""
    ),
)
def test_a_term_that_does_not_fit_its_source_is_rejected(term: Term, source: SomeTypeRep, message: str) -> None:
    with pytest.raises(TermTypeError, match=re.escape(message)):
        target_of(term, source)


def test_a_loop_fits_a_body_that_feeds_its_source_back() -> None:
    assert target_of(Loop(Plumbing("tag_by_digest")), PAIR) == PAIR


def test_the_stage_of_a_term_at_two_types() -> None:
    stage: P.Stage[tuple[int, int], P.Either[int, int]] = stage_at(
        Chain((Plumbing("fst"), Plumbing("tag_by_digest"))), PAIR, SUM
    )
    assert all(SUM.holds(out) for out in meaning(stage, [(1, 2), (2, 3)]))
    with pytest.raises(TermTypeError, match=r"`fst` gives int for \(int, int\), not \(int \+ int\)"):
        stage_at(Plumbing("fst"), PAIR, SUM)


def test_a_term_built_twice_makes_the_calls_of_one_leaf() -> None:
    """Each build makes a new stage of the same leaves, so that a term and a rewritten one compare by their
    calls."""

    def one[T](_: TypeRep[T], stage: P.Stage[int, T]) -> Counter[LeafCall]:
        return observed(stage, [1, 2, 3])[1]

    term = Chain((A, B))
    assert built(term, INT).opened_by(one) == built(term, INT).opened_by(one) != Counter()
