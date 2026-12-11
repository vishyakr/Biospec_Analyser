import pytest
import requests
from selenium.webdriver.common.by import By

from config.settings import Settings, is_backend_configured
from conftest import mark_blocked, mark_not_applicable
from pages.login_page import LoginPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("Authentication")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_authentication(case, driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if case.get("default_status") == "NOT_APPLICABLE":
        mark_not_applicable(case["unsupported_reason"])
    if case.get("default_status") == "BLOCKED":
        mark_blocked(case["unsupported_reason"])
    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("API_BASE_URL is not configured; backend authentication endpoint cannot be verified.")
    if p.get("requires_oauth") and not (Settings.GOOGLE_TEST_USER and is_backend_configured()):
        mark_blocked("Google OAuth test configuration / API_BASE_URL not configured.")

    login = LoginPage(driver, live_base_url)

    if kind == "login_render":
        login.open_root()
        assert login.is_loaded()
        assert "Labmetrica" in driver.page_source
    elif kind == "login_submit_btn":
        login.open_root()
        assert driver.find_element(*login.SUBMIT_BTN).is_enabled()
    elif kind == "login_chips":
        login.open_root()
        chips = driver.find_elements(By.CSS_SELECTOR, ".chip-btn")
        assert len(chips) >= 2
    elif kind == "login_empty_email":
        login.open_root()
        driver.find_element(*login.SUBMIT_BTN).click()
        assert login.is_loaded()
    elif kind == "login_malformed_email":
        login.open_root()
        login.login_with_email(p["email"])
        assert login.is_loaded()
    elif kind == "login_valid":
        login.open_root()
        login.login_with_email(p["email"])
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    elif kind == "login_chip_click":
        login.open_root()
        login.click_quick_login_chip(p["email"])
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    elif kind == "login_denied":
        login.open_root()
        login.login_with_email(p["email"])
        err = login.get_error_message()
        assert "access" in err.lower()
    elif kind == "logout_flow":
        login.open_root()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        login.logout()
        assert login.is_loaded()
    elif kind == "session_refresh":
        login.open_root()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        driver.refresh()
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    elif kind == "logout_refresh":
        login.open_root()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        login.logout()
        driver.refresh()
        assert login.is_loaded()
    elif kind == "auth_error_query":
        driver.get(f"{live_base_url}?auth_error=unauthorized")
        assert "doesn't have access" in login.get_error_message()
    elif kind == "oauth_btn_visibility":
        login.open_root()
        has_btn = login.has_google_oauth_button()
        if is_backend_configured():
            cfg = requests.get(f"{Settings.API_BASE_URL}/api/auth/config", timeout=10).json()
            assert has_btn == bool(cfg.get("googleOAuthConfigured"))
        else:
            assert has_btn is False
    elif kind == "login_error_recovery":
        login.open_root()
        login.login_with_email("denied@example.com")
        assert login.get_error_message()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    elif kind == "sidebar_user_email":
        login.open_root()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert Settings.ALLOWLISTED_TEST_EMAIL in login.get_sidebar_status_text()
    elif kind == "sidebar_status":
        login.open_root()
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        st = login.get_sidebar_status_text()
        assert ("ONLINE" in st) or ("LOCAL MODE" in st)
    elif kind == "api_auth_config":
        r = requests.get(f"{Settings.API_BASE_URL}/api/auth/config", timeout=10)
        assert r.status_code == 200
        assert "googleOAuthConfigured" in r.json()
    elif kind == "api_auth_anon":
        r = requests.get(f"{Settings.API_BASE_URL}/api/auth/session", timeout=10)
        assert r.status_code == 200 and r.json().get("authenticated") is False
    elif kind == "api_auth_missing_email":
        r = requests.post(f"{Settings.API_BASE_URL}/api/auth/login", json={}, timeout=10)
        assert r.status_code == 400
    elif kind == "api_auth_forbidden":
        r = requests.post(f"{Settings.API_BASE_URL}/api/auth/login", json={"email": "bad@example.com"}, timeout=10)
        assert r.status_code == 403
    elif kind == "api_auth_cookie":
        r = requests.post(f"{Settings.API_BASE_URL}/api/auth/login", json={"email": Settings.ALLOWLISTED_TEST_EMAIL}, timeout=10)
        assert r.status_code == 200
        assert "labmetrica_sid" in r.cookies
    elif kind == "api_auth_logout":
        s = requests.Session()
        s.post(f"{Settings.API_BASE_URL}/api/auth/login", json={"email": Settings.ALLOWLISTED_TEST_EMAIL}, timeout=10)
        r = s.post(f"{Settings.API_BASE_URL}/api/auth/logout", timeout=10)
        assert r.status_code == 200 and r.json().get("authenticated") is False
    elif kind == "oauth_redirect":
        r = requests.get(f"{Settings.API_BASE_URL}/api/auth/google", allow_redirects=False, timeout=10)
        assert r.status_code in {302, 501}
    elif kind == "oauth_bad_state":
        r = requests.get(f"{Settings.API_BASE_URL}/api/auth/google/callback?code=abc", timeout=10)
        assert r.status_code == 400
    elif kind == "oauth_forged_state":
        r = requests.get(f"{Settings.API_BASE_URL}/api/auth/google/callback?code=abc&state=forged", timeout=10)
        assert r.status_code == 400
