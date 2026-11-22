"""Tests of the enumerator of small terms (`enumeration.py`), on small sets of symbols: the equations it finds,
what explains them, and the lines of its command."""

from collections import Counter
from collections.abc import Sequence

import pytest
from enumeration import (
    SEEDS,
    VARIABLES,
    Enumerator,
    Explanation,
    FoundEquation,
    SizeReport,
    Symbols,
    call_relation,
    equation_line,
    explains,
    main,
    observation_of,
    summary_line,
)
from hash_leaves import LeafCall, LeafNumber
from items import INT, Digest, SomeTypeRep, list_of, pair_of, sum_of
from laws import CallRelation
from rewriting import Equation, Var
from term_laws import CATEGORY_LAWS, TERM_LAWS
from terms import Chain, Gather, Lifted, Loop, Plumbing, Term, parts_of

PAIR, SUM = pair_of(INT, INT), sum_of(INT, INT)
F, G = Var("f"), Var("g")
IDENTITY, SWAP, FST = Plumbing("identity"), Plumbing("swap"), Plumbing("fst")
SECOND_IS_SWAPPED_FIRST = next(law for law in TERM_LAWS if law.name == "second_is_swapped_first")


def equations_up_to(
    max_size: int, symbols: Symbols, max_steps: int = 1, laws: Sequence[Equation[Term]] = TERM_LAWS
) -> list[FoundEquation]:
    enumerator = Enumerator(symbols, max_steps, laws)
    return [equation for _ in range(max_size) for equation in enumerator.next_size().equations]


def the_equation(equations: list[FoundEquation], lhs: Term, source: SomeTypeRep) -> FoundEquation:
    (found,) = [equation for equation in equations if equation.lhs == lhs and equation.source == source]
    return found


def has_a_loop(term: Term) -> bool:
    return isinstance(term, Loop) or any(map(has_a_loop, parts_of(term)))


# ----------------------------------------------------------------------------- the equations and what explains them
def test_an_equation_that_is_a_law_is_explained_by_the_laws() -> None:
    symbols = Symbols(types=[INT, PAIR], variables=["f", "g"], plumbing=[], combinators={"first"})
    lifted_twice = Chain((Lifted("first", F), Lifted("first", G)))
    found = the_equation(equations_up_to(4, symbols), lifted_twice, PAIR)
    assert found == FoundEquation(
        size=4,
        source=PAIR,
        target=PAIR,
        lhs=lifted_twice,
        rhs=Lifted("first", Chain((F, G))),
        calls="same",
        explained_by="the laws",
    )


def test_an_equation_that_no_law_explains_is_found_with_its_types_and_calls() -> None:
    """With the laws of a chain alone: `swap | swap = identity` is a law of the suite."""
    symbols = Symbols(types=[INT, PAIR], variables=["f"], plumbing=["swap"], combinators=set())
    found = the_equation(equations_up_to(2, symbols, laws=CATEGORY_LAWS), Chain((SWAP, SWAP)), PAIR)
    assert found == FoundEquation(
        size=2, source=PAIR, target=PAIR, lhs=Chain((SWAP, SWAP)), rhs=IDENTITY, calls="same", explained_by="none"
    )
    assert equation_line(found) == "  2 (int, int) -> (int, int):  swap | swap  =  identity   (the same calls)"


@pytest.mark.parametrize(("max_steps", "explained_by"), [(1, "none"), (2, "equations above")])
def test_an_equation_found_before_explains_one_within_the_bound_of_steps(
    max_steps: int, explained_by: Explanation
) -> None:
    """With the one law `second(f) = swap | first(f) | swap`, `second(f) | swap = swap | first(f)` takes two
    steps: that law, and `swap | swap = identity`, which is found before it."""
    symbols = Symbols(types=[INT, PAIR], variables=["f"], plumbing=["swap"], combinators={"first", "second"})
    mirrored = Chain((Lifted("second", F), SWAP))
    found = the_equation(equations_up_to(3, symbols, max_steps, [SECOND_IS_SWAPPED_FIRST]), mirrored, PAIR)
    assert found.rhs == Chain((SWAP, Lifted("first", F)))
    assert found.explained_by == explained_by


@pytest.mark.parametrize("between", [SWAP, Chain((FST, FST))], ids=["other outputs", "does not build"])
def test_an_explanation_leads_through_terms_of_the_same_types_and_outputs(between: Term) -> None:
    """Two false equations lead from `swap | swap` to `identity`, which is true, through `between`; two true
    ones lead there through `first(identity)`."""
    twice, lifted = Chain((SWAP, SWAP)), Lifted("first", IDENTITY)
    false = [
        Equation[Term](name="to_between", lhs=twice, rhs=between),
        Equation[Term](name="from_between", lhs=between, rhs=IDENTITY),
    ]
    true = [
        Equation[Term](name="there", lhs=twice, rhs=lifted),
        Equation[Term](name="on", lhs=lifted, rhs=IDENTITY),
    ]
    assert not explains(false, PAIR, twice, IDENTITY, 2)
    assert explains(true, PAIR, twice, IDENTITY, 2)
    assert not explains(true, PAIR, twice, IDENTITY, 1)


def test_only_the_first_term_of_a_class_becomes_a_part_of_larger_terms() -> None:
    symbols = Symbols(types=[INT, PAIR], variables=["f"], plumbing=["swap"], combinators={"first"})
    enumerator = Enumerator(symbols)
    reports = [enumerator.next_size() for _ in range(4)]
    equal = {equation.lhs for report in reports for equation in report.equations}
    assert Chain((SWAP, SWAP)) in equal
    for by_source in enumerator.representatives:
        for representatives in by_source.values():
            for _, term in representatives:
                assert Lifted("first", Chain((SWAP, SWAP))) != term
                assert enumerator._pattern(term) not in equal


def test_a_term_that_ends_in_a_type_outside_the_set_is_not_observed() -> None:
    symbols = Symbols(types=[INT, PAIR], variables=[], plumbing=["duplicate", "fst"], combinators=set())
    enumerator = Enumerator(symbols)
    assert enumerator.next_size().num_terms == 4  # `identity` at both types, `duplicate` of an int, `fst`
    duplicate = Plumbing("duplicate")
    assert (duplicate, INT) in enumerator._observations
    assert (duplicate, PAIR) not in enumerator._observations  # a pair of pairs


def test_every_term_with_a_loop_ends() -> None:
    """The loop is the fuelled one, on pairs of an item and its fuel: the enumeration returns, with loops among
    its terms, also one whose body always feeds back."""
    symbols = Symbols(types=[INT, PAIR, SUM], variables=["f"], plumbing=["to_left", "to_right"], combinators={"loop"})
    enumerator = Enumerator(symbols)
    equations = [equation for _ in range(3) for equation in enumerator.next_size().equations]
    loops = [
        term for by_source in enumerator.representatives for _, term in by_source.get(PAIR, []) if has_a_loop(term)
    ]
    feeding_back = Loop(Chain((Lifted("first", Plumbing("to_left")), Plumbing("spend_fuel"))))
    assert feeding_back in loops
    observation = observation_of(feeding_back, PAIR)
    assert observation is not None
    assert observation.target == INT
    assert not any(observation.outputs)
    # a call in front of what feeds back without an exit is a call for nothing
    with_a_call = Loop(Chain((Lifted("first", Chain((F, Plumbing("to_left")))), Plumbing("spend_fuel"))))
    assert the_equation(equations, with_a_call, PAIR).calls == "no more on the right"


@pytest.mark.parametrize("name", ["h", "w"])
def test_a_variable_is_another_leaf_for_each_seed(name: str) -> None:
    """The gather of a loop that never exits gives the empty list for every input. One leaf behind it would
    give the same for each, nothing for some leaves, and the term would equal the loop alone, which is false.
    Behind the loop alone the variable has no call, and that equation is true."""
    symbols = Symbols(
        types=[INT, PAIR, SUM, list_of(INT)], variables=[name], plumbing=["to_left"], combinators={"gather", "loop"}
    )
    enumerator = Enumerator(symbols)
    equations = [equation for _ in range(4) for equation in enumerator.next_size().equations]
    never_exits = Loop(Chain((Lifted("first", Plumbing("to_left")), Plumbing("spend_fuel"))))
    on_one_input = Chain((Gather(never_exits), VARIABLES[name]))
    observation = observation_of(on_one_input, PAIR)
    assert observation is not None
    assert list(observation.calls.values()) == [len(SEEDS)]  # of one variable, on one input
    assert 0 < sum(map(bool, observation.outputs)) < len(SEEDS)  # outputs for some seeds
    assert on_one_input in [term for _, term in enumerator.representatives[3][PAIR]]
    assert the_equation(equations, Chain((never_exits, Var(name))), PAIR).rhs == never_exits


def test_a_variable_is_one_leaf_for_the_inputs_that_come_of_one_seed() -> None:
    """A filter keeps what it has kept, so that a law which names a variable twice holds; and no equation is
    found where a gather gives the empty list for the items that the filter drops: `gather(w | flatten) | w`
    is not `w`."""
    w, flatten = Var("w"), Plumbing("flatten")
    symbols = Symbols(types=[INT, list_of(INT)], variables=["w"], plumbing=["flatten"], combinators={"gather"})
    equations = equations_up_to(4, symbols)
    lhs = [equation.lhs for equation in equations]
    assert the_equation(equations, Chain((w, w)), list_of(INT)).rhs == w
    assert Chain((Gather(Chain((w, flatten))), w)) not in lhs
    assert the_equation(equations, Chain((w, Gather(Chain((w, flatten))))), list_of(INT)).rhs == w


def test_a_term_that_does_not_build_has_no_observation() -> None:
    assert observation_of(SWAP, INT) is None
    observation = observation_of(VARIABLES["p"], PAIR)
    assert observation is not None
    assert observation.target == INT
    num_outputs = sum(count for outputs in observation.outputs for _, count in outputs)
    assert sum(observation.calls.values()) == num_outputs > 0  # one output per call


def test_the_relation_of_the_calls_is_the_strongest_that_holds() -> None:
    one, other = LeafCall(LeafNumber(1), Digest(5)), LeafCall(LeafNumber(2), Digest(5))
    assert call_relation(Counter([one, other]), Counter([other, one])) == "same"
    assert call_relation(Counter([one]), Counter([one, one, other])) == "no more on the left"
    assert call_relation(Counter([one, other]), Counter([other])) == "no more on the right"
    assert call_relation(Counter([one]), Counter([other])) == "unrelated"


# ----------------------------------------------------------------------------- the command
def _equation(explained_by: Explanation, calls: CallRelation = "same") -> FoundEquation:
    return FoundEquation(size=3, source=INT, target=SUM, lhs=F, rhs=G, calls=calls, explained_by=explained_by)


def test_the_summary_of_a_size_counts_the_equations_by_what_explains_them() -> None:
    equations = [_equation("the laws"), _equation("none"), _equation("the laws"), _equation("equations above")]
    line = summary_line(SizeReport(3, 20, equations), 61.4)
    assert line == "size 3: 20 terms, 4 equal to a smaller one: 2 by the laws, 1 by equations above, 1 printed; 61 s"
    assert equation_line(_equation("none", "unrelated")) == "  3 int -> (int + int):  f  =  g   (unrelated calls)"


def test_the_command_prints_the_unexplained_equations_and_a_line_per_size(capsys: pytest.CaptureFixture[str]) -> None:
    main(["2", "--variables", "f,u"])
    lines = capsys.readouterr().out.splitlines()
    assert "  2 (int, int) -> (int, int):  first(identity)  =  identity   (the same calls)" in lines  # two steps
    accepted = "  2 (int, int) -> int:  loop(first(to_right) | spend_fuel)  =  fst   (the same calls)"
    assert accepted not in lines
    assert [line.split(":")[0] for line in lines if not line.startswith("  ")] == ["size 1", "size 2"]
    assert all(line.startswith("  2 ") for line in lines[1:-1])


def test_the_command_rejects_a_variable_it_does_not_know(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["2", "--variables", "f,z"])
    assert "no variables: z" in capsys.readouterr().err
