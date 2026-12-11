from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from config.settings import Settings
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class StockManagerPage(BasePage):
    REMOVE_SELECT = "#sm-remove-sel"

    def open(self):
        self.navigate_to("Stock Manager")
        wait_visible(self.driver, (By.CSS_SELECTOR, ".tabs-bar"))

    def open_tab(self, tab_label: str):
        btn = wait_clickable(
            self.driver,
            (By.XPATH, f"//button[contains(@class,'tab-btn') and contains(., '{tab_label}')]"),
        )
        btn.click()

    def _wait_alert_contains(self, substrings: tuple[str, ...]):
        def _has_match(drv):
            for el in drv.find_elements(By.CSS_SELECTOR, ".alert-banner"):
                txt = el.text
                if any(s in txt for s in substrings):
                    return True
            return False

        WebDriverWait(self.driver, Settings.EXPLICIT_WAIT_SEC).until(_has_match)

    def add_reagent(
        self,
        name: str,
        unit: str = "mL",
        stock: float = 100.0,
        threshold: float = 20.0,
        location: str = "Test Shelf",
        lot: str = "LOT-E2E",
        expiry: str = "2028-12-31",
    ):
        self.open_tab("Add / Edit Reagent")
        self.set_input_value("#sm-rname", name)
        self.select_dropdown_by_text("#sm-runit", unit)
        self.set_input_value("#sm-rstock", str(stock))
        self.set_input_value("#sm-rthresh", str(threshold))
        self.set_input_value("#sm-rloc", location)
        self.set_input_value("#sm-rlot", lot)
        self.set_input_value("#sm-rexp", expiry)
        wait_clickable(self.driver, (By.XPATH, "//button[contains(., 'Add to inventory')]")).click()
        self._wait_alert_contains((f"'{name}' added to inventory",))

    def log_usage(self, reagent_name: str, amount: float, user: str = "E2E", note: str = "Test"):
        self.open_tab("Log Usage")
        self.select_dropdown_by_text("#sm-use-sel", reagent_name)
        self.set_input_value("#sm-use-amt", str(amount))
        self.set_input_value("#sm-use-user", user)
        self.set_input_value("#sm-use-note", note)
        wait_clickable(self.driver, (By.XPATH, "//button[contains(., 'Log usage')]")).click()
        self._wait_alert_contains(("Logged ", "Cannot deduct", "not found"))

    def remove_reagent(self, reagent_name: str):
        self.open_tab("Add / Edit Reagent")
        self.select_dropdown_by_text(self.REMOVE_SELECT, reagent_name)
        wait_clickable(self.driver, (By.XPATH, "//button[contains(., 'Remove from inventory')]")).click()
        self._wait_alert_contains((f"'{reagent_name}' removed.",))

    def inventory_row_count(self) -> int:
        return len(self.driver.find_elements(By.CSS_SELECTOR, ".data-table tbody tr"))
