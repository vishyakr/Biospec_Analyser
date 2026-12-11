from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class AnalysisPage(BasePage):
    CSV_BTN = (By.XPATH, "//button[contains(., 'Download as CSV')]")
    TXT_BTN = (By.XPATH, "//button[contains(., 'Download as TXT')]")

    def open(self):
        self.navigate_to("Analysis")
        wait_visible(self.driver, self.CSV_BTN)

    def pick_specific_ingredient(self, name: str):
        self.select_multiselect_option(name, box_index=1)

    def click_download_csv(self):
        wait_clickable(self.driver, self.CSV_BTN).click()

    def click_download_txt(self):
        wait_clickable(self.driver, self.TXT_BTN).click()
