"""Drive real uploads and jobs through the gateway. No database shortcuts."""

import os
import time
import uuid
import argparse
from pathlib import Path
import httpx
from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")
client = httpx.Client(
    base_url=os.getenv("PUBLIC_URL", "http://127.0.0.1:3000/api"), timeout=90
)


def request(method, path, **kwargs):
    reply = client.request(method, path, **kwargs)
    if reply.is_error:
        print(path, reply.status_code, reply.text[:200])
        reply.raise_for_status()
    return reply.json()


def login():
    login = request(
        "POST",
        "/auth/login",
        json={"email": "admin@sentinel.test", "password": os.environ["DEMO_PASSWORD"]},
    )
    client.headers["Authorization"] = "Bearer " + login["token"]


def wait(job):
    for _ in range(600):
        result = request("GET", "/jobs/" + job["id"])
        if result["status"] == "FAILED":
            raise RuntimeError(result["error"])
        if result["status"] == "SUCCEEDED":
            return result
        time.sleep(0.5)
    raise TimeoutError(job)


def upload(folder, entity, label):
    with (folder / (entity + ".csv")).open("rb") as stream:
        ds = request(
            "POST",
            "/datasets",
            files={"file": (entity + ".csv", stream, "text/csv")},
            data={"name": label, "entity": entity},
        )
    pipe = request(
        "POST",
        "/pipelines",
        json={"dataset_id": ds["id"], "name": label, "threshold": 99},
    )
    return pipe["id"]


def run(pipe):
    job = wait(
        request(
            "POST",
            "/jobs",
            headers={"idempotency-key": str(uuid.uuid4())},
            json={"pipeline_id": pipe},
        )
    )
    result = job["result"]
    print(
        job["name"],
        job["id"],
        {
            k: result[k]
            for k in ["total", "passed", "failed", "score", "inserted", "matched"]
        },
        flush=True,
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pipeline")
    args = parser.parse_args()
    login()
    if args.pipeline:
        run(args.pipeline)
    else:
        clean = root / "datasets" / "clean"
        pipes = {}
        for entity, name in zip(
            ["customers", "products", "orders", "order_items", "payments"],
            [
                "Customer directory",
                "Product catalog",
                "Order intake",
                "Order items",
                "Payment ledger",
            ],
        ):
            pipes[entity] = upload(clean, entity, name)
            assert run(pipes[entity])["failed"] == 0
        dirty = upload(
            root / "datasets" / "corrupted", "orders", "Order intake · validation"
        )
        assert run(dirty)["failed"] > 0
        assert run(pipes["orders"])["inserted"] == 0
        time.sleep(4)
        overview = request("GET", "/overview")
        print("Incidents", len(overview["incidents"]))
        assert overview["incidents"]
