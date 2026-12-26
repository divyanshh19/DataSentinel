import asyncio
import csv
import hmac
import itertools
import json
import os
import re
import time
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from fastapi import (
    FastAPI,
    APIRouter,
    Header,
    Depends,
    Request,
    HTTPException,
    UploadFile,
    Form,
    Response,
)
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator
from prometheus_client import generate_latest, Histogram
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from app.core.config import UPLOAD, KEY, log
from app.models.schema import *
from app.pipelines.io import inspect_csv, stream_rows
from app.validation.engine import TYPES
from app.workers.tasks import dispatch, recover, pool


async def supervisor():
    while True:
        try:
            await asyncio.to_thread(recover)
        except Exception as exc:
            log("dispatch_error", error=type(exc).__name__)
        await asyncio.sleep(20)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(supervisor())
    yield
    task.cancel()


app = FastAPI(title="DataSentinel engineering", lifespan=lifespan)
latency = Histogram("sentinel_internal_seconds", "Internal request duration", ["method", "status"])


@app.middleware("http")
async def trace(request: Request, call_next):
    start = time.monotonic()
    cid = request.headers.get("x-correlation-id", uid())[:100]
    try:
        response = await call_next(request)
    except Exception as exc:
        log("request_error", correlation=cid, error=type(exc).__name__)
        response = JSONResponse({"detail": "Internal processing error", "correlation": cid}, 500)
    response.headers["x-correlation-id"] = cid
    latency.labels(request.method, response.status_code).observe(time.monotonic() - start)
    return response


@app.exception_handler(csv.Error)
def malformed(request, exc):
    return JSONResponse({"detail": "Malformed CSV"}, 422)


@app.exception_handler(LookupError)
def missing(request, exc):
    return JSONResponse({"detail": "Resource not found"}, 404)


@app.exception_handler(ValueError)
def invalid(request, exc):
    return JSONResponse({"detail": "Invalid configuration or file"}, 422)


def authenticate(x_service_key: str = Header()):
    if not hmac.compare_digest(KEY, x_service_key):
        raise HTTPException(403, "Service denied")


Org = Annotated[str, Header(alias="x-org", min_length=1, max_length=64)]
router = APIRouter(dependencies=[Depends(authenticate)])


@app.get("/health")
def health():
    with engine.connect() as con:
        con.execute(select(1))
    return {"status": "ok"}


@app.get("/metrics")
def metrics_page():
    with engine.connect() as con:
        jobs = rows(
            con,
            select(
                runs.c.status, runs.c.kind, runs.c.result, runs.c.started_at, runs.c.ended_at
            ).order_by(runs.c.created_at),
        )
        lines = []
        for status in ["SUCCEEDED", "FAILED", "RUNNING", "QUEUED"]:
            count = sum(x["status"] == status and x["kind"] == "ETL" for x in jobs)
            lines.append(f'sentinel_runs{{status="{status}"}} {count}')
        done = [x["result"] for x in jobs if x["status"] == "SUCCEEDED" and x["kind"] == "ETL"]
        for name in ["total", "failed"]:
            lines.append("sentinel_rows_" + name + " " + str(sum(x[name] for x in done)))
        for name in ["duration", "score", "freshness"]:
            if done and done[-1].get(name) != None:
                lines.append("sentinel_" + name + " " + str(done[-1][name]))
        lines.append(
            "sentinel_validation_failures " + str(con.scalar(select(func.sum(results.c.failures))) or 0)
        )
        for kind in ["ETL", "INVESTIGATE"]:
            durations = [
                (x["ended_at"] - x["started_at"]).total_seconds()
                for x in jobs
                if x["kind"] == kind and x["ended_at"] and x["started_at"]
            ]
            lines.append(f'sentinel_task_seconds_sum{{kind="{kind}"}} {sum(durations)}')
            lines.append(f'sentinel_task_seconds_count{{kind="{kind}"}} {len(durations)}')
    return Response(generate_latest() + ("\n".join(lines) + "\n").encode(), media_type="text/plain")


def register(org, name, entity, config, fields, preview):
    if entity not in targets or len(name) > 150:
        raise HTTPException(422, "Invalid entity or name")
    sid, did = uid(), uid()
    with engine.begin() as con:
        con.execute(
            sources.insert().values(
                id=sid, org=org, name=name, kind="CSV" if "file" in config else "MySQL", config=config
            )
        )
        con.execute(
            datasets.insert().values(
                id=did, org=org, name=name, entity=entity, columns=fields, preview=preview, source_id=sid
            )
        )
    return {"id": did}


@router.post("/datasets", status_code=201)
def upload(org: Org, file: UploadFile, entity: str = Form("records"), name: str = Form("")):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(415, "CSV required")
    path = UPLOAD / (uid() + ".csv")
    try:
        with path.open("xb") as f:
            while buf := file.file.read(1048576):
                if b"\0" in buf:
                    raise ValueError()
                if f.tell() + len(buf) > int(os.getenv("MAX_UPLOAD_MB", 128)) * 1048576:
                    raise HTTPException(413)
                f.write(buf)
        fields, preview = inspect_csv(path)
        if any(None in row for row in preview):
            raise ValueError()
        return register(org, name or file.filename, entity, {"file": path.name}, fields, preview)
    except Exception:
        path.unlink(missing_ok=True)
        raise


class Source(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    entity: str
    alias: str
    table: str
    cursor: str


@router.post("/sources")
def mysql_source(org: Org, body: Source, test: bool = False):
    config = body.model_dump(exclude={"name", "entity"})
    preview = list(itertools.islice(stream_rows(config, None), 5))
    if not preview:
        raise HTTPException(422, "No sample rows")
    return (
        {"columns": list(preview[0])}
        if test
        else register(org, body.name, body.entity, config, list(preview[0]), preview)
    )


class Pipeline(BaseModel):
    dataset_id: str
    name: str = Field(min_length=1, max_length=100)
    threshold: float = Field(default=99, ge=0, le=100)


@router.post("/pipelines", status_code=201)
def pipeline(org: Org, body: Pipeline):
    with engine.begin() as con:
        get(con, datasets, org, body.dataset_id)
        key = uid()
        con.execute(pipelines.insert().values(org=org, id=key, **body.model_dump()))
    return {"id": key}


class Rule(BaseModel):
    dataset_id: str
    field: str = Field(min_length=1, max_length=64)
    kind: str
    value: str = Field(default="", max_length=256)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = "HIGH"
    enabled: bool = True

    @model_validator(mode="after")
    def valid(self):
        k, v = self.kind, self.value
        if k not in TYPES:
            raise ValueError("Unknown rule")
        if k == "REGEX":
            if len(v) > 96 or re.search(r"[()|]|\\[1-9]", v) or sum(v.count(x) for x in "*+{") > 2:
                raise ValueError("Simple regex only")
            try:
                re.compile(v)
            except re.error:
                raise ValueError("Bad pattern")
        if k == "RANGE":
            a, b = map(float, v.split(","))
            if not a <= b:
                raise ValueError("Invalid bounds")
        if k in ["MIN_ROWS", "MAX_ROWS", "FRESHNESS"] and not v.isdigit():
            raise ValueError("Enter a nonnegative integer")
        if k == "FOREIGN_KEY" and v not in targets:
            raise ValueError("Unknown target")
        if k == "REFERENCE" and (len(v.split(".")) != 3 or v.split(".")[0] not in targets):
            raise ValueError("Use table.key.column")
        return self


@router.post("/rules")
@router.put("/rules/{key}")
def save_rule(org: Org, body: Rule, key: str | None = None):
    with engine.begin() as con:
        ds = get(con, datasets, org, body.dataset_id)
        if body.field not in ds["columns"]:
            raise HTTPException(422, "Choose a column in this dataset")
        if key:
            get(con, rules, org, key)
            con.execute(rules.update().where(rules.c.id == key).values(**body.model_dump()))
        else:
            key = uid()
            con.execute(rules.insert().values(id=key, org=org, **body.model_dump()))
    return {"id": key}


class Job(BaseModel):
    kind: Literal["ETL", "CHECK", "INVESTIGATE"] = "ETL"
    pipeline_id: str | None = None
    rule_id: str | None = None
    incident: dict | None = None
    history: list[dict] = []
    question: str = Field(default="", max_length=500)


@router.post("/jobs", status_code=202)
def submit(
    org: Org,
    body: Job,
    idempotency_key: str = Header(min_length=1, max_length=150),
    x_correlation_id: str = Header(default="local"),
):
    key = uid()
    options = body.model_dump()
    existing = select(runs.c.id).where(runs.c.org == org, runs.c.request_key == idempotency_key)
    try:
        with engine.begin() as con:
            prior = con.scalar(existing)
            if prior:
                return {"id": prior}
            if body.kind == "INVESTIGATE":
                if not body.incident:
                    raise HTTPException(422)
                name = "Incident investigation"
                lock = "ai:" + body.incident["id"]
            else:
                pipe = get(con, pipelines, org, body.pipeline_id)
                lock = pipe["id"]
                name = pipe["name"]
                active = rows(
                    con,
                    select(rules).where(
                        rules.c.org == org,
                        rules.c.dataset_id == pipe["dataset_id"],
                        rules.c.enabled.is_(True),
                    ),
                )
                if body.rule_id:
                    active = [r for r in active if r["id"] == body.rule_id]
                    if not active:
                        raise HTTPException(422, "Rule disabled or missing")
                options.update(
                    rules=json.loads(json.dumps(active, default=str)),
                    watermark=pipe["watermark"] if body.kind == "ETL" else None,
                )
            con.execute(
                runs.insert().values(
                    id=key,
                    org=org,
                    name=name,
                    pipeline_id=body.pipeline_id,
                    kind=body.kind,
                    status="QUEUED",
                    options=options,
                    request_key=idempotency_key,
                    active_key=org + ":" + lock,
                    correlation=x_correlation_id,
                )
            )
    except IntegrityError:
        with engine.connect() as con:
            prior = con.scalar(existing)
            if prior:
                return {"id": prior}
        raise HTTPException(409, "This pipeline is already running")
    pool.submit(dispatch, key)
    return {"id": key}


@router.post("/jobs/{key}/retry", status_code=202)
def retry(org: Org, key: str):
    with engine.begin() as con:
        job = get(con, runs, org, key)
        if job["status"] != "FAILED" or job["kind"] != "ETL":
            raise HTTPException(409, "Requires failed ETL")
        pipe = get(con, pipelines, org, job["pipeline_id"])
        if pipe["watermark"] != job["options"]["watermark"]:
            raise HTTPException(409, "Watermark advanced")
        con.execute(
            runs.update()
            .where(runs.c.id == key)
            .values(status="QUEUED", active_key=org + ":" + pipe["id"], error=None, ended_at=None)
        )
    pool.submit(dispatch, key)
    return {"id": key}


@router.get("/overview")
def overview(org: Org):
    with engine.connect() as con:
        data = {
            t.name: rows(con, select(t).where(t.c.org == org).order_by(t.c.created_at.desc()))
            for t in [datasets, pipelines, rules]
        }
        data["sources"] = rows(
            con, select(sources.c.id, sources.c.kind, sources.c.name).where(sources.c.org == org)
        )
        data["runs"] = rows(
            con,
            select(runs)
            .where(runs.c.org == org)
            .order_by(runs.c.created_at.desc(), runs.c.updated_at.desc())
            .limit(200),
        )
        for job in data["runs"]:
            job.pop("options")
            if job["result"]:
                job["result"] = {
                    k: v
                    for k, v in job["result"].items()
                    if k not in ["profile", "evidence", "documents"]
                }
        return data


@router.get("/jobs/{key}")
def detail(org: Org, key: str):
    with engine.connect() as con:
        job = get(con, runs, org, key)
        job.pop("options")
        for t in [steps, audit, reports]:
            job[t.name] = rows(con, select(t).where(t.c.run_id == key).order_by(t.c.created_at))
        return job


@router.post("/jobs/{key}/review")
def review(org: Org, key: str, decision: Literal["APPROVED", "REJECTED"]):
    with engine.begin() as con:
        get(con, runs, org, key)
        count = con.execute(
            reports.update()
            .where(reports.c.run_id == key, reports.c.review == "PENDING")
            .values(review=decision)
        ).rowcount
        if not count:
            raise HTTPException(409, "No pending report")
    return {"review": decision}


@router.get("/jobs/{key}/rejected")
def quarantine(org: Org, key: str, offset: int = 0, limit: int = 100):
    with engine.connect() as con:
        get(con, runs, org, key)
        return rows(
            con,
            select(rejected.c.source_row_id, rejected.c.reasons, staging.c.raw, staging.c.ordinal)
            .join(staging, rejected.c.stage_id == staging.c.id)
            .where(rejected.c.run_id == key)
            .order_by(staging.c.ordinal)
            .offset(max(0, offset))
            .limit(min(5000, max(1, limit))),
        )


@router.get("/events")
def events():
    with engine.connect() as con:
        return rows(
            con, select(outbox).where(outbox.c.sent.is_(False)).order_by(outbox.c.created_at).limit(50)
        )


@router.post("/events/{key}")
def ack(key: str):
    with engine.begin() as con:
        con.execute(outbox.update().where(outbox.c.id == key).values(sent=True))
    return {"ok": True}


app.include_router(router)
