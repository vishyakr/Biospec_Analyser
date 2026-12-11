from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from config.settings import Settings


def create_driver(window_size: tuple[int, int] = (1440, 900)):
    """Create a managed Selenium WebDriver instance with console logging enabled."""
    browser = Settings.BROWSER
    width, height = window_size

    if browser == "edge":
        options = EdgeOptions()
        if Settings.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"--window-size={width},{height}")
        options.set_capability("ms:loggingPrefs", {"browser": "ALL"})
        driver = webdriver.Edge(options=options)
    else:
        options = ChromeOptions()
        if Settings.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument(f"--window-size={width},{height}")
        options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        driver = webdriver.Chrome(options=options)

    driver.set_page_load_timeout(Settings.PAGE_LOAD_TIMEOUT_SEC)
    driver.implicitly_wait(0)
    return driver
