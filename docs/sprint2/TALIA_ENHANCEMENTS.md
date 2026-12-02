# Talia Semaan — three Sprint II enhancements

1. **Secure configuration and credential rotation (users).** `TOKEN_SIGNING_KEY`
   separates bearer-token signatures from `SERVICE_SECRET` internal HTTP
   authentication. Both are generated locally into an ignored `.env`, excluded
   from images and Git. Keys require at least 32 characters. For compatibility,
   a local Sprint I setup with no token-key variable still uses its existing
   service key; the Sprint II Compose configuration requires the separate key.
   `scripts/rotate_token_key.py` atomically generates a replacement, retaining
   the former key as `PREVIOUS_TOKEN_SIGNING_KEY`. Recreate the users service to
   apply it. Existing tokens verify during this explicitly configured grace
   period, while new tokens use the current key. Run the script with
   `--retire-previous` and recreate users to invalidate the former signatures.
   Keys and tokens are never printed by the rotation script. Account role,
   status and deletion are still rechecked on every request. The operator must
   choose the grace period; there is no automatic retirement scheduler.
2. **Health and readiness (users, logs, notifications).** Each service exposes
   `/talia-semaan/health` (public liveness) and `/talia-semaan/ready` (requires
   `X-Service-Key`). Readiness checks a real database read plus required
   dependency liveness over HTTP with two-second timeouts. It returns explicit
   boolean checks and 200/503 without exposing paths or exceptions. Users checks
   logs; logs checks users; notifications checks both. Dependency checks call
   `/health`, not `/ready`, avoiding recursive dependency checks. The Compose
   startup TCP probes remain separate to avoid cyclic startup ordering.
   Liveness does not claim that authentication or business operations work;
   readiness is a bounded operational probe, not an exhaustive integration test.
3. **API versioning (notifications).** Original unversioned Sprint I routes stay
   compatible: `/talia-semaan/notifications/user/<id>` returns the original list.
   `/talia-semaan/v2/notifications/user/<id>` adds a response envelope with items,
   page, page_size, total, has_next and api_version=2, plus per-item `is_read`.
   Page defaults to 1; page_size defaults to 20 and is bounded at 100. Ordering
   uses creation_date and id descending for deterministic ties. The same role
   and recipient ownership checks protect both versions. No v1 retirement is
   scheduled for this sprint; clients can migrate explicitly. Offset pagination
   can shift during concurrent inserts and is not a snapshot guarantee.

Automated cases verify rotation grace/retirement, live account suspension,
invalid configuration, healthy/unhealthy/recovered readiness, ownership,
invalid pagination and unchanged v1 response shape. Final report evidence must
also include actual integrated executions and screenshots beside explanations.
