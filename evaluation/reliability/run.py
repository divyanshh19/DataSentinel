"""Local, isolated fault and recovery checks. No production services are stopped."""

import os
import tempfile
import time
import sys
import json
import uuid
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root / "python-backend")]
tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATA_DATABASE_URL="sqlite:///" + str(Path(tmp.name) / "test.db"),
    UPLOAD_DIR=tmp.name,
    EXECUTOR="local",
    BATCH_SIZE="2",
    SERVICE_KEY=uuid.uuid4().hex,
)
from app.models.schema import engine, meta, outbox, select, rows, targets
from app.api.main import app
from fastapi.testclient import TestClient

meta.create_all(engine)
org = uuid.uuid4().hex
client = TestClient(
    app, headers={"x-org": org, "x-service-key": os.environ["SERVICE_KEY"]}
)


def submit(pipe, key):
    return client.post(
        "/jobs", json={"pipeline_id": pipe}, headers={"idempotency-key": key}
    )


def wait(key):
    for _ in range(500):
        r = client.get("/jobs/" + key).json()
        if r["status"] in ["SUCCEEDED", "FAILED"]:
            return r
        time.sleep(0.02)
    raise TimeoutError()


def fixture(content, entity):
    upload = client.post(
        "/datasets", data={"entity": entity}, files={"file": ("test.csv", content)}
    )
    dataset = upload.json()["id"]
    pipe = client.post(
        "/pipelines", json=dict(name="simulation", dataset_id=dataset)
    ).json()["id"]
    return pipe, dataset


scenarios = [
    "Database temporarily unavailable",
    "Missing input file",
    "Duplicate transactions",
    "Missing required column",
    "Invalid data type",
    "Interrupted halfway",
    "Repeated batch",
    "Gemini unavailable",
    "Volume drop",
    "Delayed data",
    "Empty input",
    "Notification unavailable",
    "Multiple errors",
    "Concurrent submissions",
    "Invalid database credentials",
    "Celery interruption",
    "Redis unavailable",
    "Duplicate completion",
    "FastAPI unavailable",
    "Socket disconnected",
]


def scenario(n):
    header = "product_id,price\n"
    good = header + "P1,10\nP2,12\nP3,11\n"
    inputs = {
        3: header + "P1,10\nP1,12",
        4: "product_id\nP1",
        5: header + "P1,abc",
        6: header + "P1,10\nP2,12\nP3",
        9: header + "P1,10",
        10: "product_id,price,arrived\nP1,10,2001-01-01",
        11: header,
        13: header + ",-1",
    }
    content = inputs.get(n, good)
    pipe, dataset = fixture(content, "products")
    if n == 2:
        from app.models.schema import sources, datasets, get

        with engine.connect() as con:
            path = (
                Path(tmp.name)
                / get(con, sources, org, get(con, datasets, org, dataset)["source_id"])[
                    "config"
                ]["file"]
            )
        path.rename(path.with_suffix(".held"))
    if n in [9, 10]:
        rule = {
            "dataset_id": dataset,
            "field": "price" if n == 9 else "arrived",
            "kind": "MIN_ROWS" if n == 9 else "FRESHNESS",
            "value": "3",
        }
        client.post("/rules", json=rule).raise_for_status()
    key = uuid.uuid4().hex
    started = time.perf_counter()
    if n == 14:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(2) as pool:
            a, b = pool.map(lambda _: submit(pipe, key), range(2))
            assert a.json()["id"] == b.json()["id"]
    else:
        a = submit(pipe, key)
    job = wait(a.json()["id"])
    result = job["result"] or {}
    with engine.connect() as con:
        events = [
            x["payload"]["kind"]
            for x in rows(con, select(outbox).where(outbox.c.run_id == job["id"]))
        ]
    expected = {
        2: "PIPELINE",
        3: "DUPLICATE",
        4: "SCHEMA",
        5: "QUALITY",
        6: "PIPELINE",
        7: "COMPLETED",
        9: "MIN_ROWS",
        10: "FRESHNESS",
        11: "VOLUME",
        13: "QUALITY",
        14: "COMPLETED",
    }[n]
    detection = time.perf_counter() - started
    assert expected in events, (expected, events)
    if n == 13:
        assert len(result["failures"]) == 2 and result["failed"] == 1
    if n == 6:
        assert job["processed"] == 2
    if n == 7:
        assert submit(pipe, key).json()["id"] == job["id"]
    started = time.perf_counter()
    if n == 2:
        path.with_suffix(".held").rename(path)
        recovery = wait(client.post("/jobs/" + job["id"] + "/retry").json()["id"])
    else:
        recovery = wait(
            submit(fixture(good, "products")[0], uuid.uuid4().hex).json()["id"]
        )
    assert recovery["result"]["score"] == 100
    with engine.connect() as con:
        assert len(rows(con, select(targets["products"]))) == 3
    return dict(
        expected=expected,
        actual=events,
        detection_seconds=detection,
        recovery_seconds=time.perf_counter() - started,
        run=job["id"],
        status="PASS",
    )


report = []
for n, name in enumerate(scenarios, 1):
    result = {"status": "NOT RUN"}
    if n in [2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14]:
        try:
            result = scenario(n)
        except Exception as exc:
            result = {"status": "FAIL", "error": type(exc).__name__}
    report.append(dict(case=name, **result))
out = dict(
    scope="Isolated SQLite, outbox emission and recovery. No external outages injected.",
    cases=report,
    passed=sum(x["status"] == "PASS" for x in report),
)
(root / "evaluation/reports/reliability.json").write_text(json.dumps(out, indent=2))
print([(x["case"], x["status"]) for x in report])
engine.dispose()
tmp.cleanup()
if any(x["status"] == "FAIL" for x in report):
    raise SystemExit(1)
