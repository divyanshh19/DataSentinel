# External dependency failures

## Symptoms
Unavailable services delay jobs and alerts. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A broker outage, provider quota or bad endpoint is blocking requests. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Probe dependencies from their callers and compare pending events with live consumers. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT sent,COUNT(*) FROM event_outbox GROUP BY sent;
```

```bash
curl -fsS http://localhost:8000/health
```

## Resolution
Restore service access and let bounded retries drain queued events. Verify single delivery. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Monitor queues and preserve offline diagnostics. Assign a follow-up to the pipeline owner.
