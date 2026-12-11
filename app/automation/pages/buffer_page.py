from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible


class BufferPage(BasePage):
    def open(self):
        self.navigate_to("Buffer Calculator")
        wait_visible(self.driver, (By.ID, "buf-sys"))

    def configure(self, system_name: str, target_ph: float, conc_mm: float, vol_ml: float):
        self.select_dropdown_by_text("#buf-sys", system_name)
        self.set_input_value("#buf-ph", str(target_ph))
        self.set_input_value("#buf-conc", str(conc_mm))
        self.set_input_value("#buf-vol", str(vol_ml))

    def get_acid_mass_text(self) -> str:
        return wait_visible(self.driver, (By.CSS_SELECTOR, ".component-card--acid .component-mass")).text.strip()

    def get_base_mass_text(self) -> str:
        return wait_visible(self.driver, (By.CSS_SELECTOR, ".component-card--base .component-mass")).text.strip()
