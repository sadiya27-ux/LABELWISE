# Engineering checklist

Scope: Cloudflare migration branch, audited against b0818787 on 25 December 2026. The original Render master, database schema, data, private service bindings and billing are unchanged.

| # | Control | Evidence and status |
|---:|---|---|
| 1 | Redis caching | Alternative: existing Hyperdrive connection pooling and private report-file KV; query cache not verified. No shared cache of private data or Redis dependency. |
| 2 | Debounce search | No per-keystroke server search found in relevant screens; local filtering is adequate. |
| 3 | Lazy images | Logo is small and eager; browser OCR loads its worker only on submit. No unnecessary broad lazy-loading. |
| 4 | WebP | Product scanner accepts WebP, JPEG and PNG; single-label analyzer accepts JPEG and PNG only. Client checks mirror the server. No re-encoding or image-service dependency. |
| 5 | Pagination | Personal history now pages 25 records, bounds page values and preserves ownership. Some admin lists remain unbounded. |
| 6 | N+1 | History details now eagerly loaded with one batched relationship query per page. Ingredient candidates are filtered/joined; other lists need profiling. |
| 7 | Brotli | Cloudflare negotiates Brotli/gzip; no duplicate application compressor. |
| 8 | Skeletons | Existing real OCR progress is more informative than a decorative skeleton for server-rendered forms. Progress moves near submit. |
| 9 | Optimistic UI | No speculative data writes; confirm server response before success. |
| 10 | Layout shifts | Logo dimensions, bounded form layout and progress area exist; field CLS not measured. |
| 11 | Responsive layout | Existing viewport and mobile CSS; preserve visual identity. |
| 12 | Empty states | Existing actionable empty history, product and admin states; history now distinguishes empty page. |
| 13 | Transitions | Reduced-motion preference now respected, with no heavy animations. |
| 14 | Argon2id | Existing salted scrypt private authentication Worker with timing-safe verification, native fallback. Avoid untested password-hash migration. |
| 15 | API keys | Worker runtime secret, Hyperdrive binding and server-side email credential access. No secrets committed. |
| 16 | RBAC | Flask-login role restrictions, owner-scoped history/PDF access; maintain existing checks. |
| 17 | SQL injection | SQLAlchemy bound queries and fixed migration identifiers; not an exhaustive penetration-test result. |
| 18 | Rate limiting | Atomic per-account verification resend cooldown using existing token expiry, no schema/counter cache. Login IP/global rate limiter still not provisioned; native binding needs separate runtime/plan verification. |
| 19 | Secure cookies | Worker Secure, HttpOnly, SameSite=Lax; global Flask-WTF CSRF. Expired form and oversize responses are now friendly. Dynamic pages no-store. |
| 20 | Horizontal scaling | Cloudflare globally manages runtime scaling; per-isolate WSGI lock preserved pending concurrency tests. Peak capacity unknown. |
| 21 | Queue/offload | Browser OCR and private PDF/auth workers already offload expensive work. No new queue without measured need. |
| 22 | Stateless servers | Neon PostgreSQL and private report KV are durable; ephemeral local file is not source of truth. |
| 23 | Load balancing | Managed global Worker routing; no paid multi-origin load balancer. |
| 24 | Circuit breaker | Existing bounded eight-second Brevo request and safe failure messaging. Distributed breaker not configured; no automatically retried writes. |
| 25 | Idempotency | Existing account uniqueness and now atomic resend reservation; file selections locked while browser OCR runs. Replaying a completed analysis POST can still create duplicates; durable submission IDs require separate staging tests. |
| 26 | Automated backups | Neon and report KV need a verified private encrypted backup/restore workflow. No backup/export or public data copy performed in this release. |
| 27 | Structured logging | Raw OCR data and unexpected analysis exception strings removed from sampled app logs/user errors. Access to provider logs remains restricted; legacy verification URLs contain path tokens, not exported or shared. |
| 28 | OpenTelemetry | Native observability logs exist; tracing not enabled until privacy and budget verified. |
| 29 | API timeouts | Brevo 8s existing. Private PDF and DB deadlines require further Worker runtime testing. |
| 30 | Integration tests | Existing Flask/SQLite and OCR regression fixtures; added blank forms, CSRF/oversize, history pagination, wrong token, resend cooldown and private exception tests. Real email delivery remains unverified. |
| 31 | Automated rollback | Keep previous Worker version and exact migration-branch commit; manual compatible code rollback only after checking live status. No database rollback or automatic production write. |
| 32 | p95 latency | Pre-release 24-hour native Worker wall-time baseline: 110 invocations, median 435ms, p95 4,375ms, p99 6,212ms. This is all logged main Worker invocations, not an API-only or browser latency metric. Compare the same routes/version/window; do not conflate with end-to-end browser latency or stress-test real students. |

## Release safety

Run the test suite against isolated fixtures; build dry-run and verify the active Cloudflare version. Check public landing, login, register, and malformed CSRF-protected forms. Verify no real account creation or outbound email during QA. Preserve the previous Worker version for rollback. Confirm the sender and end-to-end authorized inbox separately before claiming verification delivery works.

## Rollout result (25 December 2026)

The migration-branch patch passed 165 local tests. A follow-up strict HTTPS CSRF test confirmed ordinary form responses must use a same-origin Referrer-Policy, with no-referrer limited to the verification link endpoint; 26 focused tests passed. Production version 8 was replaced by the referrer-only version 9, but its live smoke showed HTTP 500/503 and timeout. Cloudflare telemetry identified **Python Worker exceeded CPU time limit** during cold Flask initialization, while registering the analyzer blueprint and compiling Werkzeug URL rules (one failed GET recorded 1,940 ms CPU and 2,008 ms wall time).

At 08:43:16 UTC, production was rolled back to version `066ad8d8-b75a-495d-af65-18f7985d7dcb` at 100% traffic. Subsequent public home, login and register requests returned 200; malformed CSRF-protected login and registration forms also returned 200 with the earlier validation messages. No account or email was created by the tests. The changes in this branch are **not currently served by production**.

Do not promote these changes again by repeating the same module patch. First rebuild a proper isolated Python Worker and measure snapshot/cold-start initialization, route compilation, warm request CPU and protected form behavior against a test database. Preserve authentication and the one-million-character nutrition scan request bound, and do not loosen provider CPU limits or buy a plan without agreement. Restore the known healthy version if any future live smoke fails.
