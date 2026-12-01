# Khalil Ayoub — three Sprint II enhancements

1. **Database indexing.** New composite indexes cover asset history by asset/id,
   asset/analyst permission checks, and vulnerabilities by asset/id. These extend
   the original tables without rebuilding them. The repeatable script
   `scripts/measure_relationship_indexes.py` records real before/after query plans,
   15 timing trials of 20 identical queries and equality of result rows. Its
   independent 50,000-record-per-table fixture measures SQL, not whole HTTP latency.
   Indexes use storage and add write overhead; no speedup is claimed for arbitrary
   searches or the threats table's existing unique index.
2. **Configurable create rate limiting.** Each of the three resource service
   instances limits authenticated POST creation attempts per user. Defaults:
   `RESOURCE_CREATE_LIMIT=30`, `RESOURCE_CREATE_WINDOW_SECONDS=60`. Invalid
   authenticated attempts count; unauthenticated requests fail authentication
   first. A rejected attempt returns 429 with a safe JSON body and `Retry-After`.
   Reads remain available. A lock protects updates; a monotonic clock handles
   expiry. Expired user entries are removed. This deliberately simple limiter is
   per process and resets on restart; it is not a distributed quota.
3. **Analyst-owned favorites.** For each of assets, threats and vulnerabilities,
   `POST /khalil-ayoub/<service>/<id>/favorite` saves a link,
   `GET /khalil-ayoub/<service>/favorites` lists the caller's links, and
   `DELETE /khalil-ayoub/<service>/<id>/favorite` removes only the caller's link.
   Analyst role is required. Duplicate links return 409, missing resources/links
   404, and unauthorized roles 403. Resource deletion cascades to its links.
   Asset favorites require an assigned incident, and listing rechecks assignment
   so a reassigned analyst cannot retain access through a saved link. Removing
   one's own saved link remains possible after assignment is revoked.

These additions preserve the original API routes and the original Sprint I report.
Tests use real Flask and SQLite with explicit identity/audit HTTP doubles; Docker
and Postman evidence must also demonstrate the integrated behavior. Raw automated
measurements are supporting evidence; screenshots still need embedding in the
final Word report with captions.
