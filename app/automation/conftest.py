import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

AUTOMATION_DIR = Path(__file__).resolve().parent
if str(AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(AUTOMATION_DIR))

from config.settings import DATA_DIR, TEST_RESULTS_DIR, Settings, validate_live_base_url  # noqa: E402
from pages.login_page import LoginPage  # noqa: E402
from utils.browser_console import collect_browser_console_logs, format_console_logs  # noqa: E402
from utils.driver_factory import create_driver  # noqa: E402
from utils.logging_manager import get_logger, save_failure_log  # noqa: E402
from utils.screenshot_manager import capture_failure_screenshot  # noqa: E402
from utils.wait_utils import wait_visible  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402

LOGGER = get_logger()


def load_registry() -> list[dict]:
    return json.loads((DATA_DIR / "test_case_registry.json").read_text(encoding="utf-8"))


def mark_blocked(reason: str):
    pytest.skip(f"BLOCKED::{reason}")


def mark_not_applicable(reason: str):
    pytest.skip(f"NOT_APPLICABLE::{reason}")


def _worker_jsonl_path() -> Path:
    worker_id = os.getenv("PYTEST_XDIST_WORKER", "master")
    out_dir = TEST_RESULTS_DIR / "JSON" / "workers"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"{worker_id}.jsonl"


@pytest.fixture(scope="session")
def live_base_url() -> str:
    return validate_live_base_url()


@pytest.fixture(scope="function")
def driver(live_base_url, request):
    drv = None
    try:
        drv = create_driver()
        request.node._selenium_driver = drv
        yield drv
    finally:
        if drv is not None:
            try:
                drv.quit()
            except Exception:
                pass


@pytest.fixture(scope="function")
def authenticated_driver(driver, live_base_url):
    login = LoginPage(driver, live_base_url)
    login.open_root()
    wait_visible(driver, (By.CSS_SELECTOR, "#login-email, .sidebar-nav"))
    if len(driver.find_elements(By.ID, "login-email")) > 0:
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    return driver


@pytest.fixture(scope="function")
def admin_driver(driver, live_base_url):
    login = LoginPage(driver, live_base_url)
    login.open_root()
    wait_visible(driver, (By.CSS_SELECTOR, "#login-email, .sidebar-nav"))
    if len(driver.find_elements(By.ID, "login-email")) > 0:
        login.login_with_email(Settings.ALLOWLISTED_ADMIN_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    return driver


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()

    # Record setup errors/skips or call phase outcomes
    is_terminal_phase = (rep.when == "call") or (rep.when == "setup" and rep.outcome != "passed")
    if not is_terminal_phase:
        return

    case_meta = getattr(item, "callspec", None)
    case_dict = case_meta.params.get("case") if case_meta and "case" in case_meta.params else {}
    test_id = case_dict.get("test_id")
    if not test_id:
        marker = item.get_closest_marker("test_id")
        test_id = marker.args[0] if marker else item.name

    status = "PASSED"
    failure_reason = ""
    error_type = ""
    screenshots: list[str] = []
    console_logs: list[dict] = []

    if rep.skipped:
        msg = str(rep.longrepr[2]) if isinstance(rep.longrepr, tuple) and len(rep.longrepr) > 2 else str(rep.longrepr)
        if "BLOCKED::" in msg:
            status = "BLOCKED"
            failure_reason = msg.split("BLOCKED::", 1)[1].strip()
        elif "NOT_APPLICABLE::" in msg:
            status = "NOT_APPLICABLE"
            failure_reason = msg.split("NOT_APPLICABLE::", 1)[1].strip()
        else:
            status = "SKIPPED"
            failure_reason = msg
    elif rep.failed:
        status = "FAILED"
        failure_reason = str(rep.longreprtext).splitlines()[-1] if rep.longreprtext else "Test failed"
        error_type = type(call.excinfo.value).__name__ if call.excinfo else "Failure"

        drv = getattr(item, "_selenium_driver", None)
        if drv is not None:
            screenshots = capture_failure_screenshot(drv, test_id, case_dict.get("test_name", item.name))
            console_logs = collect_browser_console_logs(drv)
            page_url = ""
            try:
                page_url = drv.current_url
            except Exception:
                page_url = ""
            log_body = (
                f"Test ID: {test_id}\n"
                f"Test Name: {case_dict.get('test_name', item.name)}\n"
                f"Timestamp: {datetime.now(timezone.utc).isoformat()}\n"
                f"Page URL: {page_url}\n"
                f"Exception: {error_type}\n"
                f"Screenshots: {screenshots}\n\n"
                f"--- Browser Console Logs ---\n{format_console_logs(console_logs)}\n\n"
                f"--- Python Stack Trace ---\n{rep.longreprtext}\n"
            )
            save_failure_log(test_id, log_body)
            LOGGER.error("FAILED %s (%s): %s", test_id, error_type, failure_reason)

    record = {
        "test_id": test_id,
        "status": status,
        "duration_sec": round(float(rep.duration), 3),
        "actual_result": (
            case_dict.get("expected_result", "Passed")
            if status == "PASSED"
            else failure_reason
        ),
        "failure_reason": failure_reason if status == "FAILED" else "",
        "error_type": error_type,
        "screenshots": screenshots,
        "console_logs": [f"[{e.get('level')}] {e.get('message')}" for e in console_logs],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    jsonl_path = _worker_jsonl_path()
    with open(jsonl_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
