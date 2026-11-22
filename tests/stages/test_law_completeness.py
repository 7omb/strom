"""Tests that the laws are complete for the small terms: the laws (`term_laws.TERM_LAWS`) explain every equation
that the enumerator of small terms finds (`enumeration`), but the accepted laws, `term_laws.ACCEPTED_LAWS`. So a
new combinator, a new pure stage or a law that is taken out shows as an equation that nothing explains
(`docs/decisions/law-completeness.md`).

When the first test names an equation: judge it, and make it a law or an accepted law. When the second one
fails for an accepted law: take it out, because the laws explain it now. That an accepted law holds is tested
with the laws (`test_combinators.py`)."""

from collections.abc import Sequence

import pytest
from enumeration import FEW_TYPES, VARIABLES, Enumerator, FoundEquation, Symbols, equation_line, explains
from items import INT, SomeTypeRep, pair_of
from laws import Law, instantiated
from rewriting import Equation, substituted
from term_laws import ACCEPTED_LAWS, LAWS, TERM_LAWS
from terms import TERMS, Term, flat

SYMBOLS = Symbols(types=FEW_TYPES, variables=["f", "g"])
"""Two variables, so that a `product` or a `route` of two different stages is among the terms."""
MAX_SIZE = 3
MAX_STEPS = 2


def source_of(law: Law) -> SomeTypeRep:
    """The type of the inputs of `law` where the enumerator states it: with ints for its parameters."""
    return instantiated(law.source, dict.fromkeys(law.parameters, INT))


def equations_up_to(max_size: int, symbols: Symbols, laws: Sequence[Equation[Term]]) -> list[FoundEquation]:
    enumerator = Enumerator(symbols, MAX_STEPS, laws)
    return [equation for _ in range(max_size) for equation in enumerator.next_size().equations]


def unexplained(equations: list[FoundEquation]) -> list[str]:
    """The equations that the laws of their run do not explain, as the lines of the enumerator's command."""
    return [equation_line(equation) for equation in equations if equation.explained_by != "the laws"]


def test_the_laws_and_the_accepted_laws_explain_every_equation_up_to_size_3() -> None:
    """The accepted laws are laws of the run, so that each explains itself and what follows from it. Each of
    them is an equation that the enumeration states: a term and the first term of its class."""
    equations = equations_up_to(MAX_SIZE, SYMBOLS, LAWS)
    assert unexplained(equations) == []
    stated = {(equation.source, flat(equation.lhs), flat(equation.rhs)) for equation in equations}
    assert [law.name for law in ACCEPTED_LAWS if (source_of(law), flat(law.lhs), flat(law.rhs)) not in stated] == []


@pytest.mark.parametrize("law", ACCEPTED_LAWS, ids=lambda law: law.name)
def test_an_accepted_law_does_not_follow_from_the_laws(law: Law) -> None:
    """In the steps of the first test: else it explains nothing there and has no place in the list."""
    lhs, rhs = substituted(TERMS, law.lhs, VARIABLES), substituted(TERMS, law.rhs, VARIABLES)
    assert not explains(TERM_LAWS, source_of(law), lhs, rhs, MAX_STEPS)


def test_a_law_taken_out_shows_as_an_unexplained_equation() -> None:
    symbols = Symbols(types=[INT, pair_of(INT, INT)], variables=[], plumbing=["swap"], combinators=set())
    without = [law for law in TERM_LAWS if law.name != "swap_undoes_swap"]
    line = "  2 (int, int) -> (int, int):  swap | swap  =  identity   (the same calls)"
    assert unexplained(equations_up_to(2, symbols, [*without, *ACCEPTED_LAWS])) == [line]
    assert unexplained(equations_up_to(2, symbols, LAWS)) == []
