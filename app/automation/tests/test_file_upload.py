import tempfile
from pathlib import Path
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from config.settings import Settings
from conftest import mark_blocked
from pages.datasets_page import DatasetsPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("File Upload")

VALID_3_CSV = (
    "name,formula,mw,ph,qty,purity,cas,hazard\n"
    "TestSafe,C2H6O,46.07,7.0,100ml,99.5,64-17-5,SAFE\n"
    "TestWarn,CH4O,32.04,6.5,50ml,98.0,67-56-1,WARNING\n"
    "TestDanger,NaN3,65.01,7.0,5g,99.5,26628-22-8,DANGER\n"
)


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_file_upload(case, authenticated_driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if case.get("default_status") == "BLOCKED":
        mark_blocked(case["unsupported_reason"])

    dp = DatasetsPage(authenticated_driver, live_base_url)
    dp.open()

    if kind == "upl_input_exists":
        assert len(authenticated_driver.find_elements(*dp.FILE_INPUT)) == 1
        return
    if kind == "upl_template_dl":
        dp.click_download_template()
        return

    payload_map = {
        "upl_valid_1": "name,formula,mw,ph,qty,purity,cas,hazard\nCompoundOne,H2O,18.02,7.0,10ml,99.9,7732-18-5,SAFE\n",
        "upl_valid_3": VALID_3_CSV,
        "upl_metrics": VALID_3_CSV,
        "upl_chart": VALID_3_CSV,
        "upl_table": VALID_3_CSV,
        "upl_merge_btn": VALID_3_CSV,
        "upl_badges": VALID_3_CSV,
        "upl_quoted_comma": 'name,formula,mw,ph,qty,purity,cas,hazard\n"Buffer, Custom",C4H11NO3,121.14,8.0,10g,99.0,77-86-1,SAFE\n',
        "upl_utf8_bom": "\ufeffname,formula,mw,ph,qty,purity,cas,hazard\nBomSample,NaCl,58.44,7.0,10g,99.9,7647-14-5,SAFE\n",
        "upl_missing_col": "name,formula,mw,ph,qty,purity,cas\nNoHaz,NaCl,58.44,7.0,10g,99.9,7647-14-5\n",
        "upl_missing_multi": "name,formula\nOnlyTwo,H2O\n",
        "upl_empty_file": "",
        "upl_header_only": "name,formula,mw,ph,qty,purity,cas,hazard\n",
        "upl_crlf": "name,formula,mw,ph,qty,purity,cas,hazard\r\nCrlfSample,NaCl,58.44,7.0,10g,99.9,7647-14-5,SAFE\r\n",
        "upl_whitespace_hdr": " name , formula , mw , ph , qty , purity , cas , hazard \nTrimmed,NaCl,58.44,7.0,10g,99.9,7647-14-5,SAFE\n",
        "upl_non_csv": "\x00\x01NOT_A_CSV_HEADER\n",
    }

    if kind == "upl_replace_invalid":
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as t1:
            t1.write(VALID_3_CSV)
            p1 = Path(t1.name)
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as t2:
            t2.write("name,formula\nBad,H2O\n")
            p2 = Path(t2.name)
        try:
            dp.upload_csv_file(p1)
            wait_visible(authenticated_driver, dp.MERGE_BTN)
            assert dp.is_merge_button_present()
            dp.upload_csv_file(p2)
            WebDriverWait(authenticated_driver, Settings.EXPLICIT_WAIT_SEC).until(
                lambda d: not dp.is_merge_button_present()
            )
            assert not dp.is_merge_button_present()
        finally:
            p1.unlink(missing_ok=True)
            p2.unlink(missing_ok=True)
        return

    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="") as tmp:
        tmp.write(payload_map[kind])
        tmp_path = Path(tmp.name)

    try:
        dp.upload_csv_file(tmp_path)
        if kind in {"upl_missing_col", "upl_missing_multi", "upl_empty_file", "upl_non_csv"}:
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".alert-banner--error"))
            errs = authenticated_driver.find_elements(By.CSS_SELECTOR, ".alert-banner--error")
            assert len(errs) >= 1
            if kind == "upl_missing_col":
                assert "hazard" in errs[0].text
        elif kind == "upl_header_only":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".alert-banner"))
            assert any("0 ingredients found" in a for a in dp.get_alerts())
        elif kind == "upl_valid_1":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".alert-banner"))
            assert any("1 ingredients found" in a for a in dp.get_alerts())
        elif kind == "upl_valid_3":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".metric-card"))
            m = dp.get_metric_values()
            assert m["Total"] == "3" and m["Danger"] == "1"
        elif kind == "upl_metrics":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".metric-card"))
            m = dp.get_metric_values()
            assert "g/mol" in m["Avg MW"] and m["Avg pH"]
        elif kind == "upl_chart":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".svg-chart"))
            assert len(authenticated_driver.find_elements(By.CSS_SELECTOR, ".svg-chart")) == 1
        elif kind == "upl_table":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".data-table tbody tr"))
            assert len(authenticated_driver.find_elements(By.CSS_SELECTOR, ".data-table tbody tr")) == 3
        elif kind == "upl_merge_btn":
            wait_visible(authenticated_driver, dp.MERGE_BTN)
            assert dp.is_merge_button_present()
        elif kind == "upl_badges":
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".data-table .hazard-badge"))
            assert len(authenticated_driver.find_elements(By.CSS_SELECTOR, ".data-table .hazard-badge")) == 3
        elif kind in {"upl_quoted_comma", "upl_utf8_bom", "upl_crlf", "upl_whitespace_hdr"}:
            wait_visible(authenticated_driver, (By.CSS_SELECTOR, ".alert-banner"))
            assert any("1 ingredients found" in a for a in dp.get_alerts())
    finally:
        tmp_path.unlink(missing_ok=True)
