# FraudGuard system architecture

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

The browser keeps optional balance context locally. The public report reads static evaluation JSON. No guest data flows into training. [Database](database.md) · [Lifecycle](prediction-flow.md) · [Hosting](deployment.md)
