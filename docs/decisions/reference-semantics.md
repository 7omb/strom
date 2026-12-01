# Reference semantics

`run_reference` builds an ItemFn that is lazy and depth-first, and it knows no pools: a leaf means the items of its
function, lazily, whatever its resource, because where a function runs is a run's business.

- `evaluate` fails like a run: it raises the one group that `run_failed` builds, which the runner shares, a `RunFailed`
  or a plain group if an error is no `Exception`. The errors have the stage notes of a run (`stage_note`, shared too;
  where they go: the docstring of `_noted`). A mistake in the shared code passes every comparison of a run with the
  reference semantics, so the tests that state the notes and the errors (`test_error_notes_name_the_stages` in
  `tests/interpreters/test_streaming.py`) are the check of that code.
- The reference runs unfused, so it names the step of a fused group, not its chain.

**Rejected**

- lists per chain part (diverged on endless sources, met other errors than runs)
- pool leaves through its own offloader (`item_fn_of(leaf, _DIRECT)`, until 2026-11-11: the reference imported the
  runtime for it, and its "cpu" leaf listed the items first, a difference no test could see: with every `Expand`
  evaluated as an event-loop leaf the suite passed unchanged)
