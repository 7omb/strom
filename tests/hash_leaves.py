"""The leaves of the generated pipelines (`strategies`, `typed_stages`): a hash leaf takes the digest of its
input, an item of its source type, and gives hashes of it, each as an item of its target type (`items`). It is
drawn part by part: its salt, its fan-out, the kind of its step, its concurrency and its buffer. Every leaf
records its calls, as call events with the digest of its input, in the `Calls` that is on (`recorded`), and fails with a
`TypeError` for an input that is not of its source type: a stage before it gave a wrong item."""

import asyncio
import itertools
import time
from collections import Counter
from collections.abc import AsyncIterator, Generator, Iterable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Literal, NamedTuple, NewType, final

from helpers import Failure
from items import Digest, TypeRep, digest, mix

import strom as P

LeafNumber = NewType("LeafNumber", int)
"""Tells the hash leaves apart: every new leaf gets the next number (`HashLeaf.number`)."""


@final
@dataclass(frozen=True, slots=True)
class CallStarted:
    """A call of a leaf started, for the input with the digest `input_digest`."""

    input_digest: Digest


@final
@dataclass(frozen=True, slots=True)
class CallEnded:
    """A call of a leaf ended."""


type CallEvent = CallStarted | CallEnded
"""What a hash leaf records of a call, in the order it happens at the leaf (no event of `strom.metrics`: a leaf
records it inside its function, on the thread that runs it)."""

_ENDED = CallEnded()


@dataclass(frozen=True)
class CallTotals:
    """What the call events of one leaf add up to: `counts`, its calls by the digest of their input,
    `num_running`, its calls that have started and not ended, and `peak_running`, the most calls it had running
    at one time."""

    counts: Counter[Digest]
    num_running: int
    peak_running: int


def totals_of(events: Iterable[CallEvent]) -> CallTotals:
    """The totals of the call events of one leaf, which are in the order they happened."""
    counts: Counter[Digest] = Counter()
    num_running = peak_running = 0
    for event in events:
        match event:
            case CallStarted(input_digest=input_digest):
                counts[input_digest] += 1
                num_running += 1
                peak_running = max(peak_running, num_running)
            case CallEnded():
                num_running -= 1
    return CallTotals(counts, num_running, peak_running)


class LeafCall(NamedTuple):
    """What the calls are counted by: the number of the leaf, `leaf`, and the digest of the input, `input_digest`."""

    leaf: LeafNumber
    input_digest: Digest


@dataclass(frozen=True)
class AboveLimit:
    """The leaf with the number `leaf` had `peak_running` calls running at one time, more than its `concurrency`."""

    leaf: LeafNumber
    concurrency: int
    peak_running: int


@dataclass(frozen=True)
class _LeafLog:
    """The call events of the leaf with the number `leaf`, whose step has `concurrency`."""

    leaf: LeafNumber
    concurrency: int
    events: list[CallEvent]

    def totals(self) -> CallTotals:
        return totals_of(self.events.copy())  # a copy: calls may go on while the events are added up


class Calls:
    """What the hash leaves did in one run, as a log of call events per leaf, which a call only appends to and
    which is added up when it is read (`totals_of`): `counts` by leaf and the digest of the input, the calls
    that are running, and the leaves that had more calls at one time than their `concurrency`. The call of a lazy
    or async leaf runs until its iterator ends or is closed.

    It holds no lock, so that recording makes no call wait for a call of another leaf: appending to a list and
    adding a key to a dict are each one step for all threads, and the order of the events in the list of a leaf
    is the order of its calls.

    `overlapping`: a call in a pool sleeps 50 µs for one input in four, so that the calls of a leaf overlap
    on pool threads; never on the inline backend, where the sleep would hold the event loop. `hold_iterators`: the
    iterators of the lazy and async leaves stay referenced, because CPython closes a generator that nothing
    references, which hides a close that a run left out."""

    def __init__(self, overlapping: bool = False, hold_iterators: bool = False) -> None:
        self.overlapping = overlapping
        self._held: list[object] | None = [] if hold_iterators else None
        self._logs: dict[LeafNumber, _LeafLog] = {}

    @contextmanager
    def call(self, leaf: LeafNumber, concurrency: int, input_digest: Digest) -> Generator[None]:
        """Around a call of the leaf with the number `leaf`, whose step has `concurrency`, with the digest
        `input_digest` of its input."""
        log = self._logs.get(leaf)
        if log is None:
            log = self._logs.setdefault(leaf, _LeafLog(leaf, concurrency, []))
        events = log.events
        events.append(CallStarted(input_digest))
        try:
            yield
        finally:
            events.append(_ENDED)

    def hold[T](self, iterator: T) -> T:
        if self._held is not None:
            self._held.append(iterator)
        return iterator

    def _leaf_logs(self) -> list[_LeafLog]:
        """The logs of the leaves that were called so far."""
        return list(self._logs.copy().values())  # a copy: a leaf may get its first call while they are read

    @property
    def counts(self) -> Counter[LeafCall]:
        """The calls by leaf and the digest of the input."""
        counts: Counter[LeafCall] = Counter()
        for log in self._leaf_logs():
            for input_digest, count in log.totals().counts.items():
                counts[LeafCall(log.leaf, input_digest)] = count
        return counts

    def num_running(self) -> int:
        """The calls that have started and not ended: none once every iterator of a leaf has ended or is closed."""
        return sum(log.totals().num_running for log in self._leaf_logs())

    def above_limit(self) -> list[AboveLimit]:
        """The leaves that had more calls running at one time than their `concurrency`."""
        found: list[AboveLimit] = []
        for log in self._leaf_logs():
            peak_running = log.totals().peak_running
            if peak_running > log.concurrency:
                found.append(AboveLimit(log.leaf, log.concurrency, peak_running))
        return found

    def overlap(self, salt: int, value: int) -> None:
        """Sleeps for one value in four (a digest or a hash) of the leaf with `salt`, where the calls are
        `overlapping`."""
        if self.overlapping and not mix(value, salt ^ 0x5A5A) & 3:
            # long enough for the calls of concurrent inputs to overlap, which a call that returns at once never does
            time.sleep(0.00005)


_calls = Calls()  # of the run that is on: a module variable, because pool threads see no context variable of the loop


@contextmanager
def recorded(overlapping: bool = False, hold_iterators: bool = False) -> Generator[Calls]:
    """The `Calls` that the hash leaves record into during the block."""
    global _calls
    before, _calls = _calls, Calls(overlapping, hold_iterators)
    try:
        yield _calls
    finally:
        _calls = before


type FanOut = Literal["one", "some", "keep", "fail"]


@dataclass(frozen=True)
class HashLeaf[S, T]:
    """The function of a hash leaf, as its methods (an instance pickles, for a backend without shared memory):
    `on_loop` and `in_pool` return a list, `lazily` an iterator and `asynchronously` an async iterator of the same
    items, which are of the type `target`, for an input of the type `source`. `number` tells the leaves of a
    pipeline apart; `concurrency` is that of its step."""

    number: LeafNumber
    salt: int
    fan_out: FanOut
    concurrency: int
    source: TypeRep[S]
    target: TypeRep[T]

    def _input_digest(self, item: S) -> Digest:
        """The digest of `item`, which is of the source type: what a wrong stage before the leaf gave is not."""
        if not self.source.holds(item):
            raise TypeError(f"leaf {self.number} of {self.source!r} got {item!r}")
        return digest(item)

    def _call(self, calls: Calls, input_digest: Digest) -> AbstractContextManager[None]:
        return calls.call(self.number, self.concurrency, input_digest)

    def _num_items(self, input_digest: Digest, hashed: int) -> int:
        """How many items the leaf gives for the input with the hash `hashed`, or its failure."""
        match self.fan_out:
            case "one":
                return 1
            case "some":
                return hashed % 4
            case "keep":
                return hashed & 1
            case "fail":
                if hashed % 16 == 0:
                    raise Failure(input_digest)
                return 1

    def _hashes(self, input_digest: Digest) -> list[int]:
        """The hash of the input decides how many items the leaf gives, and each item is made of a hash of that
        hash: none is the hash itself, so that no item shows what its bits decided."""
        hashed = mix(input_digest, self.salt)
        return [mix(hashed, index) for index in range(self._num_items(input_digest, hashed))]

    def _outputs(self, input_digest: Digest) -> list[T]:
        return [self.target.inhabitant(hashed) for hashed in self._hashes(input_digest)]

    def outputs(self, item: S) -> list[T]:
        return self._outputs(self._input_digest(item))

    def on_loop(self, item: S) -> list[T]:
        input_digest = self._input_digest(item)
        with self._call(_calls, input_digest):
            return self._outputs(input_digest)

    def in_pool(self, item: S) -> list[T]:
        calls, input_digest = _calls, self._input_digest(item)
        with self._call(calls, input_digest):
            calls.overlap(self.salt, input_digest)
            return self._outputs(input_digest)

    def as_one_item(self, item: S) -> list[list[T]]:
        return [self.in_pool(item)]  # ONE item: a list

    def keeps(self, item: S) -> bool:
        input_digest = self._input_digest(item)
        with self._call(_calls, input_digest):
            return bool(mix(input_digest, self.salt) & 1)

    def lazily(self, item: S) -> Iterator[T]:
        calls = _calls
        return calls.hold(self._lazily(calls, self._input_digest(item)))

    def _lazily(self, calls: Calls, input_digest: Digest) -> Iterator[T]:
        with self._call(calls, input_digest):
            for hashed in self._hashes(input_digest):
                calls.overlap(self.salt, hashed)
                yield self.target.inhabitant(hashed)

    def asynchronously(self, item: S) -> AsyncIterator[T]:
        calls = _calls
        return calls.hold(self._asynchronously(calls, self._input_digest(item)))

    async def _asynchronously(self, calls: Calls, input_digest: Digest) -> AsyncIterator[T]:
        with self._call(calls, input_digest):
            for out in self._outputs(input_digest):
                # an async leaf waits before each of its outputs
                await asyncio.sleep(0)
                yield out


type LeafKind = Literal["event loop", "io list", "io one list", "io iterator", "cpu", "async"]
FAN_OUTS: list[FanOut] = ["one", "one", "one", "some", "some", "keep", "keep", "fail"]  # a failing leaf in eight
LEAF_KINDS: list[LeafKind] = ["event loop", "io list", "io one list", "io iterator", "cpu", "async"]
_leaf_numbers = map(LeafNumber, itertools.count())


def next_leaf_number() -> LeafNumber:
    """The number of a new leaf."""
    return next(_leaf_numbers)


def leaf_stage[S, T](
    number: LeafNumber,
    source: TypeRep[S],
    target: TypeRep[T],
    salt: int,
    fan_out: FanOut,
    kind: LeafKind,
    concurrency: int,
    buffer_size: int,
) -> P.Stage[S, T]:
    """A step of the kind `kind` whose function is the hash leaf `number` from items of `source` to items of
    `target`. Two stages of one number are one leaf: their calls are counted together."""
    leaf = HashLeaf(number, salt, fan_out, 1 if kind == "event loop" else concurrency, source, target)
    name = f"{fan_out}_{salt}"
    match kind:
        case "event loop":
            return P.stage(leaf.on_loop, name=name)
        case "io list":
            return P.io_stage(leaf.in_pool, concurrency=concurrency, buffer_size=buffer_size, name=name)
        case "io one list":
            listed = P.io_stage(leaf.as_one_item, concurrency=concurrency, buffer_size=buffer_size, name=name)
            return listed | P.flatten()
        case "io iterator":
            return P.io_stage(leaf.lazily, concurrency=concurrency, buffer_size=buffer_size, name=name)
        case "cpu":
            return P.cpu_stage(leaf.in_pool, concurrency=concurrency, name=name)
        case "async":
            return P.async_stage(leaf.asynchronously, concurrency=concurrency, buffer_size=buffer_size, name=name)


def where_stage[T](number: LeafNumber, item_type: TypeRep[T], salt: int) -> P.Stage[T, T]:
    """Keeps the items of `item_type` whose hash is odd, as they are; `number`: as that of `leaf_stage`."""
    return P.where(HashLeaf(number, salt, "keep", 1, item_type, item_type).keeps, name=f"where_{salt}")
