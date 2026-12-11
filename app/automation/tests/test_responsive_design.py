import pytest
from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_clickable

CASES = get_cases_by_category("Responsive Design")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_responsive_design(case, authenticated_driver, live_base_url):
    p = case["params"]
    bp = BasePage(authenticated_driver, live_base_url)
    bp.set_viewport(p["width"], p["height"])

    if p["width"] <= 820:
        topbar = authenticated_driver.find_element(By.CSS_SELECTOR, ".mobile-topbar")
        assert topbar.is_displayed()
        wait_clickable(authenticated_driver, (By.CSS_SELECTOR, ".hamburger-btn")).click()
        bp.navigate_to(p["page"])
    else:
        bp.navigate_to(p["page"])

    assert not bp.has_horizontal_overflow(), f"Horizontal overflow on {p['viewport']} ({p['page']})"
