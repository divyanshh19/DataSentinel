"""The parent grants a process capability for exactly one investigation."""

import os
import time
import hmac
import json
from mcp.server.fastmcp import FastMCP
from app.models.schema import engine, get, runs, rows, steps, select, audit
from ai.rag.search import search
from app.core.config import KEY

mcp = FastMCP("DataSentinel")
job_id = os.environ["DIAGNOSTIC_JOB"]
org = os.environ["DIAGNOSTIC_ORG"]
names = [
    "get_pipeline_status",
    "get_pipeline_run_history",
    "get_failed_validations",
    "get_quality_score",
    "get_recent_sanitized_logs",
    "get_database_health",
    "get_schema_changes",
    "get_dataset_profile",
    "get_anomaly_details",
    "get_incident_details",
    "get_historical_incidents",
    "search_runbooks",
]


def inspect(name, job, con):
    opts = job["options"]
    incident = opts["incident"]
    run = get(con, runs, org, incident["run_id"]) if incident.get("run_id") else {}
    result = run.get("result") or {}
    if name == "get_incident_details":
        return incident
    if name == "get_historical_incidents":
        return [{k: x[k] for k in ("id", "kind", "severity")} for x in opts["history"]]
    if name == "get_database_health":
        return {"connected": con.scalar(select(1)) == 1}
    if name == "get_pipeline_status":
        return {
            k: run.get(k)
            for k in ["status", "error", "processed", "pipeline_id", "attempts"]
        }
    if name == "get_pipeline_run_history":
        return rows(
            con,
            select(runs.c.id, runs.c.status, runs.c.processed)
            .where(runs.c.org == org, runs.c.pipeline_id == run.get("pipeline_id"))
            .order_by(runs.c.created_at.desc())
            .limit(6),
        )
    if name == "get_recent_sanitized_logs":
        return rows(
            con,
            select(steps.c.stage, steps.c.detail)
            .where(steps.c.org == org, steps.c.run_id == incident["run_id"])
            .limit(12),
        )
    if name == "search_runbooks":
        terms = {
            "DUPLICATE": "duplicate records replay order",
            "QUALITY": "data type mismatch missing customer incorrect total",
            "SCHEMA": "schema drift renamed columns",
            "VOLUME": "volume drops counts",
            "FRESHNESS": "late data arrival stale",
            "DEPENDENCY": "database connection timeout",
            "PIPELINE": "interrupted batch processing failure",
        }
        query = (
            terms.get(incident["kind"], incident["kind"])
            + " "
            + (
                " ".join(result.get("failures", {})).replace("_", " ")
                if incident["kind"] == "QUALITY"
                else ""
            )
            + " "
            + opts["question"]
        )
        return search(query, org, opts["history"])
    if name == "get_dataset_profile":
        return {
            k: {field: v.get(field) for field in ["type", "missing", "unique"]}
            for k, v in result.get("profile", {}).items()
        }
    return result.get(
        {
            "get_failed_validations": "failures",
            "get_quality_score": "score",
            "get_schema_changes": "changes",
            "get_anomaly_details": "anomalies",
        }[name]
    )


def expose(name):
    @mcp.tool(
        name=name,
        description="Return scoped diagnostic evidence for the authorized incident.",
    )
    def invoke(capability: str) -> dict:
        start = time.monotonic()
        if not hmac.compare_digest(capability, os.environ["TOOL_CAPABILITY"]):
            raise PermissionError()
        status = "FAILED"
        try:
            with engine.connect() as con:
                job = get(con, runs, org, job_id)
                if job["kind"] != "INVESTIGATE" or job["status"] != "RUNNING":
                    raise PermissionError()
                data = inspect(name, job, con)
                if len(json.dumps(data)) > 24000:
                    data = {"omitted": "Result exceeds tool output limit"}
                status = "OK"
                return {"tool": name, "value": data}
        finally:
            with engine.begin() as con:
                con.execute(
                    audit.insert().values(
                        org=org,
                        run_id=job_id,
                        tool=name,
                        status=status,
                        duration=time.monotonic() - start,
                    )
                )


if __name__ == "__main__":
    if not KEY:
        raise PermissionError()
    for name in names:
        expose(name)
    mcp.run(transport="stdio")
