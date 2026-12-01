# Khalil Ayoub profiling and optimization

Services: assets, threats and vulnerabilities. Source remains the existing
`part1/app.py`; the shared row converter is in `common/runtime.py`.

Each service has three justified opportunities:

1. Reduce SQLite row-to-dictionary conversion overhead in list/search responses.
   cProfile and line_profiler identify the collection conversion as a hotspot.
2. Remove repeated sorting of every JSON object's keys. cProfile identifies JSON
   encoding as another significant cost. JSON object member order is not part of
   the API; response fields, values and list ordering remain unchanged.
3. Investigate per-request dependency connection/session setup. Profiles show
   identity HTTP overhead. This opportunity is not implemented: permission checks
   must remain fresh, and connection reuse needs separate server/keep-alive work.

The implemented improvement combines the first two opportunities for all three
services. Existing identity verification is still performed on every protected
request. No role or permission information is cached.

## Controlled workload and actual results

Each target table contains 5,000 fixture records. The tool makes five real Flask
requests per batch and measures 15 sequential batches after warm-up. Real identity
and audit services run in separate local HTTP processes, with real password login.
Measurements use Python 3.11.1 on Windows. This measures target service/test-harness
execution; it is not a production load test or a Docker capacity measurement.

| Service | Before median seconds per 5-request batch | After median seconds per batch | Observed reduction | Before peak MiB | After peak MiB |
|---|---:|---:|---:|---:|---:|
| assets | 0.353898 | 0.328553 | 7.16% | 57.43 | 58.97 |
| threats | 0.282881 | 0.243750 | 13.83% | 58.27 | 57.39 |
| vulnerabilities | 0.378964 | 0.288905 | 23.76% | 59.73 | 58.49 |

The assets peak memory measurement is higher after the change; no memory reduction
is claimed for it. These are observed medians on one workstation, not guaranteed
gains or a statistical-significance claim. Earlier five-trial exploratory runs
were noisy and did not consistently improve. Their local raw outputs are retained;
the final comparison uses the same longer protocol on both implementations.

Raw cProfile files/text, line-profiler files/text, memory samples, workload hashes,
source hashes, full trial arrays and comparison JSON are under
`docs/sprint2/evidence/khalil/profiles/`. Request counts, workload script hashes and
response byte counts match between the compared runs. Dependency child-process
RSS is excluded from the foreground memory measurement.

The 49 Part 1 Pytest cases and three build-clean safety tests passed after the
optimization. Execution screenshots still need to be captured and embedded in
the Sprint II report; these text reports alone are not the final submission.
