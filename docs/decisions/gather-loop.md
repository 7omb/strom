# Gather and loop

`gather` and `loop` are separate kinds, like `Join`: a body plus a `Focus`, with a shared `_InFlight`. Their
`concurrency` is the number of inputs in flight, and their part is named `body`. A gather in a branch is counted for
uniformity, although it is always 1:1: its +1 and -1 cancel, so a mutant without the count is equivalent.

Decided with it:

- A gather drops the list of an input that completes after the body's output stream has ended, because that happens in a
  failed run only, when a step of the body that still holds an item is cancelled and completes the input
  (`_run_streaming_gather` in `strom._interpreters.streaming`).

**Rejected**

- a gather's ready queue that stays open when the run has failed (the failure flag would have to be set for every way
  the body's output stream ends early, also for an error that no step raises: a route's untagged item, a join's check)
- an end marker in a gather's ready queue in place of its shutdown (every list would be tested for the marker, for a put
  that only a failed run makes)
- on top of `route` (no cycle)
- bounded feedback with Parks-style deadlock detection (reason not recorded)
- FIFO feedback (model: peak 190 vs 14 items)
- no admission limit (unbounded queues)
- `buffer_size` as the limit (mixes capacity and in-flight inputs)
- part `left` (the body of a gather or loop is no branch: `docs/decisions/step-ids.md`)
