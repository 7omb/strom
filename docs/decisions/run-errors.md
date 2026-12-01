# Run errors

A failed run always raises one `ExceptionGroup` ("pipeline run failed") of the errors `failing` recorded, even of a
single one, because a bare error for the common case leaves callers without code for the group. Always raising a group
is strict like asyncio's TaskGroup, anyio and Trio >= 0.25 (Trio docs, "Designing for multiple errors").

Decided with it:

- The errors are as raised, with only the run's TaskGroup nesting removed, so a user's own group stays whole.
- What else a failed run promises (KeyboardInterrupt, the block of `stream`, the end of the outputs): the user guide,
  Failures.

**Rejected**

- the block's error alone unchanged and the block not cancelled (Trio's "option 2"; users know the TaskGroup rules)
- one error unwrapped, several as a flat group (callers handle only the common case; flattening took a user's group
  apart)
- a library error raised `from` the group (user errors only via `__cause__`)
- only the first error (drops concurrent ones)
