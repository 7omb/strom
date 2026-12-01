# `io_stage` items

How the items of an `io_stage` function come follows what it returns, not only the resource: an iterator is streamed, a
list or a tuple comes whole, because it has nothing to stream.

- How many pool tasks each takes: the docstrings of `io_stage` and `open_iterator`.
- `using` keeps the shape: a list's use of its handle ends when fn returns.
- Users batch lazy iterators themselves if needed.

**Measured**

- The first pool task also fetching the first item, a `1:1` `io_stage` at concurrency 4: 100–134 → 70–71 µs per item.
- A cheap item costs about 41 µs streamed and 1.35 µs collected first.
- The 1000 items of one list took 1001 pool tasks and 160 ms before, one pool task and about 5 ms after (2026-11-11,
  recorded runs, machine not idle).

**Rejected**

- fixed batches (latency for slow iterators)
- time-limited batches (more code, two constants)
- every in-memory collection whole (`Collection`, `Sequence`: a lazy one, such as a query set, would be iterated on the
  event loop; a subclass of list or tuple is taken for what it is)
- a delivery parameter on the factories (see `docs/decisions/resources.md`)
