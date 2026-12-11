from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from config.settings import validate_live_base_url, Settings
from utils.wait_utils import wait_visible, wait_clickable, wait_document_ready


class BasePage:
    def __init__(self, driver, base_url: str | None = None):
        self.driver = driver
        self.base_url = validate_live_base_url(base_url or Settings.BASE_URL)

    def open_root(self):
        self.driver.get(self.base_url)
        wait_document_ready(self.driver)

    def open_hash(self, slug: str):
        clean_slug = slug.lstrip("#/")
        self.driver.get(f"{self.base_url}#/{clean_slug}")
        wait_document_ready(self.driver)

    def navigate_to(self, page_name: str):
        locator = (By.CSS_SELECTOR, f"button[data-nav-page='{page_name}']")
        btn = wait_clickable(self.driver, locator)
        btn.click()

    def get_active_nav_name(self) -> str:
        el = wait_visible(self.driver, (By.CSS_SELECTOR, "button.nav-item.is-active .nav-label"))
        return el.text.strip()

    def get_page_heading(self) -> str:
        el = wait_visible(self.driver, (By.CSS_SELECTOR, ".page-header h1"))
        return el.text.strip()

    def get_metric_values(self) -> dict[str, str]:
        cards = self.driver.find_elements(By.CSS_SELECTOR, ".metric-card")
        out = {}
        for card in cards:
            label = card.find_element(By.CSS_SELECTOR, ".metric-label").text.replace("?", "").strip()
            val = card.find_element(By.CSS_SELECTOR, ".metric-value").text.strip()
            out[label] = val
        return out

    def get_alerts(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(By.CSS_SELECTOR, ".alert-banner")]

    def click_quick_add_ingredient(self):
        btn = wait_clickable(self.driver, (By.XPATH, "//aside//button[contains(., 'Add ingredient')]"))
        btn.click()

    def logout(self):
        btn = wait_clickable(self.driver, (By.CSS_SELECTOR, ".user-box .btn-link"))
        btn.click()

    def get_sidebar_status_text(self) -> str:
        el = wait_visible(self.driver, (By.CSS_SELECTOR, ".sidebar-status"))
        return el.text

    def select_dropdown_by_text(self, css_selector: str, visible_text: str):
        el = wait_visible(self.driver, (By.CSS_SELECTOR, css_selector))
        Select(el).select_by_visible_text(visible_text)

    def set_input_value(self, css_selector: str, value: str):
        el = wait_visible(self.driver, (By.CSS_SELECTOR, css_selector))
        self.driver.execute_script(
            "const el = arguments[0]; const val = arguments[1]; "
            "const proto = el.tagName === 'TEXTAREA' "
            "? window.HTMLTextAreaElement.prototype "
            ": window.HTMLInputElement.prototype; "
            "const setter = Object.getOwnPropertyDescriptor(proto, 'value').set; "
            "setter.call(el, val); el.dispatchEvent(new Event('input', { bubbles: true })); "
            "el.dispatchEvent(new Event('change', { bubbles: true }));",
            el,
            str(value),
        )

    def select_multiselect_option(self, option_text: str, box_index: int = 0):
        inputs = self.driver.find_elements(By.CSS_SELECTOR, ".multiselect-input")
        inp = inputs[box_index]
        inp.click()
        inp.clear()
        inp.send_keys(option_text)
        opt = wait_clickable(
            self.driver,
            (By.XPATH, f"//button[contains(@class,'multiselect-option') and normalize-space(.)='{option_text}']"),
        )
        opt.click()
        # Close multiselect dropdown so subsequent page clicks are not intercepted
        headers = self.driver.find_elements(By.CSS_SELECTOR, ".page-header h1")
        if headers:
            headers[0].click()

    def set_viewport(self, width: int, height: int):
        self.driver.set_window_size(width, height)

    def has_horizontal_overflow(self) -> bool:
        return bool(
            self.driver.execute_script(
                "return document.documentElement.scrollWidth > window.innerWidth + 2;"
            )
        )
