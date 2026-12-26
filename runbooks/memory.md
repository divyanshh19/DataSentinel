# High memory utilization

## Symptoms
High worker RSS precedes unexpected process exits. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Large records or excessive concurrency consume memory. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare RSS and container limits with current chunk size. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT offset_rows FROM pipeline_checkpoints ORDER BY updated_at DESC LIMIT 5;
```

```bash
free -m
```

## Resolution
Reduce parallelism and batch size then resume the last committed offset. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Measure peak memory for wide rows and cap uploads. Assign a follow-up to the pipeline owner.
