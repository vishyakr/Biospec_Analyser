import pytest
from selenium.webdriver.common.by import By

from config.settings import Settings
from conftest import mark_not_applicable
from pages.base_page import BasePage
from pages.login_page import LoginPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("Authorization")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_authorization(case, driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if case.get("default_status") == "NOT_APPLICABLE":
        mark_not_applicable(case["unsupported_reason"])

    login = LoginPage(driver, live_base_url)
    login.open_root()

    if kind == "std_page":
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        bp = BasePage(driver, live_base_url)
        bp.navigate_to(p["page"])
        assert bp.get_active_nav_name() == p["page"]
    elif kind == "admin_page":
        login.login_with_email(Settings.ALLOWLISTED_ADMIN_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        bp = BasePage(driver, live_base_url)
        bp.navigate_to(p["page"])
        assert bp.get_active_nav_name() == p["page"]
    elif kind == "admin_badge":
        login.login_with_email(Settings.ALLOWLISTED_ADMIN_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        badges = driver.find_elements(
            By.CSS_SELECTOR, f"button[data-nav-page='{p['page']}'] .admin-tag"
        )
        assert len(badges) == 1 and badges[0].text.strip() == "ADMIN"
    elif kind == "no_admin_badge":
        login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
        wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        badges = driver.find_elements(
            By.CSS_SELECTOR, f"button[data-nav-page='{p['page']}'] .admin-tag"
        )
        assert len(badges) == 0
    elif kind == "deny_email":
        login.login_with_email(p["email"])
        assert "doesn't have access" in login.get_error_message()
        assert len(driver.find_elements(By.CSS_SELECTOR, ".sidebar-nav")) == 0
