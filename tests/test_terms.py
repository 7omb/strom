"""Tests of the terms of the generated pipelines (`terms.py`): their text, their parts, the flat form of their
chains, the terms as a language of the algebra of rewriting (`TERMS`) and the bound of their outputs."""

import pytest
from hash_leaves import LeafNumber
from items import INT
from rewriting import Var, matches
from terms import (
    MAX_OUTPUTS,
    TERMS,
    Chain,
    Gather,
    Leaf,
    Lifted,
    Loop,
    Mapped,
    Plumbing,
    Product,
    Route,
    Term,
    Where,
    chain,
    flat,
    output_bound,
    parts_of,
    same_node,
    shown,
    with_parts,
)

ONE = Leaf(LeafNumber(1), INT, 1, "one", "event loop", 1, 1)
SOME = Leaf(LeafNumber(2), INT, 2, "some", "io list", 2, 1)
KEEP = Leaf(LeafNumber(3), INT, 3, "keep", "async", 2, 1)
FILTER = Where(LeafNumber(4), 4)
F, G = Var("f"), Var("g")

EVERY_NODE: list[Term] = [
    ONE,
    FILTER,
    Plumbing("swap"),
    Chain((ONE, SOME, KEEP)),
    Lifted("first", SOME),
    Mapped("first", ONE),
    Product(ONE, SOME, 2),
    Route(ONE, SOME, 2),
    Gather(SOME, 2, 1),
    Loop(SOME, 2, 1),
    F,
]


@pytest.mark.parametrize(
    ("term", "text"),
    [
        (ONE, "one_1"),
        (FILTER, "where_4"),
        (Plumbing("swap"), "swap"),
        (Chain((ONE, SOME)), "one_1 | some_2"),
        (Chain((ONE, Chain((SOME, KEEP)))), "one_1 | (some_2 | keep_3)"),
        (Lifted("first", Chain((ONE, SOME))), "first(one_1 | some_2)"),
        (Lifted("right", ONE), "right(one_1)"),
        (Mapped("each", ONE), "mapped_each(one_1)"),
        (Product(ONE, Plumbing("identity")), "product(one_1, identity)"),
        (Route(ONE, SOME, 2), "route(one_1, some_2)"),
        (Gather(SOME), "gather(some_2)"),
        (Loop(Chain((Lifted("first", F), Plumbing("spend_fuel")))), "loop(first(f) | spend_fuel)"),
    ],
    ids=lambda case: case if isinstance(case, str) else "",
)
def test_the_text_of_a_term(term: Term, text: str) -> None:
    assert shown(term) == text


def test_chain_puts_terms_in_a_row_without_nesting() -> None:
    assert chain(ONE, chain(SOME, KEEP)) == chain(chain(ONE, SOME), KEEP) == Chain((ONE, SOME, KEEP))
    assert chain(ONE) == ONE  # one term is no chain


def test_a_chain_keeps_the_nesting_it_was_made_with() -> None:
    """As `|` does: `a | (b | c)` and `(a | b) | c` are two stages, and a generator draws both."""
    nested = Chain((ONE, Chain((SOME, KEEP))))
    assert nested != Chain((Chain((ONE, SOME)), KEEP)) != Chain((ONE, SOME, KEEP))
    assert flat(nested) == flat(Chain((Chain((ONE, SOME)), KEEP))) == Chain((ONE, SOME, KEEP))


def test_the_flat_form_reaches_the_chains_inside_other_nodes() -> None:
    nested = Chain((ONE, Chain((SOME, KEEP))))
    term = Loop(Product(nested, Lifted("first", Chain((nested,))), 2), 2, 1)
    row = Chain((ONE, SOME, KEEP))
    assert flat(term) == Loop(Product(row, Lifted("first", row), 2), 2, 1)
    assert flat(flat(term)) == flat(term)


@pytest.mark.parametrize("term", EVERY_NODE, ids=shown)
def test_a_node_made_of_its_own_parts_is_the_node(term: Term) -> None:
    assert with_parts(term, parts_of(term)) == term


@pytest.mark.parametrize("term", [node for node in EVERY_NODE if parts_of(node)], ids=shown)
def test_a_node_made_of_other_parts_has_those_parts_and_its_settings(term: Term) -> None:
    others = tuple(Var(f"part{index}") for index in range(len(parts_of(term))))
    rebuilt = with_parts(term, others)
    assert parts_of(rebuilt) == others
    assert type(rebuilt) is type(term)
    assert with_parts(rebuilt, parts_of(term)) == term  # the side of a lifting and the settings stayed


# ----------------------------------------------------------------------------- the terms as a language
@pytest.mark.parametrize("term", EVERY_NODE, ids=shown)
def test_the_chain_is_the_row_of_the_terms(term: Term) -> None:
    """The rules of `rewriting.Signature` for the row; those of the parts are the two tests above."""
    assert TERMS.row_of(term) == (parts_of(term) if isinstance(term, Chain) else None)
    assert TERMS.row_of(TERMS.row((term, term))) == (term, term)


def test_a_variable_has_no_parts_and_is_no_chain() -> None:
    assert parts_of(F) == ()
    assert TERMS.row_of(F) is None


def test_a_node_matches_its_kind_with_its_settings() -> None:
    assert list(matches(TERMS, Product(F, G), Product(ONE, SOME, 2))) == [{"f": ONE, "g": SOME}]  # None fits any buffer
    assert list(matches(TERMS, Product(F, G, 2), Product(ONE, SOME, 2))) == [{"f": ONE, "g": SOME}]
    assert list(matches(TERMS, Product(F, G, 1), Product(ONE, SOME, 2))) == []
    assert list(matches(TERMS, Product(F, G), Route(ONE, SOME))) == []
    assert list(matches(TERMS, Lifted("first", F), Lifted("second", ONE))) == []
    assert list(matches(TERMS, Gather(F, None, 1), Gather(ONE, 2, 1))) == [{"f": ONE}]
    assert list(matches(TERMS, Loop(F, 1, None), Loop(ONE, 2, 1))) == []
    assert list(matches(TERMS, ONE, ONE)) == [{}]
    assert list(matches(TERMS, ONE, SOME)) == []
    assert list(matches(TERMS, Plumbing("fst"), Plumbing("snd"))) == []
    assert list(matches(TERMS, FILTER, FILTER)) == [{}]
    assert list(matches(TERMS, FILTER, Where(LeafNumber(5), 4))) == []


@pytest.mark.parametrize("term", EVERY_NODE, ids=shown)
def test_a_node_is_the_same_node_as_itself_and_as_no_other_kind(term: Term) -> None:
    """A variable and a chain apart: the algebra asks `same_node` for neither."""
    others = [other for other in EVERY_NODE if other is not term]
    assert same_node(term, term) == (not isinstance(term, Chain | Var))
    assert not any(same_node(term, other) for other in others)


# each case has a larger bound than a wrong rule would give: the product for a chain and a `product`, the larger
# branch for a route, one for a gather, the body applied twice for a loop
@pytest.mark.parametrize(
    ("term", "bound"),
    [
        (ONE, 1),
        (SOME, 3),
        (KEEP, 1),
        (FILTER, 1),
        (Plumbing("identity"), 1),
        (Plumbing("flatten"), MAX_OUTPUTS),
        (Plumbing("at_most_three"), 3),
        (Chain((SOME, ONE, SOME)), 9),
        (Lifted("second", SOME), 3),
        (Mapped("left", ONE), 1),
        (Plumbing("cartesian"), 1),
        (Product(SOME, SOME), 9),
        (Route(SOME, ONE), 3),
        (Gather(Chain((SOME, SOME))), 1),
        (Loop(Chain((Lifted("first", SOME), Plumbing("count_down")))), 9),
    ],
    ids=lambda case: shown(case) if not isinstance(case, int) else "",
)
def test_the_bound_of_the_outputs_of_a_term(term: Term, bound: int) -> None:
    assert output_bound(term) == bound


def test_a_pattern_has_no_bound() -> None:
    with pytest.raises(ValueError, match="the variable f has no bound"):
        output_bound(Chain((ONE, F)))
    assert G != F
