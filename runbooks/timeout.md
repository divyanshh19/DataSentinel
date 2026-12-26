# Pipeline execution timeout

## Symptoms
Long running jobs exceed their scheduled window. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Lock contention or oversized batches slow the load. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare step timings and isolate extraction from insertion time. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT stage,created_at FROM pipeline_steps ORDER BY created_at DESC LIMIT 12;
```

```bash
ps -eo pid,etime,pcpu,comm --sort=-pcpu | head
```

## Resolution
Resolve the bottleneck and resume the checkpoint after checking ownership. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Alert on stage duration using historical percentiles. Assign a follow-up to the pipeline owner.
