# Talia Semaan — profiling of the three actual services

Measurements are under `evidence/talia/profiles/`, with cProfile binary/text,
line_profiler binary/text, memory_profiler samples and workload metadata for
each before/after run. The workload uses 5,000 fixture rows per populated table
(including users), real password login, real users/logs HTTP dependencies and
the actual Flask view. There are 15 sequential timed trials, each containing
five identical GET requests, after warm-up. Dependency child-process memory
is excluded from the foreground RSS measurement. These are Windows local
service/harness measurements, not container or production latency guarantees.

| Service | Median before/after, seconds per five requests | Observed reduction | Peak RSS before/after, MiB |
|---|---|---|---|
| users | 0.255881 / 0.209246 | 18.23% | 59.742 / 59.051 |
| logs | 0.280693 / 0.251122 | 10.54% | 57.578 / 58.234 |
| notifications | 0.378499 / 0.277035 | 26.81% | 58.352 / 58.848 |

Users opportunities: (1) selecting password hashes and other fields that are
immediately discarded; (2) repeated named-row conversions and a temporary
fetchall list; (3) sorting every JSON object's keys. All three were addressed:
select only the original safe fields, convert tuples directly using cached
column names and disable unnecessary JSON key sorting. Response fields and
record ordering remain unchanged.

Logs opportunities: (1) avoid materializing a temporary fetchall list before
creating response dictionaries; (2) avoid sorting every JSON object's keys;
(3) evaluate timestamp/user indexes for the ordered history queries. The first
two were implemented. New log indexes were not added without separate plan
and workload justification.

Notifications opportunities: (1) eliminate duplicate materialization and repeated
named-row conversion; (2) avoid JSON key sorting; (3) bound large recipient lists
through a compatible paginated API. The first two improve the original endpoint;
the third is provided by v2. The comparison intentionally measures the same
original endpoint, not a smaller v2 response, so pagination is not credited for
the measured reduction.

The logs/notifications peak RSS and all three measured RSS increases did not
uniformly improve; these remain trade-offs, not memory-saving claims. CPU/line
reports identify the actual list views/methods. Measurements are subject to
workstation load, allocator state and real dependency latency, with no statistical
significance or production scalability claim. Workload hashes and response-byte
counts match within each before/after pair. The profiling script was expanded to
seed users before these measurements; Khalil's earlier measurements retain their
earlier script hash and must be reproduced using that version in Git history.

The new and original Talia suites passed 48 tests after these changes. Coverage
and final screenshots are separate required evidence; raw profiler files alone
do not satisfy the Word report requirement.
