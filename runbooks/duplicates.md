# Duplicate records

## Symptoms
Duplicate order or payment IDs inflate totals. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
A batch was replayed or incremental windows overlap. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare business IDs in ordinal order, then check the previous watermark. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT run_id,COUNT(*) FROM rejected_records GROUP BY run_id;
```

```bash
sort orders.csv | uniq -cd | head
```

## Resolution
Keep the first occurrence and quarantine later ones. Ask the producer to correct reused IDs. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Enforce a unique business key and stable retry key. Assign a follow-up to the pipeline owner.
