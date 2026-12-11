from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class LabWorkflowPage(BasePage):
    CHECKBOXES = (By.CSS_SELECTOR, ".checklist input[type='checkbox']")
    STEP_CARDS = (By.CSS_SELECTOR, ".workflow-step-card")
    EQUIPMENT_ITEMS = (By.CSS_SELECTOR, ".bullet-list li")
    DISPOSAL_ITEMS = (By.CSS_SELECTOR, ".disposal-item")
    DOWNLOAD_BTN = (By.XPATH, "//button[contains(., 'Download workflow as TXT')]")

    def open(self):
        self.navigate_to("Lab Workflow")
        wait_visible(self.driver, (By.CSS_SELECTOR, ".multiselect-input"))

    def select_ingredients(self, names: list[str]):
        for name in names:
            self.select_multiselect_option(name, box_index=0)

    def get_step_names(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(By.CSS_SELECTOR, ".workflow-step-name")]

    def get_equipment_list(self) -> list[str]:
        return [el.text.strip() for el in self.driver.find_elements(*self.EQUIPMENT_ITEMS)]

    def toggle_first_checklist_item(self):
        boxes = self.driver.find_elements(*self.CHECKBOXES)
        if boxes:
            boxes[0].click()

    def click_download(self):
        wait_clickable(self.driver, self.DOWNLOAD_BTN).click()
