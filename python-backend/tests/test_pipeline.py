import os
import tempfile
import time
from pathlib import Path
from uuid import uuid4
import pytest

if os.getenv("TEST_MYSQL") != "1":
    os.environ["DATA_DATABASE_URL"] = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "isolated.db")
os.environ.setdefault("SERVICE_KEY", "x" * 48)
os.environ["EXECUTOR"] = "local"
os.environ["BATCH_SIZE"] = "2"
from fastapi.testclient import TestClient
from app.api.main import app
from app.core.config import KEY
from app.models.schema import engine, meta, select, orders, rows
from app.anomaly_detection.stats import detect
from app.profiling.stats import drift
from app.validation.engine import validate, number, timestamp
from datetime import datetime

meta.create_all(engine)
client = TestClient(app, headers={"x-service-key": KEY, "x-org": str(uuid4())})


def fixture(entity, content):
    response = client.post("/datasets", data={"entity": entity}, files={"file": ("test.csv", content)})
    assert response.status_code == 201, response.text
    dataset = response.json()["id"]
    p = client.post("/pipelines", json={"name": "nightly", "dataset_id": dataset})
    return p.json()["id"], dataset


def run(pipe, key=None, kind="ETL"):
    response = client.post(
        "/jobs",
        json={"pipeline_id": pipe, "kind": kind},
        headers={"Idempotency-Key": key or str(uuid4())},
    )
    assert response.status_code == 202, response.text
    job = response.json()["id"]
    for _ in range(200):
        data = client.get("/jobs/" + job).json()
        if data["status"] in ("FAILED", "SUCCEEDED"):
            return data
        time.sleep(0.05)
    raise TimeoutError(job)


def test_pipeline():
    assert client.get("/overview", headers={"x-service-key": "bad"}).status_code == 403
    for table, content in [
        ("customers", "customer_id,email\nC1,a@example.org"),
        ("products", "product_id,price\nP1,10"),
    ]:
        assert run(fixture(table, content)[0])["result"]["passed"] == 1
    pipe, dataset = fixture(
        "orders",
        "source_row_id,order_id,product_id,customer_id,price,quantity,total,ordered_at\na,O1,P1,C1,10,2,20,2025-01-01\nb,O2,P2,,10,1,0,no\nc,O1,P1,C1,10,2,20,2025-01-01",
    )
    job = run(pipe, "same")
    assert job["result"]["score"] == 33.333
    assert job["result"]["duplicates"] == 1
    assert run(pipe, "same")["id"] == job["id"]
    assert run(pipe)["result"]["inserted"] == 0
    bad = client.get("/jobs/" + job["id"] + "/rejected").json()
    assert len(bad) == 2 and len(bad[0]["reasons"]) == 4
    assert client.get("/jobs/" + job["id"], headers={"x-org": "other"}).status_code == 404
    with engine.connect() as con:
        assert len(rows(con, select(orders).where(orders.c.org == client.headers["x-org"]))) == 1


def test_empty():
    job = run(fixture("records", "name,age\n")[0])
    assert job["result"]["score"] is None


def test_custom():
    pipe, dataset = fixture("records", "name,age\nJohn,8\nJane,20\nJack,22")
    rule = dict(field="age", kind="RANGE", value="18,90", dataset_id=dataset)
    key = client.post("/rules", json=rule).json()["id"]
    assert run(pipe, kind="CHECK")["result"]["failed"] == 1
    client.put("/rules/" + key, json={**rule, "enabled": False})
    assert run(pipe)["result"]["passed"] == 3


def test_price_and_amount_are_independent():
    order = dict(
        source_row_id="s",
        order_id="1",
        customer_id="X",
        product_id="Y",
        ordered_at="2025-01-02",
        price="-10",
        quantity="2",
        total="21",
    )
    result = validate(
        order, "orders", set(), {"customers": {"X"}, "products": {"Y"}}, [], datetime(2026, 1, 1)
    )
    assert result == {"Validity": ["negative_price"], "Consistency": ["incorrect_total"]}


def test_stats():
    assert detect("total", 10, [100] * 4) is None
    assert detect("total", 100, [100] * 6) is None
    assert detect("total", 10, [100] * 6)["expected"] == 100
    assert len(drift({"a": {}}, {"b": {}})) == 2
    assert timestamp("invalid") is None and number("nan") is None


@pytest.mark.parametrize(
    "kind,value,field",
    [
        ("NOT_NULL", "", ""),
        ("RANGE", "0,2", "3"),
        ("REGEX", "a+", "b"),
        ("ALLOWED", "a,b", "x"),
        ("COMPARE", "other", "a"),
        ("TYPE", "integer", "2a"),
        ("DATE", "", "oops"),
        ("TOTAL", "one,two", "8"),
        ("FOREIGN_KEY", "products", "unknown"),
    ],
)
def test_rules(kind, value, field):
    assert validate(
        dict(col=field, one="2", two="3", other="b"),
        "records",
        set(),
        {},
        [dict(id="x", field="col", value=value, kind=kind)],
        datetime.now(),
    )
