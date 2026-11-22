"""Tests of the laws as data (`laws.py`): the types of a law, what a law declares, and a law as a rewrite of
terms. That a law holds of strom is tested with the laws (`stages/test_combinators.py`)."""

from collections import Counter

import pytest
from hash_leaves import LeafNumber
from items import INT, SomeTypeRep, list_of, pair_of, sum_of
from laws import Law, ListOf, PairOf, StageType, SumOf, TypeVariable, calls_fit, instantiated, parameters_of
from rewriting import Var, rewrites
from terms import TERMS, Chain, Gather, Leaf, Lifted, Plumbing, Product, Term

A, B, C, X = TypeVariable("A"), TypeVariable("B"), TypeVariable("C"), TypeVariable("X")
F, G = Var("f"), Var("g")
IDENTITY = Plumbing("identity")
ONE = Leaf(LeafNumber(1), INT, 1, "one", "event loop", 1, 1)
TWO = Leaf(LeafNumber(2), INT, 2, "some", "io list", 2, 1)
THREE = Leaf(LeafNumber(3), INT, 3, "keep", "async", 2, 1)


def first(inner: Term) -> Term:
    return Lifted("first", inner)


FIRST_OF_CHAIN = Law(
    name="first_of_chain",
    variables={"f": StageType(source=A, target=B), "g": StageType(source=B, target=C)},
    source=PairOf(A, X),
    lhs=Chain((first(F), first(G))),
    rhs=first(Chain((F, G))),
    calls="same",
)
DISCARD = Law(
    name="discard",
    variables={"f": StageType(source=A, target=B), "g": StageType(source=C, target=X)},
    source=PairOf(A, C),
    lhs=Chain((Product(F, G), Plumbing("fst"))),
    rhs=Chain((Plumbing("fst"), F)),
    calls="no more on the right",
)


# ----------------------------------------------------------------------------- the types of a law
def test_a_type_expression_with_types_in_place_of_its_parameters() -> None:
    types: dict[str, SomeTypeRep] = {"A": INT, "B": pair_of(INT, INT)}
    assert instantiated(A, types) == INT
    assert instantiated(PairOf(A, SumOf(B, ListOf(A))), types) == pair_of(INT, sum_of(pair_of(INT, INT), list_of(INT)))
    assert instantiated(PairOf(A, list_of(INT)), types) == pair_of(INT, list_of(INT))  # a type is itself
    with pytest.raises(KeyError):
        instantiated(C, types)


def test_the_parameters_of_a_type_expression_and_of_a_law() -> None:
    assert parameters_of(PairOf(A, SumOf(B, ListOf(A)))) == {"A", "B"}
    assert parameters_of(INT) == set()
    assert FIRST_OF_CHAIN.parameters == {"A", "B", "C", "X"}


# ----------------------------------------------------------------------------- a law
def test_a_law_declares_the_variables_that_its_sides_name() -> None:
    with pytest.raises(ValueError, match=r"the law wrong names the variables \['f', 'g'\], not \['f'\]"):
        Law(
            name="wrong",
            variables={"f": StageType(source=A, target=B)},
            source=A,
            lhs=Chain((F, G)),
            rhs=F,
            calls="unrelated",
        )


def test_the_calls_of_two_sides_fit_what_a_law_says_of_them() -> None:
    once, twice = Counter(["f"]), Counter(["f", "f"])
    other = Counter(["g"])
    assert calls_fit("same", once, once)
    assert not calls_fit("same", once, twice)
    assert calls_fit("no more on the left", once, twice)
    assert calls_fit("no more on the left", once, once)
    assert not calls_fit("no more on the left", twice, once)
    assert not calls_fit("no more on the left", once, other)  # another call, not fewer
    assert calls_fit("no more on the right", twice, once)
    assert not calls_fit("no more on the right", once, twice)
    assert calls_fit("unrelated", once, other)


def test_a_law_and_its_variables_are_made_with_keywords() -> None:
    with pytest.raises(TypeError):
        StageType(A, B)  # type: ignore[call-arg]  # pyright: ignore[reportCallIssue]  # ty: ignore[too-many-positional-arguments, missing-argument]


# ----------------------------------------------------------------------------- a law as a rewrite
def test_a_law_is_an_equation_that_rewrites_a_term_both_ways() -> None:
    """A variable of a chain stands for a part of it, for several, or for `identity`, the unit of a chain."""
    lifted = first(Chain((ONE, TWO, THREE)))
    assert list(rewrites(TERMS, FIRST_OF_CHAIN, lifted)) == [
        Chain((first(IDENTITY), lifted)),
        Chain((first(ONE), first(Chain((TWO, THREE))))),
        Chain((first(Chain((ONE, TWO))), first(THREE))),
        Chain((lifted, first(IDENTITY))),
    ]
    assert all(lifted in rewrites(TERMS, FIRST_OF_CHAIN, back) for back in rewrites(TERMS, FIRST_OF_CHAIN, lifted))


def test_a_law_whose_right_side_lacks_a_variable_rewrites_from_the_left_only() -> None:
    discarded = Chain((Plumbing("fst"), ONE))
    assert list(rewrites(TERMS, DISCARD, Chain((Product(ONE, TWO, 2), Plumbing("fst"))))) == [discarded]
    assert list(rewrites(TERMS, DISCARD, discarded)) == []


def test_a_rewrite_keeps_the_settings_of_the_node_around_it() -> None:
    term = Gather(Chain((Chain((ONE, first(TWO))), first(THREE))), 2, 1)
    steps = list(rewrites(TERMS, FIRST_OF_CHAIN, term))
    assert steps[0] == Gather(Chain((ONE, first(Chain((TWO, THREE))))), 2, 1)
    assert all(isinstance(step, Gather) and (step.concurrency, step.buffer_size) == (2, 1) for step in steps)
