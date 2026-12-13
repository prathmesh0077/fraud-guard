# Reporting and operating safely

Use GitHub private vulnerability reporting if enabled, or contact the maintainer privately. Do not include credentials, session tokens, identifying records or real payments in an issue.

Only simulated records belong here. The demo uses tab-scoped bearer tokens, fixed session expiry, private PostgreSQL tables, scoped queries and bounded writes. Guest session loss cannot be reversed. Rate counters are process-local and reset on restart. Storage cleanup runs when the app starts and accepts sessions or writes. Offline storage may persist past logical expiry until traffic resumes.

The example database credentials are for a private local Podman network only. For hosted use, follow the [deployment runbook](docs/deployment.md), isolate the migration owner from the application login, verify TLS, and avoid wildcard origins. Never train from uploads or ship Kaggle credentials.
