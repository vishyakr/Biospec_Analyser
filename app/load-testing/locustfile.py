"""
LabMetrica (React + Node.js) - Baseline / Load Test (Locust)

Scenario : 100 concurrent virtual users, spawn rate 10/s, 1 minute continuous run
Target   : Node.js Express API + built React SPA (http://127.0.0.1:3001)
Notes    :
  - Authenticates once per user via POST /api/auth/login (no repeated OAuth calls)
  - Exercises read-only API endpoints & React shell without mutating DB/stock
  - Names static shell requests separately from API endpoints for clean API RPS reporting
"""

import itertools
from locust import HttpUser, task, between


TEST_ACCOUNTS = itertools.cycle([
    "vishyakr@gmail.com",
    "vishalk0062.sse@saveetha.com",
])


class LabMetricaWebUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Simulate initial browser visit + one-time session login."""
        self.email = next(TEST_ACCOUNTS)

        with self.client.get("/", name="Static: React App Shell (/)", catch_response=True) as resp:
            if resp.status_code == 200 and '<div id="root">' in resp.text:
                resp.success()
            else:
                resp.failure(f"App shell failed: HTTP {resp.status_code}")

        with self.client.get(
            "/api/auth/config", name="API: GET /api/auth/config", catch_response=True
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Auth config failed: HTTP {resp.status_code}")

        with self.client.post(
            "/api/auth/login",
            json={"email": self.email},
            name="API: POST /api/auth/login (on_start)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200 and resp.json().get("authenticated") is True:
                resp.success()
            else:
                resp.failure(f"Login failed: HTTP {resp.status_code}")

    @task(4)
    def get_ingredients(self):
        """Fetch master ingredient catalog (Overview, Profiler, Heatmap, Calculators)."""
        with self.client.get(
            "/api/ingredients", name="API: GET /api/ingredients", catch_response=True
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data.get("ingredients"), list) and len(data["ingredients"]) >= 96:
                    resp.success()
                else:
                    resp.failure("Unexpected ingredients payload")
            else:
                resp.failure(f"GET /api/ingredients failed: HTTP {resp.status_code}")

    @task(3)
    def get_stock(self):
        """Fetch laboratory stock inventory and usage log (Stock Manager)."""
        with self.client.get(
            "/api/stock", name="API: GET /api/stock", catch_response=True
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data.get("stock"), list):
                    resp.success()
                else:
                    resp.failure("Unexpected stock payload")
            else:
                resp.failure(f"GET /api/stock failed: HTTP {resp.status_code}")

    @task(2)
    def check_session(self):
        """Verify authenticated session state."""
        with self.client.get(
            "/api/auth/session", name="API: GET /api/auth/session", catch_response=True
        ) as resp:
            if resp.status_code == 200 and resp.json().get("authenticated") is True:
                resp.success()
            else:
                resp.failure(f"GET /api/auth/session failed: HTTP {resp.status_code}")

    @task(2)
    def health_check(self):
        """Poll backend health endpoint."""
        with self.client.get(
            "/api/health", name="API: GET /api/health", catch_response=True
        ) as resp:
            if resp.status_code == 200 and resp.json().get("status") == "ok":
                resp.success()
            else:
                resp.failure(f"GET /api/health failed: HTTP {resp.status_code}")

    @task(1)
    def reload_app_shell(self):
        """Occasional browser refresh of React SPA shell."""
        with self.client.get("/", name="Static: React App Shell (/)", catch_response=True) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"App shell reload failed: HTTP {resp.status_code}")
