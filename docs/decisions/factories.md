# Factories

There is a factory per placement (the user guide's factory table), and every stage is 1:0..n, without a `Void`. An
effect is a stage that returns nothing or what it did, or it is the consumer's code. Items that a blocking or async
function makes come from a stage of that function on one input, or from async inputs.

**Rejected**

- sinks (effects are consumer code or effect stages; their concurrency is consumers in a TaskGroup)
- source factories (a second way into a run)
- separate 1:1 and flat_map factories (a `Map` type and 1:1 special cases in steps, chains, lifting and `product`)
- a streaming `cpu_stage` (iterators can't cross processes)
