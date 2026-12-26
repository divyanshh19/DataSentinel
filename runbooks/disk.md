# Disk space exhaustion

## Symptoms
File writes fail as storage fills. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Staging retention or growing logs exhaust bytes or inodes. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Inspect volume capacity and largest tables before requesting additional space. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT table_name,data_length FROM information_schema.tables WHERE table_schema=DATABASE() ORDER BY data_length DESC LIMIT 5;
```

```bash
df -hi
```

## Resolution
Request capacity or an approved archive and verify a test write. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Monitor filesystem growth and set a retention schedule. Assign a follow-up to the pipeline owner.
