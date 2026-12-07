import os
from urllib.parse import urljoin, urlsplit

import pytest
from pytest_bdd import given, parsers, then, when

from locators.pages import DEMO_PAGE
from common_methods import wpc_common_methods as wpc
from common_methods.wpc_common_methods import get_dropdown_values
from environment_config import ENVIRONMENTS, page_url
from locators.page_config import PAGE_CONFIG
from project_config import CONFIG


def read_dropdown_values(driver, page_name):
    driver.get(ENVIRONMENTS["local"][page_name])
    dropdown = PAGE_CONFIG[page_name]["dropdown"]
    return get_dropdown_values(
        driver,
        dropdown["trigger_locator"],
        dropdown["item_locator"],
        dropdown["label"],
        dropdown["first_item"],
    )


@given("the demo page is configured", target_fixture="page_name")
def demo_page():
    return DEMO_PAGE


@when("I open the Country dropdown", target_fixture="dropdown_values")
def open_country_dropdown(driver, page_name):
    return read_dropdown_values(driver, page_name)


@then("the Country options match the page configuration")
def check_country_options(page_name, dropdown_values):
    assert dropdown_values == PAGE_CONFIG[page_name]["dropdown"]["expected_values"]


@pytest.fixture
def chart_settings():
    return CONFIG["chart_test"]


@given("User is logged into MI")
def log_in_to_mi(driver, chart_settings):
    base_url = CONFIG["base_url"]
    if urlsplit(base_url).scheme not in ("http", "https"):
        pytest.fail("Set base_url in config.yml to your MI environment before running this scenario.")
    username, password = os.getenv("MI_USERNAME"), os.getenv("MI_PASSWORD")
    if not username or not password:
        pytest.fail("Set MI_USERNAME and MI_PASSWORD in your environment.")
    login = chart_settings["login"]
    login_url = urljoin(base_url.rstrip("/") + "/", login["path"])
    wpc.sign_in(
        driver=driver,
        login_url=login_url,
        settings=login,
        username=username,
        password=password,
        timeout=chart_settings["timeout"],
    )


@given(parsers.parse('I go to the "{page_name}" page'))
def go_to_page(driver, page_name):
    wpc.go_to_page(driver, page_url(page_name))


@given("I wait for the current page to finish loading")
def wait_for_page(driver, chart_settings):
    wpc.wait_for_page_loading(driver, chart_settings)


@given("I open the collapsed sections on the page")
def open_collapsed_sections_on_page(driver, chart_settings):
    wpc.open_outermost_sections(driver, chart_settings)


@when("I make the first change to the chart control", target_fixture="first_chart_action")
def make_first_change_to_chart_control(driver, chart_settings):
    return wpc.make_first_change_to_chart_control(driver, chart_settings)


@then('the chart SVG path "d" values should differ from their initial values',
      target_fixture="first_chart_paths")
def verify_first_chart_change(driver, chart_settings, first_chart_action):
    initial_paths, _ = first_chart_action
    return wpc.wait_for_chart_paths(driver, chart_settings, initial_paths)


@when("I make a second change to the same chart control")
def second_chart_change(driver, chart_settings, first_chart_action):
    _, first_choice = first_chart_action
    wpc.change_chart_control(driver, chart_settings, previous_choice=first_choice)


@then('the chart SVG path "d" values should differ from the values after the first change')
def verify_second_chart_change(driver, chart_settings, first_chart_paths):
    wpc.wait_for_chart_paths(driver, chart_settings, first_chart_paths)


@then("every available filter dropdown should update the chart after one change")
def verify_all_filter_dropdowns(driver, chart_settings):
    wpc.verify_all_chart_dropdowns(driver, chart_settings)
