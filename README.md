# FraudGuard

Explainable risk scoring for simulated mobile-money transactions. Explore a prediction, inspect signed SHAP contributions, score a CSV, and compare review thresholds against held-out data.

**FraudGuard uses simulated financial data for educational purposes. Predictions are experimental and must not be used to make real financial decisions.**

[Live application](https://fraudguard-cyan.vercel.app) · [Interactive model report](https://huggingface.co/spaces/prathmesh0077/fraudguard) · [Live API docs](https://fraudguard-api-8060.onrender.com/docs) · [Local app](http://127.0.0.1:5173) · [Local API](http://127.0.0.1:8000/docs) · [Walkthrough](docs/screenshots/walkthrough.webm) · [Model card](artifacts/releases/v1/model_card.md) · [Implementation plan](PLAN.md)

![FraudGuard dashboard showing fictional transactions](docs/screenshots/overview.png)

[Mobile](docs/screenshots/mobile.png) · [Dark theme](docs/screenshots/dark.png) · [Simulator and explanations](docs/screenshots/simulator.png) · [History](docs/screenshots/transactions.png) · [Batch](docs/screenshots/batch.png) · [Model report](docs/screenshots/model.png)

## Try the application

Use Linux with rootless Podman, Bash and Git. The tested host runs Fedora and Podman 6.2.1. Python, Node, PostgreSQL, Playwright and training dependencies run in containers. Make is optional. The first setup downloads the images, browser and locked packages. The approved model is already included.

```bash
./fg doctor
./fg setup
./fg up
./fg status
```

Open [the overview](http://localhost:5173). Sample data contains 1,155 fictional examples chosen to include large amounts. Switch to My session to see only your submissions. In Simulator try Small payment, then Review example. The latter cash-out of 8,610,460.31 simulated units scores 79.49. The amount contributes about +6.034 and type adds +2.781 to a baseline raw margin of about −7.46. The balance check stays in the browser.

Upload the [example CSV](frontend/public/template.csv) and export the results. A batch accepts up to 500 rows and 1 MiB. A tab-scoped guest token grants access for up to 24 hours. Clear history to delete the session. The sample dashboard and model report work without a database connection.

Use ./fg logs for diagnostics. ./fg down stops containers and preserves the fg-pg volume. After backend edits run ./fg api-image then ./fg up. Vite reloads source changes. The local database is internal. The host ports are 5173 and 8000 on loopback. The optional notebook runs on 8888. See [.env.example](.env.example) for development defaults and [security](SECURITY.md) for production boundaries.

## What the model learned

PaySim v2 includes 8,213 positive labels among 6,362,620 events. Only type and log amount enter the classifier. Balance columns are affected by simulated cancellations. Identifiers, rule flags and timestamps are excluded. The chronological split ends at steps 281, 323, 354, 398 and 743. [Data card](data/README.md)

| Candidate | Model-validation average precision |
|---|---:|
| Prevalence | 0.000700 |
| Logistic regression | 0.004012 |
| Balanced logistic regression | 0.003715 |
| Selected XGBoost trial 4 | 0.181477 |

[All 15 candidate results](artifacts/releases/v1/experiments.json). Candidates within 1% relative AP were compared by simplicity and latency. Identity mapping had the best validation log loss at 0.004500 versus 0.004533 for sigmoid and 0.005192 for isotonic. The validation F1 optimum was a probability of 0.1207986285651114. The API compares unrounded probabilities and shows scores out of 100.

| Locked test, 636,723 transactions | Result |
|---|---:|
| Precision | 97.71% |
| Recall | 18.17% |
| F1 | 0.30645 |
| Average precision | 0.26174 |
| No-skill prevalence | 0.00591 |
| ROC-AUC | 0.92133 |
| Brier score | 0.00500 |

| Actual label | Below threshold | Flagged for review |
|---|---:|---:|
| Legitimate | 632,943 | 16 |
| Fraud | 3,080 | 684 |

**Most labeled fraud was missed.** Two inputs cannot distinguish similar legitimate and fraudulent transactions. Time drift also affects estimates. Excluding test steps containing only fraud produces F1 of 0.30156. [Metrics, step bootstrap intervals and error examples](artifacts/releases/v1/metrics.json) · [SHAP analysis](reports/figures/explanation.png)

## Architecture

```mermaid
flowchart TB
    Visitor --> UI[React dashboard on Vercel]
    Visitor --> Space[Hugging Face static report]
    UI -->|Guest bearer token over HTTPS| API[FastAPI on Render]
    subgraph APIContainer[Single inference worker]
    API --> Validate[Validate session and payload]
    Validate -->|Single or bounded CSV| Pipeline[log amount and five indicators]
    Pipeline --> Booster[XGBoost]
    Booster --> Calibration[Probability mapping]
    Calibration --> Decision[Full precision F1 cutoff]
    Booster --> Explain[Raw margin TreeSHAP]
    Decision --> Save[Atomic persistence]
    Explain --> Save
    API --> Analytics[Guest history and analytics]
    end
    Save --> DB[(PostgreSQL on Supabase)]
    Analytics --> DB
    subgraph Training[Local Podman jobs]
    PaySim --> Parquet[Chronological partitions]
    Parquet --> Fit[Candidate selection]
    Fit --> Freeze[Calibration and threshold]
    Freeze --> Test[Locked evaluation]
    Test --> Bundle[Versioned model bundle]
    end
    Bundle -.-> Booster
    Bundle -.-> UI
    Bundle -.-> Space
```

| Location | Responsibility |
|---|---|
| frontend | React, TypeScript, Tailwind, React Router, TanStack Query, React Hook Form, Zod, Recharts |
| backend | FastAPI, SQLAlchemy, Psycopg, Alembic and PostgreSQL |
| packages/fraudguard_features | Shared transform, artifact verification and native SHAP scoring |
| ml | Pandas, NumPy, Parquet, scikit-learn, XGBoost and offline SHAP |
| artifacts, reports, data | Approved models, analysis and provenance |
| fg, Makefile | Podman orchestration and checks |
| docs | [Diagrams](docs/architecture/system.md), [ADRs](docs/adr/README.md), [API](docs/api.md), [interview guide](docs/interview-guide.md) |

## Reproduce the experiment

These optional commands use CPU training with a 6 GiB container limit. Allow extra disk space and stop unused containers before training. Run download once. Verify the version and hash before preprocessing.

```bash
./fg download
./fg data-check
./fg preprocess
./fg train
./fg evaluate
./fg explain
./fg notebook
```

Evaluation includes the offline SHAP parity check. Use the Jupyter token from its container log. The candidate stays in ignored storage. ./fg export-model refuses to overwrite v1. [Release policy](artifacts/README.md)

## Validation

```bash
./fg lint
./fg test
./fg build
./fg test-e2e
./fg access
./fg smoke
```

Run these with the local stack active. The browser suite refreshes portfolio screenshots. ./fg demo records the walkthrough. Local checks passed for 5 API integration cases, 4 model tests and 3 frontend tests. Chromium completed the prediction, batch, download, history, analytics and theme flow. Axe checked six routes and responsive overflow checks covered 390, 820 and 1440 px. The standalone report passed a browser test with no API requests.

The latest local Podman run measured 7.34 ms single prediction p95 and 7.40 ms history p95 over 25 requests each. One 500-row batch took 108.88 ms. The API container reported a peak of 90,193,920 bytes during that run. These measurements exclude public network latency and cold starts.

## Publishing and next steps

The [deployment runbook](docs/deployment.md) covers Supabase, Render, Vercel, Hugging Face Static Spaces, free limits and rollback. ./fg build creates frontend/dist and frontend/space. The Render Free API runs in Singapore against Supabase. A hosted smoke test verified session isolation, CSV rollback, a 500-row export and cleanup. The initial GitHub Actions run passed through the smoke test but failed at teardown. A compatibility fix passed locally. A green CI run and a release tag remain pending. Validate with timestamped account histories and delayed feedback before considering higher-stakes research.

PaySim v2 by Edgar Lopez-Rojas, [Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Attribution and licensing](LICENSE)
