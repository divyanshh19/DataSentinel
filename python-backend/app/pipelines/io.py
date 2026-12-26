import csv
import os
import itertools
import re
from sqlalchemy import create_engine, text
from app.core.config import UPLOAD


def source_engine(alias):
    if alias not in os.getenv("SOURCE_HOSTS", "").split(",") or not re.fullmatch("[A-Z0-9_]+", alias):
        raise ValueError("Unconfigured source")
    db = create_engine(
        os.environ["SOURCE_" + alias], connect_args=dict(connect_timeout=5, read_timeout=30)
    )
    if db.dialect.name != "mysql":
        raise ValueError("Expected MySQL")
    return db


def inspect_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if (
            not fields
            or any(field in {"__proto__", "prototype", "constructor"} for field in fields)
            or len(fields) > 100
            or len(set(fields)) != len(fields)
            or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", x) for x in fields)
        ):
            raise ValueError("Use unique SQL-style header names")
        return fields, list(itertools.islice(reader, 5))


def stream_rows(config, watermark):
    if "file" in config:
        with (UPLOAD / config["file"]).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, strict=True):
                if None in row or None in row.values():
                    raise ValueError("Malformed CSV width")
                yield row
    else:
        table, key = config["table"], config["cursor"]
        if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", x) for x in [table, key]):
            raise ValueError("Bad identifier")
        where = f"WHERE `{key}` > :last" if watermark is not None else ""
        query = text(f"SELECT * FROM `{table}` {where} ORDER BY `{key}`")
        db = source_engine(config["alias"])
        try:
            with db.connect().execution_options(stream_results=True) as con:
                for row in con.execute(query, dict(last=watermark)).mappings():
                    yield {k: str(v) if v is not None else "" for k, v in row.items()}
        finally:
            db.dispose()
