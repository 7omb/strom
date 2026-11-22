"""The terms of the generated pipelines: a term is the data of what a pipeline is made of, a node per combinator
of the library (and `Mapped`, for the laws of a function), and the stage of a term is built later
(`term_stages.built`). So a term shows `first`, `product`
or `loop` where a generator used them, which the built stage no longer does, and a law can rewrite it
(`rewriting`).

A node holds no type but the target of a leaf: a term gets its types from the type of its inputs, when it is
built. A pattern is a term with variables (`rewriting.Var`). A chain keeps the nesting it was made with, as `|`
does; `flat` is the term without that nesting, and two terms with one flat form are the same up to the
associativity of `|`.

`TERMS` is what the algebra of rewriting knows of these terms (`rewriting.Signature`): the parts of a node, which
settings of a node fit, and the chain as the node whose parts stand in a row."""

import math
from dataclasses import dataclass
from typing import Literal, final

import rewriting
from hash_leaves import FanOut, LeafKind, LeafNumber
from items import SomeTypeRep
from rewriting import Signature, Var

MAX_OUTPUTS = 9
"""The most outputs per input of a generated stage (`strategies.stages`): two 1:3 leaves in a row or in a
`product`. Why: `docs/decisions/generated-stages.md`."""

type StageKind = Literal["any", "at most one output", "exactly one output", "function"]
"""What a stage that is drawn for a variable of a law may be (`laws.StageType`): any stage within the bound, one
with at most one or with exactly one output per input, or a function, one leaf with one output."""

type PlumbingName = Literal[
    # of the library
    "identity",
    "duplicate",
    "swap",
    "fst",
    "snd",
    "untag",
    "flatten",
    # the pure functions of the generators (`term_stages`)
    "tag_by_digest",
    "digested",
    "skewed",
    "with_depth",
    "count_down",
    "at_most_three",  # `helpers.at_most_three`: a stage with a known number of outputs, for the tests of the bounds
    # the pure functions of the laws of `loop`
    "spend_fuel",
    "spend_fuel_nested",
    "merge_feedbacks",
    "carry_into_feedback",
    "regroup_tags",
    # the pure functions of the other laws
    "assoc_right",
    "assoc_left",
    "assoc_sum",
    "dist",
    "undist",
    "to_left",
    "to_right",
    "singleton",
    "cartesian",
    "spread",
    "fail_on_some",
]
type Side = Literal["first", "second", "left", "right"]
type MappedPart = Literal["first", "left", "right", "each"]


@final
@dataclass(frozen=True)
class Leaf:
    """A hash leaf (`hash_leaves`) to items of `target`, with what a generator drew for it. `number` is its
    leaf, the same in every stage built of the term, so that the calls of two such stages compare."""

    number: LeafNumber
    target: SomeTypeRep
    salt: int
    fan_out: FanOut
    kind: LeafKind
    concurrency: int
    buffer_size: int


@final
@dataclass(frozen=True)
class Where:
    """A filter by the hash of an item (`hash_leaves.where_stage`)."""

    number: LeafNumber
    salt: int


@final
@dataclass(frozen=True)
class Plumbing:
    """A stage without parts and without settings: one of the library, or a pure function."""

    name: PlumbingName


@final
@dataclass(frozen=True)
class Chain:
    """Its parts in a row, built from the left: a part that is a chain is a nested one."""

    parts: tuple[Term, ...]


@final
@dataclass(frozen=True)
class Lifted:
    """`first`, `second`, `left` or `right` of `inner`."""

    side: Side
    inner: Term


@final
@dataclass(frozen=True)
class Product:
    """`buffer_size`: None is the library's default, and in a pattern any size."""

    left: Term
    right: Term
    buffer_size: int | None = None


@final
@dataclass(frozen=True)
class Route:
    """`buffer_size`: as that of a `Product`."""

    left: Term
    right: Term
    buffer_size: int | None = None


@final
@dataclass(frozen=True)
class Gather:
    """The settings: as the buffer size of a `Product`."""

    body: Term
    concurrency: int | None = None
    buffer_size: int | None = None


@final
@dataclass(frozen=True)
class Loop:
    """`body` leads from A to `Either[A, B]`. The settings: as the buffer size of a `Product`."""

    body: Term
    concurrency: int | None = None
    buffer_size: int | None = None


@final
@dataclass(frozen=True)
class Mapped:
    """The function of the leaf `inner`, which has one output or fails, on a part of an item, in one step on the event
    loop: on the first element of a pair, on a `Left` or a `Right`, or on each item of a list. It stands for no
    combinator: it is what `stage(fn)` gives for the plain function that the laws of a lifted function name,
    `first (arr f) = arr (first f)`."""

    part: MappedPart
    inner: Term


type Term = Leaf | Where | Plumbing | Chain | Lifted | Mapped | Product | Route | Gather | Loop | Var
"""A term, or a pattern: a term with variables (`rewriting.Var`)."""


# ----------------------------------------------------------------------------- the parts of a node
def parts_of(term: Term) -> tuple[Term, ...]:
    """The terms that `term` is made of, in their order."""
    match term:
        case Leaf() | Where() | Plumbing() | Var():
            return ()
        case Chain(parts):
            return parts
        case Lifted(_, part) | Mapped(_, part) | Gather(part) | Loop(part):
            return (part,)
        case Product(left, right) | Route(left, right):
            return (left, right)


def with_parts(term: Term, parts: tuple[Term, ...]) -> Term:
    """`term` made of `parts` in place of its own: as many as it has, a chain of any number."""
    match term:
        case Leaf() | Where() | Plumbing() | Var():
            return term
        case Chain():
            return Chain(parts)
        case Lifted(side):
            (inner,) = parts
            return Lifted(side, inner)
        case Mapped(part):
            (inner,) = parts
            return Mapped(part, inner)
        case Product(_, _, buffer_size):
            left, right = parts
            return Product(left, right, buffer_size)
        case Route(_, _, buffer_size):
            left, right = parts
            return Route(left, right, buffer_size)
        case Gather(_, concurrency, buffer_size):
            (body,) = parts
            return Gather(body, concurrency, buffer_size)
        case Loop(_, concurrency, buffer_size):
            (body,) = parts
            return Loop(body, concurrency, buffer_size)


# ----------------------------------------------------------------------------- the terms as a language
def _fits(setting: int | None, of_term: int | None) -> bool:
    return setting is None or setting == of_term


def same_node(pattern: Term, term: Term) -> bool:
    """Whether the two are one kind of node with settings that fit, whatever their parts: a setting of a
    combinator that is None in the pattern fits any."""
    match pattern, term:
        case (Leaf(), Leaf()) | (Where(), Where()) | (Plumbing(), Plumbing()):
            return pattern == term
        case Lifted(side), Lifted(other_side):
            return side == other_side
        case Mapped(part), Mapped(other_part):
            return part == other_part
        case (Product(_, _, size), Product(_, _, other_size)) | (Route(_, _, size), Route(_, _, other_size)):
            return _fits(size, other_size)
        case (Gather(_, concurrency, size), Gather(_, other_concurrency, other_size)) | (
            Loop(_, concurrency, size),
            Loop(_, other_concurrency, other_size),
        ):
            return _fits(concurrency, other_concurrency) and _fits(size, other_size)
        case _:
            return False


def _chain_parts(term: Term) -> tuple[Term, ...] | None:
    return term.parts if isinstance(term, Chain) else None


TERMS: Signature[Term] = Signature(
    parts_of=parts_of,
    with_parts=with_parts,
    same_node=same_node,
    row_of=_chain_parts,
    row=Chain,
    unit=Plumbing("identity"),
)
"""The terms as a language of the algebra of rewriting: its row is the chain, whose unit is `identity`."""


def chain(*terms: Term) -> Term:
    """The terms in a row, those that are chains as their parts; one term is itself."""
    return rewriting.in_a_row(TERMS, terms)


def flat(term: Term) -> Term:
    """`term` without the nesting of its chains: no chain is a part of a chain, and none has one part."""
    return rewriting.flat(TERMS, term)


# ----------------------------------------------------------------------------- what a term says of itself
def shown(term: Term) -> str:
    """The text of `term`, as the user guide writes a pipeline; a nested chain stands in parentheses."""
    match term:
        case Leaf():
            return f"{term.fan_out}_{term.salt}"
        case Where(_, salt):
            return f"where_{salt}"
        case Plumbing(name) | Var(name):
            return name
        case Chain(parts):
            return " | ".join(f"({shown(part)})" if isinstance(part, Chain) else shown(part) for part in parts)
        case Lifted(side, inner):
            return f"{side}({shown(inner)})"
        case Mapped(part, inner):
            return f"mapped_{part}({shown(inner)})"
        case Product(left, right):
            return f"product({shown(left)}, {shown(right)})"
        case Route(left, right):
            return f"route({shown(left)}, {shown(right)})"
        case Gather(body):
            return f"gather({shown(body)})"
        case Loop(body):
            return f"loop({shown(body)})"


def output_bound(term: Term) -> int:
    """The most outputs that the stage of `term` gives per input. A loop counts as its body applied twice:
    the loops of the generators and of the laws feed an item back at most once."""
    match term:
        case Leaf():
            return 3 if term.fan_out == "some" else 1
        case Where():
            return 1
        case Plumbing(name):
            match name:
                case "flatten":  # as long as the list of a gather may be
                    return MAX_OUTPUTS
                case "at_most_three":
                    return 3
                case _:
                    return 1
        case Chain(parts):
            return math.prod(map(output_bound, parts))
        case Lifted(_, inner) | Mapped(_, inner):
            return output_bound(inner)
        case Product(left, right):
            return output_bound(left) * output_bound(right)
        case Route(left, right):
            return max(output_bound(left), output_bound(right))
        case Gather():
            return 1
        case Loop(body):
            return output_bound(body) ** 2
        case Var(name):
            raise ValueError(f"the variable {name} has no bound: a pattern is no pipeline")
