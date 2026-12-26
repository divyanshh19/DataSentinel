# Linux operations

Run `chmod +x scripts/*.sh docker/init.sh` on Linux or use make setup. All scripts source common.sh, use strict Bash mode, a private temporary file, timestamped diagnostics and nonzero failure exits. Supply SERVICE_KEY and ORG through a protected environment. Use a run UUID from the pipeline detail. The default gateway and data URLs target native localhost services. For Compose run probes from an authorized host with connectivity to the relevant private service. Host ports for the internal API are intentionally absent.

|Example|What it checks|
|---|---|
|scripts/health_check.sh|Both native health endpoints|
|CPU_LIMIT=80 scripts/monitor_cpu.sh|Process CPU average normalized by cores|
|MEMORY_LIMIT=85 scripts/monitor_memory.sh|Available memory using free|
|DISK_LIMIT=85 scripts/monitor_disk.sh|df utilization and dataset footprint|
|scripts/check_database.sh|Compose MySQL read|
|LINES=1000 scripts/analyze_logs.sh|Recent errors and retries by frequency|
|scripts/check_pipeline_status.sh "$RUN"|Status and processed count|
|scripts/backup_database.sh|Private compressed single-transaction dump of both schemas|
|RUN_KEY=daily-2026-12-26 scripts/run_pipeline.sh "$PIPELINE"|Idempotent request|
|scripts/generate_daily_report.sh "$RUN"|Save quality report with ACCESS_TOKEN|
|FRESHNESS_HOURS=24 scripts/check_data_freshness.sh "$RUN"|Age at validation time|

Host-only monitoring can run separately from Airflow. Example cron entry for a capacity check follows.

```cron
*/10 * * * * cd /opt/sentinel && scripts/monitor_disk.sh >> .local/capacity.log 2>&1
```

For practice, run the recovery suite with stdout redirected to .local/failures.log. Locate processing_error with grep, extract the job UUID and search for its next started and finished lines. Compare the checkpoint offset after the fourth malformed CSV record with the run history. Inspect a stalled native job with the following commands.

```bash
grep 'processing_error' .local/failures.log | tail -n 5
ps -eo pid,etime,pcpu,rss,comm --sort=-rss | head
ss -ltn | grep -E '3000|5173|8000'
find .local -name '*.log' -type f -mtime -1
docker compose logs --tail 100 worker
```
