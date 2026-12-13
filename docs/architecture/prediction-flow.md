# Prediction lifecycle

```mermaid
sequenceDiagram
    actor Visitor
    participant UI as React
    participant API as FastAPI
    participant ML as Bundle
    participant DB as PostgreSQL
    Visitor->>UI: Enter synthetic amount and type
    UI->>API: Submit with bearer token and retry key
    API->>DB: Verify guest, expiry and previous submission
    alt Identical retry
        DB-->>API: Original resource
    else New submission
        API->>ML: Transform and predict
        ML-->>API: Probability, decision, margin and SHAP
        API->>DB: Commit records and key together
    end
    API-->>UI: Result or structured failure
    UI-->>Visitor: Explain estimate and limitations
```
