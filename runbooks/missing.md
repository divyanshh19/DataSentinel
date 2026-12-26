# Missing customer information

## Symptoms
Missing customer_id or invalid email leaves a purchase unmatched. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
An export was incomplete or a field was renamed. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare blank counts to the header contract and inspect the earliest rejected ordinal. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT rule,SUM(failures) FROM validation_results WHERE rule LIKE 'missing%' GROUP BY rule;
```

```bash
head -n 1 customers.csv
```

## Resolution
Obtain corrected customer keys from the owner before replaying child records. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Enforce required customer keys at export. Assign a follow-up to the pipeline owner.
