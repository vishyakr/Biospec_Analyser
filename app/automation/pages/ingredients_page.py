from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible


class IngredientsPage(BasePage):
    SEARCH_INPUT = (By.ID, "ing-detail-search")
    SELECT_BOX = (By.ID, "ing-detail-select")
    DETAIL_NAME = (By.CSS_SELECTOR, ".detail-name")
    DETAIL_HAZARD = (By.CSS_SELECTOR, ".detail-hazard-box")
    SAFETY_NOTES = (By.CSS_SELECTOR, ".safety-notes-list li")

    def open(self):
        self.navigate_to("Ingredients")
        wait_visible(self.driver, self.SEARCH_INPUT)

    def search_ingredient(self, query: str):
        inp = wait_visible(self.driver, self.SEARCH_INPUT)
        inp.clear()
        inp.send_keys(query)

    def select_ingredient(self, name: str):
        self.select_dropdown_by_text("#ing-detail-select", name)

    def get_detail_name(self) -> str:
        return wait_visible(self.driver, self.DETAIL_NAME).text.strip()

    def get_detail_hazard(self) -> str:
        return wait_visible(self.driver, self.DETAIL_HAZARD).text.strip()

    def get_safety_notes(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(*self.SAFETY_NOTES)]
