# Test timeouts

A test has 120 s, by pytest-timeout's thread method, which ends the process, because under the signal method a
Hypothesis test that hangs is never ended (2026-11-12). pytest-timeout was added on 2026-11-11, because past sessions
had wrapped 254 commands in `timeout` by hand, and a hang showed no stack. The slowest test took 10.6 s under the `ci`
profile (2026-11-13).

Decided with it:

- A run of a sync test has 5 s (2026-11-13, also in the runs of the law tests; why: the docstring of
  `helpers.RUN_LIMIT_TIME`). Each shrink of a stall waits the limit: an injected stall of `loop` (its body's input never
  shut down) shrank to `f=inc` in 11 s at 5 s and ran past the 120 s timeout at 30 s. The suite passed twice under the
  `ci` profile with a limit of 1 s.
- The stacks of a hung test: the docstring of `tests/conftest.py`.

**Rejected**

- pytest-timeout's signal method (the default): Hypothesis takes the `Failed` that it raises in the test for a failing
  example and runs the next example without a timer, and an exception that a signal handler raises can stall the run it
  interrupts (2026-11-13: one raised from `SIGALRM` at random times stalled a run within 10 rounds, as a law test had
  stalled on 2026-11-12).
- pytest's own `faulthandler_timeout` instead of pytest-timeout (dumps the stacks but lets the hang go on)
- a timeout of 300 s per test (it allowed for the fan-out of generated law examples, up to 232 s, until their outputs
  were bounded; a hang takes that long to end)
- the stacks on SIGUSR1 to stderr (pytest captures the file descriptor: the dump went into a deleted temporary file)
