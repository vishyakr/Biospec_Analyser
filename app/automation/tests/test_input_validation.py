import pytest
from selenium.webdriver.common.by import By

from config.settings import is_backend_configured
from conftest import mark_blocked
from pages.overview_page import OverviewPage
from pages.ingredients_page import IngredientsPage
from pages.formulation_page import FormulationPage
from pages.profiler_page import ProfilerPage
from pages.risk_heatmap_page import RiskHeatmapPage
from pages.reaction_predictor_page import ReactionPredictorPage
from pages.stock_manager_page import StockManagerPage
from pages.solubility_page import SolubilityPage
from pages.dilution_page import DilutionPage
from pages.buffer_page import BufferPage
from tests.registry_loader import get_cases_by_category

CASES = get_cases_by_category("Input Validation")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_input_validation(case, authenticated_driver, live_base_url):
    drv = authenticated_driver
    p = case["params"]
    kind = p["kind"]

    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("Requires live API_BASE_URL deployment for stock over-deduction validation.")

    if kind in {"form_min", "form_decimal"}:
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.set_input_value("#form-amount", p["val"])
        val = float(drv.find_element(By.ID, "form-amount").get_attribute("value"))
        assert val >= 0.1
    elif kind.startswith("sol_"):
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        if kind in {"sol_mw_clamp", "sol_mw_large"}:
            sop.set_input_value("#sol-mw", p["val"])
            assert float(drv.find_element(By.ID, "sol-mw").get_attribute("value")) >= 1.0
        elif kind in {"sol_purity_max", "sol_purity_min"}:
            sop.set_input_value("#sol-purity", p["val"])
            pv = float(drv.find_element(By.ID, "sol-purity").get_attribute("value"))
            assert 1.0 <= pv <= 100.0
        elif kind in {"sol_conc_min", "sol_decimal"}:
            sop.set_input_value("#sol-conc", p["val"])
            assert float(drv.find_element(By.ID, "sol-conc").get_attribute("value")) >= 0.0001
        elif kind in {"sol_vol_min", "sol_large_vol"}:
            sop.set_input_value("#sol-vol", p["val"])
            assert float(drv.find_element(By.ID, "sol-vol").get_attribute("value")) >= 0.001
            assert "NaN" not in drv.page_source
    elif kind.startswith("dil_"):
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        if kind == "dil_c1_neg":
            dlp.set_input_value("#c1v", p["val"])
            assert float(drv.find_element(By.ID, "c1v").get_attribute("value")) >= 0.0
        elif kind == "dil_c2_gt_c1":
            dlp.set_simple_values(1, "mM", 0, "mL", 10, "mM", 100, "mL")
            assert any("Target concentration is higher" in a for a in dlp.get_alerts())
        elif kind == "dil_zero_c1":
            dlp.set_simple_values(0, "M", 0, "mL", 1, "mM", 100, "mL")
            assert any("Fill in C" in a for a in dlp.get_alerts())
        elif kind == "dil_zero_v2":
            dlp.set_simple_values(10, "M", 0, "mL", 1, "mM", 0, "mL")
            assert any("Fill in C" in a for a in dlp.get_alerts())
        elif kind == "dil_nanomolar":
            dlp.set_simple_values(1, "mM", 0, "mL", 1, "nM", 100, "mL")
            assert "NaN" not in drv.page_source
        elif kind in {"dil_steps_min", "dil_steps_max"}:
            dlp.configure_serial(10, 6, "1:2", 1.0)
            dlp.set_input_value("#sd-steps", p["val"])
            assert 2 <= dlp.serial_row_count() <= 12
        elif kind == "dil_vol_min":
            dlp.configure_serial(10, 4, "1:2", 0)
            assert float(drv.find_element(By.ID, "sd-vol").get_attribute("value")) >= 0.01
        elif kind == "dil_custom_min":
            dlp.configure_serial(10, 4, "Custom", 1.0)
            dlp.set_input_value("#sd-custom", p["val"])
            assert float(drv.find_element(By.ID, "sd-custom").get_attribute("value")) >= 1.01
    elif kind.startswith("buf_"):
        bp = BufferPage(drv, live_base_url)
        bp.open()
        if kind in {"buf_conc_min", "buf_conc_max"}:
            bp.set_input_value("#buf-conc", p["val"])
            cv = float(drv.find_element(By.ID, "buf-conc").get_attribute("value"))
            assert 1.0 <= cv <= 2000.0
        elif kind in {"buf_vol_min", "buf_vol_max"}:
            bp.set_input_value("#buf-vol", p["val"])
            vv = float(drv.find_element(By.ID, "buf-vol").get_attribute("value"))
            assert 1.0 <= vv <= 5000.0
        elif kind == "buf_low_cap":
            bp.configure("Tris-HCl (pH 7.0 – 9.0)", 7.0, 100, 100)
            assert "Poor" in bp.get_metric_values()["Buffer capacity"]
        elif kind == "buf_good_cap":
            bp.configure("Phosphate (pH 5.8 – 8.0)", 7.2, 100, 100)
            assert bp.get_metric_values()["Buffer capacity"] == "Good"
    elif kind.startswith("sm_"):
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        if kind == "sm_blank_name":
            sp.open_tab("Add / Edit Reagent")
            drv.find_element(By.XPATH, "//button[contains(., 'Add to inventory')]").click()
            assert any("required" in a.lower() for a in sp.get_alerts())
        elif kind == "sm_neg_stock":
            sp.open_tab("Add / Edit Reagent")
            sp.set_input_value("#sm-rstock", "-5")
            assert float(drv.find_element(By.ID, "sm-rstock").get_attribute("value")) >= 0.0
        elif kind == "sm_neg_thresh":
            sp.open_tab("Add / Edit Reagent")
            sp.set_input_value("#sm-rthresh", "-5")
            assert float(drv.find_element(By.ID, "sm-rthresh").get_attribute("value")) >= 0.0
        elif kind == "sm_usage_min":
            sp.open_tab("Log Usage")
            sp.set_input_value("#sm-use-amt", "0")
            assert float(drv.find_element(By.ID, "sm-use-amt").get_attribute("value")) >= 0.01
        elif kind == "sm_over_deduct":
            sp.log_usage("Ethanol", 999999, "E2E", "Over-deduct test")
            assert any("Cannot deduct" in a for a in sp.get_alerts())
    elif kind.startswith("ov_"):
        ov = OverviewPage(drv, live_base_url)
        ov.search(p["q"])
        assert ov.row_count() == (96 if kind == "ov_spaces" else 0)
    elif kind == "ing_no_match":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.search_ingredient(p["q"])
        assert any("No ingredients found" in a for a in ip.get_alerts())
    elif kind == "prof_special":
        pp = ProfilerPage(drv, live_base_url)
        pp.open()
        pp.search(p["q"])
        assert any("No ingredient found" in a for a in pp.get_alerts())
    elif kind == "hm_empty_filter":
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        drv.find_element(By.CSS_SELECTOR, ".multiselect-clear").click()
        assert any("No data to display" in a for a in hp.get_alerts())
    elif kind == "hm_unknown_lookup":
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        hp.switch_to_lookup()
        hp.lookup_ingredient(p["q"])
        assert any("No ingredient found" in a for a in hp.get_alerts())
    elif kind == "rxn_one_only":
        rp = ReactionPredictorPage(drv, live_base_url)
        rp.open()
        rp.select_ingredients(["Ethanol"])
        assert len(drv.find_elements(By.CSS_SELECTOR, ".empty-hero")) == 1
    elif kind == "rxn_unreactive":
        rp = ReactionPredictorPage(drv, live_base_url)
        rp.open()
        rp.select_ingredients(["Ethanol", "Glucose"])
        assert any("No known direct reactions" in a for a in rp.get_alerts())
