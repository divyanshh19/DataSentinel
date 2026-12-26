# Ingestion and warehouse loading

```mermaid
flowchart LR
  CSV --> Reader
  MySQL --> Reader
  Reader --> Chunk
  Chunk --> Normalize
  Normalize --> Validate
  Validate --> Stage
  Stage -->|valid and ETL| Warehouse
  Stage -->|invalid| Quarantine
  Warehouse --> Checkpoint
  Quarantine --> Checkpoint
  Checkpoint -->|more| Chunk
  Checkpoint -->|end| Reconcile
  Reconcile --> Metrics --> Outbox
```

Upload a UTF-8 CSV with a unique simple header, up to 100 fields and the configured byte limit. Choose records for arbitrary tables. Set source_row_id for durable upstream identity. Without it file ordinals identify occurrences in that delivery. The generated business contracts are below.

|Destination|Required fields|
|---|---|
|customers|customer_id, email|
|products|product_id, price|
|orders|order_id, customer_id, product_id, quantity, price, total, ordered_at|
|order_items|item_id, order_id, product_id, quantity|
|payments|payment_id, order_id, amount|

Ingest the first two dimensions before orders and orders before items or payments. Order rows represent a single priced line. The normalized line table and payment table link to stored orders. Source rows stay in staging with original values. Missing references go to quarantine. There is no silent imputation.

app/pipelines/load.py normalizes whitespace and looks up parent keys in batches. Each checkpoint transaction includes stage, failures, new business keys and counts. The first occurrence in source order reserves each unique value even if it fails another check. A completed rerun inserts only previously unseen business IDs. Reconciliation counts matched keys. Existing business records remain immutable. Changes to already accepted amounts need a versioned correction process.

app/pipelines/runner.py rereads a stable source up to a checkpoint on resume. A failed chunk rolls back. Keep inputs immutable during retries. A cursor is committed only after success, so the next incremental MySQL extraction reads strictly greater values. A cursor must be unique, increasing and non-null. Generic records also need a stable source_row_id across incremental batches. Empty incremental windows are distinguished from an empty initial batch.

The worker retries transient operational exceptions with exponential waits, then emits failure evidence. A failed ETL can be resumed through the retry API. If the original input is defective, upload a corrected immutable file. Dispatch recovery scans queued jobs every 20 seconds and reclaims stale leases after ten minutes. A transaction verifies lease ownership before committing rows. A pipeline has at most one active submission. Cross-pipeline identity collisions are protected by database unique constraints.
