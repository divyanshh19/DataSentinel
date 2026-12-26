"""Single-host Locust bursts. This intentionally never addresses a remote host."""

from gevent import monkey

monkey.patch_all()
import os, json, time
from pathlib import Path
from datetime import datetime, timezone
import gevent, requests
from locust import HttpUser, task, constant
from locust.env import Environment

root = Path(__file__).resolve().parents[2]
url = "http://127.0.0.1:3000"
login = requests.post(
    url + "/api/auth/login",
    json={"email": "admin@sentinel.test", "password": os.environ["DEMO_PASSWORD"]},
    timeout=10,
)
login.raise_for_status()
token = login.json()["token"]


class Reader(HttpUser):
    host = url
    wait_time = constant(90)

    @task
    def read(self):
        self.client.get(
            "/api/overview", headers={"Authorization": "Bearer " + token}, timeout=30
        )


def burst(n):
    env = Environment(user_classes=[Reader])
    runner = env.create_local_runner()
    start = time.monotonic()
    runner.start(n, spawn_rate=n)
    while env.stats.total.num_requests < n and time.monotonic() - start < 40:
        gevent.sleep(0.02)
    stats = env.stats.total
    duration = time.monotonic() - start
    result = dict(
        users=n,
        requests=stats.num_requests,
        duration_seconds=duration,
        average_ms=stats.avg_response_time,
        p95_ms=stats.get_response_time_percentile(0.95),
        p99_ms=stats.get_response_time_percentile(0.99),
        requests_per_second=stats.num_requests / duration,
        failures=stats.num_failures,
        error_rate=stats.fail_ratio,
    )
    runner.quit()
    return result


if __name__ == "__main__":
    levels = [int(n) for n in os.getenv("LEVELS", "10,50,100,200").split(",")]
    if not all(1 <= n <= 200 for n in levels):
        raise ValueError("Supported range is 1 through 200")
    results = []
    for n in levels:
        row = burst(n)
        print(row, flush=True)
        results.append(row)
        if row["failures"] or row["requests"] < n:
            break
        gevent.sleep(1)
    requests.post(url + "/api/auth/logout", cookies=login.cookies, timeout=10)
    report = dict(
        timestamp=datetime.now(timezone.utc).isoformat(),
        scope="Locust /api/overview, one request per virtual user per burst, shared development session, loopback, includes spawn time. Not a sustained throughput test.",
        results=results,
    )
    (root / "evaluation/reports/http.json").write_text(json.dumps(report, indent=2))
