import pytest
from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible, wait_document_ready

CASES = get_cases_by_category("Navigation")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_navigation(case, authenticated_driver, live_base_url):
    p = case["params"]
    kind = p["kind"]
    bp = BasePage(authenticated_driver, live_base_url)

    if kind == "sidebar_nav":
        bp.navigate_to(p["page"])
        assert bp.get_active_nav_name() == p["page"]
        assert f"#/{p['slug']}" in authenticated_driver.current_url
    elif kind == "direct_hash_refresh":
        bp.open_hash(p["slug"])
        wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert bp.get_active_nav_name() == p["page"]
        authenticated_driver.refresh()
        wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".sidebar-nav"))
        assert bp.get_active_nav_name() == p["page"]
    elif kind == "back_forward":
        bp.navigate_to("Buffer Calculator")
        assert bp.get_active_nav_name() == "Buffer Calculator"
        authenticated_driver.back()
        wait_document_ready(authenticated_driver)
        assert bp.get_active_nav_name() == "Overview"
    elif kind == "back_forward_fwd":
        bp.navigate_to("Buffer Calculator")
        authenticated_driver.back()
        wait_document_ready(authenticated_driver)
        authenticated_driver.forward()
        wait_document_ready(authenticated_driver)
        assert bp.get_active_nav_name() == "Buffer Calculator"
    elif kind == "unknown_route":
        bp.open_hash(p["slug"])
        assert "Page Not Found" in bp.get_page_heading()
    elif kind == "recover_unknown":
        bp.open_hash("nonexistent-route")
        authenticated_driver.find_element(By.XPATH, "//button[contains(., 'Return to Overview')]").click()
        assert bp.get_active_nav_name() == "Overview"
    elif kind == "subpath_404":
        authenticated_driver.get(f"{live_base_url}missing-subpath-check")
        wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".sidebar-nav, #login-email"))
    elif kind == "quick_action":
        bp.click_quick_add_ingredient()
        assert any("Feature coming soon" in a for a in bp.get_alerts())
    elif kind == "sidebar_meta":
        txt = authenticated_driver.find_element(By.CSS_SELECTOR, ".sidebar").text
        assert "LABMETRICA" in txt and "ANALYSER V0.1" in txt and "BIO-01" in txt
