# Data type mismatch

## Symptoms
Invalid timestamp, negative price or incorrect total breaks validation. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Currency formatting or timezone conventions changed. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Recompute price times quantity and inspect precision and timestamp patterns. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT rule,failures FROM validation_results ORDER BY failures DESC LIMIT 10;
```

```bash
file orders.csv
```

## Resolution
Correct the source format and revalidate the affected rows. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Require decimal amounts and ISO timestamps. Assign a follow-up to the pipeline owner.
