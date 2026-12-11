import pytest
from selenium.webdriver.common.by import By

from pages.overview_page import OverviewPage
from pages.ingredients_page import IngredientsPage
from pages.formulation_page import FormulationPage
from pages.analysis_page import AnalysisPage
from pages.profiler_page import ProfilerPage
from pages.risk_heatmap_page import RiskHeatmapPage
from pages.reaction_predictor_page import ReactionPredictorPage
from pages.lab_workflow_page import LabWorkflowPage
from pages.stock_manager_page import StockManagerPage
from pages.solubility_page import SolubilityPage
from pages.dilution_page import DilutionPage
from pages.buffer_page import BufferPage
from tests.registry_loader import get_cases_by_category

CASES = get_cases_by_category("Forms")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_forms(case, authenticated_driver, live_base_url):
    drv = authenticated_driver
    p = case["params"]
    kind = p["kind"]

    if kind == "ov_search":
        ov = OverviewPage(drv, live_base_url)
        ov.search(p["q"])
        assert ov.row_count() >= p["min_rows"]
    elif kind == "ov_search_haz":
        ov = OverviewPage(drv, live_base_url)
        ov.select_hazard_filter(p["haz"])
        ov.search(p["q"])
        assert ov.row_count() >= 1
    elif kind == "ing_search":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.search_ingredient(p["q"])
        assert p["expected"] in ip.get_detail_name()
    elif kind == "ing_select":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.select_ingredient(p["name"])
        assert ip.get_detail_name() == p["name"]
    elif kind == "form_add":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.add_ingredient(p["name"], p["amt"], p["unit"])
        assert fp.table_row_count() == 1
    elif kind == "analysis_pick":
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        ap.pick_specific_ingredient(p["name"])
        assert "1 ingredients" in drv.find_element(By.CSS_SELECTOR, ".section-lead").text
    elif kind == "analysis_pick2":
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        for nm in p["names"]:
            ap.pick_specific_ingredient(nm)
        assert "2 ingredients" in drv.find_element(By.CSS_SELECTOR, ".section-lead").text
    elif kind == "prof_search":
        pp = ProfilerPage(drv, live_base_url)
        pp.open()
        pp.search(p["q"])
        assert pp.card_count() >= p["min_cards"]
    elif kind == "prof_search_exact":
        pp = ProfilerPage(drv, live_base_url)
        pp.open()
        pp.search(p["q"])
        assert p["q"] in pp.get_card_names()
    elif kind == "hm_lookup":
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        hp.switch_to_lookup()
        hp.lookup_ingredient(p["q"])
        assert hp.risk_card_count() == 1
    elif kind == "hm_topn":
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        hp.set_input_value("#hm-topn", str(p["n"]))
        assert hp.heatmap_row_count() == p["n"]
    elif kind == "rxn_pair":
        rp = ReactionPredictorPage(drv, live_base_url)
        rp.open()
        rp.select_ingredients([p["a"], p["b"]])
        assert len(rp.get_reaction_titles()) >= 1
    elif kind == "wf_select":
        wp = LabWorkflowPage(drv, live_base_url)
        wp.open()
        wp.select_ingredients(p["names"])
        wp.toggle_first_checklist_item()
        assert len(wp.get_step_names()) == len(p["names"])
    elif kind in {"sm_prefill", "sm_manual"}:
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        sp.open_tab("Add / Edit Reagent")
        if kind == "sm_prefill":
            sp.select_dropdown_by_text("#sm-db-pick", p["name"])
            assert drv.find_element(By.ID, "sm-rname").get_attribute("value") == p["name"]
        else:
            sp.select_dropdown_by_text("#sm-db-pick", "Glucose")
            sp.select_dropdown_by_text("#sm-db-pick", "— Enter manually —")
            assert drv.find_element(By.ID, "sm-rname").get_attribute("value") == ""
    elif kind == "sol_pick":
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        sop.select_ingredient(p["name"])
        assert p["mw"] in drv.find_element(By.ID, "sol-mw").get_attribute("value")
    elif kind == "sol_manual":
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        sop.toggle_library_pick()
        assert drv.find_element(By.ID, "sol-mw").get_attribute("value") == "180.16"
    elif kind == "sol_unit":
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        sop.set_concentration(2.0, p["unit"])
        assert len(sop.get_metric_values()) == 3
    elif kind == "sol_vol_unit":
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        sop.set_volume(1.0, p["unit"])
        assert len(sop.get_metric_values()) == 3
    elif kind == "dil_solve":
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        dlp.set_simple_values(p["c1"], p["c1u"], 0, "mL", p["c2"], p["c2u"], p["v2"], "mL")
        assert "Volume to take (V₁)" in dlp.get_metric_values()
    elif kind == "dil_verify":
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        dlp.set_simple_values(10, "M", 1, "mL", 1, "M", 10, "mL")
        assert "Calculated C₂" in dlp.get_metric_values()
    elif kind == "dil_serial_factor":
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        dlp.configure_serial(10, p["steps"], p["factor"], 1.0)
        assert dlp.serial_row_count() == p["steps"]
    elif kind == "dil_serial_custom":
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        dlp.configure_serial(10, p["steps"], "Custom", 1.0)
        dlp.set_input_value("#sd-custom", str(p["custom"]))
        assert dlp.serial_row_count() == p["steps"]
    elif kind == "dil_serial_steps":
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        dlp.configure_serial(10, p["steps"], "1:2", 1.0)
        assert dlp.serial_row_count() == p["steps"]
    elif kind == "buf_sys":
        bp = BufferPage(drv, live_base_url)
        bp.open()
        bp.select_dropdown_by_text("#buf-sys", p["sys"])
        assert bp.get_metric_values()["pKa of system"] == p["pka"]
    elif kind == "buf_scale":
        bp = BufferPage(drv, live_base_url)
        bp.open()
        m1 = float(bp.get_acid_mass_text().split()[0])
        bp.set_input_value("#buf-vol", "200")
        m2 = float(bp.get_acid_mass_text().split()[0])
        assert abs(m2 - 2 * m1) < 0.05
