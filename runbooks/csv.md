# Invalid CSV structure

## Symptoms
Malformed CSV width or decode failure stops extraction. Record the organization, run ID and affected time window. Check whether a later run has already recovered.

## Possible causes
Broken quoting, another delimiter or truncation corrupted the export. Treat this as a hypothesis until diagnostics confirm it.

## Diagnostics
Compare file size to the delivery receipt and verify the header. Use read-only access in the affected environment. Scope output to the affected organization and redact personal fields before sharing.

```sql
SELECT name,error FROM pipeline_runs WHERE status='FAILED' ORDER BY created_at DESC LIMIT 5;
```

```bash
wc -lc orders.csv
```

## Resolution
Re-export a rectangular comma-delimited UTF-8 file with unique headers. Compare the next completed run with the original incident and record the evidence before closure.

## Prevention
Check quote escaping and encoding before delivery. Assign a follow-up to the pipeline owner.
