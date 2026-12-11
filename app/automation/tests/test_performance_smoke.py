import time
import pytest
import requests
from selenium.webdriver.common.by import By

from config.settings import Settings, is_backend_configured
from conftest import mark_blocked
from pages.base_page import BasePage
from pages.buffer_page import BufferPage
from pages.overview_page import OverviewPage
from pages.risk_heatmap_page import RiskHeatmapPage
from tests.registry_loader import get_cases_by_category
from utils.browser_console import collect_browser_console_logs
from utils.wait_utils import wait_document_ready

CASES = get_cases_by_category("Performance Smoke Tests")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_performance_smoke(case, authenticated_driver, live_base_url):
    p = case["params"]
    kind = p["kind"]

    if p.get("requires_backend") and not is_backend_configured():
        mark_blocked("API_BASE_URL not configured; skipping backend latency smoke check.")

    bp = BasePage(authenticated_driver, live_base_url)

    if kind == "page_perf":
        t0 = time.perf_counter()
        bp.navigate_to(p["page"])
        bp.get_page_heading()
        elapsed_ms = (time.perf_counter() - t0) * 1000
        assert elapsed_ms < Settings.PERF_NAV_THRESHOLD_MS
        severe = [e for e in collect_browser_console_logs(authenticated_driver) if e.get("level") == "SEVERE"]
        assert len(severe) == 0
    elif kind == "initial_load":
        t0 = time.perf_counter()
        authenticated_driver.get(live_base_url)
        wait_document_ready(authenticated_driver)
        assert (time.perf_counter() - t0) * 1000 < Settings.PERF_NAV_THRESHOLD_MS
    elif kind == "console_clean":
        ov = OverviewPage(authenticated_driver, live_base_url)
        ov.select_hazard_filter("DANGER")
        ov.search("Sodium")
        severe = [e for e in collect_browser_console_logs(authenticated_driver) if e.get("level") == "SEVERE"]
        assert len(severe) == 0
    elif kind == "assets_perf":
        entries = authenticated_driver.execute_script(
            "return performance.getEntriesByType('resource').map(e => ({name: e.name, dur: e.duration}));"
        )
        assert len(entries) >= 1
    elif kind == "filter_perf":
        ov = OverviewPage(authenticated_driver, live_base_url)
        t0 = time.perf_counter()
        ov.search("Chloride")
        assert (time.perf_counter() - t0) * 1000 < 1500
    elif kind == "heatmap_perf":
        hp = RiskHeatmapPage(authenticated_driver, live_base_url)
        t0 = time.perf_counter()
        hp.open()
        assert hp.heatmap_row_count() == 30
        assert (time.perf_counter() - t0) * 1000 < 2000
    elif kind == "buffer_perf":
        buf = BufferPage(authenticated_driver, live_base_url)
        buf.open()
        t0 = time.perf_counter()
        buf.configure("Phosphate (pH 5.8 – 8.0)", 7.2, 100, 100)
        assert (time.perf_counter() - t0) * 1000 < 1500
    elif kind == "api_health_perf":
        t0 = time.perf_counter()
        r = requests.get(f"{Settings.API_BASE_URL}/api/health", timeout=10)
        assert r.status_code == 200
        assert (time.perf_counter() - t0) * 1000 < Settings.PERF_API_THRESHOLD_MS
