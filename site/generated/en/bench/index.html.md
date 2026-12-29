<!-- servakov: 3c52e0212ba01bf8514ad2bbfc4e9d48c42354d1dac888f3a311fdb307fc6c1f -->
---
title: Performance — ServaKov
description: Serving documents and handling API requests in ServaKov, FastAPI and Axum.
plot: Loading results…
method: How we tested
hardware: We used HTTP/1.1 on Linux x86-64 with an AMD EPYC 9V45. The charts show the median of three runs with a different server order each time. Each run used 16 persistent connections for 2 seconds and one connection for 1 second after a 0.3-second warm-up.
cache: ServaKov 0.3.0 caches documents in memory by default. “No cache” uses the same version with
servers: The other configurations used standard file serving with a warm OS cache. FastAPI used StaticFiles with Uvicorn and Axum used ServeDir.
counter: Each implementation stores the counter in one file with locking, atomic replacement and disk synchronization. ServaKov 0.3.0 uses a single persistent process to handle successive requests. API calls bypass the page cache.
results: Full results in JSON
test_code: Benchmark code on GitHub
no_cache: No cache
read: API reads
write: API writes
fetch_error: Could not load the measurements.
load: Load
many: 16 connections
one: 1 connection
metric: Metric
rate: Requests/s
median: Median
throughput: More requests per second is better. Each chart has its own scale.
latency: Response time in milliseconds. Lower is better. Each chart has its own scale.
---
{bench}
# Performance

We compared how ServaKov, FastAPI with Uvicorn and Rust with Axum serve prebuilt pages and handle a view counter. All servers ran locally on the same CPU core. The client used a separate core.
{/bench}
