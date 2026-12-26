# Interrupted batch processing

## Symptoms
An expired lease accompanies a partial batch. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A worker exited during a deployment or resource outage. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Check for a live owner and compare staged rows with committed offsets. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT run_id,offset_rows FROM pipeline_checkpoints ORDER BY updated_at DESC LIMIT 5;
```

```bash
ps -eo pid,etime,comm | grep celery
```

## Resolution
Allow the lease to expire and resume the original immutable input. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Commit checkpoints atomically with warehouse rows. Assign a follow-up to the pipeline owner.
