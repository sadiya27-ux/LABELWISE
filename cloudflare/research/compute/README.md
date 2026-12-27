# Cloudflare-only compute isolation

Cloudflare Workers Free HTTP requests normally have a 10 ms CPU budget. The existing
Flask/Pyodide application, PDF generation and secure scrypt verification can exceed it.
SQLite Durable Objects are available on Workers Free and their documented default
CPU limit is 30 seconds per invocation. Free plans still have daily request and
duration limits; this is not unlimited hosting.

## Staged architecture
- Keep the public hostname and current PostgreSQL database, session secret, report KV,
  verification requirements and scrypt work factors.
- Move CPU-heavy requests into private, sharded compute objects. Static assets
  bypass the application entirely. Do not replicate any user data into SQLite.
- Retain bounded request sizes, no automatic mutation retries, no public password
  or report service routes, and no shared cache for personalized content.
- Enforce an edge per-client authentication rate limit and verify overload behavior.
- Deploy in isolation and measure real Cloudflare CPU, response times, and correct
  credential handling before promoting. No paid subscription activation.

## Proof
A private SQLite Durable Object performed three synthetic scrypt operations
(same N=32768, r=8, p=1, 64-byte output). Five staged calls returned HTTP 200 and a
correct comparison result. Initial logs recorded 0 ms edge CPU and 217–231 ms
object CPU, with no errors; actual login, email and report routes were not tested.
The production deployment was restored at 100%; this is NOT a production fix.

Official limits: https://developers.cloudflare.com/durable-objects/platform/limits/
Free allowances: https://developers.cloudflare.com/durable-objects/platform/pricing/

The private authentication adapter passed two full synthetic create/verify/wrong
password cycles on Cloudflare, preserving the Werkzeug scrypt format. The Python
app fixture passed three POST/SQLite/Flask request checks after correcting a
fixture-only Flask request variable shadowing bug. The Python front forwarding
invocation was 5–24 ms, so it is not reliably below the Free HTTP CPU budget.
A direct JavaScript-to-Python Durable Object gateway passed four synthetic checks.
Production users, credentials, Neon contents and reports were not changed.

Direct gateway logs: four successful requests, 0–1 ms CPU; wall time 90–860 ms
in Cloudflare telemetry. This avoids the extra Python HTTP forwarding budget.
Cross-Worker secret inheritance was tested with a dummy binding and rejected by
Cloudflare. Configure private backend secrets through an approved secure transfer
or a controlled rename with rollback, preserving the existing session signing
secret and mail key. Do not put secrets in request headers, logs, code, or git.

## Private RPC release candidate
The gateway keeps the existing encrypted session and Brevo bindings. Its private,
same-account Durable Object receives exactly those config values over RPC (never
HTTP headers or URLs); all existing database/report bindings are attached only to
the private application Worker. The private Worker refuses ordinary fetch access.
RPC tracing is disabled. Neither credentials nor request contents are recorded.

The cross-instance synthetic session test preserved secure cookies and passed a
valid CSRF POST (302) while rejecting an invalid token (400). Four isolated real
Flask login fixture cases passed: verified student cannot open admin (403),
verified admin opens admin (200), unverified and wrong-password accounts cannot
open either protected page. The fixture used SQLite with synthetic users only and
the private secure scrypt service. The real staged app subsequently returned 200
for homepage, sign-in, registration and password recovery; protected routes
returned 302 without credentials; both CSS and browser OCR assets returned 200.
An invalid synthetic login reached the existing PostgreSQL lookup and returned
the expected error. Gateway telemetry was 0–1 ms CPU for these requests.
