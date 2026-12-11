from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class DilutionPage(BasePage):
    def open(self):
        self.navigate_to("Dilution Calculator")
        wait_visible(self.driver, (By.ID, "c1v"))

    def switch_mode(self, mode_label: str):
        btn = wait_clickable(
            self.driver,
            (By.XPATH, f"//button[contains(@class,'tab-btn') and contains(., '{mode_label}')]"),
        )
        btn.click()

    def set_simple_values(
        self,
        c1: float,
        c1_unit: str,
        v1: float,
        v1_unit: str,
        c2: float,
        c2_unit: str,
        v2: float,
        v2_unit: str,
    ):
        self.set_input_value("#c1v", str(c1))
        self.select_dropdown_by_text("#c1u", c1_unit)
        self.set_input_value("#v1v", str(v1))
        self.select_dropdown_by_text("#v1u", v1_unit)
        self.set_input_value("#c2v", str(c2))
        self.select_dropdown_by_text("#c2u", c2_unit)
        self.set_input_value("#v2v", str(v2))
        self.select_dropdown_by_text("#v2u", v2_unit)

    def configure_serial(self, stock_conc: float, steps: int, factor: str, vol_per_step: float):
        self.switch_mode("Serial Dilution")
        self.set_input_value("#sd-stock", str(stock_conc))
        self.set_input_value("#sd-steps", str(steps))
        self.select_dropdown_by_text("#sd-factor", factor)
        self.set_input_value("#sd-vol", str(vol_per_step))

    def serial_row_count(self) -> int:
        return len(self.driver.find_elements(By.CSS_SELECTOR, ".data-table tbody tr"))
