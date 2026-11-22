"""Tests of `strom._stages.combinators`: their semantics with expected values, and their laws on the
reference semantics and in runs (arrows, the monoidal product `product`, ArrowChoice, `gather`, `loop`)."""

import asyncio
import functools
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, NamedTuple, final

import helpers
import pytest
from hash_leaves import LeafCall, recorded
from helpers import (
    RUN_LIMIT_TIME,
    Pickling,
    Tagged,
    bag,
    collect,
    collect_inline,
    countdown_from,
    double,
    explode,
    inc,
    is_odd,
    many,
    meaning,
    neg,
    outputs_of,
    repeat,
    tagged_items,
    tagged_pairs,
    text,
    to_right,
    tracked_a,
    tracked_b,
)
from hypothesis import Phase, event, given, settings
from hypothesis import strategies as st
from items import SomeTypeRep, TypeRep, bag_of, some_list, some_pair, some_sum
from laws import Law, PairOf, StageType, TypeVariable, calls_fit, instantiated
from rewriting import Context, Var, rewrites, substituted
from strategies import BUFFER, IN_FLIGHT, INPUTS, stages
from term_laws import LAWS
from term_stages import TermTypeError, built, target_of
from terms import (
    TERMS,
    Chain,
    Gather,
    Lifted,
    Plumbing,
    Product,
    Route,
    Side,
    Term,
    flat,
    parts_of,
)
from typed_stages import TYPES, typed_terms

import strom as P

swap_tagged: P.Stage[tuple[Tagged, int], tuple[int, Tagged]] = P.swap()


def sorted_list(items: list[int]) -> list[list[int]]:
    return [sorted(items)]


def paths(path: str) -> list[P.Either[str, str]]:
    """Emits the path and feeds back its two extensions up to length 2: a tree, iterated."""
    extensions: list[P.Either[str, str]] = [P.Left(path + "a"), P.Left(path + "b")] if len(path) < 2 else []
    return [P.Right(path), *extensions]


# ------------------------------------------------------- semantics with expected values
def test_first_and_second_product_semantics() -> None:
    kept: P.Stage[tuple[int, str], tuple[int, str]] = P.first(P.where(is_odd))
    assert sorted(collect(kept, [(1, "a"), (2, "b"), (3, "c")])) == [(1, "a"), (3, "c")]  # 0 outputs: pair dropped
    unpacked: P.Stage[tuple[list[int], str], tuple[int, str]] = P.first(P.flatten())
    outputs = collect(unpacked, [([1, 2], "x"), ([], "y")])
    assert sorted(outputs) == [(1, "x"), (2, "x")]  # n outputs: n pairs
    negated: P.Stage[tuple[str, int], tuple[str, int]] = P.second(P.stage(neg))
    assert collect(negated, [("k", 1)]) == [("k", -1)]
    duplicated: P.Stage[int, tuple[int, int]] = P.duplicate()
    assert collect(duplicated, [7]) == [(7, 7)]


def test_product_pairs_the_results_of_both_branches() -> None:
    outputs = collect(P.product(P.io_stage(many), P.stage(many)), [(2, 3), (0, 1), (3, 0)])
    assert bag(outputs) == bag([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)])  # 2 x 3; none if a branch emits none
    duplicated: P.Stage[int, tuple[int, int]] = P.duplicate()
    outputs = collect(duplicated | P.product(P.io_stage(tracked_a), P.io_stage(tracked_b)), [1, 2])
    assert sorted(outputs) == [(1, 1), (2, 2)]
    assert (helpers.TRACK.num_calls["a"], helpers.TRACK.num_calls["b"]) == (2, 2)  # each branch once per input


def test_reordering_lifted_stages_keeps_the_outputs_not_the_calls() -> None:
    """Laws of stages equate outputs (as bags), not calls (`test_first_and_second_commute` checks the
    outputs)."""

    def three_tracked_a(item: int) -> list[int]:
        return [helpers.TRACK.run("a", item)] * 3

    pairs = [(1, 2), (3, 4)]
    f: P.Stage[tuple[int, int], tuple[int, int]] = P.first(P.stage(three_tracked_a))
    g: P.Stage[tuple[int, int], tuple[int, int]] = P.second(P.io_stage(tracked_b))
    f_then_g = collect(f | g, pairs)
    assert (helpers.TRACK.num_calls["a"], helpers.TRACK.num_calls["b"]) == (2, 6)  # g once per output of f
    helpers.TRACK.num_calls.clear()
    g_then_f = collect(g | f, pairs)
    assert (helpers.TRACK.num_calls["a"], helpers.TRACK.num_calls["b"]) == (2, 2)  # g once per input
    assert bag(f_then_g) == bag(g_then_f)


@pytest.mark.parametrize("interpret", [meaning, collect])
def test_interchange_keeps_the_outputs_not_the_failures(
    interpret: Callable[[P.Stage[tuple[int, int], tuple[int, int]], list[tuple[int, int]]], list[tuple[int, int]]],
) -> None:
    """Laws of stages equate the outputs of stages that succeed: the side that makes a call which the other
    side leaves out may fail alone."""
    dropping, failing = P.where(is_odd), P.stage(explode)
    one_after_another = P.product(P.stage(inc), dropping) | P.product(failing, P.stage(inc))
    in_the_branches = P.product(P.stage(inc) | failing, dropping | P.stage(inc))
    assert interpret(one_after_another, [(1, 2)]) == []  # no pair reaches `failing`
    with pytest.raises(P.RunFailed):
        interpret(in_the_branches, [(1, 2)])


def test_route_sends_each_input_to_one_branch() -> None:
    outputs = collect(P.route(P.io_stage(tracked_a), P.io_stage(tracked_b)), tagged_items())
    assert bag(outputs) == bag([P.Left(1), P.Right(2), P.Left(3)])
    assert (helpers.TRACK.num_calls["a"], helpers.TRACK.num_calls["b"]) == (2, 1)  # each input in its branch only
    outputs = collect(P.route(P.io_stage(many), P.where(is_odd)), tagged_items())
    assert bag(outputs) == bag([P.Left(0), P.Left(0), P.Left(1), P.Left(2)])  # 1:0..n, the Right dropped


def test_tag_by_left_and_right() -> None:
    tagged = P.tag_by(is_odd)
    assert bag(collect(tagged, [1, 2, 3])) == bag([P.Left(1), P.Right(2), P.Left(3)])
    assert bag(collect(tagged | P.left(P.io_stage(neg)), [1, 2, 3])) == bag([P.Left(-1), P.Right(2), P.Left(-3)])
    assert bag(collect(tagged | P.right(P.io_stage(neg)), [1, 2, 3])) == bag([P.Left(1), P.Right(-2), P.Left(3)])


def test_lifted_route_and_route_in_a_product_branch() -> None:
    route = P.route(P.io_stage(neg), P.stage(functools.partial(repeat, times=2)))
    lifted: P.Stage[tuple[Tagged, int], tuple[Tagged, int]] = P.first(route)
    assert bag(collect(lifted, tagged_pairs())) == bag([(P.Left(-2), 0), (P.Right(2), 0), (P.Right(2), 0)])
    mirrored: P.Stage[tuple[int, Tagged], tuple[int, Tagged]] = P.second(route)
    assert bag(collect(swap_tagged | mirrored, tagged_pairs())) == bag(
        [(0, P.Left(-2)), (0, P.Right(2)), (0, P.Right(2))]
    )
    in_branch = P.product(route, P.io_stage(text))  # the branch counts the route's items
    assert bag(collect(in_branch, tagged_pairs())) == bag([(P.Left(-2), "0"), (P.Right(2), "0"), (P.Right(2), "0")])


def test_gather_emits_the_outputs_of_each_input_as_one_list() -> None:
    stage = P.gather(P.io_stage(many) | P.where(is_odd)) | P.stage(sorted_list)
    assert stage.name == "gather(many | is_odd) | sorted_list"
    assert bag(collect(stage, [4, 0, 2])) == bag([[1, 3], [], [1]])  # [] for no outputs
    assert bag(collect(P.gather(P.stage(inc)), [2, 3])) == bag([[3], [4]])


def test_loop_feeds_left_outputs_back() -> None:
    looped = P.loop(P.io_stage(countdown_from))
    assert looped.name == "loop(countdown_from)"
    assert bag(collect(looped, [2, 0])) == bag([2, 1, 0, 0])
    assert meaning(looped, [2, 0]) == [2, 1, 0, 0]
    tree = P.loop(P.stage(paths))
    assert meaning(tree, [""]) == ["", "a", "aa", "ab", "b", "ba", "bb"]  # depth-first (pre-order)
    assert bag(collect(tree, [""])) == bag(meaning(tree, [""]))
    assert bag(collect(P.loop(P.stage(to_right)), [5, 6])) == bag([5, 6])  # no feedback


def test_lifted_gather_and_loop_and_in_a_product_branch() -> None:
    gathered: P.Stage[int, list[int]] = P.gather(P.io_stage(many)) | P.stage(sorted_list)
    looped: P.Stage[int, int] = P.loop(P.io_stage(countdown_from))
    lifted_gather: P.Stage[tuple[int, str], tuple[list[int], str]] = P.first(gathered)
    assert bag(collect(lifted_gather, [(2, "x"), (0, "y")])) == bag([([0, 1], "x"), ([], "y")])
    mirrored_loop: P.Stage[tuple[str, int], tuple[str, int]] = P.second(looped)
    assert bag(collect(mirrored_loop, [("x", 1)])) == bag([("x", 1), ("x", 0)])
    in_branches = P.product(looped, gathered)  # each branch counts the items of the gather or loop
    assert bag(collect(in_branches, [(1, 2)])) == bag([(1, [0, 1]), (0, [0, 1])])


type Nested = tuple[tuple[str, tuple[tuple[int, int], int]], str]


def test_nested_product_first_and_second() -> None:
    inner = P.product(P.stage(neg), P.io_stage(functools.partial(repeat, times=2)))
    assert collect(P.product(P.stage(text), inner), [(1, (2, 3))]) == [("1", (-2, 3))] * 2
    stage: P.Stage[Nested, Nested] = P.first(
        P.second(P.product(P.product(P.stage(neg), P.stage(inc)), P.stage(double)))
    )
    assert collect(stage, [(("x", ((1, 2), 3)), "y")]) == [(("x", ((-1, 3), 6)), "y")]


# ------------------------------------------------------------------- the order of a chain
@given(stages(), stages(), stages(), INPUTS)
def test_a_chain_keeps_the_order_of_the_reference_semantics(
    a: P.Stage[int, int], b: P.Stage[int, int], c: P.Stage[int, int], items: list[int]
) -> None:
    """Either nesting of a chain and `identity()` on either side give the same outputs in the same order; the
    laws below compare bags."""
    assert meaning((a | b) | c, items) == meaning(a | (b | c), items)
    same: P.Stage[int, int] = P.identity()
    assert meaning(same | a, items) == meaning(a, items) == meaning(a | same, items)


# ------------------------------------------------------------------- what a stage did on its inputs
type Interpreter = Literal["reference", "inline run", "run without shared memory"]
INTERPRETERS: list[Interpreter] = ["reference", "inline run"]
"""The two that every law is tested on; the laws of `product` run without shared memory too."""


class Observed(NamedTuple):
    """What a stage did on its inputs: the bag of its outputs, or None where it failed, and the calls of the
    generated leaves by leaf and input."""

    outputs: Counter[str] | None
    calls: Counter[LeafCall]


def collect_without_shared_memory[I](stage: P.Stage[I, object], inputs: list[I]) -> list[object]:
    """The outputs of a run in an event loop of its own (the Hypothesis tests are sync), within
    `RUN_LIMIT_TIME`, on `PicklingBackend`s; no worker keeps an iterator."""
    cpu, io = Pickling(), Pickling()

    async def run() -> list[object]:
        async with asyncio.timeout(RUN_LIMIT_TIME), P.Pools.open_on(cpu=cpu, io=io) as pools:
            return await outputs_of(stage, inputs, pools)

    outputs = asyncio.run(run())
    assert cpu.num_registered() == io.num_registered() == 0
    return outputs


def outputs_on[I](interpreter: Interpreter, stage: P.Stage[I, object], inputs: list[I]) -> list[object]:
    match interpreter:
        case "reference":
            return [*meaning(stage, inputs)]
        case "inline run":
            return [*collect_inline(stage, inputs)]
        case "run without shared memory":
            return collect_without_shared_memory(stage, inputs)


def observed_of[I](interpreter: Interpreter, stage: P.Stage[I, object], inputs: list[I]) -> Observed:
    with recorded() as calls:
        try:
            outputs = bag_of(outputs_on(interpreter, stage, inputs))
        except ExceptionGroup:
            return Observed(None, calls.counts)
    return Observed(outputs, calls.counts)


SEEDS = st.lists(st.integers(0, 2**32 - 1), min_size=4, max_size=12)
"""The seeds of the inputs of a term: an item of its source type for each (`TypeRep.inhabitant`). At least four,
because a loop in a loop exits for one item in four, and with one to six inputs half of its examples had no
output (2026-11-21)."""


@final
@dataclass(frozen=True)
class Instance:
    """A law with types in place of its parameters and a term in place of each variable: its two sides, and
    the type of their inputs."""

    source: SomeTypeRep
    lhs: Term
    rhs: Term


@st.composite
def instances_of(draw: st.DrawFn, law: Law, failing: str | None = None) -> Instance:
    """`failing`: the variable whose stage fails (`typed_terms`)."""
    types = {name: draw(st.sampled_from(TYPES)) for name in sorted(law.parameters)}
    substitution: dict[str, Term] = {}
    for name, variable in law.variables.items():
        source, target = instantiated(variable.source, types), instantiated(variable.target, types)
        substitution[name] = draw(
            typed_terms(source, target, max_outputs=variable.max_outputs, kind=variable.kind, failing=name == failing)
        )
    return Instance(
        instantiated(law.source, types),
        substituted(TERMS, law.lhs, substitution),
        substituted(TERMS, law.rhs, substitution),
    )


@final
@dataclass(frozen=True)
class TypedContext:
    """A term with a place for another term: `put` gives the whole, which takes items of `source`."""

    source: SomeTypeRep
    put: Context[Term]


def _around(outer: Context[Term], inner: Context[Term]) -> Context[Term]:
    return lambda new: outer(inner(new))


type ContextKind = Literal["in front", "behind", "first", "second", "product", "left", "right", "route", "gather"]
CONTEXTS: list[ContextKind] = ["in front", "behind", "first", "second", "product", "left", "right", "route", "gather"]


def _around_a_term(
    draw: st.DrawFn, source: SomeTypeRep, target: SomeTypeRep
) -> tuple[SomeTypeRep, SomeTypeRep, Context[Term]]:
    """One drawn layer around a term from `source` to `target`: the types of the whole, and how to put the term
    into it."""
    other = draw(st.sampled_from(TYPES))
    match draw(st.sampled_from(CONTEXTS)):
        case "in front":
            return other, target, _putting_behind(draw(typed_terms(other, source, depth=0)))
        case "behind":
            return source, other, _putting_in_front_of(draw(typed_terms(target, other, depth=0)))
        case "first":
            return some_pair(source, other), some_pair(target, other), _lifting("first")
        case "second":
            return some_pair(other, source), some_pair(other, target), _lifting("second")
        case "product":
            beside = _putting_beside(draw(typed_terms(other, other, depth=0)), draw(BUFFER))
            return some_pair(source, other), some_pair(target, other), beside
        case "left":
            return some_sum(source, other), some_sum(target, other), _lifting("left")
        case "right":
            return some_sum(other, source), some_sum(other, target), _lifting("right")
        case "route":
            on_right = _putting_on_the_other_tag_of(draw(typed_terms(other, other, depth=0)), draw(BUFFER))
            return some_sum(other, source), some_sum(other, target), on_right
        case "gather":
            return source, some_list(target), _gathering(draw(IN_FLIGHT), draw(BUFFER))


@st.composite
def contexts_of(draw: st.DrawFn, source: SomeTypeRep, target: SomeTypeRep) -> TypedContext:
    """A context for a term from `source` to `target`, up to two deep: a leaf in front or behind, a lifting,
    a `product` or a `route` with a leaf as its other branch, or a `gather`."""
    put: Context[Term] = _itself
    for _ in range(draw(st.integers(0, 2))):
        source, target, wrap = _around_a_term(draw, source, target)
        put = _around(wrap, put)
    return TypedContext(source, put)


def _itself(new: Term) -> Term:
    return new


def _lifting(side: Side) -> Context[Term]:
    return lambda new: Lifted(side, new)


def _putting_behind(head: Term) -> Context[Term]:
    return lambda new: Chain((head, new))


def _putting_in_front_of(tail: Term) -> Context[Term]:
    return lambda new: Chain((new, tail))


def _putting_beside(other: Term, buffer_size: int) -> Context[Term]:
    return lambda new: Product(new, other, buffer_size)


def _putting_on_the_other_tag_of(other: Term, buffer_size: int) -> Context[Term]:
    return lambda new: Route(other, new, buffer_size)


def _gathering(concurrency: int, buffer_size: int) -> Context[Term]:
    return lambda new: Gather(new, concurrency, buffer_size)


class ObservedTerm(NamedTuple):
    """What the stage of a term did on its inputs: the type of its outputs, and its `Observed`."""

    target: SomeTypeRep
    observed: Observed


def observed_of_term(interpreter: Interpreter, term: Term, source: SomeTypeRep, seeds: list[int]) -> ObservedTerm:
    def from_source[S](item_type: TypeRep[S]) -> ObservedTerm:
        inputs = [item_type.inhabitant(seed) for seed in seeds]

        def of_stage[T](target: TypeRep[T], stage: P.Stage[S, T]) -> ObservedTerm:
            return ObservedTerm(target, observed_of(interpreter, stage, inputs))

        return built(term, item_type).opened_by(of_stage)

    return source.opened_by(from_source)


class Sides(NamedTuple):
    """An instance of a law in a drawn context: its two sides as terms, the type of their inputs and the seeds
    of the inputs."""

    before: Term
    after: Term
    source: SomeTypeRep
    seeds: list[int]

    def observed(self, interpreter: Interpreter, term: Term) -> ObservedTerm:
        return observed_of_term(interpreter, term, self.source, self.seeds)


@st.composite
def sides_of(draw: st.DrawFn, law: Law, failing: str | None = None) -> Sides:
    """`failing`: as that of `instances_of`."""
    instance = draw(instances_of(law, failing))
    context = draw(contexts_of(instance.source, target_of(instance.lhs, instance.source)))
    return Sides(context.put(instance.lhs), context.put(instance.rhs), context.source, draw(SEEDS))


def check_term_law(law: Law, interpreter: Interpreter, data: st.DataObject) -> None:
    """An instance of `law` in a drawn context: its two sides have one type and one bag of outputs, their calls
    relate as the law says, and matching finds the step from one to the other; none where the two sides have one
    flat form, as those of a law of the chain have."""
    sides = data.draw(sides_of(law))
    before, after = sides.before, sides.after
    one, other = sides.observed(interpreter, before), sides.observed(interpreter, after)
    event(f"outputs: {'some' if one.observed.outputs else 'none'}")
    assert one.target == other.target
    assert one.observed.outputs is not None
    assert one.observed.outputs == other.observed.outputs
    assert calls_fit(law.calls, one.observed.calls, other.observed.calls)
    assert flat(after) in [flat(before), *rewrites(TERMS, law, before)]


@pytest.mark.parametrize("interpreter", INTERPRETERS)
@pytest.mark.parametrize("law", LAWS, ids=lambda law: law.name)
@given(st.data())
def test_term_laws_hold_in_every_context(law: Law, interpreter: Interpreter, data: st.DataObject) -> None:
    check_term_law(law, interpreter, data)


def parametrized_by_law_and_variable(laws: list[Law]) -> pytest.MarkDecorator:
    """Parametrises a test by `law` and `variable`: each of the laws with each of its variables."""
    cases = [(law, variable) for law in laws for variable in law.variables]
    return pytest.mark.parametrize(
        ("law", "variable"), cases, ids=[f"{law.name}-{variable}" for law, variable in cases]
    )


LAWS_THAT_KEEP_THE_FAILURES = [law for law in LAWS if law.calls == "same"]
"""A law that keeps the calls keeps the failures too, which is what lets it serve as a rewrite
(`docs/decisions/law-rewrites.md`): the side that fails makes a call that the other side makes too."""


@pytest.mark.parametrize("interpreter", INTERPRETERS)
@parametrized_by_law_and_variable(LAWS_THAT_KEEP_THE_FAILURES)
@given(st.data())
def test_term_laws_that_keep_the_calls_keep_the_failures(
    law: Law, variable: str, interpreter: Interpreter, data: st.DataObject
) -> None:
    """With a stage that fails in place of `variable`: both sides fail or neither does, and then they agree."""
    sides = data.draw(sides_of(law, failing=variable))
    one, other = sides.observed(interpreter, sides.before), sides.observed(interpreter, sides.after)
    event(f"run: {'failed' if one.observed.outputs is None else 'succeeded'}")
    assert (one.observed.outputs is None) == (other.observed.outputs is None)
    if one.observed.outputs is not None:
        assert one.observed == other.observed


LAWS_THAT_SAVE_CALLS = [law for law in LAWS if law.calls in ("no more on the left", "no more on the right")]


@pytest.mark.parametrize("interpreter", INTERPRETERS)
@parametrized_by_law_and_variable(LAWS_THAT_SAVE_CALLS)
@given(st.data())
def test_the_side_with_no_more_calls_succeeds_where_the_other_one_does(
    law: Law, variable: str, interpreter: Interpreter, data: st.DataObject
) -> None:
    """With a stage that fails in place of `variable`: where the side with more calls succeeds, the other side
    gives the same outputs with no more calls. It may succeed alone, because a call that it leaves out can fail:
    that is what lets it replace the other side, and not the other way round (`docs/decisions/law-rewrites.md`)."""
    sides = data.draw(sides_of(law, failing=variable))
    lhs, rhs = sides.observed(interpreter, sides.before).observed, sides.observed(interpreter, sides.after).observed
    fewer, more = (lhs, rhs) if law.calls == "no more on the left" else (rhs, lhs)
    if more.outputs is None:
        event(f"the side with more calls failed: {'with the other one' if fewer.outputs is None else 'alone'}")
    else:
        event("the side with more calls succeeded")
        assert fewer.outputs == more.outputs
        assert fewer.calls <= more.calls


def _has_a_product(term: Term) -> bool:
    return isinstance(term, Product) or any(map(_has_a_product, parts_of(term)))


LAWS_OF_PRODUCT = [law for law in LAWS if _has_a_product(law.lhs) or _has_a_product(law.rhs)]


@pytest.mark.parametrize("law", LAWS_OF_PRODUCT, ids=lambda law: law.name)
@settings(max_examples=15)
@given(st.data())
def test_runs_without_shared_memory_satisfy_the_laws_of_product(law: Law, data: st.DataObject) -> None:
    """Both sides give the outputs of the reference semantics in a run on backends that pickle, and no worker
    keeps an iterator: no other test runs a join there."""
    sides = data.draw(sides_of(law))
    one = sides.observed("run without shared memory", sides.before)
    other = sides.observed("run without shared memory", sides.after)
    assert one.observed.outputs is not None
    assert one.observed.outputs == other.observed.outputs == sides.observed("reference", sides.before).observed.outputs


# What `check_term_law` must reject: the checkers do not see a law that is data.
_A, _B, _C, _X = (TypeVariable(name) for name in "ABCX")
_F, _G = Var("f"), Var("g")
_DUPLICATE = Plumbing("duplicate")
_FEW = 3  # the outputs of a stage that stands twice in a row


def _first(inner: Term) -> Term:
    return Lifted("first", inner)


WRONG_TERM_LAWS = [
    Law(  # the two sides make other calls: a chain calls its tail once per output of its head
        name="the_calls_of_first_then_second",
        variables={"f": StageType(source=_A, target=_B), "g": StageType(source=_C, target=_X)},
        source=PairOf(_A, _C),
        lhs=Chain((_first(_F), Lifted("second", _G))),
        rhs=Product(_F, _G),
        calls="same",
    ),
    Law(  # the right side lacks the `swap` behind it
        name="the_types_of_swap_then_first",
        variables={"f": StageType(source=_A, target=_B)},
        source=PairOf(_X, _A),
        lhs=Chain((Plumbing("swap"), _first(_F))),
        rhs=Lifted("second", _F),
        calls="same",
    ),
    Law(
        name="the_outputs_of_a_stage_twice",
        variables={"f": StageType(source=_A, target=_A, max_outputs=_FEW)},
        source=_A,
        lhs=Chain((_F, _F)),
        rhs=_F,
        calls="unrelated",
    ),
    Law(  # the copy law with the wrong side of no more calls: the product calls f twice
        name="the_side_of_no_more_calls_of_a_copy",
        variables={"f": StageType(source=_A, target=_B, kind="at most one output")},
        source=_A,
        lhs=Chain((_F, _DUPLICATE)),
        rhs=Chain((_DUPLICATE, Product(_F, _F))),
        calls="no more on the right",
    ),
]


@pytest.mark.parametrize("law", WRONG_TERM_LAWS, ids=lambda law: law.name)
def test_the_check_of_a_term_law_rejects_a_wrong_law(law: Law) -> None:
    @settings(max_examples=200, database=None, phases=[Phase.generate], report_multiple_bugs=False)
    @given(st.data())
    def check(data: st.DataObject) -> None:
        check_term_law(law, "reference", data)

    with pytest.raises((AssertionError, TermTypeError)):
        check()
