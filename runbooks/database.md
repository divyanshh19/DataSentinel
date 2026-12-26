# Database connection timeout

## Symptoms
OperationalError prevents worker checkout. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
The listener is down or the pool is saturated. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare checkout time with connection capacity and test from the worker network. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SHOW STATUS LIKE 'Threads_connected';
```

```bash
ss -ltn | grep 3306
```

## Resolution
Restore the configured endpoint and test a read before resuming the batch. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Cap worker concurrency and monitor pool waits. Assign a follow-up to the pipeline owner.
