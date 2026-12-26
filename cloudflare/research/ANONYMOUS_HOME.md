# Anonymous home request path (research only)

This mock tests a narrow split: when a request is an exact GET or HEAD of / with no query, cookies, or Authorization header, serve an extracted guest-only home HTML asset; every other request passes unchanged to the Python backend. The guest HTML must be generated from the existing Flask templates under synthetic configuration at build time, with no tokens, personalized information, or session-dependent controls. This is not runtime configuration or a deployable Worker.

Cloudflare's static asset router matches paths, not sessions. Simply publishing an index.html in front of the existing Flask route would hide its logged-in welcome/navigation and flash messages. A small JavaScript routing Worker would need to run first on /, and forward non-guest requests to a private Python binding on the original public hostname. Existing public static assets can stay assets-first. Establish first that the Flask application receives the original public URL, and cookie/CSRF/redirect/Set-Cookie behavior is identical. Do not cache private paths. Do not expose the Python service directly. No cookie contents are inspected in this experiment; even an unrelated cookie is forwarded.

Run the isolated fixture: `node --test cloudflare/research/anonymous-home-router.test.mjs`. No network, secrets, processes outside Node, or actual deployment are involved. This avoids the Python cold path only for anonymous homepage visits, not login, registration, analysis, administration or PDF work.

## Next stages

1. Measure an isolated anonymous-router staging deployment with synthetic traffic; test cold and warm p50/p95/p99 CPU, HTTP errors, and exact guest HTML parity. The documented Free HTTP CPU budget is 10 ms. Leave margin below that threshold, not just successful responses.
2. Preserve the original Flask application and its PostgreSQL schema. A later JS/TS request-path pilot should use the existing Neon database via Hyperdrive, private AUTH service with the original scrypt work factors and hash format, and existing private PDF and report storage. Never weaken password hashing for CPU savings.
3. Convert independently testable routes incrementally. Verify CSRF, cookie separation, verified-email lifecycle, roles and report ownership before moving login or registration. Compare ingredient matching, allergen/risk logic, nutrition and PDF outcomes on representative synthetic labels. Keep browser OCR off the server CPU and test actual mobile device behavior.
4. Require functional parity, cold/warm CPU headroom and error-free staged traffic before any public switch. Verify actual email delivery and backup/restore separately. Do not delete Render as a fallback until verified. Do not add paid resources without approval.

## Current production observations

On December 26 the stable Python Worker remained at 100%. In a small aggregate of 36 invocation records marked ok, CPU median was 17 ms, p95 1390 ms and max 1680 ms. A later failed version had an exceeded-CPU invocation at 79 ms and an exception at 1940 ms. These are Cloudflare invocation outcomes, not a load test or guarantee of HTTP success. The earlier isolated startup experiment still used 62 ms cold and 17–24 ms on warm routes; it did not establish a safe Free-plan margin.

The current observability setup can persist invocation URL paths; verification tokens are sensitive. Keep no-referrer/no-store on verification pages. Review route-specific log redaction and the retention period before enabling real email delivery; query-string redaction does not conceal a token embedded in a path. Avoid logging tokens, passwords or session cookies from application code. Preserve useful CPU and 5xx monitoring.

References: [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Python startup lifecycle](https://developers.cloudflare.com/workers/languages/python/how-python-workers-work/), [Static asset routing](https://developers.cloudflare.com/workers/static-assets/routing/worker-script/).

## Historical reports

The current KV download route checks ownership before reading bytes, but it cannot read older Render disk files. A missing KV file returns 404; the authorized owner can still open their saved analysis. Existing history records preserve OCR input and selected result fields, not a complete historical report snapshot: original allergen mappings, regulatory information, references and some metadata are not frozen. An exact original report cannot be regenerated from history alone. If a new report from retained OCR is later offered, it must be labelled as a new analysis against the current database, with its own date, owner-only access and no rewrite of the original record. No historical report bytes or production data were inspected or moved here.

The official 1-second Worker startup limit is validation at deployment, not the nominal 10-ms per-HTTP-request Free CPU budget. The 62-ms result cited above was measured request CPU on a synthetic cold request, not deployment-validation startup time.
