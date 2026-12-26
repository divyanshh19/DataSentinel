# Foreign key violations

## Symptoms
Unknown product_id or customer_id causes a missing parent. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Dimension loads arrived late or identifiers changed. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Check parent completion and compare orphan keys within one tenant. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT org,COUNT(*) FROM products GROUP BY org;
```

```bash
head -n 1 products.csv
```

## Resolution
Load verified dimensions before rerunning child validation and reconciling counts. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Declare parent dependencies in orchestration. Assign a follow-up to the pipeline owner.
