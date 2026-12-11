from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class FormulationPage(BasePage):
    ADD_BTN = (By.CSS_SELECTOR, ".builder-form button[type='submit']")
    CLEAR_BTN = (By.CSS_SELECTOR, "button.btn-danger-outline")
    TABLE_ROWS = (By.CSS_SELECTOR, ".data-table tbody tr")

    def open(self):
        self.navigate_to("Formulation Builder")
        wait_visible(self.driver, (By.ID, "form-ing-select"))

    def add_ingredient(self, name: str, amount: float = 1.0, unit: str = "g"):
        self.select_dropdown_by_text("#form-ing-select", name)
        self.set_input_value("#form-amount", str(amount))
        self.select_dropdown_by_text("#form-unit", unit)
        wait_clickable(self.driver, self.ADD_BTN).click()

    def clear_formulation(self):
        btns = self.driver.find_elements(*self.CLEAR_BTN)
        if btns:
            btns[0].click()

    def table_row_count(self) -> int:
        return len(self.driver.find_elements(*self.TABLE_ROWS))
