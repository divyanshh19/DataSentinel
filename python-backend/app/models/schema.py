from uuid import uuid4
from sqlalchemy import (
    Column as C,
    String as S,
    Integer as I,
    Numeric,
    Float,
    DateTime,
    Boolean,
    JSON,
    Text,
    ForeignKey,
    UniqueConstraint as U,
    Index,
    Table,
    MetaData,
    create_engine,
    select,
)
from app.core.config import DB, now

engine = create_engine(DB, pool_pre_ping=True, hide_parameters=True)
meta = MetaData()


def uid():
    return str(uuid4())


def fk(name, target, nullable=False):
    return C(name, S(36), ForeignKey(target + ".id"), nullable=nullable, index=True)


def table(name, *columns):
    return Table(
        name,
        meta,
        C("id", S(36), primary_key=True, default=uid),
        C("org", S(64), nullable=False, index=True),
        C("created_at", DateTime, default=now, nullable=False),
        C("updated_at", DateTime, default=now, onupdate=now, nullable=False),
        *columns,
    )


def col(name, kind=S(160), **kw):
    return C(name, kind, nullable=False, **kw)


def run():
    return fk("run_id", "pipeline_runs")


sources = table("data_sources", col("name"), col("kind"), col("config", JSON))
datasets = table(
    "datasets",
    fk("source_id", "data_sources"),
    col("name"),
    col("entity"),
    col("columns", JSON),
    col("preview", JSON),
)
pipelines = table(
    "pipelines",
    fk("dataset_id", "datasets"),
    col("name"),
    col("threshold", Float),
    C("watermark", S(160)),
)
rules = table(
    "validation_rules",
    fk("dataset_id", "datasets"),
    col("kind"),
    col("field"),
    col("value", Text),
    col("severity"),
    col("enabled", Boolean),
)
runs = table(
    "pipeline_runs",
    fk("pipeline_id", "pipelines", True),
    col("kind"),
    col("name"),
    col("status"),
    col("request_key"),
    col("correlation"),
    col("options", JSON),
    C("active_key", S(140), unique=True),
    C("started_at", DateTime),
    C("ended_at", DateTime),
    C("lease", S(36)),
    C("error", S(240)),
    C("result", JSON),
    col("processed", I, default=0),
    col("attempts", I, default=0),
    U("org", "request_key"),
    Index("run_status_time", "status", "updated_at"),
)
steps = table("pipeline_steps", run(), col("stage"), col("detail", Text))
checkpoints = table(
    "pipeline_checkpoints", run(), col("offset_rows", I), col("state", JSON), U("run_id")
)
staging = table(
    "staging_rows",
    run(),
    col("source_row_id"),
    col("raw", JSON),
    col("ordinal", I),
    U("run_id", "ordinal"),
)
seen = table("unique_keys", run(), col("field"), col("digest", S(64)), U("run_id", "field", "digest"))
rejected = table(
    "rejected_records",
    run(),
    fk("stage_id", "staging_rows"),
    col("source_row_id"),
    col("reasons", JSON),
    U("stage_id"),
)
results = table("validation_results", run(), col("rule"), col("failures", I), col("severity"))
metrics = table(
    "data_quality_metrics",
    run(),
    col("total", I),
    col("failed", I),
    C("score", Float),
    col("dimensions", JSON),
    U("run_id"),
)
anomalies = table(
    "anomaly_events",
    run(),
    col("metric"),
    col("observed", Float),
    col("expected", Float),
    col("baseline", JSON),
    col("threshold", Float),
    col("score", Float),
    col("method"),
    col("explanation", Text),
)
snapshots = table("schema_snapshots", run(), col("entity"), col("structure", JSON), col("changes", JSON))
reports = table(
    "investigation_reports", run(), col("incident_id"), col("state", JSON), col("review"), U("run_id")
)
lineage = table(
    "data_lineage", run(), fk("dataset_id", "datasets"), col("destination"), col("matched", I)
)
outbox = table(
    "event_outbox", run(), col("payload", JSON), col("sent", Boolean, default=False, index=True)
)
audit = table("tool_audit", run(), col("tool"), col("status"), col("duration", Float))


def warehouse(entity, *extra):
    return table(
        entity,
        col("business_id"),
        run(),
        col("source_row_id"),
        col("data", JSON),
        *extra,
        U("org", "business_id"),
    )


customers = warehouse("customers", col("email"))
products = warehouse("products", col("price", Numeric(16, 2)))
orders = warehouse(
    "orders", fk("customer_id", "customers"), col("total", Numeric(16, 2)), col("ordered_at", DateTime)
)
items = warehouse(
    "order_items", fk("order_id", "orders"), fk("product_id", "products"), col("quantity", I)
)
payments = warehouse("payments", fk("order_id", "orders"), col("amount", Numeric(16, 2)))
generic = warehouse("records", col("dataset"))
targets = {t.name: t for t in [customers, products, orders, items, payments, generic]}


def rows(con, query):
    return [dict(row) for row in con.execute(query).mappings()]


def get(con, t, org, key):
    row = con.execute(select(t).where(t.c.org == org, t.c.id == key)).mappings().first()
    if not row:
        raise LookupError(t.name)
    return dict(row)


def step(con, job, stage, detail):
    con.execute(steps.insert().values(org=job["org"], run_id=job["id"], stage=stage, detail=detail))


def emit(con, job, **payload):
    con.execute(
        outbox.insert().values(
            org=job["org"],
            run_id=job["id"],
            payload=dict(correlation=job["correlation"], pipeline_id=job["pipeline_id"], **payload),
        )
    )
