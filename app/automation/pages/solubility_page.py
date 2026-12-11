from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible


class SolubilityPage(BasePage):
    def open(self):
        self.navigate_to("Solubility Calculator")
        wait_visible(self.driver, (By.ID, "sol-mw"))

    def select_ingredient(self, name: str):
        self.select_dropdown_by_text("#sol-ing", name)

    def set_concentration(self, value: float, unit: str):
        self.set_input_value("#sol-conc", str(value))
        self.select_dropdown_by_text("#sol-cunit", unit)

    def set_volume(self, value: float, unit: str):
        self.set_input_value("#sol-vol", str(value))
        self.select_dropdown_by_text("#sol-vunit", unit)

    def set_mw_and_purity(self, mw: float, purity: float):
        self.set_input_value("#sol-mw", str(mw))
        self.set_input_value("#sol-purity", str(purity))

    def toggle_library_pick(self):
        cb = self.driver.find_element(By.CSS_SELECTOR, ".toggle-row input[type='checkbox']")
        cb.click()
