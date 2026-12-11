from pathlib import Path
from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class DatasetsPage(BasePage):
    FILE_INPUT = (By.CSS_SELECTOR, "input[type='file']")
    TEMPLATE_BTN = (By.XPATH, "//button[contains(., 'Download template CSV')]")
    MERGE_BTN = (By.XPATH, "//button[contains(., 'Merge into main database')]")

    def open(self):
        self.navigate_to("Datasets")
        wait_visible(self.driver, self.TEMPLATE_BTN)

    def upload_csv_file(self, file_path: Path):
        inp = self.driver.find_element(*self.FILE_INPUT)
        inp.send_keys(str(file_path.resolve()))

    def click_download_template(self):
        wait_clickable(self.driver, self.TEMPLATE_BTN).click()

    def is_merge_button_present(self) -> bool:
        return len(self.driver.find_elements(*self.MERGE_BTN)) > 0
