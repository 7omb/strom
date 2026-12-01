# Public modules

The top level of `strom` holds what builds and runs pipelines, because the metrics names, which only users of `recorder`
need, were 17 of the 55 names of `__all__`. What only some users need is in a public module beside the top level, and a
name is public in one place only. So the metrics names (the recorder, the events, the statistics) are in
`strom.metrics`, a module like `strom.testing` and `strom.backends`. Each has its guide in its own docstring, and the
user guide a short section that points there.

**Rejected**

- `StatsRecorder` and `diagnose` at the top level as well (two import paths for them, or a metrics module without its
  two entry points)
