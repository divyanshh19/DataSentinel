"""Isolated microbenchmarks. SQLite timings are explicitly separate from MySQL ETL."""

import argparse
import time
import statistics
import json
import platform
import random
import csv
import sqlite3
import tempfile
import threading
from importlib.metadata import version
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import psutil


def trial(n, seed):
    rng = random.Random(seed)
    result = {}
    process = psutil.Process()
    done = threading.Event()
    rss = []

    def sample():
        while not done.wait(0.01):
            rss.append(process.memory_info().rss)

    threading.Thread(target=sample, daemon=True).start()

    def measure(name, fun):
        before = time.perf_counter()
        value = fun()
        result[name] = time.perf_counter() - before
        return value

    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "input.csv"
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "price", "qty"])
            writer.writerows(
                (i, rng.randint(1, 500), rng.randint(1, 8)) for i in range(n)
            )
        process.cpu_percent()
        data = measure("extract_full", lambda: pd.read_csv(path))
        amount = measure("transform_vector", lambda: data.price * data.qty)
        valid = measure("validate_vector", lambda: amount > 0)
        assert (
            measure(
                "transform_loop", lambda: [p * q for p, q in zip(data.price, data.qty)]
            )
            == amount.tolist()
        )

        def stream():
            return sum(len(batch) for batch in pd.read_csv(path, chunksize=10000))

        assert measure("extract_chunks", stream) == n
        assert valid.all()
        db = sqlite3.connect(Path(temp) / "trial.db")

        def insert(table, batch, start=0):
            query = f"INSERT INTO {table} VALUES(?,?)"
            db.execute(f"CREATE TABLE IF NOT EXISTS {table}(id INTEGER,amount INTEGER)")
            values = zip(range(start, n), amount.iloc[start:])
            if batch:
                db.executemany(query, values)
            else:
                for row in values:
                    db.execute(query, row)
            db.commit()

        measure("insert_batch", lambda: insert("bulk", True))
        measure("insert_individual", lambda: insert("single", False))

        def query():
            return [
                db.execute("SELECT amount FROM bulk WHERE id=?", (i,)).fetchone()
                for i in range(0, n, max(1, n // 20))
            ]

        plain = measure("query_scan", query)
        db.execute("CREATE INDEX idx ON bulk(id)")
        assert plain == measure("query_indexed", query)
        cut = n * 9 // 10
        for table in ["full", "incremental"]:
            db.execute(f"CREATE TABLE {table} AS SELECT * FROM bulk WHERE id<?", (cut,))

        def full():
            db.execute("DELETE FROM full")
            insert("full", True)

        measure("full_reload", full)
        measure("incremental_load", lambda: insert("incremental", True, cut))
        assert db.execute("SELECT COUNT(*) FROM incremental").fetchone()[0] == n
        db.close()
        result["cpu_process_pct"] = process.cpu_percent()
        done.set()
        result["peak_rss_mb"] = max(rss + [process.memory_info().rss]) / 1048576
        result["pipeline_seconds"] = sum(
            result[k]
            for k in [
                "extract_full",
                "transform_vector",
                "validate_vector",
                "insert_batch",
            ]
        )
        result["rows_per_second"] = n / result["pipeline_seconds"]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--sizes", nargs="+", type=int, default=[1000, 10000, 100000, 1000000]
    )
    p.add_argument("--trials", type=int, default=3)
    args = p.parse_args()
    report = dict(
        scope="Local CSV, quantity × price, positive totals, SQLite insert microbenchmark. Timings in seconds. Excludes network, full rule engine and MySQL.",
        timestamp=datetime.now(timezone.utc).isoformat(),
        hardware=dict(
            cpu=platform.processor(),
            logical_cores=psutil.cpu_count(),
            ram=psutil.virtual_memory().total,
            os=platform.platform(),
        ),
        seed=42,
        python=platform.python_version(),
        versions={k: version(k) for k in ["pandas", "numpy", "psutil"]},
        results={},
    )
    for size in args.sizes:
        rows = [trial(size, 42) for _ in range(args.trials)]
        report["results"][size] = dict(
            trials=rows,
            median={k: statistics.median(r[k] for r in rows) for k in rows[0]},
            stdev={k: statistics.pstdev(r[k] for r in rows) for k in rows[0]},
        )
        print(size, report["results"][size]["median"]["rows_per_second"], flush=True)
        (Path(__file__).resolve().parents[1] / "reports/performance.json").write_text(
            json.dumps(report, indent=2)
        )
