from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config.settings import Settings


def wait_visible(driver, locator, timeout: int | None = None):
    return WebDriverWait(driver, timeout or Settings.EXPLICIT_WAIT_SEC).until(
        EC.visibility_of_element_located(locator)
    )


def wait_clickable(driver, locator, timeout: int | None = None):
    return WebDriverWait(driver, timeout or Settings.EXPLICIT_WAIT_SEC).until(
        EC.element_to_be_clickable(locator)
    )


def wait_present(driver, locator, timeout: int | None = None):
    return WebDriverWait(driver, timeout or Settings.EXPLICIT_WAIT_SEC).until(
        EC.presence_of_element_located(locator)
    )


def wait_text_in_element(driver, locator, text: str, timeout: int | None = None):
    return WebDriverWait(driver, timeout or Settings.EXPLICIT_WAIT_SEC).until(
        EC.text_to_be_present_in_element(locator, text)
    )


def wait_document_ready(driver, timeout: int | None = None):
    return WebDriverWait(driver, timeout or Settings.EXPLICIT_WAIT_SEC).until(
        lambda d: d.execute_script("return document.readyState") == "complete"
    )
