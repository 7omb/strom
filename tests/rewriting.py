"""The algebra of term rewriting, for any language of terms: it knows a language by its `Signature` alone, and
imports nothing but the standard library. A term is a value of the language's type T, a pattern a term with
variables (`Var`, which the language names in its union), and an `Equation` two patterns.

- `substituted` puts terms in place of the variables of a pattern.
- `matches` gives every binding of its variables under which a pattern is a term: the inverse of substitution.
- `positions` gives each part of a term with its context, the function that puts another term there.
- `rewrites` is the three together: every term that one use of an equation makes of a term.
- `num_steps` is how many rewrites with a list of equations lead from a term to another one.

All of them work up to the associativity of the language's row, the one node whose parts stand in a row (a
chain of stages, a sum): matching and the rewrites take the flat form of a term (`flat`), in which a variable of
a row takes one part or several in a row. So a pattern may have several bindings, and an equation of two parts
fits inside a longer row.

A language may name the unit of its row (`Signature.unit`: the stage that passes its items, zero). Then all of
them work up to the unit as well: the flat form has no unit in a row, and a variable of a row may take no part
and stands for the unit then. So a step that leaves a unit in a row needs no second step that takes it away, and
a pattern matches its instance with the unit for a variable.

An equation is sound if its two sides mean the same for all terms in place of its variables, in every context.
That is a property of what the terms stand for, which the algebra does not know: the tests of the language show
it, and it makes every step keep the meaning of a term, so that no rewrite needs a test of its own."""

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import final


# ----------------------------------------------------------------------------- a language of terms
@final
@dataclass(frozen=True)
class Var:
    """A variable of a pattern: any term in its place."""

    name: str


@final
@dataclass(frozen=True, kw_only=True)
class Signature[T]:
    """What the algebra knows of a language of terms of the type T, a union that holds `Var`.

    The operations hold for a signature that keeps these rules:

    - `with_parts(term, parts_of(term))` is `term`, and `parts_of(with_parts(term, parts))` is `parts`, for as
      many parts as the term has, for a row any number.
    - `row_of(term)` is `parts_of(term)` for a row and None for every other term, and `row_of(row(parts))` is
      `parts`.
    - A variable has no parts and is no row, and neither has the unit, where the language names one."""

    parts_of: Callable[[T], tuple[T, ...]]
    """The terms that a term is made of, in their order."""
    with_parts: Callable[[T, tuple[T, ...]], T]
    """A term made of other parts in place of its own, with everything else it holds."""
    same_node: Callable[[T, T], bool]
    """Whether the node of a pattern and that of a term are one kind with settings that fit, whatever their
    parts; it is asked for no variable and no row."""
    row_of: Callable[[T], tuple[T, ...] | None]
    """The parts of a row; None for any other term."""
    row: Callable[[tuple[T, ...]], T]
    """The row of the parts."""
    unit: T | None = None
    """The term that a row holds anywhere without a change of its meaning; None for a language without one."""


@dataclass(frozen=True, kw_only=True)
class Equation[T]:
    """`lhs = rhs`, two patterns of a language: for every term in place of a variable the two sides mean the
    same. A language adds what it claims of an equation in a subclass. An equation states its type,
    `Equation[Expression](...)`, or gets it from such a subclass: the type checkers take the type of its sides
    from the two nodes, not the union of the language."""

    name: str
    lhs: T
    rhs: T


# ----------------------------------------------------------------------------- the flat form
def _row_parts[T](signature: Signature[T], term: T) -> tuple[T, ...]:
    parts = signature.row_of(term)
    return (term,) if parts is None else parts


def in_a_row[T](signature: Signature[T], terms: tuple[T, ...]) -> T:
    """The terms in a row, those that are rows as their parts; one term is itself."""
    parts = tuple(part for term in terms for part in _row_parts(signature, term))
    return parts[0] if len(parts) == 1 else signature.row(parts)


def flat[T](signature: Signature[T], term: T) -> T:
    """`term` without the nesting of its rows: no row is a part of a row, and none has one part. With a unit, no
    row holds it either, and a row of units alone is the unit."""
    parts = tuple(flat(signature, part) for part in signature.parts_of(term))
    if signature.row_of(term) is None:
        return signature.with_parts(term, parts)
    in_row = _row_parts(signature, in_a_row(signature, parts))
    if signature.unit is not None:
        unit = signature.unit
        in_row = tuple(part for part in in_row if part != unit) or (unit,)
    return in_row[0] if len(in_row) == 1 else signature.row(in_row)


# ----------------------------------------------------------------------------- substitution
def variables_of[T](signature: Signature[T], pattern: T) -> set[str]:
    if isinstance(pattern, Var):
        return {pattern.name}
    return set[str]().union(*(variables_of(signature, part) for part in signature.parts_of(pattern)))


def substituted[T](signature: Signature[T], pattern: T, substitution: Mapping[str, T]) -> T:
    """`pattern` with the term that `substitution` has for each variable in its place; a variable it lacks stays."""
    if isinstance(pattern, Var):
        return substitution.get(pattern.name, pattern)
    parts = tuple(substituted(signature, part, substitution) for part in signature.parts_of(pattern))
    return signature.with_parts(pattern, parts)


# ----------------------------------------------------------------------------- matching
def matches[T](signature: Signature[T], pattern: T, term: T) -> Iterator[dict[str, T]]:
    """Every binding of the variables of `pattern` under which it is `term`, up to the nesting of rows and to
    their unit: the bound terms are flat. A variable that the pattern names twice stands for one term. Which
    settings of a node fit is the signature's (`Signature.same_node`)."""
    return _matches(signature, flat(signature, pattern), flat(signature, term), {})


def _matches[T](signature: Signature[T], pattern: T, term: T, substitution: dict[str, T]) -> Iterator[dict[str, T]]:
    if isinstance(pattern, Var):
        if pattern.name not in substitution:
            yield {**substitution, pattern.name: term}
        elif substitution[pattern.name] == term:
            yield substitution
        return
    row = signature.row_of(pattern)
    if row is not None:
        yield from _matches_in_a_row(signature, row, _row_parts(signature, term), substitution)
    elif signature.row_of(term) is None and signature.same_node(pattern, term):
        found = [substitution]
        for part_pattern, part in zip(signature.parts_of(pattern), signature.parts_of(term), strict=True):
            found = [more for one in found for more in _matches(signature, part_pattern, part, one)]
        yield from found


def _matches_in_a_row[T](
    signature: Signature[T], patterns: tuple[T, ...], terms: tuple[T, ...], substitution: dict[str, T]
) -> Iterator[dict[str, T]]:
    """The parts of a row against the parts of a row: a variable takes one part or several in a row, and none
    where the language has a unit, for which it stands then; another pattern takes one part."""
    if not patterns:
        if not terms:
            yield substitution
        return
    first, rest = patterns[0], patterns[1:]
    needed_by_rest = len(rest)
    if signature.unit is not None:
        needed_by_rest = sum(not isinstance(pattern, Var) for pattern in rest)
        if isinstance(first, Var):
            for one in _matches(signature, first, signature.unit, substitution):
                yield from _matches_in_a_row(signature, rest, terms, one)
    most = len(terms) - needed_by_rest if isinstance(first, Var) else min(1, len(terms))
    for taken in range(1, most + 1):
        for one in _matches(signature, first, in_a_row(signature, terms[:taken]), substitution):
            yield from _matches_in_a_row(signature, rest, terms[taken:], one)


# ----------------------------------------------------------------------------- the positions of a term
type Context[T] = Callable[[T], T]
"""A term with a hole: it puts a term at a position of another term, and gives the whole."""


def positions[T](signature: Signature[T], term: T) -> Iterator[tuple[T, Context[T]]]:
    """The parts of `term`, each with the function that puts another term in its place: the term, the parts
    of its parts, and every two or more neighbours of a row as a row, in whose place a row is put as its
    parts."""
    yield term, _itself
    parts = signature.parts_of(term)
    if signature.row_of(term) is not None:
        for start in range(len(parts)):
            for end in range(start + 2, len(parts) + 1):
                if end - start < len(parts):
                    yield signature.row(parts[start:end]), _putting_neighbours(signature, parts, start, end)
    for index, part in enumerate(parts):
        for inner, put in positions(signature, part):
            yield inner, _putting_part(signature, term, index, put)


def _itself[T](new: T) -> T:
    return new


def _putting_neighbours[T](signature: Signature[T], parts: tuple[T, ...], start: int, end: int) -> Context[T]:
    def put(new: T) -> T:
        return signature.row(parts[:start] + _row_parts(signature, new) + parts[end:])

    return put


def _putting_part[T](signature: Signature[T], term: T, index: int, put_inner: Context[T]) -> Context[T]:
    def put(new: T) -> T:
        parts = signature.parts_of(term)
        return signature.with_parts(term, (*parts[:index], put_inner(new), *parts[index + 1 :]))

    return put


# ----------------------------------------------------------------------------- the steps of an equation
def rewrites[T](signature: Signature[T], equation: Equation[T], term: T) -> Iterator[T]:
    """Every other term that one use of `equation` makes of `term`, flat: a side of the equation matched at a
    position, and the other side put there with that binding. An equation runs both ways if its sides name the
    same variables, else from the left to the right. A use that gives the term itself is no rewrite: the law of
    a unit, whose sides have one flat form, gives none."""
    return _rewrites_of_flat(signature, _directions(signature, equation), flat(signature, term))


def _directions[T](signature: Signature[T], equation: Equation[T]) -> list[tuple[T, T]]:
    """The flat sides of `equation` in each direction that it runs: the side that is matched, and the one that
    is put."""
    lhs, rhs = flat(signature, equation.lhs), flat(signature, equation.rhs)
    if variables_of(signature, lhs) == variables_of(signature, rhs):
        return [(lhs, rhs), (rhs, lhs)]
    return [(lhs, rhs)]


def _rewrites_of_flat[T](signature: Signature[T], directions: Sequence[tuple[T, T]], whole: T) -> Iterator[T]:
    """`rewrites` of the flat term `whole`, for equations as their directions: so that a search flattens each
    equation and each term once."""
    for before, after in directions:
        for part, put in positions(signature, whole):  # a part of a flat term is flat, as `before` is
            for substitution in _matches(signature, before, part, {}):
                step = flat(signature, put(substituted(signature, after, substitution)))
                if step != whole:
                    yield step


def num_steps[T](
    signature: Signature[T],
    equations: Sequence[Equation[T]],
    term: T,
    goal: T,
    max_steps: int,
    admits: Callable[[T], bool],
) -> int | None:
    """The fewest rewrites with `equations` that lead from `term` to `goal`, both up to the nesting of rows: at
    most `max_steps`, and None where that many do not reach it. Every term between the two is one that `admits`
    takes: a language admits the terms for which its equations are sound, so that an equation used elsewhere
    explains nothing. It is asked for flat terms, each once, and only for a term from which the steps that are
    left reach the goal: so neither for `term` nor for `goal`, and for no term that leads nowhere."""
    start, wanted = flat(signature, term), flat(signature, goal)
    if start == wanted:
        return 0
    directions = [direction for equation in equations for direction in _directions(signature, equation)]
    reached: dict[tuple[T, int], bool] = {}
    admitted: dict[T, bool] = {}

    def steps_from(from_: T) -> Iterator[T]:
        return _rewrites_of_flat(signature, directions, from_)

    def is_admitted(step: T) -> bool:
        if step not in admitted:
            admitted[step] = admits(step)
        return admitted[step]

    def reaches(from_: T, steps: int) -> bool:
        """Whether `steps` rewrites, one at least, lead from `from_` to the goal through admitted terms."""
        key = (from_, steps)
        if key not in reached:
            if steps == 1:
                reached[key] = any(step == wanted for step in steps_from(from_))
            else:
                reached[key] = any(reaches(step, steps - 1) and is_admitted(step) for step in steps_from(from_))
        return reached[key]

    return next((steps for steps in range(1, max_steps + 1) if reaches(start, steps)), None)
