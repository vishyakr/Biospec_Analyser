from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible


class ReactionPredictorPage(BasePage):
    REACTION_CARDS = (By.CSS_SELECTOR, ".reaction-card")
    HAZARD_BANNER = (By.CSS_SELECTOR, ".combined-hazard-banner")
    COMPAT_ITEMS = (By.CSS_SELECTOR, ".compat-list li")

    def open(self):
        self.navigate_to("Reaction Predictor")
        wait_visible(self.driver, (By.CSS_SELECTOR, ".multiselect-input"))

    def select_ingredients(self, names: list[str]):
        for name in names:
            self.select_multiselect_option(name, box_index=0)

    def get_reaction_titles(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(By.CSS_SELECTOR, ".reaction-type")]

    def get_combined_hazard_text(self) -> str:
        return wait_visible(self.driver, self.HAZARD_BANNER).text.strip()
