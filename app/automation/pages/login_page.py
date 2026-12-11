from selenium.webdriver.common.by import By
from pages.base_page import BasePage
from utils.wait_utils import wait_visible, wait_clickable


class LoginPage(BasePage):
    EMAIL_INPUT = (By.ID, "login-email")
    SUBMIT_BTN = (By.CSS_SELECTOR, ".login-card button[type='submit']")
    ERROR_BANNER = (By.CSS_SELECTOR, ".login-card .alert-banner--error")
    GOOGLE_OAUTH_LINK = (By.CSS_SELECTOR, ".login-card a[href*='/api/auth/google']")

    def is_loaded(self) -> bool:
        return wait_visible(self.driver, self.EMAIL_INPUT).is_displayed()

    def login_with_email(self, email: str):
        inp = wait_visible(self.driver, self.EMAIL_INPUT)
        inp.clear()
        inp.send_keys(email)
        wait_clickable(self.driver, self.SUBMIT_BTN).click()

    def click_quick_login_chip(self, email: str):
        chip = wait_clickable(
            self.driver,
            (By.XPATH, f"//button[contains(@class,'chip-btn') and normalize-space(.)='{email}']"),
        )
        chip.click()

    def get_error_message(self) -> str:
        return wait_visible(self.driver, self.ERROR_BANNER).text.strip()

    def has_google_oauth_button(self) -> bool:
        return len(self.driver.find_elements(*self.GOOGLE_OAUTH_LINK)) > 0
