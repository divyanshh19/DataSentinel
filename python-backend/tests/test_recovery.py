import pytest
from uuid import uuid4
from sqlalchemy import select
from test_pipeline import fixture, run, client
from app.models.schema import sources, datasets, engine, rows, checkpoints, staging
from app.core.config import UPLOAD
from app.pipelines.io import inspect_csv, source_engine
from app.validation.engine import timestamp, number
from app.profiling.stats import profile, drift
from ai.rag.search import search


def test_recovery():
    pipe, ds = fixture("records", "id,value\n1,a\n2,b\n3,c")
    with engine.connect() as con:
        config = con.scalar(select(sources.c.config).join(datasets).where(datasets.c.id == ds))
    path = UPLOAD / config["file"]
    held = path.with_suffix(".held")
    path.rename(held)
    try:
        failure = run(pipe)
        assert failure["status"] == "FAILED"
    finally:
        path = held.rename(path)
    assert client.post("/jobs/" + failure["id"] + "/retry").status_code == 202
    import time

    for _ in range(100):
        job = client.get("/jobs/" + failure["id"]).json()
        if job["status"] == "SUCCEEDED":
            break
        time.sleep(0.05)
    assert job["result"]["matched"] == 3
    assert job["attempts"] == 2
    assert client.post("/jobs/" + job["id"] + "/retry").status_code == 409
    with engine.connect() as con:
        assert (
            con.scalar(select(checkpoints.c.offset_rows).where(checkpoints.c.run_id == job["id"])) == 3
        )


def test_rollback():
    pipe, ds = fixture("records", "id,value\n1,a\n2,b\n3,c")
    job = run(pipe)
    with pytest.raises(RuntimeError):
        with engine.begin() as con:
            con.execute(
                staging.insert().values(
                    org=job["org"], run_id=job["id"], source_row_id="rollback", ordinal=4, raw={}
                )
            )
            raise RuntimeError()
    with engine.connect() as con:
        assert len(rows(con, select(staging).where(staging.c.run_id == job["id"]))) == 3


def test_anomaly_profile():
    sample = profile([dict(amount=str(i), key=str(i % 2)) for i in [1, 2, 3, 4, 100]])
    assert sample["amount"]["outliers"] == 1
    assert sample["amount"]["median"] == 3
    changes = drift(sample, profile([dict(amount="", key="X"), dict(amount="5", key="X")]))
    assert len(changes) == 2
    assert timestamp("2020-03-01T01:00:00+01:00").hour == 0
    assert number("1.001") is None


def test_auth_and_schema(tmp_path):
    assert client.get("/health").status_code == 200
    assert "sentinel_runs" in client.get("/metrics").text
    assert client.get("/overview").status_code == 200
    assert client.get("/jobs/" + str(uuid4())).status_code == 404
    assert client.post("/datasets", files={"file": ("sample.txt", "a,b")}).status_code == 415
    with pytest.raises(ValueError):
        source_engine("unknown")
    path = tmp_path / "broken.csv"
    path.write_text("name,name\nx,y")
    with pytest.raises(ValueError):
        inspect_csv(path)
    assert client.post("/datasets", files={"file": ("test.csv", b"a,b\n1,\x00")}).status_code == 422


def test_rule_validation():
    pipe, key = fixture("records", "event,amount\n2001-01-01,10")

    def save(kind, value):
        return client.post("/rules", json=dict(kind=kind, value=value, field="event", dataset_id=key))

    for kind, value in [
        ("RANGE", "9"),
        ("MIN_ROWS", "-1"),
        ("REFERENCE", "bad"),
        ("FOREIGN_KEY", "bad"),
        ("REGEX", "("),
        ("OTHER", "1"),
    ]:
        assert save(kind, value).status_code == 422
    for kind, value in [("MIN_ROWS", "2"), ("MAX_ROWS", "0"), ("FRESHNESS", "1"), ("SCHEMA", "event")]:
        assert save(kind, value).status_code == 200
    r = run(pipe)["result"]
    assert r["score"] == 100
    assert all(not c["passed"] for c in r["checks"])
    assert r["freshness"] > 24


def test_retrieval(monkeypatch):
    monkeypatch.setenv("VECTOR_SEARCH", "0")
    docs = search("duplicate records order IDs replay", "test")
    assert docs[0]["source"] == "duplicates"
    assert len(set(d["source"] for d in docs)) == 3
    assert len(search("timeout", "test", source="database")) == 1
