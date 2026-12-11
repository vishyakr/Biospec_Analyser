"""
LabMetrica - Baseline / Load Test (Locust)

Scenario : 100 concurrent virtual users, running for 1 minute
Measures : requests per second (RPS), min / avg / max / p95 response time, failures

Install  : pip install locust
Run      : see the command at the bottom of this file
"""

from locust import HttpUser, task, between


class LabMetricaUser(HttpUser):
    # Each virtual user pauses 1-3 seconds between actions, like a real person
    wait_time = between(1, 3)

    @task(5)
    def load_home_page(self):
        """Main page shell (what every visitor requests first)."""
        with self.client.get("/", name="Home page", catch_response=True) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Unexpected status {resp.status_code}")

    @task(2)
    def health_check(self):
        """Streamlit's built-in health endpoint."""
        with self.client.get("/_stcore/health", name="Health check", catch_response=True) as resp:
            if resp.status_code == 200 and resp.text.strip() == "ok":
                resp.success()
            else:
                resp.failure(f"Health check failed: {resp.status_code}")

    @task(1)
    def host_config(self):
        """Config endpoint the browser calls on page load."""
        self.client.get("/_stcore/host-config", name="Host config")


# ----------------------------------------------------------------------
# HOW TO RUN (copy one of these into Git Bash / terminal)
#
# 1) Test locally first (recommended) - in one terminal run:
#       streamlit run app.py
#    then in a second terminal:
#       locust -f locustfile.py --headless -u 100 -r 10 -t 1m \
#              --host http://localhost:8501 --csv=results --html=report.html
#
# 2) Test the deployed site:
#       locust -f locustfile.py --headless -u 100 -r 10 -t 1m \
#              --host https://YOUR-APP-NAME.streamlit.app --csv=results --html=report.html
#
# Flags:  -u 100  = 100 users     -r 10 = spawn 10 users per second
#         -t 1m   = run for 1 minute
#         --csv / --html = save results for your report
# ----------------------------------------------------------------------
