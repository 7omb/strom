"""The laws of strom as data: a law is an equation of two patterns of terms (`rewriting.Equation`, `terms`) with
what strom claims of it, the types of the stages that stand for its variables, the type of its inputs and
how the calls of its sides relate. The types of a law are expressions over its type parameters.

A law is sound if its two sides, for all types in place of its parameters and all stages in place of its
variables, in every context, have one type, give the same outputs and make the calls that it says:
`stages/test_combinators.py` tests that for the laws of `term_laws`. Such a law is a rewrite as well
(`rewriting.rewrites`)."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, final

from items import SomeTypeRep, some_list, some_pair, some_sum
from rewriting import Equation, variables_of
from terms import MAX_OUTPUTS, TERMS, StageKind, Term


# ----------------------------------------------------------------------------- the types of a law
@final
@dataclass(frozen=True)
class TypeVariable:
    """A type parameter of a law: any type in its place."""

    name: str


@final
@dataclass(frozen=True)
class PairOf:
    first: TypeExpression
    second: TypeExpression


@final
@dataclass(frozen=True)
class SumOf:
    left: TypeExpression
    right: TypeExpression


@final
@dataclass(frozen=True)
class ListOf:
    item: TypeExpression


type TypeExpression = TypeVariable | PairOf | SumOf | ListOf | SomeTypeRep
"""A type over the parameters of a law; a `SomeTypeRep` is itself."""


def instantiated(expression: TypeExpression, types: Mapping[str, SomeTypeRep]) -> SomeTypeRep:
    """The type that `expression` is with `types` in place of its parameters."""
    match expression:
        case TypeVariable(name):
            return types[name]
        case PairOf(first, second):
            return some_pair(instantiated(first, types), instantiated(second, types))
        case SumOf(left, right):
            return some_sum(instantiated(left, types), instantiated(right, types))
        case ListOf(item):
            return some_list(instantiated(item, types))
        case SomeTypeRep():
            return expression


def parameters_of(expression: TypeExpression) -> set[str]:
    match expression:
        case TypeVariable(name):
            return {name}
        case PairOf(one, other) | SumOf(one, other):
            return parameters_of(one) | parameters_of(other)
        case ListOf(item):
            return parameters_of(item)
        case SomeTypeRep():
            return set()


# ----------------------------------------------------------------------------- a law
@final
@dataclass(frozen=True, kw_only=True)
class StageType:
    """What may stand for a variable of a law: a stage of the kind `kind` from `source` to `target` with at
    most `max_outputs` per input."""

    source: TypeExpression
    target: TypeExpression
    max_outputs: int = MAX_OUTPUTS
    kind: StageKind = "any"


type CallRelation = Literal["same", "no more on the left", "no more on the right", "unrelated"]
"""How the calls that the two sides of a law make of their leaves relate, for every stage that may stand for a
variable: the same calls; one side makes each call at most as often as the other one; or neither holds
(`docs/decisions/law-rewrites.md`)."""


def calls_fit[T](relation: CallRelation, lhs: Counter[T], rhs: Counter[T]) -> bool:
    """Whether the calls of the two sides of a law, as bags, are as `relation` says."""
    match relation:
        case "same":
            return lhs == rhs
        case "no more on the left":
            return lhs <= rhs
        case "no more on the right":
            return rhs <= lhs
        case "unrelated":
            return True


@final
@dataclass(frozen=True, kw_only=True)
class Law(Equation[Term]):
    """`lhs = rhs`: for all types in place of the parameters and every stage in place of a variable, the two
    patterns are stages from `source` with the same outputs, as bags. `calls`: with the same calls of their
    leaves either side may replace the other in a pipeline that is run, and a side with no more calls may replace
    the other one, because it succeeds wherever the other one does."""

    variables: Mapping[str, StageType]
    source: TypeExpression
    calls: CallRelation

    def __post_init__(self) -> None:
        named = variables_of(TERMS, self.lhs) | variables_of(TERMS, self.rhs)
        if named != set(self.variables):
            raise ValueError(f"the law {self.name} names the variables {sorted(named)}, not {sorted(self.variables)}")

    @property
    def parameters(self) -> set[str]:
        """The type parameters of the law."""
        of_variables = [parameters_of(v.source) | parameters_of(v.target) for v in self.variables.values()]
        return parameters_of(self.source).union(*of_variables)
