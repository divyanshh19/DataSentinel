# Deployment and recovery

```mermaid
flowchart LR
 Host --> Nginx --> Gateway
 Gateway --> MySQL
 Gateway --> Mailpit
 Gateway --> FastAPI --> Redis --> Worker
 Worker --> MySQL
 Worker --> OptionalChroma
 Airflow --> FastAPI
 Airflow --> Postgres
 Grafana --> Prometheus
 Prometheus --> Gateway
 Prometheus --> FastAPI
 Prometheus --> Exporter
```

The Compose default network contains the core services. MySQL initializes two databases with independent credentials on its first start. See docker/init.sh and the named volumes. Gateway and FastAPI apply their own migrations. Worker startup depends on data health. Use `docker compose --profile full config --quiet` to check interpolation without printing secrets. Use `docker compose logs --tail 100 data gateway worker` for startup errors.

The orchestration profile uses a separate PostgreSQL metadata store. Supply SCHEDULE_ORG and SCHEDULE_PIPELINE for a preconfigured pipeline. The daily DAG performs dependency checks, submits one idempotent ETL, polls completion, checks reconciliation and freshness and stores an aggregate and daily summary in XCom. Trigger a backfill with an Airflow run ID for each date. The configured source must itself identify the intended partition. Unpause only after setting both IDs. Celery handles execution and FastAPI recovers dispatch. No Celery Beat or ETL cron duplicate is required.

The monitoring profile provisions Prometheus on localhost port 9090 and Grafana on 3001. Use admin and the generated GRAFANA_PASSWORD. Verify targets before reading dashboards. Node exporter runs inside a container, so interpret infrastructure metrics in that namespace. Worker metrics derive from durable run records. Stats queries scanning run JSON need rollups at production volumes.

## Backup and restore

Run scripts/backup_database.sh on the Compose host and save the corresponding uploads volume and configuration securely. Verify the archive with gzip -t. Restore only to a separate new stack until counts and permissions match. A restore overwrites matching tables, so explicitly select a disposable or approved destination. Stop its writers first.

```bash
gzip -dc "$APPROVED_BACKUP" | docker compose -p restore exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot'
```

Restore upload bytes under the same file identifiers, recreate service grants if necessary, rerun migrations and reconcile checkpoints and latest runs. Keep a copy of the original volume until the restored service passes the demo.

## Optional AWS design

No resources are created. Estimate costs before choosing a region and capacity. Place an HTTPS ingress in front of an EC2 host or private container deployment, keep databases and workers private, and restrict security groups to required application paths. Use RDS MySQL with separate identities and automated backups. Replace shared filesystem uploads with a versioned S3 adapter before adding hosts. Grant an instance role access to the specific bucket prefix and required secrets only. Forward redacted JSON logs and metrics to CloudWatch. Configure alarms for queued age, error rates and disk headroom. Disable open signup and demo seeding, use managed TLS and secrets, define retention and quotas, validate egress and review dependencies before production use.
