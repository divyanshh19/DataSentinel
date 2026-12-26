# Slow database queries

## Symptoms
Read latency grows while workers are idle. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Missing indexes, outdated estimates or locks delay reads. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Review EXPLAIN and compare estimated scan size with table cardinality. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
EXPLAIN SELECT id FROM pipeline_runs WHERE status='QUEUED' ORDER BY updated_at LIMIT 100;
```

```bash
ps -C mysqld -o pid,pcpu,rss
```

## Resolution
Test a selective composite index in staging against the same query. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Review query plans after large imports. Assign a follow-up to the pipeline owner.
