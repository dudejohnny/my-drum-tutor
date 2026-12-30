# Python in Johnny's style, with dataclasses (v0.2, WIP)

## Core rules

These override every other section of this file.

1. Every function's inputs and outputs are dataclasses (lists, or plain old data). The only exceptions are listed under Dataclasses at the boundary.
2. A parameter is named after its dataclass: a `Point` is `point`, two of them are `point_1, point_2` or `point_left, point_right`.
3. No comments or docstrings, in `.py` files.
4. Lines may be up to 96 characters.
5. Prefer `assert` to `raise`. Never put information in an exception that a live stack frame already shows (variable values, the failing condition, the function name).

## Mindset

1. There must be a better way. Clumsy code (index arithmetic, flag variables, temporaries, hand-rolled counting, `try`/`finally` boilerplate) means an idiom is missing. Find it first.
2. The standard library is the vocabulary: builtins, `dataclasses`, `collections`, `itertools`, `functools`, `operator`, `contextlib`, `bisect`, `heapq`.
3. Think in data flow: sources produce dataclasses, stages transform them, sinks consume them.
4. Separate deciding from doing. Decisions are pure functions over dataclasses; I/O lives at the top.
5. Use the simplest construct that works: an expression, then a function, then a closure, then a class.
6. Every mechanism should be one you can explain: when code runs, what it iterates, who owns which data.

## Dataclasses at the boundary

1. A value that crosses a function boundary, as an argument or a return value, is a dataclass instance, Python plain old data, or a list or iterator of them.
2. Never pass or return a tuple, a `namedtuple`, a dict with a fixed set of keys, or several loose arguments that always travel together. Return one dataclass instead of `return a, b`; take one dataclass instead of `f(x, y, z)` when `x, y, z` describe one thing.
3. The exceptions:
   - truly dynamic dicts, whose keys are data and not a schema: word to count, id to record, a parsed JSON blob of unknown shape;
   - a single standalone scalar or stdlib value (`int`, `str`, `bool`, `datetime`, `Path`), such as a keyword-only option `n=5` or a function that returns a count;
   - callables passed as strategies;
   - collections of the above.
4. Convert raw responses (API payloads, rows, parsed lines) into dataclasses at the boundary, so the core never sees a third-party shape or a dict pretending to be a record.
5. Locals inside one function may be anything: unpacked tuples from `dict.items()` or `Counter.most_common()` never leave the function.

## Defining dataclasses

1. `@dataclass` requires annotations, which are type hints, so never write it in a `.py` file. Use `make_dataclass`:
   `Point = make_dataclass("Point", ["x", "y"], frozen=True, slots=True)`.
2. Default to `frozen=True, slots=True`. Functions never mutate their arguments, so derive a changed copy with `dataclasses.replace(point, x=0)` or `copy.replace`.
3. Pass `kw_only=True` when positional construction would be ambiguous, such as several fields of the same kind.
4. Dataclasses hold data. Behaviour lives in functions that take them. If one truly needs a method or property, pass it through `namespace=`.
5. Define dataclasses at module level, next to the functions that use them.

## Architecture: I/O at the top, lazy core

1. Hoist I/O to the outermost function: network, disk, database, clock, randomness, environment. The top function is a short script that reads like a table of contents.
2. Core functions take dataclasses and return dataclasses or iterators of them. They never take clients, sessions, cursors or file handles, and never call `open`, `requests`, `boto3`, `datetime.now`, `random` or `os.environ`.
3. Lazy by default. Core stages are generators that take an iterable of dataclasses and yield dataclasses. Build a list only on purpose: for `len`, indexing or a second pass.
4. The shell may hand the core a lazy source, such as a generator that reads files. That I/O code lives in the shell even though it runs while the core iterates; the core never knows where its items come from.
5. When a computation needs I/O halfway through, split it there: work out what to fetch (pure, returns a dataclass describing the request), fetch it (shell), compute from the result (pure).
6. Bundle settings read in the shell (clock, environment, CLI flags) into one dataclass and pass it down, instead of threading many scalars through the core.

## Iteration

1. Loop over items, not indexes. Use `enumerate`, `zip(..., strict=True)`, `reversed`.
2. Sort with `key=`: `attrgetter("x")` for dataclass fields, `str.casefold`.
3. For "search and maybe not find", use `for`/`else`, `any()`, `all()` or `next((x for x in xs if p(x)), default)`.
4. Use two-argument `iter` for call-until-sentinel loops: `iter(partial(f.read, 4096), b"")`.
5. Feed generator expressions straight into consumers: `sum`, `max(..., default=)`, `"".join`, `set`, `dict`.
6. Compose `itertools` (`chain.from_iterable`, `islice`, `groupby`, `accumulate`, `pairwise`, `batched`) instead of writing loops. Delegate and flatten with `yield from`.
7. Iterate files line by line; never call `f.read()` or `f.readlines()` on large input.
8. Generators are single-pass. For a second pass, build a list on purpose or rebuild the pipeline.

## Collections

1. Counting uses `Counter`, grouping uses `defaultdict(list)`, layered lookups use `ChainMap`. Never write `if k not in d: d[k] = ...` by hand. These are dynamic dicts; when a result leaves the function, turn it into dataclasses unless its keys are truly data.
2. Queues and sliding windows use `deque` (`maxlen=n` keeps the last n items). Top-N uses `heapq.nlargest(n, points, key=attrgetter("y"))`; sorted lookups use `bisect`.
3. Use sets for membership and set algebra; frozen dataclasses are hashable, so they can be set members and dict keys. Build strings with `"".join`.
4. Unpack instead of indexing: `k, v = pair`, `first, *rest = xs`. Update related state in one statement: `a, b = b, a + b`.
5. For millions of records, `slots=True` dataclasses keep memory low; measure before optimising further.

## Functions and dependency injection

1. Keep functions small and single-purpose: dataclasses in, dataclasses out, arguments never mutated.
2. Inject dependencies with closures and `functools.partial`. No DI containers, no service locators, no classes whose only job is to hold collaborators.
3. Make options keyword-only.

## Composition, not inheritance

1. Subclassing is a smell. Compose instead: a dataclass field holds another dataclass, or a function receives the function it collaborates with.
2. The only subclassing allowed is to plug into a protocol the language defines, such as an exception type or a `collections.abc` mixin.
3. A class with `__init__` and one other method is a closure or a function.
4. Non-dataclass classes (context managers, protocol implementations) expose plain attributes, then a `@property` if one needs computing. No getters or setters.
5. Alternative constructors are plain functions that return the dataclass: `point_from_polar(polar)`.

## Metaprogramming

1. Admin logic (caching, timing, locking, retrying, cleanup) lives in decorators and context managers, never inside business logic. Use `@cache`, `@contextmanager`, `contextlib.ExitStack`, and `functools.wraps` on every decorator.
2. Use decorators, descriptors and class decorators to delete boilerplate repeated at call sites. If a reader can't find out within a minute how a value gets set, write it plainly.

## Design patterns

1. Functions are strategies: pass a function, a closure or a `partial`, never a strategy class.
2. When a pattern is needed, use its Python form: a class is already a factory; a generator is an iterator; a module-level instance is a singleton; `_MISSING = object()` marks "not passed" when `None` is a legal value; a `@cache`d factory is a flyweight; `dataclasses.replace` replaces a builder.

## Naming

1. A parameter is named after its dataclass in snake_case: `Point` is `point`, `LogHit` is `log_hit`. When there are several, keep the dataclass name and add a suffix or prefix: `point_1, point_2`, `point_left, point_right`, `start_point, end_point`.
2. A parameter that holds a list or iterator of dataclasses is the plural: `points`, `log_hits`, `points_sorted`.
3. Strategy parameters are named for what they decide: `keep`, `score`, `key`.
4. Locals in a tight scope may stay short: `f`, `row`, `k`, `v`, `x`, `n`, `i`, `p`. A name grows with its scope; module-level names and function names are spelled out.
5. Plural for collections, singular for elements: `for point in points`.

## Density

Any of these is fine; pick whichever reads best for the code at hand:

- a dense one-liner that expresses one thought;
- extracted, well-named functions, each at one level of abstraction;
- a pipeline declared one named stage per line.

## Errors

1. Check preconditions and invariants with a bare `assert`: `assert points`, `assert n > 0`.
2. Don't catch an exception you can't handle; let it propagate.
3. When an exception must change type, chain it without a message: `raise ParseError from err`.
4. No `except` clause that only logs or re-wraps.

## Concurrency

1. Choose the model by the bottleneck: processes for CPU-bound work on the GIL build, threads for modest I/O, `asyncio` for many concurrent waits.
2. Each shared resource has exactly one owning thread. Other threads talk to it through a `queue.Queue` of dataclasses, and the producer signals shutdown with a sentinel.
3. Async all the way down. Run blocking calls with `asyncio.to_thread`; use `await asyncio.sleep`, never `time.sleep`.
4. Start tasks in an `asyncio.TaskGroup`, never with a forgotten `create_task`. Bound waits with `asyncio.timeout()`.

## Example

Count server errors per path over the last hour, top five.

`hits.py`:

```python
from collections import Counter
from dataclasses import make_dataclass
from datetime import UTC, datetime, timedelta
from functools import partial

Hit = make_dataclass("Hit", ["at", "status", "path"], frozen=True, slots=True)
HitFilter = make_dataclass("HitFilter", ["since", "status_min"], frozen=True, slots=True)
PathCount = make_dataclass("PathCount", ["path", "count"], frozen=True, slots=True)


def read_lines(paths):
    for p in paths:
        with open(p) as f:
            yield from f


def parse(lines):
    for line in lines:
        ts, status, path = line.split()
        yield Hit(datetime.fromtimestamp(int(ts), UTC), int(status), path)


def is_kept(hit, hit_filter):
    return hit.at >= hit_filter.since and hit.status >= hit_filter.status_min


def top_path_counts(hits, keep, *, n):
    counts = Counter(hit.path for hit in hits if keep(hit))
    return [PathCount(path, count) for path, count in counts.most_common(n)]


def main(paths):
    assert paths
    hit_filter = HitFilter(since=datetime.now(UTC) - timedelta(hours=1), status_min=500)
    keep = partial(is_kept, hit_filter=hit_filter)
    for path_count in top_path_counts(parse(read_lines(paths)), keep, n=5):
        print(f"{path_count.count:6} {path_count.path}")
```

`read_lines` is the shell's lazy source, while `parse`, `is_kept` and `top_path_counts` are the pure core. Every record that crosses a function is a dataclass, and each parameter is named after its dataclass (`hit`, `hit_filter`, `hits`). The clock reading travels inside `HitFilter`, and `partial` turns `is_kept` into the `keep` strategy. The `Counter` and its `(path, count)` tuples stay local; `PathCount` is what leaves the function.
