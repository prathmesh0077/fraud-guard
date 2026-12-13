# FraudGuard — Explainable Financial Fraud Detection System

Implementation roadmap · 13 December 2026 · 110–145 estimated hours · zero-cost portfolio target

FraudGuard uses simulated financial data for educational purposes. Predictions are experimental and must not be used to make real financial decisions.

## Product and scope

Provide a public-facing, anonymous demo of transaction classification, score interpretation, saved history and model evaluation. The MVP includes the local scorer, explanations, API, database, simulator, dashboard and tests. V1 adds bounded batch scoring, downloadable results, threshold experiments, presentation materials and hosted services. No bank or payment integration, personal data, payment blocking, paid APIs, stream infrastructure, deep learning or automatic retraining.

Guest data expires after 24 hours. The sample dashboard uses separately scored fictional transactions. Never treat guest results as labeled data. Show review status rather than confirmed fraud outside evaluation views. Clearly identify simulated units, calibration limits and lack of cross-device recovery.

## System and interfaces

- Keep one repository. React, TypeScript, Vite, Tailwind, Recharts, React Router, TanStack Query, React Hook Form and Zod serve the SPA. A second static build shows the frozen model report without calling the API.
- FastAPI, Pydantic, SQLAlchemy, Psycopg and Alembic provide a single-worker modular backend. PostgreSQL is the sole durable datastore. Supabase hosts PostgreSQL when provisioned. The API owns credentials and authorizes each guest record.
- Train with Pandas, NumPy, PyArrow, scikit-learn, CPU XGBoost and SHAP. Import the shared transformer for training, inference and validation. Ship native model files and JSON. Verify bundle integrity and schema before readiness. Never accept uploads of executable models.
- [System diagram](docs/architecture/system.md) · [Prediction sequence](docs/architecture/prediction-flow.md) · [ER diagram](docs/architecture/database.md) · [Deployment](docs/architecture/deployment.md) · [REST contract](docs/api.md)
- Maintain [numbered decision records](docs/adr/README.md). Add a superseding record when a choice changes. Document the alternative, tradeoff, evidence and status.

## Dataset and modeling contract

1. Download [PaySim v2](https://www.kaggle.com/datasets/ealaxi/paysim1). Keep the CSV local and read-only during training. Record version, attribution, license, hash and label count. Validate 200,000-row chunks and write indexed Parquet blocks. Profile missing values, finite amounts, duplicates, categories, step coverage, class rates, identifier overlap, quantiles and anomalous periods. Do not deduplicate by shared feature values.
2. Use only the nonnegative decimal-string amount (up to 999999999.99 and two decimal places) and one of PAYMENT, TRANSFER, CASH_OUT, CASH_IN, DEBIT. Apply log1p and fixed-order one-hot encoding. Standardize only the logistic amount using training statistics. Exclude identifiers, rule flags, simulation time and all four balances. Optional sender balance stays browser-local. Flag type-specific extrapolation beyond training extrema.
3. Freeze whole-step cutoffs nearest cumulative row shares of 60/70/80/90/100%. Require both labels in training, model validation, calibration, threshold validation and locked test. Keep natural prevalence outside fitting. Evaluate a sensitivity slice excluding fraud-only steps separately.
4. Compare prevalence, plain and balanced logistic regression, and 12 seeded histogram XGBoost trials. Try positive weights of one, square-root class ratio and full class ratio. Sample depths 3/5/7, learning rates .05/.1, subsampling .8/1 and minimum child weights 1/5. Stop after 30 stale validation rounds within 500 rounds. Use seed 42. Prioritize average precision with a 1% relative tolerance for simpler and faster models.
5. Compare sigmoid, identity and isotonic probability mappings using later validation log loss, Brier and ranking. Maximize F1 across distinct validation probabilities, then precision, then threshold. Compare unrounded probability with the frozen cutoff. Show 100 times probability to two decimals. A validation slider cannot change deployed scoring.
6. Report precision, recall, F1, average precision, prevalence, ROC-AUC, Brier, log loss, alerts per 10,000, raw and normalized confusion matrices, reliability, temporal and category slices, error examples and step-block bootstrap intervals. Evaluate native tree contributions against offline SHAP. Group type indicators and preserve the raw margin baseline. Display calibrated probability separately. Publish observed limitations even when performance is weak.
7. Keep model version, Git base, seed, dataset and split checksums, parameters, preprocessing, calibration, threshold, metrics, samples, explanation metadata, checksums and model card together. Retain previous releases. Training outputs are candidates until reviewed.

## Application contract

- Follow [DESIGN.md](DESIGN.md). Semantic light/dark role pairs, 4px spacing, 12px cards, 8px chips, 4px fields, pill controls, 48px interactive targets and visible focus. One primary action per view. Honor reduced motion and include chart data alternatives. Test 200% scaling and widths around 600, 840, 1200 and 1600px. Adapt bottom navigation to rail and drawer.
- Overview enables sample and guest selection, time filtering, four summary statistics, activity, type mix, review rates, risk histogram and recent transactions. Simulator displays actual examples, score, cutoff, contextual warning, contribution bars and explanation details.
- Transaction history supports UUID prefix, amount and score bounds, date range, source, type, status, batch, guest deletion and stable cursor pagination. Present accessible compact records. CSV accepts UTF-8 type,amount only. Limit 1 MiB and 500 rows. Validate all rows, score as one batch, commit atomically and export in source order.
- Model page distinguishes locked test metrics from validation exploration, includes comparison, calibration, SHAP and error cases. Preserve a working static report through backend outages.
- Sessions use hashed opaque tokens and fixed expiry. Apply a private schema, parameterized queries, origin allowlist, TLS in production, idempotent retries, bounded cleanup and 2,000 guest / 25,000 global transaction limits. Throttle sessions to 10/hour per peer, predictions to 30/minute, reads to 120/minute and batches to 3/10 minutes per guest. Serialize batches. Avoid logging bodies or secrets.

## Delivery gates

| Phase | Hours | Depends on | Acceptance and current state |
|---|---:|---|---|
| 0 Foundation | 5–7 | — | Native Podman, locked dependencies, versioned design, diagrams and CI configuration present |
| 1 Dataset | 8–11 | 0 | Complete PaySim parsed, provenance and frozen partitions recorded |
| 2 Baselines | 9–12 | 1 | Shared features tested and all candidates compared |
| 3 Evaluation | 12–16 | 2 | Cutoff frozen, SHAP checked, bundle verified and test metrics published locally |
| 4 API | 13–17 | 0,3 | PostgreSQL, scoring, ownership, expiry and retry behavior tested |
| 5 Simulator | 13–16 | 0,4 | Browser prediction, local-only balance, themes and explanation available |
| 6 Overview | 10–13 | 4,5 | Local MVP available with separate guest/sample history |
| 7 Public MVP | 6–8 | 6 | Supabase and public Render API verified. Frontend deployed. Cold start benchmarks pending |
| 8 CSV | 7–10 | 7 hosted | Local 500-row parity and atomicity checked. Hosted CSV and export verified. Hosted peak memory pending |
| 9 Model report | 8–11 | 3,7 | Static Space published and verified in Chromium, including threshold reset |
| 10 Hardening | 11–14 | 8,9 | Local test suite and accessibility checks. Remote CI, full manual accessibility and hosted rollback remain |
| 11 Portfolio | 8–10 | 10 | README, ADRs, screenshots and walkthrough. Public links added. Tagged release pending |

Local work on dependent phases can proceed against the same API image while public provisioning is unavailable. Do not mark hosted gates complete until exercised. Estimated elapsed effort at 15 hours/week is 8–10 weeks.

## Operations and verification

Use ./fg or corresponding Make targets. All Python, Node, database, build and test processes run in rootless Podman. Mount raw inputs read-only and keep the named PostgreSQL volume through shutdown. Bind development ports only to loopback. See [README](README.md) for paths and commands.

Test schema rejection, deterministic transformations, split boundaries, checksum failure, probability bounds, SHAP additivity, single/batch parity, tenant ownership, expiration, rollback, duplicate submission, exports, loading and error states, responsive views and static report independence. Target warm local p95 under 250 ms for prediction and 200 ms for history. Hosted targets are under one second for prediction, 15 seconds per 500 rows, warm memory under 350 MiB and peak under 430 MiB. Measure cold start separately. No performance claims without evidence.

[Free-tier limits and release runbook](docs/deployment.md). Vercel Hobby serves personal static assets. Render Free runs inference. Supabase Free stores guest results. Hugging Face Static Space provides a second report because ordinary new compute Spaces require paid eligibility. Monitor egress, memory, database usage and pauses. Avoid keep-alive workarounds.

## Remaining risks and extensions

Limited inputs miss many labeled cases. Simulation drift affects probability interpretation. A production system needs reliable timestamped history, delayed labels, cost-based thresholds, fairness review, authentication, audits, monitoring and independent validation. Revisit those in separate ADRs before extending beyond the educational demo.
