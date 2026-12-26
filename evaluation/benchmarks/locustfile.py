from locust import HttpUser, task, between
import os


class Reader(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        r = self.client.post(
            "/api/auth/login",
            json={
                "email": "admin@sentinel.test",
                "password": os.environ["DEMO_PASSWORD"],
            },
        )
        r.raise_for_status()
        self.client.headers["Authorization"] = "Bearer " + r.json()["token"]

    @task
    def dashboard(self):
        self.client.get("/api/overview")
