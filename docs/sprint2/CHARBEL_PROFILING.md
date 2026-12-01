# Charbel Faddoul — actual-service profiling and optimization

Raw cProfile, line_profiler, memory_profiler and workload metadata are under
`evidence/charbel/profiles/`. The workload uses the actual service views, a
5,000-row controlled fixture, real HTTP identity/audit dependencies, warm-up,
then 15 sequential trials of five GET requests each. Reports also launches its
real HTTP source services. Foreground RSS excludes dependency processes.
The playbook fixture has one playbook with 5,000 actions and 5,000 history
rows, deliberately exposing the original repeated-query cost.

| Service | Median before/after, seconds per five requests | Observed reduction | Peak RSS before/after, MiB |
|---|---|---|---|
| incidents | 0.363407 / 0.290288 | 20.12% | 58.348 / 59.676 |
| reports | 2.808399 / 2.102540 | 25.13% | 70.191 / 70.770 |
| playbooks | 8.948249 / 0.353035 | 96.05% | 61.965 / 60.047 |

Incidents opportunities: (1) repeated named-row-to-dict conversion, (2) sorting
every response object's keys, (3) evaluating separate assignment/reporter
indexes for scoped lists. The first two were implemented with tuple conversion
and cached column names plus disabled JSON key sorting. Indexes for unrelated
list predicates were not added without separate measurements.

Reports opportunities: (1) fully sorting all activity rows to take only ten,
(2) sorting every JSON object's keys, (3) repeated HTTP dependency connection
overhead. The first two were implemented using `heapq.nlargest` and disabled
key sorting. HTTP pooling/concurrent fan-out remains unimplemented: permission
checks must stay current and connection/partial-failure behavior needs its own
tests. The measured summary endpoint exercises the top-ten operation and all
real dependencies. The full-stack comparison includes dependency latency;
it cannot attribute every timing change solely to the report algorithm.

Playbooks opportunities: (1) one history SELECT per action, (2) repeated named
row conversion, (3) sorting JSON keys. All three were addressed. The detail
path now uses three SQL reads (playbook, actions, all matching histories),
groups histories by action id and preserves the original action/each-history
order. It does not construct one huge SQL IN list. The large observed reduction
applies to this deliberately history-heavy fixture, not every small playbook.

Response byte counts and workload script hashes match within each service's
before/after pair. Incident/report peak RSS increased, so no blanket memory
improvement is claimed. Workstation load and allocator state affect timings;
the initial baseline overlapped part of the test run, so timing percentages
are descriptive observations, not isolated causal estimates or statistical
significance claims. The query-count reduction is independently testable.
Final screenshots, service coverage output and the full regression result
must accompany this analysis in the Word report.
