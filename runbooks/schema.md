# Schema drift

## Symptoms
Added or removed columns change the delivery contract. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A producer release changed a query projection. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare the latest two schema snapshots and verify possible renames with the owner. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT entity,changes FROM schema_snapshots ORDER BY created_at DESC LIMIT 2;
```

```bash
head -n 1 orders.csv
```

## Resolution
Restore the contracted header or approve a versioned mapping. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Test nullable fields and types before promoting producer changes. Assign a follow-up to the pipeline owner.
