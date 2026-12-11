import pytest
import requests
from selenium.webdriver.common.by import By

from config.settings import Settings, is_backend_configured
from conftest import mark_blocked, mark_not_applicable
from pages.base_page import BasePage
from pages.login_page import LoginPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("Session Management")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_session_management(case, driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if case.get("default_status") == "NOT_APPLICABLE":
        mark_not_applicable(case["unsupported_reason"])
    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("Requires live API_BASE_URL deployment for server session checks.")

    login = LoginPage(driver, live_base_url)
    login.open_root()

    if kind == "sess_corrupt_storage":
        driver.execute_script("localStorage.setItem('labmetrica_user', '{corrupt_json');")
        driver.refresh()
        assert login.is_loaded()
        return

    login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
    wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    bp = BasePage(driver, live_base_url)

    if kind == "sess_persist_page":
        bp.navigate_to(p["page"])
        driver.refresh()
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert bp.get_active_nav_name() == p["page"]
    elif kind == "sess_logout":
        bp.logout()
        assert login.is_loaded()
    elif kind == "sess_logout_refresh":
        bp.logout()
        driver.refresh()
        assert login.is_loaded()
    elif kind == "sess_logout_deeplink":
        bp.logout()
        bp.open_hash("stock-manager")
        assert login.is_loaded()
    elif kind == "sess_switch_user":
        bp.logout()
        login.login_with_email(Settings.ALLOWLISTED_ADMIN_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert len(driver.find_elements(By.CSS_SELECTOR, ".admin-tag")) >= 1
    elif kind == "sess_switch_user_back":
        bp.logout()
        login.login_with_email(Settings.ALLOWLISTED_ADMIN_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        bp.logout()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert len(driver.find_elements(By.CSS_SELECTOR, ".admin-tag")) == 0
    elif kind == "sess_multi_tab":
        driver.execute_script(f"window.open('{live_base_url}', '_blank');")
        driver.switch_to.window(driver.window_handles[1])
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    elif kind == "sess_multi_tab_logout":
        driver.execute_script(f"window.open('{live_base_url}', '_blank');")
        bp.logout()
        driver.switch_to.window(driver.window_handles[1])
        driver.refresh()
        assert login.is_loaded()
    elif kind == "sess_email_display":
        assert Settings.ALLOWLISTED_TEST_EMAIL in bp.get_sidebar_status_text()
    elif kind == "sess_cleared_storage":
        driver.execute_script("localStorage.clear();")
        driver.delete_all_cookies()
        driver.refresh()
        assert login.is_loaded()
    elif kind == "sess_clean_logout":
        bp.logout()
        assert login.is_loaded()
    elif kind == "sess_api_check":
        s = requests.Session()
        s.post(f"{Settings.API_BASE_URL}/api/auth/login", json={"email": Settings.ALLOWLISTED_TEST_EMAIL}, timeout=10)
        r = s.get(f"{Settings.API_BASE_URL}/api/auth/session", timeout=10)
        assert r.status_code == 200 and r.json().get("authenticated") is True
    elif kind == "sess_api_logout":
        s = requests.Session()
        s.post(f"{Settings.API_BASE_URL}/api/auth/login", json={"email": Settings.ALLOWLISTED_TEST_EMAIL}, timeout=10)
        s.post(f"{Settings.API_BASE_URL}/api/auth/logout", timeout=10)
        r = s.get(f"{Settings.API_BASE_URL}/api/auth/session", timeout=10)
        assert r.status_code == 200 and r.json().get("authenticated") is False
