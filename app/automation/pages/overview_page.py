from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class OverviewPage(BasePage):
    SEARCH_INPUT = (By.CSS_SELECTOR, ".overview-controls .search-input")
    TABLE_ROWS = (By.CSS_SELECTOR, ".data-table tbody tr")
    CHARTS = (By.CSS_SELECTOR, ".svg-chart")

    def open(self):
        self.navigate_to("Overview")
        wait_visible(self.driver, self.SEARCH_INPUT)

    def search(self, query: str):
        inp = wait_visible(self.driver, self.SEARCH_INPUT)
        inp.clear()
        inp.send_keys(query)

    def select_hazard_filter(self, label: str):
        btn = wait_clickable(
            self.driver,
            (By.XPATH, f"//div[contains(@class,'filter-pill-group')]//button[normalize-space(.)='{label}']"),
        )
        btn.click()

    def row_count(self) -> int:
        return len(self.driver.find_elements(*self.TABLE_ROWS))

    def chart_count(self) -> int:
        return len(self.driver.find_elements(*self.CHARTS))
