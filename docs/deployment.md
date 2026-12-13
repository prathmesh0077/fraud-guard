# Deployment and recovery

The Supabase schema is provisioned. Restricted runtime login and the local API against the hosted database are verified. The Render API is live. The [static report](https://huggingface.co/spaces/prathmesh0077/fraudguard) is live. The [Vercel frontend](https://fraudguard-cyan.vercel.app) is live on Hobby. Use synthetic inputs only.

## Cost envelope

Reviewed 13 December 2026. Recheck the plans immediately before provisioning and leave paid upgrades and overages disabled.

| Target | Free limits | Action |
|---|---|---|
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | 100 GB fast transfer, 1M CDN requests, [personal use](https://vercel.com/legal/terms) | Serve static assets only |
| [Render Free](https://render.com/docs/free) | [512 MB](https://render.com/pricing), 750 workspace hours monthly, sleeps after 15 minutes idle | One Uvicorn worker, no keep-alive service |
| Render Hobby | [5 GB egress](https://render.com/docs/outbound-bandwidth), [500 build minutes](https://render.com/docs/build-pipeline) | Monitor usage, omit payment method to avoid automatic charges |
| [Supabase](https://supabase.com/pricing) | 500 MB DB, 5 GB egress, two active projects, pauses after a week idle | Keep raw data offline. Restore paused project before live demos |
| [Hugging Face](https://huggingface.co/spaces/launch) | Static Spaces free, ordinary new compute Spaces require paid eligibility | Publish only the static report |

## Release sequence

1. Run the checks in the README. Verify the model checksum and record the commit and model ID. Preserve the last release, image and matching static assets.
2. Create a free PostgreSQL project. Match major version 17. Use the [shared session pooler](https://supabase.com/docs/guides/platform/ipv4-address) on 5432 and obtain the server CA. Keep credentials out of Git and image builds. Use a SQLAlchemy URL starting with `postgresql+psycopg://` and TLS certificate verification with `sslmode=verify-full` and `sslrootcert` pointing to a mounted CA. Percent-encode credentials. Use a migration owner only for migrations. From a Podman terminal with DATABASE_URL supplied by a secret manager, run `podman run --rm -e DATABASE_URL -v "$CA_FILE:/ca.pem:ro,Z" localhost/fg-api alembic -c backend/alembic.ini upgrade head` with the URL referencing /ca.pem.
3. Create a login role named fg_runtime using a secure password in the provider console. Grant USAGE on schema fraudguard, SELECT on all tables in that schema, INSERT on guest_sessions, transactions, batches, predictions, model_versions and idempotency_keys, and DELETE on guest_sessions. Do not expose the schema via PostgREST. Verify the API cannot perform DDL. Keep these grants current when adding tables.
4. Reserve the Vercel frontend hostname. Create a free Render service using render.yaml. Set DATABASE_URL for fg_runtime, mount the CA as a secret file, and set ALLOWED_ORIGINS to exact HTTPS frontend origins separated by commas. Leave forwarded headers disabled until the proxy chain is verified. Session creation throttles can be shared behind a proxy. Check /api/v1/health/ready and confirm the model version.
5. Deploy frontend/ on Vercel with Vite, npm ci and npm run build. Set VITE_API_BASE_URL to the HTTPS Render origin followed by /api/v1. Never expose database credentials in Vite settings.
6. Set VITE_APP_URL to the live app URL for the report build. Run ./fg report and publish frontend/space/ including its README to a static Space. Verify the threshold slider with the API offline.
7. Verify allowed and disallowed origins, two isolated sessions, prediction parity, invalid CSV rollback, download and deletion. Record cold start separately from 25 warm requests. Check provider CPU, database size and egress, and lower MAX_GLOBAL_ROWS before 80% capacity. Update README links only after verifying them.

## Recovery

A 503 warrants checking database pause state, TLS configuration, Alembic revision and model checksums. Resume the database via its dashboard. Retry an ambiguous submit with the original idempotency key. A 429 requires waiting or clearing the current guest's history. Restart resets process-local rate counters. Roll back API and static deployments as a pair to the previous version. Keep additive schema changes in place. Back up the database before a separate recovery migration. Downgrading migration 001 removes the project schema, so never use that operation as application rollback.

## FraudGuard Singapore project · 13 December 2026

The [Supabase project](https://supabase.com/dashboard/project/psktumlfictptasqvewb) is on the free plan in ap-southeast-1, PostgreSQL 17.12. The owner applied the SQL from migration 001, revision metadata and [restricted grants](../infra/supabase/runtime.sql) in one dashboard transaction. Do not rerun these creation commands on this project. Catalog checks returned six tables, revision 001, SELECT and INSERT across those tables, DELETE on guest_sessions, no schema CREATE privilege for fg_runtime, and no schema usage for anon or authenticated. The initial role cannot log in.

After building the API image, run `./fg activate-db` from an interactive terminal in this checkout. Enter the owner password only at the hidden prompt. The container uses the project's verified public CA, checks the existing role, generates a separate SCRAM credential and stores the restricted DATABASE_URL in .credentials/.env.hosted (mode 0600, ignored by Git and both image builders). The owner password stays in memory only. Subsequent invocations test the saved role without changing its password. The check rolls back a synthetic guest insert. If the role or file changes unexpectedly, stop and verify both before any rotation.

Use only the restricted URL value in Render's DATABASE_URL secret. The API image already includes the [project CA](../backend/app/certs/supabase.crt) at /project/backend/app/certs/supabase.crt. This replaces the separate CA mount for the runtime. The [Supabase SSL guide](https://supabase.com/docs/guides/platform/ssl-enforcement) describes certificate verification. A TLS 1.3 handshake with hostname verification succeeded against the Singapore session pooler on port 5432. The role activation helper was tested against a throwaway local PostgreSQL 17 database.

### Verification after activation

The restricted account is active. Run `./fg api-image && ./fg hosted-smoke` to recheck the production image against the Singapore database. It runs on container loopback, creates a temporary guest, scores a single transaction and a two-row CSV, checks history and aggregates, deletes its guest and expects 401 on reuse. The test passed on 13 December 2026. It caught an earlier cleanup query that requested an unnecessary update lock. The API now deletes bounded batches in expiry order without granting UPDATE. Local development still uses the isolated PostgreSQL container.

### Render API verification

The [Singapore API](https://fraudguard-api-8060.onrender.com/api/v1/health/ready) was deployed on Render Free from GitHub main revision `5fa0e40`. Automatic deploys are disabled. The production origin allowlist contains only https://fraudguard-cyan.vercel.app. The runtime database connection lives in Render environment settings. Preserve it when changing individual variables.

A public HTTPS check scored the cash-out example at 79.49 in 223 ms and processed a 500-row transfer batch in 815 ms. These are individual warm measurements. The check verified a second guest could not read the first guest's transaction, rejected an invalid CSV, confirmed the export and aggregate counts and deleted both sessions.

### Frontend and report

The initial deployment used Vercel CLI to publish only the Vite output and vercel.json as a static site to project fraudguard. There is no automatic Git deployment configured. Build with VITE_API_BASE_URL=https://fraudguard-api-8060.onrender.com/api/v1 inside the Node container. The local development build defaults to a relative proxy. Verify the hostname in compiled assets before publishing. Keep the stable production alias when redeploying.

Run `VITE_APP_URL=https://fraudguard-cyan.vercel.app ./fg report` to build the independent Space. Publish index.html, README.md, metrics.json and assets from frontend/space to the public static Space prathmesh0077/fraudguard. The report requires no API or database credentials.

The public browser check verified overview samples, a direct /model route, the 79.49 simulator result and SHAP details, CSV upload and download, three history records and successful guest deletion. The Render preflight allowed the exact Vercel alias. The separate public Space passed threshold slider and reset checks.
