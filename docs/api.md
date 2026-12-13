# HTTP API

The [local interactive reference](http://127.0.0.1:8000/docs) exposes OpenAPI. Paths below follow /api/v1. Monetary inputs are decimal strings in simulated units. Do not submit real financial data.

| Method and path | Access | Result |
|---|---|---|
| GET /health/live, /health/ready | Public | Process status, then database and model check |
| POST /sessions | Public | A bearer token shown once and UTC expiry |
| DELETE /sessions/current | Guest | Cascades guest data deletion |
| POST /predictions | Guest | Score, warning list, model version and explanation |
| GET /predictions/{id} | Guest | Saved result by prediction UUID |
| GET /transactions/{id} | Guest | Saved result by transaction UUID |
| GET /transactions | Guest | items and next cursor |
| POST /batches | Guest | CSV summary with id, total_rows, flagged_rows |
| GET /batches | Guest | Newest batches first |
| GET /batches/{id}?page=1 | Guest | Summary and 25 source-ordered results |
| GET /batches/{id}/export | Guest | CSV results in input order |
| GET /analytics/{kind}?hours=24 | Guest | summary, timeseries, types or risk-distribution |
| GET /model/{kind} | Public | info, metrics, explanations or thresholds |
| GET /demo/scenarios | Public | Fictional samples with scores |

Send Authorization bearer credentials on guest calls. A retry of a score or upload must reuse its Idempotency-Key and unchanged input. Conflicting input returns 409. The raw session token is never persisted in the database.

```http
POST /api/v1/predictions HTTP/1.1
Authorization: Bearer <guest token>
Content-Type: application/json
Idempotency-Key: simulation-001

{"type":"TRANSFER","amount":"12500.00"}
```

For CSV set Content-Type to text/csv and send raw UTF-8 bytes with no multipart wrapper. [Example file](../frontend/public/template.csv). Upload validation applies to the whole file. Data rows start at 1 in exports. Validation line numbers include the header.

Filter with q (UUID prefix), type, source, flagged, min_amount, max_amount, min_risk, max_risk, start, end and batch_id. Use ISO timestamps with UTC offset. Pass next as cursor and retain the filters. The default limit is 25 and maximum is 100. Guest queries return 404 for inaccessible records. Expired sessions return 401. Other error codes include 413 for excessive sizes, 415 for incorrect file format, 422 for invalid fields, 429 for throttling or capacity, and 503 for unavailable storage or model. Include the request ID when reporting failures.
