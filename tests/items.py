"""The items of the generated pipelines (`strategies`, `typed_stages`): an item is an int, a pair of items, a
`Left` or a `Right` of one, or a list of them. Every item has a `digest`, the int that a hash leaf takes for it
(`hash_leaves`), and every int stands for an item of each type (`TypeRep.inhabitant`), which a hash leaf gives; at
the type int both are the identity.

A `TypeRep[T]` is the representation of the item type T: a value that stands for T at run time, so that a stage
generated for two representations has their types for the checkers. The shape of a type is found by
`TypeRep.match`, and two drawn types are one where their representations are equal (`TypeRep.equal`); both give
an `Equal`, the evidence that retypes a stage and the only place with a cast. A type that is not known
statically, a drawn one, is a `SomeTypeRep`, which a generic function opens (`opened_by`). Why:
`docs/decisions/typed-generated-stages.md`.

A list is a bag here: its digest does not depend on its order, because a `gather` fills its list in no
particular order, and outputs are compared as `bag_of` them, lists sorted."""

import abc
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import NewType, Protocol, cast, final, override

from helpers import bag

import strom as P

_MASK = 2**64 - 1


def mix(item: int, salt: int) -> int:
    """A 64-bit hash of `item` and `salt` (SplitMix64)."""
    mixed = (item + (salt + 1) * 0x9E3779B97F4A7C15) & _MASK
    mixed = ((mixed ^ (mixed >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    mixed = ((mixed ^ (mixed >> 27)) * 0x94D049BB133111EB) & _MASK
    return mixed ^ (mixed >> 31)


# ----------------------------------------------------------------------------- the types of items, as representations
class TypeOpener[R](Protocol):
    """A generic function of a representation: what `SomeTypeRep.opened_by` takes."""

    def __call__[T](self, item_type: TypeRep[T], /) -> R: ...


class SomeTypeRep(abc.ABC):
    """The type of an item whose static type is not known: one of a list of types to draw from."""

    @abc.abstractmethod
    def opened_by[R](self, opener: TypeOpener[R]) -> R:
        """What `opener` gives for this type, which it gets as a `TypeRep[T]`."""

    @abc.abstractmethod
    def holds(self, item: object) -> bool:
        """Whether `item` is of this type."""

    def alike(self, other: SomeTypeRep) -> bool:
        """Whether both are ints, both pairs, both sums or both lists."""
        return type(self) is type(other)


@final
class Equal[A, B]:
    """Evidence that A and B are one type. It exists only for two equal representations, and it holds the only casts
    of the generated pipelines."""

    def __init__(self, one: TypeRep[A], other: TypeRep[B]) -> None:
        if one != other:
            raise ValueError(f"{one!r} is not {other!r}")

    def cast_output[I](self, stage: P.Stage[I, A]) -> P.Stage[I, B]:
        """`stage` with its outputs as items of B."""
        return cast("P.Stage[I, B]", stage)

    def cast_input[O](self, stage: P.Stage[A, O]) -> P.Stage[B, O]:
        """`stage` with its inputs as items of B."""
        return cast("P.Stage[B, O]", stage)


class Cases[T, R](abc.ABC):
    """What `TypeRep.match` gives for each shape of the type T: every case gets the parts of the type and the
    evidence of what T is."""

    @abc.abstractmethod
    def int_(self, equal: Equal[int, T]) -> R: ...

    @abc.abstractmethod
    def pair[A, B](self, first: TypeRep[A], second: TypeRep[B], equal: Equal[tuple[A, B], T]) -> R: ...

    @abc.abstractmethod
    def sum[A, B](self, left: TypeRep[A], right: TypeRep[B], equal: Equal[P.Either[A, B], T]) -> R: ...

    @abc.abstractmethod
    def list_[A](self, item: TypeRep[A], equal: Equal[list[A], T]) -> R: ...


class TypeRep[T](SomeTypeRep):
    """The representation of the item type T: an int, a pair, a sum (`Left` of the first part or `Right` of the second)
    or a list. Equal representations stand for one type."""

    @abc.abstractmethod
    def inhabitant(self, seed: int) -> T:
        """The item of this type that `seed` stands for: `seed` itself for an int; a list has up to two items."""

    @abc.abstractmethod
    def match[R](self, cases: Cases[T, R]) -> R:
        """The case of `cases` for the shape of this type."""

    def equal[U](self, other: TypeRep[U]) -> Equal[T, U] | None:
        """The evidence that T is U, where `other` is this type."""
        return Equal(self, other) if self == other else None

    @override
    def opened_by[R](self, opener: TypeOpener[R]) -> R:
        return opener(self)


@final
@dataclass(frozen=True, repr=False)
class IntType(TypeRep[int]):
    @override
    def inhabitant(self, seed: int) -> int:
        return seed

    @override
    def holds(self, item: object) -> bool:
        return isinstance(item, int)

    @override
    def match[R](self, cases: Cases[int, R]) -> R:
        return cases.int_(Equal(self, self))

    @override
    def __repr__(self) -> str:
        return "int"


@final
@dataclass(frozen=True, repr=False)
class PairType[A, B](TypeRep[tuple[A, B]]):
    first: TypeRep[A]
    second: TypeRep[B]

    @override
    def inhabitant(self, seed: int) -> tuple[A, B]:
        return self.first.inhabitant(mix(seed, 1)), self.second.inhabitant(mix(seed, 2))

    @override
    def holds(self, item: object) -> bool:
        match item:
            case tuple((first, second)):
                return self.first.holds(first) and self.second.holds(second)
            case _:
                return False

    @override
    def match[R](self, cases: Cases[tuple[A, B], R]) -> R:
        return cases.pair(self.first, self.second, Equal(self, self))

    @override
    def __repr__(self) -> str:
        return f"({self.first}, {self.second})"


@final
@dataclass(frozen=True, repr=False)
class SumType[A, B](TypeRep[P.Either[A, B]]):
    left: TypeRep[A]
    right: TypeRep[B]

    @override
    def inhabitant(self, seed: int) -> P.Either[A, B]:
        if seed & 1:
            return P.Left(self.left.inhabitant(mix(seed, 3)))
        return P.Right(self.right.inhabitant(mix(seed, 5)))

    @override
    def holds(self, item: object) -> bool:
        match item:
            case P.Left(value):
                return self.left.holds(value)
            case P.Right(value):
                return self.right.holds(value)
            case _:
                return False

    @override
    def match[R](self, cases: Cases[P.Either[A, B], R]) -> R:
        return cases.sum(self.left, self.right, Equal(self, self))

    @override
    def __repr__(self) -> str:
        return f"({self.left} + {self.right})"


@final
@dataclass(frozen=True, repr=False)
class ListType[A](TypeRep[list[A]]):
    item: TypeRep[A]

    @override
    def inhabitant(self, seed: int) -> list[A]:
        return [self.item.inhabitant(mix(seed, index)) for index in range(seed % 3)]

    @override
    def holds(self, item: object) -> bool:
        match item:
            case list():
                return all(self.item.holds(part) for part in item)
            case _:
                return False

    @override
    def match[R](self, cases: Cases[list[A], R]) -> R:
        return cases.list_(self.item, Equal(self, self))

    @override
    def __repr__(self) -> str:
        return f"[{self.item}]"


INT = IntType()


def pair_of[A, B](first: TypeRep[A], second: TypeRep[B]) -> TypeRep[tuple[A, B]]:
    return PairType(first, second)


def sum_of[A, B](left: TypeRep[A], right: TypeRep[B]) -> TypeRep[P.Either[A, B]]:
    return SumType(left, right)


def list_of[A](item: TypeRep[A]) -> TypeRep[list[A]]:
    return ListType(item)


# of types that are not known statically
def some_pair(first: SomeTypeRep, second: SomeTypeRep) -> SomeTypeRep:
    def with_first[A](first_type: TypeRep[A]) -> SomeTypeRep:
        def with_second[B](second_type: TypeRep[B]) -> SomeTypeRep:
            return pair_of(first_type, second_type)

        return second.opened_by(with_second)

    return first.opened_by(with_first)


def some_sum(left: SomeTypeRep, right: SomeTypeRep) -> SomeTypeRep:
    def with_left[A](left_type: TypeRep[A]) -> SomeTypeRep:
        def with_right[B](right_type: TypeRep[B]) -> SomeTypeRep:
            return sum_of(left_type, right_type)

        return right.opened_by(with_right)

    return left.opened_by(with_left)


def some_list(item: SomeTypeRep) -> SomeTypeRep:
    def with_item[A](item_type: TypeRep[A]) -> SomeTypeRep:
        return list_of(item_type)

    return item.opened_by(with_item)


# ----------------------------------------------------------------------------- items of any type
Digest = NewType("Digest", int)
"""The int that `digest` gives for an item."""


def digest(item: object) -> Digest:
    """An int of an item: the item itself for an int, another one for another item, for a pair swapped and for
    the other tag, the same for a list in another order."""
    match item:  # a list before a pair: `(first, second)` matches a list of two as well
        case int():
            return Digest(item)
        case list():
            return Digest(mix(sum(mix(digest(part), 4) for part in item) & _MASK, len(item)))
        case (first, second):
            return Digest(mix(digest(first), 1) ^ mix(digest(second), 2))
        case P.Left(value):
            return Digest(mix(digest(value), 3))
        case P.Right(value):
            return Digest(mix(digest(value), 5))
        case _:
            raise TypeError(f"no item: {item!r}")


def canonical(item: object) -> object:
    """`item` with every list in it sorted, by the text of its items."""
    match item:
        case list():
            return sorted(map(canonical, item), key=repr)
        case (first, second):
            return (canonical(first), canonical(second))
        case P.Left(value):
            return P.Left(canonical(value))
        case P.Right(value):
            return P.Right(canonical(value))
        case _:
            return item


def bag_of(items: Iterable[object]) -> Counter[str]:
    """`items` as a bag, each list in them as a bag too."""
    return bag(map(canonical, items))
