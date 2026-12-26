# Late data arrival

## Symptoms
Stale timestamps breach freshness thresholds. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A delayed upstream job or timezone skew shifts arrival. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare latest event time and ingestion time in UTC. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT MAX(ordered_at),UTC_TIMESTAMP() FROM orders;
```

```bash
date -u
```

## Resolution
Request the late partition and rerun downstream checks after arrival. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Track event time separately and document a grace period. Assign a follow-up to the pipeline owner.
