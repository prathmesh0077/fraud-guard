# Deployment topology

```mermaid
flowchart LR
    Browser --> Vercel[Static React app]
    Browser --> HF[Static Space]
    Vercel -->|HTTPS| Render[FastAPI container]
    Render -->|TLS| Supabase[(PostgreSQL)]
    Podman -->|Static assets| HF
    Podman -->|Approved bundle| Render
    Podman -->|Scoped migrations| Supabase
```

Local equivalents use the fraudguard-net network, Vite proxy, one Uvicorn process and a private PostgreSQL 17 service. The public topology remains a deployment target. See the [runbook](../deployment.md).
