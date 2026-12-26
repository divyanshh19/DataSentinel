"""Airflow owns the schedule. Celery owns job execution."""

import os
import logging
from datetime import datetime, timedelta, timezone
import requests
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context
from airflow.sensors.base import PokeReturnValue


def failed(context):
    logging.error(
        "scheduled_task_failed task=%s run=%s",
        context["task_instance"].task_id,
        context["run_id"],
    )


def call(path, method="GET", **kwargs):
    ctx = get_current_context()
    headers = {
        "x-org": os.environ["SCHEDULE_ORG"],
        "x-service-key": os.environ["SERVICE_KEY"],
        "idempotency-key": ctx["run_id"] + ctx["task_instance"].task_id,
    }
    r = requests.request(
        method, "http://data:8000/" + path, headers=headers, timeout=20, **kwargs
    )
    r.raise_for_status()
    return r.json()


@dag(
    dag_id="sentinel_daily",
    schedule=os.getenv("SCHEDULE_CRON", "0 2 * * *"),
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
        "execution_timeout": timedelta(hours=2),
        "on_failure_callback": failed,
    },
)
def daily():
    @task
    def ingestion():
        key = os.environ["SCHEDULE_PIPELINE"]
        return next(p["id"] for p in call("overview")["pipelines"] if p["id"] == key)

    @task
    def execute_etl(key):
        return call("jobs", "POST", json={"pipeline_id": key})["id"]

    @task.sensor(poke_interval=30, timeout=6600, mode="reschedule")
    def validation(key):
        job = call("jobs/" + key)
        if job["status"] == "FAILED":
            raise RuntimeError(job["error"])
        return PokeReturnValue(is_done=job["status"] == "SUCCEEDED", xcom_value=key)

    @task
    def reconciliation(key):
        r = call("jobs/" + key)["result"]
        if r["passed"] != r["matched"]:
            raise ValueError("Target mismatch")
        return key

    @task
    def freshness(key):
        r = call("jobs/" + key)["result"]
        if any(not c["passed"] and c["kind"] == "FRESHNESS" for c in r["checks"]):
            raise ValueError("Stale source")
        return key

    @task
    def aggregate(key):
        pipeline = call("jobs/" + key)["pipeline_id"]
        history = [
            r["result"]
            for r in call("overview")["runs"]
            if r["pipeline_id"] == pipeline and r["status"] == "SUCCEEDED"
        ]
        return {
            "run": key,
            "total": sum(r["total"] for r in history),
            "failed": sum(r["failed"] for r in history),
        }

    @task
    def daily_report(stats):
        r = call("jobs/" + stats["run"])["result"]
        return dict(
            run=stats["run"],
            daily_score=r["score"],
            rejected=r["failed"],
            history=stats,
        )

    daily_report(
        aggregate(freshness(reconciliation(validation(execute_etl(ingestion())))))
    )


daily()
