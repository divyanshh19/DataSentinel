# Storage design

Use separate MySQL schemas sentinel_app (Prisma) and sentinel_data (SQLAlchemy with Alembic). Use UTC, organization-scoped lookups and UUIDs for public references. Use a unique organization and business key for each warehouse entity. Scope a source row to its immutable batch. One rejected record may have many failures. Stage before loading to preserve raw input.

Application relationships run from organizations to users, user_roles and roles, incidents and history, notifications and preferences, audit logs, processed events and generated reports. Engineering relationships run from data_sources through datasets, pipelines, runs, steps, checkpoints, staged rows, validation results, rejected records, quality metrics, schema snapshots, anomalies, lineage and investigations. Customers and products precede orders, items and payments. Maintain a separate event_outbox for replay.

## Database evidence

[The generated dictionary](DATA_DICTIONARY.md) contains ER diagrams for both migrated schemas, types, nullable fields, secondary indexes and real MySQL EXPLAIN results. It is rebuilt by scripts/evidence.py from the local information schema. Relationship lines identify foreign-key ownership. Consult nullability and unique indexes for optional and one-to-one cardinalities.

Prisma applies node-backend/prisma/migrations/001_initial/migration.sql. Alembic revision 001 delegates baseline creation to SQLAlchemy metadata. Freeze this baseline before introducing a second revision. Development identities and roles come from npm run seed. Warehouse reference data enters through scripts/demo.py.

A run's primary key is also the batch identifier. Raw source identity and ordinal are distinct. The unique run and ordinal pair preserves repeated source IDs for investigation. The unique_keys index protects first occurrence within a run. An organization and business key constraint protects destination identity across runs. The application keeps external run IDs without a cross-schema FK. The user role mapping currently allows one active role per account.

### Operational SQL

Run the first block in sentinel_data using an authorized organization ID. Query plan costs vary as cardinality changes.

```sql
SET @org = 'replace-with-tenant-uuid';
SELECT r.id, r.name, r.status, q.total, q.failed, q.score
FROM pipeline_runs r LEFT JOIN data_quality_metrics q ON r.id=q.run_id
WHERE r.org=@org ORDER BY r.created_at DESC LIMIT 20;
SELECT rule,SUM(failures) AS affected FROM validation_results
WHERE org=@org GROUP BY rule ORDER BY affected DESC;
SELECT run_id, COUNT(*) AS waiting FROM event_outbox
WHERE org=@org AND sent=0 GROUP BY run_id;
SELECT run_id,offset_rows FROM pipeline_checkpoints
WHERE org=@org ORDER BY updated_at DESC LIMIT 10;
```

Use a separate authorized connection to sentinel_app.

```sql
SET @org = 'replace-with-tenant-uuid';
SELECT status, severity, COUNT(*) AS incidents FROM incidents
WHERE org=@org GROUP BY status,severity;
SELECT AVG(TIMESTAMPDIFF(SECOND,createdAt,resolvedAt)) AS mttr_seconds
FROM incidents WHERE org=@org AND resolvedAt IS NOT NULL;
```

Use composite indexes when a frequent filter and order require them. Measure EXPLAIN plans against realistic data before adding more indexes. Each secondary index increases insertion and storage cost. The outbox and stage tables in particular require an approved retention policy before extended operation.
