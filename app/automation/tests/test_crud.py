import time
import pytest
from selenium.webdriver.common.by import By

from config.settings import is_backend_configured
from conftest import mark_blocked, mark_not_applicable
from pages.formulation_page import FormulationPage
from pages.stock_manager_page import StockManagerPage
from tests.registry_loader import get_cases_by_category

CASES = get_cases_by_category("CRUD Operations")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_crud(case, authenticated_driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if case.get("default_status") == "NOT_APPLICABLE":
        mark_not_applicable(case["unsupported_reason"])
    if case.get("default_status") == "BLOCKED":
        mark_blocked(case["unsupported_reason"])
    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("Requires live API_BASE_URL deployment for backend CRUD persistence verification.")

    drv = authenticated_driver
    if kind == "form_create":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.add_ingredient(p["name"], 1.0, "g")
        assert fp.table_row_count() == 1
        assert p["name"] in drv.find_element(By.CSS_SELECTOR, ".data-table").text
    elif kind == "form_clear":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        for _ in range(p["count"]):
            fp.add_ingredient("Ethanol", 1.0, "ml")
        assert fp.table_row_count() == p["count"]
        fp.clear_formulation()
        assert fp.table_row_count() == 0
    elif kind == "stock_create_cleanup":
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        reagent = f"E2E_TMP_{p['suffix']}_{int(time.time())}"
        sp.add_reagent(reagent, "mL", 50, 10)
        try:
            sp.open_tab("Inventory")
            assert reagent in drv.find_element(By.CSS_SELECTOR, ".data-table").text
        finally:
            sp.remove_reagent(reagent)
    elif kind == "stock_usage_cleanup":
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        reagent = f"E2E_USE_{p['suffix']}_{int(time.time())}"
        sp.add_reagent(reagent, "mL", 50, 10)
        try:
            sp.log_usage(reagent, 15, "E2E", "Automated usage check")
            sp.open_tab("Usage Log")
            assert reagent in drv.find_element(By.CSS_SELECTOR, ".data-table").text
        finally:
            sp.remove_reagent(reagent)
