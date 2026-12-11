import pytest
from selenium.webdriver.common.by import By

from pages.analysis_page import AnalysisPage
from pages.buffer_page import BufferPage
from pages.datasets_page import DatasetsPage
from pages.dilution_page import DilutionPage
from pages.formulation_page import FormulationPage
from pages.ingredients_page import IngredientsPage
from pages.lab_workflow_page import LabWorkflowPage
from pages.overview_page import OverviewPage
from pages.profiler_page import ProfilerPage
from pages.reaction_predictor_page import ReactionPredictorPage
from pages.risk_heatmap_page import RiskHeatmapPage
from pages.solubility_page import SolubilityPage
from pages.stock_manager_page import StockManagerPage
from tests.registry_loader import get_cases_by_category

CASES = get_cases_by_category("Regression")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_regression(case, authenticated_driver, live_base_url):
    drv = authenticated_driver
    kind = case["params"]["kind"]

    if kind == "reg_total_96":
        ov = OverviewPage(drv, live_base_url)
        assert ov.get_metric_values()["TOTAL INGREDIENTS"] == "96"
    elif kind == "reg_danger_count":
        ov = OverviewPage(drv, live_base_url)
        ov.select_hazard_filter("DANGER")
        assert int(ov.get_metric_values()["TOTAL INGREDIENTS"]) == ov.row_count() > 10
    elif kind == "reg_avg_mw":
        assert "g/mol" in OverviewPage(drv, live_base_url).get_metric_values()["AVG MOL. WEIGHT"]
    elif kind == "reg_avg_ph":
        val = float(OverviewPage(drv, live_base_url).get_metric_values()["AVG pH"])
        assert 6.0 < val < 8.0
    elif kind == "reg_danger_ratio":
        assert "%" in OverviewPage(drv, live_base_url).get_metric_values()["DANGER RATIO"]
    elif kind == "reg_ing_ethanol":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.select_ingredient("Ethanol")
        assert "SAFE" in ip.get_detail_hazard() and "C2H5OH" in drv.find_element(By.CSS_SELECTOR, ".formula-block").text
    elif kind == "reg_ing_azide":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.select_ingredient("Sodium Azide")
        assert "DANGER" in ip.get_detail_hazard() and ip.get_metric_values()["CAS Number"] == "26628-22-8"
    elif kind == "reg_ing_hcl":
        ip = IngredientsPage(drv, live_base_url)
        ip.open()
        ip.select_ingredient("Hydrochloric Acid")
        assert ip.get_metric_values()["pH"] == "1" and any("PPE" in n for n in ip.get_safety_notes())
    elif kind == "reg_form_low":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.add_ingredient("Ethanol", 10, "ml")
        fp.add_ingredient("Glycerol", 10, "ml")
        assert any("LOW" in a for a in fp.get_alerts())
    elif kind == "reg_form_med":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.add_ingredient("Sodium Azide", 1, "g")
        assert any("MEDIUM" in a for a in fp.get_alerts())
    elif kind == "reg_form_high":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        for nm in ["Sodium Azide", "Formaldehyde", "Chloroform"]:
            fp.add_ingredient(nm, 1, "ml")
        assert any("HIGH" in a for a in fp.get_alerts())
    elif kind == "reg_form_avg":
        fp = FormulationPage(drv, live_base_url)
        fp.open()
        fp.add_ingredient("Ethanol", 1, "ml")
        fp.add_ingredient("Glycerol", 1, "ml")
        assert fp.get_metric_values()["Avg pH"] == "7.00"
    elif kind == "reg_analysis_all":
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        assert ap.get_metric_values()["Total"] == "96"
    elif kind == "reg_analysis_danger":
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        assert int(ap.get_metric_values()["Danger entries"]) > 10
    elif kind == "reg_analysis_pick":
        ap = AnalysisPage(drv, live_base_url)
        ap.open()
        ap.pick_specific_ingredient("Ethanol")
        ap.pick_specific_ingredient("Sodium Azide")
        m = ap.get_metric_values()
        assert m["Total"] == "2" and m["Danger entries"] == "1"
    elif kind in {"reg_prof_ethanol", "reg_prof_azide", "reg_prof_bme"}:
        pp = ProfilerPage(drv, live_base_url)
        pp.open()
        target = {"reg_prof_ethanol": "Ethanol", "reg_prof_azide": "Sodium Azide", "reg_prof_bme": "beta-Mercaptoethanol"}[kind]
        pp.search(target)
        assert target in pp.get_card_names()
    elif kind in {"reg_hm_hcl", "reg_hm_formaldehyde", "reg_hm_ethanol"}:
        hp = RiskHeatmapPage(drv, live_base_url)
        hp.open()
        hp.switch_to_lookup()
        target = {"reg_hm_hcl": "Hydrochloric Acid", "reg_hm_formaldehyde": "Formaldehyde", "reg_hm_ethanol": "Ethanol"}[kind]
        hp.lookup_ingredient(target)
        txt = drv.find_element(By.CSS_SELECTOR, ".risk-interp").text
        if kind == "reg_hm_hcl":
            assert "75" in drv.find_element(By.CSS_SELECTOR, ".risk-card").text
        elif kind == "reg_hm_formaldehyde":
            assert "High risk" in txt
        else:
            assert "Low risk" in txt
    elif kind.startswith("reg_rxn_"):
        rp = ReactionPredictorPage(drv, live_base_url)
        rp.open()
        pairs = {
            "reg_rxn_hcl_naoh": (["Hydrochloric Acid", "Sodium Hydroxide"], "Acid-Base Neutralisation"),
            "reg_rxn_azide_hcl": (["Sodium Azide", "Hydrochloric Acid"], "Acid-Azide"),
            "reg_rxn_bleach_hcl": (["Sodium Hypochlorite", "Hydrochloric Acid"], "Chlorine Gas"),
            "reg_rxn_quechers": (["Acetonitrile", "Magnesium Sulfate"], "QuEChERS"),
            "reg_rxn_hg_naoh": (["Mercury Chloride", "Sodium Hydroxide"], "Mercury(II) Oxide"),
            "reg_rxn_3_items": (["Sodium Azide", "Hydrochloric Acid", "Sodium Hydroxide"], "Acid-Base Neutralisation"),
        }
        ings, expected_sub = pairs[kind]
        rp.select_ingredients(ings)
        assert any(expected_sub in t for t in rp.get_reaction_titles())
    elif kind.startswith("reg_wf_"):
        wp = LabWorkflowPage(drv, live_base_url)
        wp.open()
        if kind == "reg_wf_sort":
            wp.select_ingredients(["Chloroform", "Ethanol"])
            assert wp.get_step_names() == ["Ethanol", "Chloroform"]
        elif kind == "reg_wf_bsa_eq":
            wp.select_ingredients(["Bovine Serum Albumin"])
            assert "Centrifuge" in wp.get_equipment_list()
        elif kind == "reg_wf_acid_eq":
            wp.select_ingredients(["Hydrochloric Acid"])
            assert "Acid cabinet" in wp.get_equipment_list()
        elif kind == "reg_wf_disp_org":
            wp.select_ingredients(["Chloroform"])
            assert "Organic / halogenated waste" in drv.find_element(By.CSS_SELECTOR, ".disposal-list").text
        elif kind == "reg_wf_disp_metal":
            wp.select_ingredients(["Mercury Chloride"])
            assert "Heavy metal waste" in drv.find_element(By.CSS_SELECTOR, ".disposal-list").text
        elif kind == "reg_wf_disp_bio":
            wp.select_ingredients(["Bovine Serum Albumin"])
            assert "Biological waste" in drv.find_element(By.CSS_SELECTOR, ".disposal-list").text
    elif kind in {"reg_stock_default", "reg_stock_kpis"}:
        sp = StockManagerPage(drv, live_base_url)
        sp.open()
        if kind == "reg_stock_default":
            assert sp.inventory_row_count() >= 6
        else:
            assert int(sp.get_metric_values()["Total Reagents"]) >= 6
    elif kind.startswith("reg_sol_"):
        sop = SolubilityPage(drv, live_base_url)
        sop.open()
        if kind == "reg_sol_nacl":
            sop.select_ingredient("Sodium Chloride")
            sop.set_concentration(1.0, "M (mol/L)")
            sop.set_volume(100.0, "mL")
            assert "5844.0000 mg" in sop.get_metric_values()["Mass to weigh (pure)"]
            assert any("Solubility check passed" in a for a in sop.get_alerts())
        elif kind == "reg_sol_etoh":
            sop.select_ingredient("Ethanol")
            sop.set_concentration(10.0, "%w/v")
            assert any("Miscible with water" in a for a in sop.get_alerts())
        elif kind == "reg_sol_folic":
            sop.select_ingredient("Folic Acid")
            sop.set_concentration(1.0, "M (mol/L)")
            assert any("Solubility limit exceeded" in a for a in sop.get_alerts())
        elif kind == "reg_sol_pure100":
            sop.toggle_library_pick()
            sop.set_mw_and_purity(100.0, 100.0)
            m = sop.get_metric_values()
            assert m["Mass to weigh (pure)"] == m["Mass to weigh (purity-corrected)"]
    elif kind.startswith("reg_dil_"):
        dlp = DilutionPage(drv, live_base_url)
        dlp.open()
        if kind == "reg_dil_solve":
            dlp.set_simple_values(10, "M", 0, "mL", 1, "mM", 100, "mL")
            m = dlp.get_metric_values()
            assert m["Volume to take (V₁)"] == "0.0100 mL" and "10000.0" in m["Dilution factor"]
        elif kind == "reg_dil_1_10":
            dlp.set_simple_values(10, "M", 0, "mL", 1, "M", 100, "mL")
            m = dlp.get_metric_values()
            assert m["Volume to take (V₁)"] == "10.0000 mL"
        elif kind == "reg_dil_serial_32":
            dlp.configure_serial(10, 6, "1:2", 1.0)
            assert "1:32" in drv.find_element(By.CSS_SELECTOR, ".data-table").text
        elif kind == "reg_dil_serial_1000":
            dlp.configure_serial(10, 4, "1:10", 1.0)
            assert "1:1000" in drv.find_element(By.CSS_SELECTOR, ".data-table").text
    elif kind.startswith("reg_buf_"):
        bp = BufferPage(drv, live_base_url)
        bp.open()
        if kind == "reg_buf_acetate":
            bp.configure("Acetate (pH 3.6 – 5.6)", 4.8, 100, 100)
            assert "52.3%" in drv.find_element(By.CSS_SELECTOR, ".component-card--base").text
        elif kind == "reg_buf_phos_pka":
            bp.configure("Phosphate (pH 5.8 – 8.0)", 7.2, 100, 100)
            assert bp.get_metric_values()["[Base] / [Acid]"] == "1.000"
        elif kind == "reg_buf_hepes":
            bp.configure("HEPES (pH 6.8 – 8.2)", 7.6, 100, 100)
            assert bp.get_metric_values()["Buffer capacity"] == "Good"
        elif kind == "reg_buf_tris_poor":
            bp.configure("Tris-HCl (pH 7.0 – 9.0)", 7.0, 100, 100)
            assert "Poor" in bp.get_metric_values()["Buffer capacity"]
        elif kind == "reg_buf_cit_poor":
            bp.configure("Citrate (pH 3.0 – 6.2)", 6.2, 100, 100)
            assert "Poor" in bp.get_metric_values()["Buffer capacity"]
        elif kind == "reg_buf_double_vol":
            bp.configure("Acetate (pH 3.6 – 5.6)", 4.8, 100, 100)
            m1 = float(bp.get_base_mass_text().split()[0])
            bp.set_input_value("#buf-vol", "200")
            m2 = float(bp.get_base_mass_text().split()[0])
            assert abs(m2 - 2 * m1) < 0.05
    elif kind == "reg_datasets_tpl":
        dp = DatasetsPage(drv, live_base_url)
        dp.open()
        assert drv.find_element(*dp.TEMPLATE_BTN).is_enabled()
