"""Tests of the algebra of term rewriting (`rewriting.py`): the flat form, the properties of substitution, of
matching and of the places of a term, and the steps of an equation. The algebra knows no strom, and neither do
its tests: their language is arithmetic, whose row is the sum. That strom's terms are a language of the algebra
is tested with them (`test_terms.py`), and a law of strom as a rewrite with the laws (`test_laws.py`)."""

import ast
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import final

import package_imports
from hypothesis import given
from hypothesis import strategies as st
from rewriting import (
    Equation,
    Signature,
    Var,
    flat,
    in_a_row,
    matches,
    num_steps,
    positions,
    rewrites,
    substituted,
    variables_of,
)


# ----------------------------------------------------------------------------- the language of the tests
@final
@dataclass(frozen=True)
class Number:
    value: int


@final
@dataclass(frozen=True)
class Sum:
    """The row of the language: `a + (b + c)` and `(a + b) + c` have one flat form."""

    parts: tuple[Expression, ...]


@final
@dataclass(frozen=True)
class Negated:
    inner: Expression


@final
@dataclass(frozen=True)
class Times:
    left: Expression
    right: Expression


type Expression = Number | Sum | Negated | Times | Var


def parts_of(expression: Expression) -> tuple[Expression, ...]:
    match expression:
        case Number() | Var():
            return ()
        case Sum(parts):
            return parts
        case Negated(inner):
            return (inner,)
        case Times(left, right):
            return (left, right)


def with_parts(expression: Expression, parts: tuple[Expression, ...]) -> Expression:
    match expression:
        case Number() | Var():
            return expression
        case Sum():
            return Sum(parts)
        case Negated():
            (inner,) = parts
            return Negated(inner)
        case Times():
            left, right = parts
            return Times(left, right)


def _same_node(pattern: Expression, expression: Expression) -> bool:
    match pattern, expression:
        case Number(value), Number(other):
            return value == other
        case (Negated(), Negated()) | (Times(), Times()):
            return True
        case _:
            return False


def _sum_parts(expression: Expression) -> tuple[Expression, ...] | None:
    return expression.parts if isinstance(expression, Sum) else None


EXPRESSIONS: Signature[Expression] = Signature(
    parts_of=parts_of, with_parts=with_parts, same_node=_same_node, row_of=_sum_parts, row=Sum
)

X, Y = Var("x"), Var("y")
ZERO, ONE, TWO, THREE, FOUR = Number(0), Number(1), Number(2), Number(3), Number(4)

WITH_ZERO: Signature[Expression] = replace(EXPRESSIONS, unit=ZERO)
"""The same language with zero named as the unit of its sum."""

NEGATED_SUM = Equation[Expression](name="negated_sum", lhs=Sum((Negated(X), Negated(Y))), rhs=Negated(Sum((X, Y))))
TIMES_ZERO = Equation[Expression](name="times_zero", lhs=Times(X, ZERO), rhs=ZERO)
PLUS_ZERO = Equation[Expression](name="plus_zero", lhs=Sum((X, ZERO)), rhs=X)
TIMES_COMMUTES = Equation[Expression](name="times_commutes", lhs=Times(X, Y), rhs=Times(Y, X))


# ----------------------------------------------------------------------------- generated terms and patterns
def _sum(parts: list[Expression]) -> Expression:
    return Sum(tuple(parts))


def _larger(inner: st.SearchStrategy[Expression]) -> st.SearchStrategy[Expression]:
    return st.one_of(
        st.builds(Negated, inner), st.builds(Times, inner, inner), st.lists(inner, min_size=2, max_size=3).map(_sum)
    )


def expressions() -> st.SearchStrategy[Expression]:
    """A term of arithmetic, with sums in sums: no variable."""
    numbers: st.SearchStrategy[Expression] = st.builds(Number, st.integers(0, 3))
    return st.recursive(numbers, _larger, max_leaves=8)


def _generalised(
    draw: st.DrawFn, term: Expression, substitution: dict[str, Expression], signature: Signature[Expression]
) -> Expression:
    """`term` with some of its parts replaced by new variables, which `substitution` gets with the flat part."""
    if draw(st.integers(0, 3)) == 0:
        name = f"v{len(substitution)}"
        substitution[name] = flat(signature, term)
        return Var(name)
    return with_parts(term, tuple(_generalised(draw, part, substitution, signature) for part in parts_of(term)))


@st.composite
def patterns_with_bindings(
    draw: st.DrawFn, signature: Signature[Expression] = EXPRESSIONS
) -> tuple[Expression, dict[str, Expression], Expression]:
    """A pattern, a binding of its variables and the term that the pattern is with it: a generated term with
    some of its parts as variables. The bound terms are flat for `signature`."""
    term = draw(expressions())
    substitution: dict[str, Expression] = {}
    return _generalised(draw, term, substitution, signature), substitution, term


# ----------------------------------------------------------------------------- the algebra and its language
def test_the_algebra_and_its_tests_know_no_strom() -> None:
    """The algebra imports the standard library alone, and its tests besides it only what runs them."""
    here = Path(__file__).parent

    def imported_by(module: str) -> set[str]:
        tree = ast.parse((here / module).read_text(encoding="utf-8"))
        return {name.split(".")[0] for name in package_imports.imports(tree)} - set(sys.stdlib_module_names)

    assert imported_by("rewriting.py") == set()
    assert imported_by("test_rewriting.py") <= {"rewriting", "package_imports", "pytest", "hypothesis"}


@given(expressions())
def test_the_language_of_the_tests_keeps_the_rules_of_a_signature(term: Expression) -> None:
    """The rules of `Signature`, for the term and for each part of its parts."""
    for part, _ in positions(EXPRESSIONS, term):
        parts = parts_of(part)
        others = tuple(Var(f"part{index}") for index in range(len(parts)))
        assert with_parts(part, parts) == part
        assert parts_of(with_parts(part, others)) == others
        assert _sum_parts(part) == (parts if isinstance(part, Sum) else None)
    assert _sum_parts(Sum((term, term))) == (term, term)
    assert parts_of(X) == ()
    assert _sum_parts(X) is None


# ----------------------------------------------------------------------------- the flat form
def test_terms_in_a_row_are_one_row_without_nesting() -> None:
    assert in_a_row(EXPRESSIONS, (ONE, Sum((TWO, THREE)))) == Sum((ONE, TWO, THREE))
    assert in_a_row(EXPRESSIONS, (Sum((ONE, TWO)), THREE)) == Sum((ONE, TWO, THREE))
    assert in_a_row(EXPRESSIONS, (ONE,)) == ONE  # one term is no row


def test_the_flat_form_reaches_the_rows_inside_other_nodes() -> None:
    nested = Sum((ONE, Sum((TWO, THREE))))
    row = Sum((ONE, TWO, THREE))
    assert flat(EXPRESSIONS, nested) == flat(EXPRESSIONS, Sum((Sum((ONE, TWO)), THREE))) == row
    assert flat(EXPRESSIONS, Times(nested, Negated(Sum((nested,))))) == Times(row, Negated(row))


@given(expressions())
def test_the_flat_form_has_no_row_in_a_row_and_is_its_own_flat_form(term: Expression) -> None:
    flattened = flat(EXPRESSIONS, term)
    assert flat(EXPRESSIONS, flattened) == flattened
    for part, _ in positions(EXPRESSIONS, flattened):
        if isinstance(part, Sum):
            assert len(part.parts) > 1
            assert not any(isinstance(inner, Sum) for inner in part.parts)


# ----------------------------------------------------------------------------- substitution
def test_substitution_puts_a_term_in_place_of_each_variable_it_binds() -> None:
    pattern = Times(Negated(Sum((X, Y))), X)
    assert substituted(EXPRESSIONS, pattern, {"x": ONE}) == Times(Negated(Sum((ONE, Y))), ONE)
    assert substituted(EXPRESSIONS, pattern, {"x": ONE, "y": TWO, "z": THREE}) == Times(Negated(Sum((ONE, TWO))), ONE)
    assert variables_of(EXPRESSIONS, pattern) == {"x", "y"}
    assert variables_of(EXPRESSIONS, substituted(EXPRESSIONS, pattern, {"x": ONE})) == {"y"}


@given(patterns_with_bindings())
def test_the_empty_substitution_changes_nothing(drawn: tuple[Expression, dict[str, Expression], Expression]) -> None:
    pattern, _, term = drawn
    assert substituted(EXPRESSIONS, pattern, {}) == pattern
    assert substituted(EXPRESSIONS, term, {"x": ONE}) == term  # a term has no variable


@given(patterns_with_bindings())
def test_two_substitutions_in_a_row_are_the_composed_one(
    drawn: tuple[Expression, dict[str, Expression], Expression],
) -> None:
    pattern, substitution, _ = drawn
    halves: dict[str, Expression] = {name: Sum((Var(f"{name}a"), Var(f"{name}b"))) for name in substitution}
    second = {f"{name}a": part for name, part in substitution.items()} | {f"{name}b": ONE for name in substitution}
    composed = {name: substituted(EXPRESSIONS, half, second) for name, half in halves.items()}
    once = substituted(EXPRESSIONS, substituted(EXPRESSIONS, pattern, halves), second)
    assert once == substituted(EXPRESSIONS, pattern, composed)


# ----------------------------------------------------------------------------- matching
@given(patterns_with_bindings())
def test_matching_is_the_inverse_of_substitution(drawn: tuple[Expression, dict[str, Expression], Expression]) -> None:
    """It finds the binding that a term was made with, and every binding it finds gives the term back, both up
    to the nesting of rows."""
    pattern, substitution, term = drawn
    found = list(matches(EXPRESSIONS, pattern, term))
    assert substitution in found
    flat_term = flat(EXPRESSIONS, term)
    assert all(flat(EXPRESSIONS, substituted(EXPRESSIONS, pattern, binding)) == flat_term for binding in found)


def test_a_variable_named_twice_stands_for_one_term() -> None:
    assert list(matches(EXPRESSIONS, Times(X, X), Times(ONE, ONE))) == [{"x": ONE}]
    assert list(matches(EXPRESSIONS, Times(X, X), Times(ONE, TWO))) == []
    assert list(matches(EXPRESSIONS, Sum((X, X)), Sum((ONE, TWO, ONE, TWO)))) == [{"x": Sum((ONE, TWO))}]
    assert list(matches(EXPRESSIONS, Sum((X, X)), Sum((ONE, TWO, ONE)))) == []


def test_a_variable_of_a_row_takes_one_part_or_several_in_a_row() -> None:
    found = list(matches(EXPRESSIONS, Sum((X, Y)), Sum((ONE, TWO, THREE))))
    assert found == [{"x": ONE, "y": Sum((TWO, THREE))}, {"x": Sum((ONE, TWO)), "y": THREE}]
    assert list(matches(EXPRESSIONS, Sum((X, Negated(Y))), Sum((ONE, TWO, Negated(THREE))))) == [
        {"x": Sum((ONE, TWO)), "y": THREE}
    ]
    assert list(matches(EXPRESSIONS, Sum((X, Y)), ONE)) == []  # each variable takes a part


def test_matching_works_up_to_the_nesting_of_rows() -> None:
    nested, other = Sum((ONE, Sum((TWO, THREE)))), Sum((Sum((ONE, TWO)), THREE))
    assert list(matches(EXPRESSIONS, nested, other)) == [{}]
    assert list(matches(EXPRESSIONS, Sum((Sum((ONE, X)), THREE)), nested)) == [{"x": TWO}]


def test_a_node_matches_what_its_signature_takes_for_the_same_node() -> None:
    assert list(matches(EXPRESSIONS, Negated(X), Negated(ONE))) == [{"x": ONE}]
    assert list(matches(EXPRESSIONS, Times(X, Y), Times(ONE, TWO))) == [{"x": ONE, "y": TWO}]
    assert list(matches(EXPRESSIONS, Negated(X), Times(ONE, TWO))) == []
    assert list(matches(EXPRESSIONS, Negated(X), Sum((ONE, TWO)))) == []  # a row is no node of another kind
    assert list(matches(EXPRESSIONS, ONE, ONE)) == [{}]
    assert list(matches(EXPRESSIONS, ONE, TWO)) == []  # the value of a number is its signature's to compare
    assert list(matches(EXPRESSIONS, Times(X, ZERO), Times(ONE, TWO))) == []


# ----------------------------------------------------------------------------- the places of a term
def test_the_positions_of_a_row_hold_its_neighbours() -> None:
    row = Sum((ONE, Negated(TWO), THREE))
    assert [part for part, _ in positions(EXPRESSIONS, row)] == [
        row,
        Sum((ONE, Negated(TWO))),
        Sum((Negated(TWO), THREE)),
        ONE,
        Negated(TWO),
        TWO,
        THREE,
    ]


def test_a_row_put_in_place_of_neighbours_is_put_as_its_parts() -> None:
    row = Sum((ONE, TWO, THREE))
    put = next(put for part, put in positions(EXPRESSIONS, row) if part == Sum((ONE, TWO)))
    assert put(FOUR) == Sum((FOUR, THREE))
    assert put(Sum((FOUR, FOUR))) == Sum((FOUR, FOUR, THREE))


@given(expressions())
def test_a_position_is_a_lens(term: Expression) -> None:
    """The part put back gives the term, what is put is found there, and the last put counts."""
    new, newer = Var("new"), Var("newer")
    for part, put in positions(EXPRESSIONS, term):
        assert put(part) == term
        puts_again = [again for found, again in positions(EXPRESSIONS, put(new)) if found == new]
        assert len(puts_again) == 1
        assert puts_again[0](newer) == put(newer)


@given(expressions())
def test_the_positions_of_a_term_hold_each_part_of_its_parts(term: Expression) -> None:
    def inner_parts(of: Expression) -> list[Expression]:
        return [of, *[inner for part in parts_of(of) for inner in inner_parts(part)]]

    found = [part for part, _ in positions(EXPRESSIONS, term)]
    assert all(part in found for part in inner_parts(term))


# ----------------------------------------------------------------------------- the steps of an equation
def test_a_rewrite_puts_the_other_side_of_an_equation_where_one_side_matches() -> None:
    term = Sum((ONE, Sum((Negated(TWO), Negated(THREE))), FOUR))
    assert list(rewrites(EXPRESSIONS, NEGATED_SUM, term)) == [Sum((ONE, Negated(Sum((TWO, THREE))), FOUR))]


def test_an_equation_runs_both_ways_and_at_every_binding() -> None:
    negated = Negated(Sum((ONE, TWO, THREE)))
    assert list(rewrites(EXPRESSIONS, NEGATED_SUM, negated)) == [
        Sum((Negated(ONE), Negated(Sum((TWO, THREE))))),
        Sum((Negated(Sum((ONE, TWO))), Negated(THREE))),
    ]
    steps = list(rewrites(EXPRESSIONS, NEGATED_SUM, negated))
    assert all(negated in rewrites(EXPRESSIONS, NEGATED_SUM, back) for back in steps)


def test_an_equation_whose_right_side_lacks_a_variable_runs_from_the_left_only() -> None:
    assert list(rewrites(EXPRESSIONS, TIMES_ZERO, Sum((Times(ONE, ZERO), TWO)))) == [Sum((ZERO, TWO))]
    assert list(rewrites(EXPRESSIONS, TIMES_ZERO, Sum((ZERO, TWO)))) == []


def test_a_rewrite_is_flat_and_is_found_inside_another_node() -> None:
    term = Times(Sum((Sum((ONE, Negated(TWO))), Negated(THREE))), FOUR)
    assert list(rewrites(EXPRESSIONS, NEGATED_SUM, term)) == [Times(Sum((ONE, Negated(Sum((TWO, THREE))))), FOUR)]


@given(expressions())
def test_the_rewrites_of_a_term_are_flat_and_differ_from_it(term: Expression) -> None:
    for step in rewrites(EXPRESSIONS, NEGATED_SUM, term):
        assert flat(EXPRESSIONS, step) == step
        assert step != flat(EXPRESSIONS, term)


def test_a_use_of_an_equation_that_gives_the_term_itself_is_no_rewrite() -> None:
    assert list(rewrites(EXPRESSIONS, TIMES_COMMUTES, Times(ONE, ONE))) == []
    assert set(rewrites(EXPRESSIONS, TIMES_COMMUTES, Times(ONE, TWO))) == {Times(TWO, ONE)}


# ----------------------------------------------------------------------------- the unit of a row
def test_the_flat_form_has_no_unit_in_a_row() -> None:
    assert flat(WITH_ZERO, Sum((ONE, ZERO, Sum((ZERO, TWO))))) == Sum((ONE, TWO))
    assert flat(WITH_ZERO, Sum((ZERO, ONE))) == ONE  # one part is no row
    assert flat(WITH_ZERO, Sum((ZERO, Sum((ZERO, ZERO))))) == ZERO  # a row of units alone is the unit
    assert flat(WITH_ZERO, Times(ZERO, Negated(Sum((ONE, ZERO))))) == Times(ZERO, Negated(ONE))  # it stays elsewhere
    assert flat(EXPRESSIONS, Sum((ONE, ZERO))) == Sum((ONE, ZERO))  # a language that names no unit keeps it


@given(expressions())
def test_the_flat_form_with_a_unit_is_its_own_flat_form(term: Expression) -> None:
    flattened = flat(WITH_ZERO, term)
    assert flat(WITH_ZERO, flattened) == flattened
    for part, _ in positions(WITH_ZERO, flattened):
        if isinstance(part, Sum):
            assert len(part.parts) > 1
            assert not any(isinstance(inner, Sum) or inner == ZERO for inner in part.parts)


def test_a_variable_of_a_row_takes_no_part_and_stands_for_the_unit() -> None:
    assert list(matches(WITH_ZERO, Sum((X, Y)), ONE)) == [{"x": ZERO, "y": ONE}, {"x": ONE, "y": ZERO}]
    assert list(matches(WITH_ZERO, Sum((X, Negated(Y))), Negated(ONE))) == [{"x": ZERO, "y": ONE}]
    assert list(matches(WITH_ZERO, Sum((X, Y, Negated(ONE))), Sum((TWO, Negated(ONE))))) == [
        {"x": ZERO, "y": TWO},
        {"x": TWO, "y": ZERO},
    ]
    assert list(matches(WITH_ZERO, Sum((Negated(X), Negated(Y))), Negated(ONE))) == []  # another pattern takes a part


@given(patterns_with_bindings(WITH_ZERO))
def test_matching_with_a_unit_is_the_inverse_of_substitution(
    drawn: tuple[Expression, dict[str, Expression], Expression],
) -> None:
    """As without a unit, up to the units of the rows too: a variable that was bound to the unit is found so."""
    pattern, substitution, term = drawn
    found = list(matches(WITH_ZERO, pattern, term))
    assert substitution in found
    flat_term = flat(WITH_ZERO, term)
    assert all(flat(WITH_ZERO, substituted(WITH_ZERO, pattern, binding)) == flat_term for binding in found)


def test_an_equation_fits_its_instance_with_the_unit_for_a_variable() -> None:
    assert list(rewrites(WITH_ZERO, NEGATED_SUM, Negated(ONE))) == [
        Sum((Negated(ZERO), Negated(ONE))),
        Sum((Negated(ONE), Negated(ZERO))),
    ]
    assert list(rewrites(EXPRESSIONS, NEGATED_SUM, Negated(ONE))) == []


def test_a_rewrite_leaves_no_unit_in_a_row() -> None:
    term = Sum((Times(ONE, ZERO), TWO))
    assert list(rewrites(WITH_ZERO, TIMES_ZERO, term)) == [TWO]
    assert num_steps(WITH_ZERO, [TIMES_ZERO], term, TWO, 1, _any) == 1
    assert num_steps(EXPRESSIONS, [TIMES_ZERO], term, TWO, 1, _any) is None


def test_the_law_of_the_unit_gives_no_rewrite() -> None:
    """Its two sides have one flat form, so every use of it gives the term itself."""
    assert list(rewrites(WITH_ZERO, PLUS_ZERO, Sum((ONE, Negated(TWO))))) == []
    assert ONE in rewrites(EXPRESSIONS, PLUS_ZERO, Sum((ONE, ZERO)))  # a step, for a language that names no unit


@given(expressions())
def test_the_rewrites_of_a_term_with_a_unit_are_flat_and_differ_from_it(term: Expression) -> None:
    for equation in (NEGATED_SUM, TIMES_ZERO, PLUS_ZERO):
        for step in rewrites(WITH_ZERO, equation, term):
            assert flat(WITH_ZERO, step) == step
            assert step != flat(WITH_ZERO, term)


# ----------------------------------------------------------------------------- the steps between two terms
DOUBLE_NEGATION = Equation[Expression](name="double_negation", lhs=Negated(Negated(X)), rhs=X)
EQUATIONS = [NEGATED_SUM, DOUBLE_NEGATION]
NEGATED_TWICE = Sum((Negated(Negated(ONE)), Negated(TWO)))  # -(-1) + -2
ONE_STEP_ON = Negated(Sum((Negated(ONE), TWO)))  # -(-1 + 2), by the negated sum
TWO_STEPS_ON = Sum((ONE, Negated(TWO)))  # 1 + -2, by the double negation alone


def _any(_: Expression) -> bool:
    return True


def test_the_steps_between_two_terms_are_counted_up_to_the_nesting_of_rows() -> None:
    assert num_steps(EXPRESSIONS, EQUATIONS, NEGATED_TWICE, NEGATED_TWICE, 0, _any) == 0
    assert num_steps(EXPRESSIONS, EQUATIONS, Sum((ONE, Sum((TWO, THREE)))), Sum((Sum((ONE, TWO)), THREE)), 0, _any) == 0
    assert num_steps(EXPRESSIONS, EQUATIONS, NEGATED_TWICE, ONE_STEP_ON, 2, _any) == 1
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, NEGATED_TWICE, 1, _any) == 1  # an equation runs both ways
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, TWO_STEPS_ON, 2, _any) == 2
    assert num_steps(EXPRESSIONS, EQUATIONS, NEGATED_TWICE, TWO_STEPS_ON, 2, _any) == 1  # the fewest steps


def test_a_goal_out_of_reach_of_the_bound_has_no_number_of_steps() -> None:
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, TWO_STEPS_ON, 1, _any) is None
    assert num_steps(EXPRESSIONS, EQUATIONS, NEGATED_TWICE, ONE_STEP_ON, 0, _any) is None
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE, TWO, 3, _any) is None  # no equation leads there
    assert num_steps(EXPRESSIONS, [], NEGATED_TWICE, ONE_STEP_ON, 3, _any) is None


def test_the_steps_between_two_terms_lead_through_admitted_terms_only() -> None:
    """The one path of two steps leads through `NEGATED_TWICE`, which alone is asked for, once: not the start,
    not the goal, and none of the other rewrites of the start, from which no step leads to the goal."""
    asked: list[Expression] = []

    def admits(term: Expression) -> bool:
        asked.append(term)
        return term != NEGATED_TWICE

    assert len(set(rewrites(EXPRESSIONS, DOUBLE_NEGATION, ONE_STEP_ON))) > 1
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, TWO_STEPS_ON, 2, admits) is None
    assert asked == [NEGATED_TWICE]
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, TWO_STEPS_ON, 3, admits) == 3  # around it
    assert len(asked[1:]) == len(set(asked[1:]))  # in the second search too, each once
    assert num_steps(EXPRESSIONS, EQUATIONS, ONE_STEP_ON, NEGATED_TWICE, 1, admits) == 1  # the goal, not admitted
