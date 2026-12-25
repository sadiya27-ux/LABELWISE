# Cloudflare migration (free-plan candidate)

This branch keeps the Flask app, templates, existing PostgreSQL data model, ingredient matching, allergen/risk logic and nutrition review. Docker deployment still uses native OCR and the original PDF service. The Cloudflare build uses a browser-local Tesseract.js scanner, the same server-side text analysis, and a private PDF Worker using the original ReportLab implementation. A private authentication Worker uses the identical original scrypt work factors when Python lacks that function. A private KV binding stores new PDF files; ownership verification is still enforced by the Flask/database route.

## Build and test

1. Install Python project test dependencies and run `python -m pytest -q tests`.
2. Run `npm ci` and `npm run build:ocr` to build the local static scanner assets.
3. Run `python scripts/prepare-cloudflare.py`. The result is isolated under `.cloudflare-build`. Each generated Worker uses the official Python Worker tooling.
4. In each Worker build directory, run `uv run pywrangler sync`. Then run `python scripts/prune-cloudflare-vendor.py` from the repository root to remove only unused test and database-dialect modules and the unused deferred DNS resolver from the main build.
5. Dry-run both generated Worker bundles before uploading. Cloudflare Free limits upload size and per-invocation CPU; a successful bundle is not sufficient to certify production compatibility.
6. Verify registration, login, admin access, product upload, allergen and nutrition output, PDF download, existing record counts, and mobile OCR against representative labels. Benchmark real CPU limits before switching traffic.

## Deployment prerequisites

- A separate, confirmed Cloudflare Free account.
- Existing PostgreSQL connection configured as a Hyperdrive binding, without exposing database credentials in Git. Set `LABELWISE_HYPERDRIVE_ID` and `LABELWISE_REPORTS_KV_ID` before staging. Do not deploy with the placeholders.
- Set a strong Worker secret `SECRET_KEY` and existing mail configuration if used. Do not place either in source code. On the new domain users may need to sign in again.
- Confirm the current database schema is up to date. The Worker intentionally does not create or alter tables on startup.
- Deploy the private PDF and authentication Workers first, then the main Worker. No public route or preview is configured for the PDF service. The main Worker access checks remain in place.
- Existing Render-hosted generated PDF files may be on its ephemeral disk. Preserve any surviving files before switching; KV stores new reports only. Existing PostgreSQL accounts and analysis records stay in the original database.
- Do not suspend or delete Render until the live Cloudflare application meets the functional and load checks. No production credentials or database data have been copied to this branch.

## Current verification

The original 130 tests and seven compatibility tests pass locally (137 total). Both optimized Worker bundles have passed a dry-run within the Free plan's compressed bundle size limit. The Workers have been deployed privately. A synthetic PDF and CSS smoke test passed on Cloudflare. The main Worker intentionally remains private until its existing PostgreSQL connection is configured and login, data access, real-image OCR and email behavior are verified. Render remains active.

## Verification email

Cloudflare uses Brevo's HTTPS transactional API rather than SMTP. Keep the original email verification requirement and existing one-hour tokens. Configure a verified sender email as a `MAIL_DEFAULT_SENDER` Worker binding and the API key as a `BREVO_API_KEY` Worker secret. Set `PUBLIC_BASE_URL` to the production HTTPS origin. Never commit credentials. Docker continues to use Flask-Mail normally. If the sender or key is absent, registration preserves the unverified account and login will not bypass verification. A test with a real authorized inbox is required before declaring email delivery fixed.
