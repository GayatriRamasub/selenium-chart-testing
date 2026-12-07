import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()

    if binary := os.getenv("CHROME_BINARY"):
        options.binary_location = binary

    driver_path = os.getenv("CHROMEDRIVER")
    service = Service(executable_path=driver_path) if driver_path else Service()
    browser = webdriver.Chrome(options=options, service=service)
    browser = webdriver.Chrome(options=options, service=service)
    try:
        browser.maximize_window()
        yield browser
    finally:
        browser.quit()
