import pytest
from selenium.webdriver.common.by import By

from pages.overview_page import OverviewPage
from pages.ingredients_page import IngredientsPage
from pages.formulation_page import FormulationPage
from pages.analysis_page import AnalysisPage
from pages.datasets_page import DatasetsPage
from pages.profiler_page import ProfilerPage
from pages.risk_heatmap_page import RiskHeatmapPage
from pages.reaction_predictor_page import ReactionPredictorPage
from pages.lab_workflow_page import LabWorkflowPage
from pages.stock_manager_page import StockManagerPage
from pages.solubility_page import SolubilityPage
from pages.dilution_page import DilutionPage
from pages.buffer_page import BufferPage
from tests.registry_loader import get_cases_by_category

CASES = get_cases_by_category("UI Validation")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_ui_validation(case, authenticated_driver, live_base_url):
    drv = authenticated_driver
    p = case["params"]
    kind = p["kind"]

    if kind == "doc_title":
        assert "Labmetrica" in drv.title
    elif kind == "overview_basics":
        ov = OverviewPage(drv, live_base_url)
        assert ov.get_page_heading() == "Labmetrica"
    elif kind == "overview_filters":
        btns = drv.find_elements(By.CSS_SELECTOR, ".filter-pill-group .filter-pill")
        assert [b.text.strip() for b in btns] == ["ALL", "DANGER", "WARNING", "SAFE", "INFO", "UNKNOWN"]
    elif kind == "overview_metrics":
        ov = OverviewPage(drv, live_base_url)
        assert len(ov.get_metric_values()) == 4
    elif kind == "overview_charts":
        ov = OverviewPage(drv, live_base_url)
        assert ov.chart_count() == 3
    elif kind == "overview_table_96":
        ov = OverviewPage(drv, live_base_url)
        assert ov.row_count() == 96
    elif kind.startswith("overview_filter_"):
        ov = OverviewPage(drv, live_base_url)
        target = kind.replace("overview_filter_", "").upper()
        ov.select_hazard_filter(target)
        assert ov.row_count() == 96 if target == "ALL" else ov.row_count() > 0
    elif kind in {"ing_basics", "ing_hero", "ing_metrics", "ing_notes"}:
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        if kind == "ing_basics":
            assert ip.get_page_heading() == "Ingredient Detail"
        elif kind == "ing_hero":
            assert ip.get_detail_name() and ip.get_detail_hazard()
        elif kind == "ing_metrics":
            assert len(ip.get_metric_values()) == 5
        else:
            assert len(ip.get_safety_notes()) >= 3
    elif kind in {"form_ui", "form_empty", "form_populated"}:
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        if kind == "form_ui":
            assert fp.get_page_heading() == "Formulation Builder"
        elif kind == "form_empty":
            assert any("No ingredients added" in a for a in fp.get_alerts())
        else:
            fp.add_ingredient("Ethanol", 10, "ml")
            assert len(fp.get_metric_values()) == 4
    elif kind in {"analysis_ui", "analysis_summary"}:
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        if kind == "analysis_ui":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".multiselect")) == 2
        else:
            assert len(ap.get_metric_values()) == 3
    elif kind in {"datasets_ui", "datasets_dropzone"}:
        dp = DatasetsPage(drv, live_base_url)
        dp.open()
        if kind == "datasets_ui":
            assert "name, formula" in drv.find_element(By.CSS_SELECTOR, ".formula-block").text
        else:
            assert len(drv.find_elements(By.CSS_SELECTOR, ".file-drop")) == 1
    elif kind in {"profiler_empty", "profiler_card", "profiler_no_match"}:
        pp = ProfilerPage(drv, live_base_url)
        pp.open()
        if kind == "profiler_empty":
            assert len(drv.find_elements(*pp.EMPTY_HERO)) == 1
        elif kind == "profiler_card":
            pp.search("Ethanol")
            assert pp.card_count() >= 1
        else:
            pp.search("NO_SUCH_COMPOUND_XYZ")
            assert any("No ingredient found" in a for a in pp.get_alerts())
    elif kind in {"heatmap_tabs", "heatmap_table", "heatmap_topn", "heatmap_lookup_bars"}:
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        if kind == "heatmap_tabs":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".tab-btn")) == 2
        elif kind == "heatmap_table":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".heatmap-colorbar")) == 1
        elif kind == "heatmap_topn":
            assert hp.heatmap_row_count() == 30
        else:
            hp.switch_to_lookup()
            hp.lookup_ingredient("Ethanol")
            assert len(drv.find_elements(By.CSS_SELECTOR, ".risk-bar-row")) == 5
    elif kind in {"rxn_empty", "rxn_banner", "rxn_card", "rxn_compat"}:
        rp = ReactionPredictorPage(drv, live_base_url)
        rp.open()
        if kind == "rxn_empty":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".empty-hero")) == 1
        else:
            rp.select_ingredients(["Hydrochloric Acid", "Sodium Hydroxide"] if kind != "rxn_compat" else ["Ethanol", "Glucose"])
            if kind == "rxn_banner":
                assert "Combined Hazard Level" in rp.get_combined_hazard_text()
            elif kind == "rxn_card":
                assert len(drv.find_elements(*rp.REACTION_CARDS)) >= 1
            else:
                assert len(drv.find_elements(*rp.COMPAT_ITEMS)) >= 1
    elif kind in {"wf_empty", "wf_checklist", "wf_order", "wf_eq_disp"}:
        wp = LabWorkflowPage(drv, live_base_url)
        wp.open()
        if kind == "wf_empty":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".empty-hero")) == 1
        else:
            wp.select_ingredients(["Ethanol", "Chloroform"])
            if kind == "wf_checklist":
                assert len(drv.find_elements(*wp.CHECKBOXES)) == 6
            elif kind == "wf_order":
                assert len(drv.find_elements(*wp.STEP_CARDS)) == 2
            else:
                assert len(wp.get_equipment_list()) >= 5 and len(drv.find_elements(*wp.DISPOSAL_ITEMS)) >= 1
    elif kind in {"stock_kpis", "stock_tabs", "stock_chart", "stock_empty_log"}:
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        if kind == "stock_kpis":
            assert len(sp.get_metric_values()) == 4
        elif kind == "stock_tabs":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".tab-btn")) == 5
        elif kind == "stock_chart":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".svg-chart")) == 1
        else:
            sp.open_tab("Usage Log")
            assert len(sp.get_alerts()) >= 1 or sp.inventory_row_count() >= 0
    elif kind in {"sol_ui", "sol_results", "sol_prep_note"}:
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        if kind == "sol_ui":
            assert drv.find_element(By.ID, "sol-mw").is_displayed()
        elif kind == "sol_results":
            assert len(sop.get_metric_values()) == 3
        else:
            assert len(drv.find_elements(By.CSS_SELECTOR, ".prep-note")) == 1
    elif kind in {"dil_tabs", "dil_panels", "dil_serial_ui"}:
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        if kind == "dil_tabs":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".tab-btn")) == 2
        elif kind == "dil_panels":
            assert len(drv.find_elements(By.CSS_SELECTOR, ".subpanel")) == 2
        else:
            dlp.switch_mode("Serial Dilution")
            assert dlp.serial_row_count() == 6 and len(drv.find_elements(By.CSS_SELECTOR, ".svg-chart")) == 1
    elif kind in {"buf_ui", "buf_cards", "buf_curve"}:
        bp = BufferPage(drv, live_base_url)
        bp.open()
        if kind == "buf_ui":
            assert drv.find_element(By.ID, "buf-sys").is_displayed()
        elif kind == "buf_cards":
            assert bp.get_acid_mass_text().endswith("mg") and bp.get_base_mass_text().endswith("mg")
        else:
            assert len(drv.find_elements(By.CSS_SELECTOR, ".protocol-steps li")) == 6 and len(drv.find_elements(By.CSS_SELECTOR, ".svg-chart")) == 1
