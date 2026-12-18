# Python Concurrency and Performance

Python offers several ways to do more than one thing at a time, and choosing the right one depends on whether the work is waiting for input and output or burning CPU.

## The Global Interpreter Lock

CPython uses a Global Interpreter Lock, or GIL, that allows only one thread to execute Python bytecode at any moment. As a result, threads do not speed up pure Python computation. The GIL is released while a thread waits for network responses, disk reads or database queries, and many native extensions such as NumPy and ONNX Runtime release it during heavy numerical work, so threads still help for I/O and for those libraries.

## Threads, processes and asyncio

The threading module and ThreadPoolExecutor suit blocking I/O such as calling web APIs. The multiprocessing module and ProcessPoolExecutor start separate interpreters, each with its own GIL, and are the right tool for CPU-bound jobs, at the price of memory and data serialisation overhead. The asyncio library runs thousands of cooperative tasks on a single thread using async and await, which is efficient for large numbers of network connections but requires async-compatible libraries.

## Background work in web apps

A chatbot can respond faster by moving non-essential work off the request path. Saving a conversation to a vector store or extracting user facts can happen in a background thread pool after the answer has been shown. Exceptions inside background threads must be caught and logged, otherwise they disappear silently. Shared mutable structures need a threading.Lock to avoid race conditions.

## Caching

The functools.lru_cache decorator memoises function results, keeping the least recently used entries when the cache is full. It works only with hashable arguments. For repeated search queries, caching the query embedding removes the model call entirely. Cache invalidation is the hard part: when underlying data changes, stale entries must be cleared.

## Measuring performance

Use time.perf_counter for timing short intervals, because it has the highest available resolution and is not affected by system clock changes. Report percentiles instead of only averages: the 50th percentile shows typical latency, while the 95th percentile reveals the slow tail that users actually notice. Warm up the system before measuring, since the first call often includes lazy loading and index construction. The cProfile module shows which functions consume the most time, and should be used before optimising anything.
