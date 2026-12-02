# Charbel Faddoul — three Sprint II enhancements

1. **Circuit breaker (reports).** Each report service instance owns a breaker
   per business-data dependency. `REPORT_BREAKER_FAILURES` defaults to 2 and
   `REPORT_BREAKER_COOLDOWN_SECONDS` to 10. Repeated 5xx/network failures open
   the circuit; requests fail quickly with 503 and `Retry-After` instead of
   repeatedly calling the failed dependency. After the cooldown one half-open
   probe is allowed; competing probes fail fast. Success closes the circuit;
   a failed probe reopens it. Normal HTTP calls retain their five-second timeout.
   Identity verification and audit checks remain live and outside the breaker.
   Authorization failures do not count as outages. No stale or partial security
   report is returned as a successful fallback. Administrators/auditors can
   inspect `/charbel-faddoul/reports/circuit-status`. State is local to the
   process and resets on restart; already in-flight calls can still complete.
2. **Security data analytics (reports).**
   `/charbel-faddoul/reports/analytics` is restricted to administrators/auditors.
   It calls the authorized incidents API over HTTP, then calculates incident
   counts by UTC creation day/category, distinct affected assets, unassigned
   incidents, and mean recorded resolution hours with its sample size.
   This extends the original severity/status counts. Empty samples return null
   rather than a misleading zero. Invalid/negative timestamps return 503;
   incomplete records are not silently treated as measured resolutions.
   Results use current incident data, not historical assignment snapshots or
   a causal measure of analyst effectiveness.
3. **Security response recommendation (playbooks).**
   `/charbel-faddoul/playbooks/recommendations/<incident_id>` retrieves the
   incident through its existing HTTP API, preserving analyst assignment scope.
   Administrators, analysts and auditors may request recommendations; employees
   cannot. Only matching incident categories qualify (case-insensitive).
   Exact severity matches score 2 and rank before other category matches
   (score 1); equal scores use playbook id for deterministic ordering.
   Results explain the matching rule, may be empty, and never execute actions
   automatically. Human review is required; rules do not claim threat prediction.

Pytest covers lifecycle/ownership, malformed inputs, immutable completed actions,
history/cascade behavior, analytics calculations and failures, breaker states and
single-probe behavior, recommendation matching and protected access. Actual
Docker/Postman demonstrations and screenshots remain required in the final report.
