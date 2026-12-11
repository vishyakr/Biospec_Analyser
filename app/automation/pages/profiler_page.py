from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible


class ProfilerPage(BasePage):
    SEARCH_INPUT = (By.CSS_SELECTOR, ".search-input-lg")
    CARDS = (By.CSS_SELECTOR, ".profiler-card")
    EMPTY_HERO = (By.CSS_SELECTOR, ".empty-hero")

    def open(self):
        self.navigate_to("Quick Profiler")
        wait_visible(self.driver, self.SEARCH_INPUT)

    def search(self, query: str):
        inp = wait_visible(self.driver, self.SEARCH_INPUT)
        inp.clear()
        inp.send_keys(query)

    def card_count(self) -> int:
        return len(self.driver.find_elements(*self.CARDS))

    def get_card_names(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(By.CSS_SELECTOR, ".profiler-name")]
