# Python Worker startup experiment — December 25, 2026

**Research only. Not deployed to production.** Do not deploy these archived text files. Production remains on the prior stable validation release at 100%.

The prior engineering candidate failed on a cold request (1940 ms CPU, 2008 ms wall, route registration). Cloudflare's Python snapshot lifecycle captures top-level imports and initialization. The Free HTTP CPU budget is nominally 10 ms. See [Python snapshot lifecycle](https://developers.cloudflare.com/workers/languages/python/how-python-workers-work/) and [Workers limits](https://developers.cloudflare.com/workers/platform/limits/).

- Archived `prototype.patch.txt`: split prepare_app (Flask route registration, no runtime config or DB extension) from configure_app (runtime secrets and extension wiring); keep existing WSGI lock and fail closed after initialization error.
- Archived `synthetic-worker.py.txt`: second remote read-only probe, pre-import pg8000 and PostgreSQL dialect and precompile four Jinja templates at snapshot time. No actual credentials, no production bindings, no DB queries, no POSTs, no signup/email or user data. The dummy PostgreSQL URI uses loopback port 1.

Native CPython tests: 167 passed, including new route-preservation/required-field regression. Native median baseline first setup 2641.79 ms; prepared runtime setup 18.86 ms, not comparable to Cloudflare WASM. Local pywrangler dev failed host interface restriction, no local Wasm runtime test was completed.

Remote synthetic guest requests: four GETs per version, one isolate each, no load test. Cloudflare telemetry:
| Probe | Cold login CPU | Warm register | Warm home | Warm login | Outcomes |
|---|---:|---:|---:|---:|---|
| Snapshot prepare | 1435 ms | 54 ms | 20 ms | 14 ms | 4/4 HTTP 200 |
| Prepare + pre-import + template compile | 62 ms | 23 ms | 24 ms | 17 ms | 4/4 HTTP 200 |

Second experiment improved cold start but every sample still exceeded 10 ms. Authenticated database operations, OCR submission, production secret configuration, email and concurrent/cross-region cold starts were not tested. There is no reliable safety margin. Synthetic Worker disabled and deleted; production was verified at 100% unchanged.

Recommendation: Keep current stable release. A lightweight JavaScript/TypeScript request path with existing private DB/auth and browser OCR is the stronger long-term free-budget route, but needs staged parity/security checks before cutover. Do not weaken password hashing or verification; do not add paid resources without user approval.
