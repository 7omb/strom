---
paths:
  - "benchmarks/**"
---

# Benchmarks

A test makes one measurement, because a second `benchmark()` call fails. Group the tests with
`pytest.mark.benchmark(group=…)`, so that a reference and the pipeline share a table. Ratios between benchmarks with
different item counts are not comparable. A 10% `--benchmark-compare-fail` flagged an unchanged benchmark in the noisy
sandbox: tune it on the target machine.

```
uv run pytest benchmarks/benchmark.py [--benchmark-autosave | --benchmark-compare --benchmark-compare-fail=min:10%]
BENCH_SCALE=0.2 uv run pytest benchmarks/benchmark.py --benchmark-min-rounds=1 --benchmark-max-time=0.1
uv run pytest benchmarks/benchmark.py --benchmark-disable   # each benchmark once, no timing: results only
```

A recorded measurement names its baseline by a tag (why: `docs/decisions/benchmarks.md`). Tag the revision before citing
it: `git tag baseline/<date> REV`, a lightweight tag. Pushing the tag is the user's step (`git push origin TAG`). The
baselines: `git tag -l 'baseline/*'`.
