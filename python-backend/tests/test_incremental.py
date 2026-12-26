"""Fixture table exists only on an explicitly selected test store."""

import os
import uuid
import pytest
from sqlalchemy import text
from test_pipeline import client, run
from app.models.schema import engine
from app.core.config import DB


@pytest.mark.skipif(os.getenv("TEST_MYSQL") != "1", reason="requires an isolated MySQL store")
def test_mysql_incremental(monkeypatch):
    monkeypatch.setenv("SOURCE_HOSTS", "TEST")
    monkeypatch.setenv("SOURCE_TEST", DB)
    name = "fixture_" + uuid.uuid4().hex
    with engine.begin() as con:
        con.execute(text(f"CREATE TABLE {name} (source_row_id BIGINT PRIMARY KEY, amount INT)"))
        con.execute(text(f"INSERT INTO {name} VALUES (1,10),(2,20)"))
    try:
        source = dict(alias="TEST", entity="records", table=name, cursor="source_row_id", name=name)
        assert client.post("/sources?test=true", json=source).json()["columns"] == [
            "source_row_id",
            "amount",
        ]
        dataset = client.post("/sources", json=source).json()["id"]
        pipe = client.post("/pipelines", json={"name": "incremental", "dataset_id": dataset}).json()[
            "id"
        ]
        assert run(pipe)["result"]["inserted"] == 2
        with engine.begin() as con:
            con.execute(text(f"INSERT INTO {name} VALUES (3,30)"))
        assert run(pipe)["result"]["inserted"] == 1
        assert run(pipe)["result"]["total"] == 0
    finally:
        with engine.begin() as con:
            con.execute(text(f"DROP TABLE {name}"))
