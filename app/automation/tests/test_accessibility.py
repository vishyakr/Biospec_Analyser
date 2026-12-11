import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from pages.base_page import BasePage
from pages.buffer_page import BufferPage
from pages.dilution_page import DilutionPage
from pages.formulation_page import FormulationPage
from pages.ingredients_page import IngredientsPage
from pages.login_page import LoginPage
from pages.profiler_page import ProfilerPage
from pages.solubility_page import SolubilityPage
from pages.stock_manager_page import StockManagerPage
from tests.registry_loader import get_cases_by_category
from utils.wait_utils import wait_visible

CASES = get_cases_by_category("Accessibility")


@pytest.mark.parametrize("case", CASES, ids=[c["test_id"] for c in CASES])
def test_accessibility(case, driver, live_base_url):
    kind = case["params"]["kind"]
    login = LoginPage(driver, live_base_url)
    login.open_root()

    if kind == "a11y_lang":
        assert driver.find_element(By.TAG_NAME, "html").get_attribute("lang") == "en"
        return
    if kind == "a11y_title":
        assert len(driver.title.strip()) > 3
        return
    if kind == "a11y_login_label":
        assert len(driver.find_elements(By.CSS_SELECTOR, "label[for='login-email']")) == 1
        return
    if kind == "a11y_keyboard_login":
        el = driver.find_element(By.ID, "login-email")
        el.click()
        el.send_keys(Keys.TAB)
        active_tag = driver.execute_script("return document.activeElement.tagName.toLowerCase();")
        assert active_tag in {"button", "a", "input"}
        return

    login.login_with_email("vishyakr@gmail.com")
    wait_visible(driver, (By.CSS_SELECTOR, ".sidebar-nav"))
    bp = BasePage(driver, live_base_url)

    if kind == "a11y_nav_landmark":
        assert len(driver.find_elements(By.CSS_SELECTOR, "nav[aria-label='Primary Navigation']")) == 1
    elif kind == "a11y_aria_current":
        assert len(driver.find_elements(By.CSS_SELECTOR, "button.nav-item[aria-current='page']")) == 1
    elif kind == "a11y_main_landmark":
        assert len(driver.find_elements(By.TAG_NAME, "main")) == 1
    elif kind == "a11y_h1":
        for page in ["Overview", "Ingredients", "Buffer Calculator"]:
            bp.navigate_to(page)
            assert len(driver.find_elements(By.CSS_SELECTOR, ".page-header h1")) == 1
    elif kind == "a11y_filter_role":
        assert driver.find_element(By.CSS_SELECTOR, ".filter-pill-group").get_attribute("role") == "group"
    elif kind == "a11y_ing_labels":
        IngredientsPage(driver, live_base_url).open()
        assert len(driver.find_elements(By.CSS_SELECTOR, "label[for='ing-detail-search']")) == 1
        assert len(driver.find_elements(By.CSS_SELECTOR, "label[for='ing-detail-select']")) == 1
    elif kind == "a11y_form_labels":
        FormulationPage(driver, live_base_url).open()
        for fid in ["form-ing-select", "form-amount", "form-unit"]:
            assert len(driver.find_elements(By.CSS_SELECTOR, f"label[for='{fid}']")) == 1
    elif kind == "a11y_sol_labels":
        SolubilityPage(driver, live_base_url).open()
        for fid in ["sol-mw", "sol-purity", "sol-conc", "sol-vol"]:
            assert len(driver.find_elements(By.CSS_SELECTOR, f"label[for='{fid}']")) == 1
    elif kind == "a11y_dil_labels":
        DilutionPage(driver, live_base_url).open()
        for fid in ["c1v", "v1v", "c2v", "v2v"]:
            assert len(driver.find_elements(By.CSS_SELECTOR, f"label[for='{fid}']")) == 1
    elif kind == "a11y_buf_labels":
        BufferPage(driver, live_base_url).open()
        for fid in ["buf-sys", "buf-ph", "buf-conc", "buf-vol"]:
            assert len(driver.find_elements(By.CSS_SELECTOR, f"label[for='{fid}']")) == 1
    elif kind == "a11y_sm_labels":
        sp = StockManagerPage(driver, live_base_url)
        sp.open()
        sp.open_tab("Add / Edit Reagent")
        for fid in ["sm-rname", "sm-runit", "sm-rstock", "sm-rthresh"]:
            assert len(driver.find_elements(By.CSS_SELECTOR, f"label[for='{fid}']")) == 1
    elif kind == "a11y_img_alt":
        pp = ProfilerPage(driver, live_base_url)
        pp.open()
        pp.search("Ethanol")
        imgs = driver.find_elements(By.CSS_SELECTOR, ".profiler-img")
        assert len(imgs) >= 1 and all(img.get_attribute("alt") for img in imgs)
    elif kind == "a11y_svg_role":
        svgs = driver.find_elements(By.CSS_SELECTOR, ".svg-chart")
        assert len(svgs) == 3 and all(s.get_attribute("role") == "img" for s in svgs)
    elif kind == "a11y_keyboard_nav":
        first_nav = driver.find_element(By.CSS_SELECTOR, "button.nav-item")
        first_nav.send_keys(Keys.TAB)
        active = driver.execute_script("return document.activeElement.className;")
        assert "nav-item" in active
    elif kind == "a11y_contrast":
        # Verify computed color vs background luminance ratio >= 4.5 on body text
        ratio = driver.execute_script("""
            function parseRgb(str) {
              const m = str.match(/\\d+/g).map(Number);
              return m.slice(0, 3).map(v => {
                const s = v / 255;
                return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
              });
            }
            const card = document.querySelector('.card');
            const fg = parseRgb(getComputedStyle(card).color);
            const bg = parseRgb(getComputedStyle(card).backgroundColor);
            const l1 = 0.2126*fg[0] + 0.7152*fg[1] + 0.0722*fg[2];
            const l2 = 0.2126*bg[0] + 0.7152*bg[1] + 0.0722*bg[2];
            return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
        """)
        assert ratio >= 4.5
    elif kind == "a11y_buttons_visible":
        btns = driver.find_elements(By.CSS_SELECTOR, ".sidebar-nav button")
        assert all(b.size["width"] > 0 and b.size["height"] > 0 for b in btns)
