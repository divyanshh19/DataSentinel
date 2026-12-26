# Unexpected record volume drops

## Symptoms
Minimum row count fails or transaction volume falls below baseline. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A partition is missing or the watermark skipped data. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare counts with prior runs and verify the source time window. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT total,created_at FROM data_quality_metrics ORDER BY created_at DESC LIMIT 8;
```

```bash
wc -l orders.csv
```

## Resolution
Recover missing partitions and reconcile the producer count before advancing the cursor. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Combine historical baselines with independent minimum counts. Assign a follow-up to the pipeline owner.
