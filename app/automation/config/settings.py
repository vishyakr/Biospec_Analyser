import os
from pathlib import Path
from urllib.parse import urlparse

AUTOMATION_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = AUTOMATION_DIR / "data"
REPORTS_DIR = AUTOMATION_DIR / "reports"
SCREENSHOTS_DIR = AUTOMATION_DIR / "screenshots"
LOGS_DIR = AUTOMATION_DIR / "logs"
DRIVERS_DIR = AUTOMATION_DIR / "drivers"
TEST_RESULTS_DIR = AUTOMATION_DIR / "Test Results"


class Settings:
    BASE_URL: str = os.getenv("BASE_URL", "").strip()
    API_BASE_URL: str = os.getenv("API_BASE_URL", "").strip().rstrip("/")
    HEADLESS: bool = os.getenv("HEADLESS", "true").strip().lower() in {"1", "true", "yes"}
    BROWSER: str = os.getenv("BROWSER", "chrome").strip().lower()
    WORKERS: str = os.getenv("WORKERS", "4").strip()
    TEST_ENV: str = os.getenv("TEST_ENV", "ci").strip().lower()
    ALLOW_LOCALHOST: bool = os.getenv("ALLOW_LOCALHOST", "false").strip().lower() in {"1", "true", "yes"}

    GOOGLE_TEST_USER: str = os.getenv("GOOGLE_TEST_USER", "").strip()
    GOOGLE_TEST_PASSWORD: str = os.getenv("GOOGLE_TEST_PASSWORD", "").strip()
    ALLOWLISTED_TEST_EMAIL: str = os.getenv("ALLOWLISTED_TEST_EMAIL", "vishyakr@gmail.com").strip()
    ALLOWLISTED_ADMIN_EMAIL: str = os.getenv(
        "ALLOWLISTED_ADMIN_EMAIL", "vishalk0062.sse@saveetha.com"
    ).strip()

    EXPLICIT_WAIT_SEC: int = int(os.getenv("EXPLICIT_WAIT_SEC", "15"))
    PAGE_LOAD_TIMEOUT_SEC: int = int(os.getenv("PAGE_LOAD_TIMEOUT_SEC", "30"))
    PERF_NAV_THRESHOLD_MS: int = int(os.getenv("PERF_NAV_THRESHOLD_MS", "5000"))
    PERF_API_THRESHOLD_MS: int = int(os.getenv("PERF_API_THRESHOLD_MS", "2000"))

    EXECUTION_ID: str = os.getenv("EXECUTION_ID", "local-manual")
    COMMIT_SHA: str = os.getenv("COMMIT_SHA", "unknown")
    BRANCH_NAME: str = os.getenv("BRANCH_NAME", "unknown")
    BUILD_STATUS: str = os.getenv("BUILD_STATUS", "UNKNOWN")
    STATIC_STATUS: str = os.getenv("STATIC_STATUS", "UNKNOWN")
    DEPLOY_STATUS: str = os.getenv("DEPLOY_STATUS", "UNKNOWN")
    VERIFY_STATUS: str = os.getenv("VERIFY_STATUS", "UNKNOWN")
    EXEC_TIMESTAMP: str = os.getenv("EXEC_TIMESTAMP", "")


def validate_live_base_url(
    url: str | None = None,
    allow_localhost: bool | None = None,
) -> str:
    """Validate BASE_URL; permits localhost only when TEST_ENV=local or ALLOW_LOCALHOST=true."""
    target = (url if url is not None else Settings.BASE_URL).strip()
    if not target:
        raise RuntimeError(
            "BASE_URL is not set. Configure BASE_URL (e.g. https://<user>.github.io/<repo>/ for CI "
            "or http://localhost:5173/ with TEST_ENV=local) before running Selenium."
        )
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise RuntimeError(f"Invalid BASE_URL '{target}'. Must include http(s):// and hostname.")
    host = (parsed.hostname or "").lower()
    local_permitted = (
        allow_localhost
        if allow_localhost is not None
        else (Settings.TEST_ENV == "local" or Settings.ALLOW_LOCALHOST)
    )
    if not local_permitted and (
        host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local")
    ):
        raise RuntimeError(
            f"Prohibited BASE_URL '{target}': CI mode requires a live remote URL. "
            "Set TEST_ENV=local (or ALLOW_LOCALHOST=true) for local Selenium runs."
        )
    return target if target.endswith("/") else f"{target}/"


def is_backend_configured() -> bool:
    return bool(Settings.API_BASE_URL)
