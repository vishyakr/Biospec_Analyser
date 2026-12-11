import tempfile
from pathlib import Path
import pytest
import requests
from selenium.webdriver.common.by import By

from config.settings import Settings, is_backend_configured
from conftest import mark_blocked
from pages.base_page import BasePage
from pages.datasets_page import DatasetsPage
from pages.dilution_page import DilutionPage
from pages.ingredients_page import IngredientsPage
from pages.login_page import LoginPage
from pages.overview_page import OverviewPage
from pages.profiler_page import ProfilerPage
from pages.reaction_predictor_page import ReactionPredictorPage
from pages.risk_heatmap_page import RiskHeatmapPage
from pages.solubility_page import SolubilityPage
from pages.stock_manager_page import StockManagerPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("Error Handling")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_error_handling(case, driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("Requires live API_BASE_URL deployment for backend API error checks.")

    if kind == "err_api_404":
        r = requests.get(f"{Settings.API_BASE_URL}/api/nonexistent-endpoint", timeout=10)
        assert r.status_code in {404, 200}
        return
    if kind == "err_merge_empty":
        r = requests.post(f"{Settings.API_BASE_URL}/api/ingredients/merge", json={"rows": []}, timeout=10)
        assert r.status_code == 400
        return
    if kind == "err_stock_dup":
        r = requests.post(f"{Settings.API_BASE_URL}/api/stock", json={"name": "Ethanol", "unit": "mL", "stock": 10, "threshold": 5}, timeout=10)
        assert r.status_code == 409
        return
    if kind == "err_usage_missing":
        r = requests.post(f"{Settings.API_BASE_URL}/api/stock/usage", json={"name": "NO_SUCH_REAGENT_XYZ", "amount": 1}, timeout=10)
        assert r.status_code == 404
        return
    if kind == "err_usage_neg":
        r = requests.post(f"{Settings.API_BASE_URL}/api/stock/usage", json={"name": "Ethanol", "amount": -5}, timeout=10)
        assert r.status_code == 400
        return

    login = LoginPage(driver, live_base_url)
    login.open_root()

    if kind == "err_unauth_login":
        login.login_with_email("denied@example.com")
        assert "doesn't have access" in login.get_error_message()
        return

    login.login_with_email(Settings.ALLOWLISTED_TEST_EMAIL)
    wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))

    if kind == "err_ov_empty":
        ov = OverviewPage(driver, live_base_url)
        ov.search("ZZZ_NO_MATCH")
        assert ov.row_count() == 0
    elif kind == "err_ing_empty":
        ip = IngredientsPage(driver, live_base_url)
        ip.open()
        ip.search_ingredient("ZZZ_NO_MATCH")
        assert any("No ingredients found" in a for a in ip.get_alerts())
    elif kind == "err_prof_empty":
        pp = ProfilerPage(driver, live_base_url)
        pp.open()
        pp.search("ZZZ_NO_MATCH")
        assert any("No ingredient found" in a for a in pp.get_alerts())
    elif kind == "err_hm_empty":
        hp = RiskHeatmapPage(driver, live_base_url)
        hp.open()
        driver.find_element(By.CSS_SELECTOR, ".multiselect-clear").click()
        assert any("No data to display" in a for a in hp.get_alerts())
    elif kind == "err_hm_lookup_empty":
        hp = RiskHeatmapPage(driver, live_base_url)
        hp.open()
        hp.switch_to_lookup()
        hp.lookup_ingredient("ZZZ_NO_MATCH")
        assert any("No ingredient found" in a for a in hp.get_alerts())
    elif kind == "err_rxn_none":
        rp = ReactionPredictorPage(driver, live_base_url)
        rp.open()
        rp.select_ingredients(["Ethanol", "Glucose"])
        assert any("No known direct reactions" in a for a in rp.get_alerts())
    elif kind == "err_dil_high_c2":
        dlp = DilutionPage(driver, live_base_url)
        dlp.open()
        dlp.set_simple_values(1, "mM", 0, "mL", 50, "mM", 100, "mL")
        assert any("Target concentration is higher" in a for a in dlp.get_alerts())
    elif kind == "err_sol_exceeded":
        sop = SolubilityPage(driver, live_base_url)
        sop.open()
        sop.select_ingredient("Folic Acid")
        sop.set_concentration(1.0, "M (mol/L)")
        assert any("Solubility limit exceeded" in a for a in sop.get_alerts())
    elif kind == "err_sm_blank":
        sp = StockManagerPage(driver, live_base_url)
        sp.open()
        sp.open_tab("Add / Edit Reagent")
        driver.find_element(By.XPATH, "//button[contains(., 'Add to inventory')]").click()
        assert any("required" in a.lower() for a in sp.get_alerts())
    elif kind == "err_backend_fallback":
        ov = OverviewPage(driver, live_base_url)
        assert ov.row_count() == 96
    elif kind in {"err_csv_missing_cols", "err_csv_empty", "err_csv_header_only"}:
        dp = DatasetsPage(driver, live_base_url)
        dp.open()
        content = (
            "name,formula\nEthanol,C2H5OH\n"
            if kind == "err_csv_missing_cols"
            else ("" if kind == "err_csv_empty" else "name,formula,mw,ph,qty,purity,cas,hazard\n")
        )
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        try:
            dp.upload_csv_file(tmp_path)
            if kind == "err_csv_header_only":
                wait_visible(driver, (By.CSS_SELECTOR, ".alert-banner"))
                assert any("0 ingredients found" in a for a in dp.get_alerts())
            else:
                wait_visible(driver, (By.CSS_SELECTOR, ".alert-banner--error"))
                assert len(driver.find_elements(By.CSS_SELECTOR, ".alert-banner--error")) >= 1
        finally:
            tmp_path.unlink(missing_ok=True)
    elif kind == "err_route_recover":
        bp = BasePage(driver, live_base_url)
        bp.open_hash("broken-route-xyz")
        driver.find_element(By.XPATH, "//button[contains(., 'Return to Overview')]").click()
        assert bp.get_active_nav_name() == "Overview"
