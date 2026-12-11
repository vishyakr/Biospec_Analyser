from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class RiskHeatmapPage(BasePage):
    TAB_HEATMAP = (By.XPATH, "//button[contains(@class,'tab-btn') and contains(., 'Full Heatmap')]")
    TAB_LOOKUP = (By.XPATH, "//button[contains(@class,'tab-btn') and contains(., 'Ingredient Lookup')]")
    HEATMAP_ROWS = (By.CSS_SELECTOR, ".heatmap-table tbody tr")
    LOOKUP_INPUT = (By.CSS_SELECTOR, "input[placeholder='Type ingredient name...']")
    RISK_CARDS = (By.CSS_SELECTOR, ".risk-card")

    def open(self):
        self.navigate_to("Risk Heatmap")
        wait_visible(self.driver, self.TAB_HEATMAP)

    def switch_to_lookup(self):
        wait_clickable(self.driver, self.TAB_LOOKUP).click()
        wait_visible(self.driver, self.LOOKUP_INPUT)

    def lookup_ingredient(self, query: str):
        inp = wait_visible(self.driver, self.LOOKUP_INPUT)
        inp.clear()
        inp.send_keys(query)

    def heatmap_row_count(self) -> int:
        return len(self.driver.find_elements(*self.HEATMAP_ROWS))

    def risk_card_count(self) -> int:
        return len(self.driver.find_elements(*self.RISK_CARDS))
