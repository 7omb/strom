"""Stages as data: `Stage`, the sum tags `Left` and `Right` with their type `Either`, the leaves and the stage kinds."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterable, Callable, Iterable
from dataclasses import dataclass
from typing import Final, Generic, Literal, TypeVar, final, override

from strom._stages.focus import Focus
from strom._validation import check_positive

type Resource = Literal["cpu", "io"]


# ---------------------------------------------------------------------------- stages
# Explicit variance, that of a function I -> O: with the self-referential `__or__`, mypy and pyright
# infer a wrong one from the PEP 695 syntax.
_I = TypeVar("_I", contravariant=True)
_O = TypeVar("_O", covariant=True)
_R = TypeVar("_R")
_T = TypeVar("_T", covariant=True)  # a sum tag's value; explicit: pyright infers PEP 695 tags invariant


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Stage(Generic[_I, _O]):
    """Maps each input to a bag of outputs (1:0..n), as data.

    Built by the factories (`stage`, `io_stage`, ...) and the combinators (`|`, `product`, ...); `stream`
    runs it."""

    name: str

    def __post_init__(self) -> None:
        if type(self) is Stage:
            raise TypeError("Stage is abstract; use the stage factories")

    def __or__(self, other: Stage[_O, _R]) -> Stage[_I, _R]:
        return Chain[_I, _O, _R](name=f"{self.name} | {other.name}", head=self, tail=other)

    @override
    def __repr__(self) -> str:
        """The name, and the settings of the parts that differ from the defaults (`strom._stages.display`)."""
        from strom._stages.display import settings as settings_of  # imported here: it matches on the kinds

        settings = settings_of(self)
        return f"<Stage {self.name!r}{f' ({"; ".join(settings)})' if settings else ''}>"


# ---- sum tags: the values of the sum type Either[A, C] that `route` takes and emits
@final
@dataclass(frozen=True, slots=True)
class Left(Generic[_T]):
    """An item for the left branch of a `route` (its first stage), or an output of that branch."""

    value: _T


@final
@dataclass(frozen=True, slots=True)
class Right(Generic[_T]):
    """An item for the right branch of a `route` (its second stage), or an output of that branch."""

    value: _T


type Either[A, B] = Left[A] | Right[B]
"""A tagged item: a `Left` of an A or a `Right` of a B."""


DEFAULT_BUFFER_SIZE: Final = 10
"""The default `buffer_size` (steps that wait, `product`) and the smallest inferred one (event-loop
steps and a run's inputs, see `strom._interpreters.streaming`)."""


DEFAULT_IN_FLIGHT: Final = 10
"""The default `concurrency` of `gather` and `loop`: inputs in flight."""


# ---- leaves: the user's function as data (where it runs); every leaf is 1:0..n
@dataclass(frozen=True, kw_only=True, eq=False)
class Expand[I, O]:
    """The items of fn(item): on the event loop (resource=None), streamed on the "io" pool or collected in
    one pool task on the "cpu" pool."""

    fn: Callable[[I], Iterable[O]]
    resource: Resource | None = None


@dataclass(frozen=True, kw_only=True, eq=False)
class AsyncExpand[I, O]:
    """The items of the async iterable fn(item), on the event loop.

    Also a fused group: `fn` is then composed by `fused` from consecutive event-loop steps."""

    fn: Callable[[I], AsyncIterable[O]]


type Leaf[I, O] = Expand[I, O] | AsyncExpand[I, O]
"""A closed union (not a class hierarchy): matching on it keeps I and O in all three type checkers."""


@final
@dataclass(frozen=True, slots=True, eq=False)
class Using(Generic[_I, _O]):
    """A user function that uses a worker handle (built by `using`): an ordinary function of a leaf that
    names its handle for the stage's repr.

    `call` is picklable if the handle's opener and the function are."""

    call: Callable[[_I], Iterable[_O]]
    fn_name: str
    handle_name: str

    @property
    def __name__(self) -> str:
        """The function's name: the default name of a stage of it."""
        return self.fn_name

    def __call__(self, item: _I) -> Iterable[_O]:
        return self.call(item)


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Step[I, O](Stage[I, O]):
    """One processing step: its leaf maps each input to 0..n outputs.

    concurrency: max inputs of this step in flight at once (per occurrence).
    buffer_size: size of the output queue; None (event-loop steps): inferred from the part that takes its
    outputs (`strom._interpreters.steps`).
    """

    leaf: Leaf[I, O]
    concurrency: int = 1
    buffer_size: int | None = None

    @override
    def __post_init__(self) -> None:
        super().__post_init__()
        check_positive("concurrency", self.concurrency)
        if self.buffer_size is not None:
            check_positive("buffer_size", self.buffer_size)


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Focused[I, O, A, B, K](Stage[I, O], ABC):
    """A stage that applies its parts (A -> 0..n B) to its inputs through `focus`: a focused step, a join, a
    gather or a loop. Lifting it wraps its focus (`with_focus`)."""

    focus: Focus[I, O, A, B, K]

    @abstractmethod
    def with_focus[I2, O2, K2](self, focus: Focus[I2, O2, A, B, K2]) -> Stage[I2, O2]:
        """This stage with `focus` in place of its own.

        A method, because only a kind's own class sees the type parameters it adds to A and B."""


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class FocusedStep[I, O, A, B, K](Focused[I, O, A, B, K]):
    """`step` applied to its inputs through `focus`: a lifted step, which runs as one step with the name
    and the settings of `step`."""

    step: Step[A, B]

    @override
    def with_focus[I2, O2, K2](self, focus: Focus[I2, O2, A, B, K2]) -> Stage[I2, O2]:
        return FocusedStep(name=self.name, step=self.step, focus=focus)


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Chain[I, M, O](Stage[I, O]):
    """`head | tail`: the output stream of `head` is the input stream of `tail`."""

    head: Stage[I, M]
    tail: Stage[M, O]


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Join[I, O, A, B, C, D, T](Focused[I, O, tuple[A, C], tuple[B, D], T]):
    """A `product` stage: `left` and `right` applied to the pair of branch inputs through `focus`.

    For each input i: ((a, c), t) = split(i); emit merge((b, d), t) for each output b of `left` on
    a and d of `right` on c; finish(t) (if any) once both branches are done with i.
    buffer_size: size of the queues into both branches and of the output queue.

    I and O are separate type parameters, not tuples of the others, so that matching a Stage[I, O] keeps
    them in the type checkers; likewise in `Route`, `Gather` and `Loop`.
    """

    left: Stage[A, B]
    right: Stage[C, D]
    buffer_size: int = DEFAULT_BUFFER_SIZE

    @override
    def __post_init__(self) -> None:
        super().__post_init__()
        check_positive("buffer_size", self.buffer_size)

    @override
    def with_focus[I2, O2, K2](self, focus: Focus[I2, O2, tuple[A, C], tuple[B, D], K2]) -> Stage[I2, O2]:
        return Join(name=self.name, left=self.left, right=self.right, focus=focus, buffer_size=self.buffer_size)


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Route[I, O, A, B, C, D](Stage[I, O]):
    """A `route` stage: each input goes to ONE branch, `left` (A -> B) or `right` (C -> D).

    For each input i: if choose(i) is Left(a), emit from_left(b) for each output b of `left` on a;
    if it is Right(c), emit from_right(d) for each output d of `right` on c. It holds no focus: lifting
    composes these functions and lifts both branches.
    buffer_size: size of the queues into both branches and of the output queue.
    """

    choose: Callable[[I], Either[A, C]]
    left: Stage[A, B]
    right: Stage[C, D]
    from_left: Callable[[B], O]
    from_right: Callable[[D], O]
    buffer_size: int = DEFAULT_BUFFER_SIZE

    @override
    def __post_init__(self) -> None:
        super().__post_init__()
        check_positive("buffer_size", self.buffer_size)


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Gather[I, O, A, B, K](Focused[I, O, A, list[B], K]):
    """A `gather` stage: `body` applied to each input through `focus`, its outputs collected.

    For each input i: (a, k) = split(i); emit merge(the list of the outputs of `body` on a, k) once the
    body holds no item of i any more; then finish(k) (if any).
    concurrency: max inputs in flight (taken, their list not yet put); buffer_size: size of the output
    queue.
    """

    body: Stage[A, B]
    concurrency: int = DEFAULT_IN_FLIGHT
    buffer_size: int = DEFAULT_BUFFER_SIZE

    @override
    def __post_init__(self) -> None:
        super().__post_init__()
        check_positive("concurrency", self.concurrency)
        check_positive("buffer_size", self.buffer_size)

    @override
    def with_focus[I2, O2, K2](self, focus: Focus[I2, O2, A, list[B], K2]) -> Stage[I2, O2]:
        return Gather(
            name=self.name, body=self.body, focus=focus, concurrency=self.concurrency, buffer_size=self.buffer_size
        )


@dataclass(frozen=True, kw_only=True, eq=False, repr=False)
class Loop[I, O, A, B, K](Focused[I, O, A, B, K]):
    """A `loop` stage: `body` applied to each input through `focus`, and again to each `Left` it emits.

    For each input i: (a, k) = split(i); `body` on a, and on each a' of an output Left(a') (feedback);
    emit merge(b, k) for each output Right(b); finish(k) (if any) once the body holds no item of i any
    more.
    concurrency: max inputs in flight (taken, not yet complete); buffer_size: size of the output queue.
    """

    body: Stage[A, Either[A, B]]
    concurrency: int = DEFAULT_IN_FLIGHT
    buffer_size: int = DEFAULT_BUFFER_SIZE

    @override
    def __post_init__(self) -> None:
        super().__post_init__()
        check_positive("concurrency", self.concurrency)
        check_positive("buffer_size", self.buffer_size)

    @override
    def with_focus[I2, O2, K2](self, focus: Focus[I2, O2, A, B, K2]) -> Stage[I2, O2]:
        return Loop(
            name=self.name, body=self.body, focus=focus, concurrency=self.concurrency, buffer_size=self.buffer_size
        )
