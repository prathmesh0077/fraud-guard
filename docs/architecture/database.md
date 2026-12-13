# Database ownership

```mermaid
erDiagram
    GUEST_SESSIONS ||--o{ TRANSACTIONS : owns
    GUEST_SESSIONS ||--o{ BATCHES : submits
    GUEST_SESSIONS ||--o{ IDEMPOTENCY_KEYS : scopes
    BATCHES o|--o{ TRANSACTIONS : contains
    TRANSACTIONS ||--|| PREDICTIONS : receives
    MODEL_VERSIONS ||--o{ PREDICTIONS : produces
```

[Migration 001](../../backend/migrations/versions/001.py) creates the private fraudguard schema. The batch ownership pair and source row number constraints protect ordering and ownership. Keys store input digests and resource IDs. Guest deletion cascades. The catalog preserves model identity. Guest records expire after 24 hours even when idle cleanup has yet to run. A transaction-scoped advisory lock serializes capacity checks and inserts. This limits write throughput for predictable demo capacity.
