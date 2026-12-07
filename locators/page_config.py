from locators.locators import COUNTRY_DROPDOWN, COUNTRY_ITEMS
from locators.pages import DEMO_PAGE

PAGE_CONFIG = {
    DEMO_PAGE: {
        "dropdown": {
            "trigger_locator": COUNTRY_DROPDOWN,
            "item_locator": COUNTRY_ITEMS,
            "label": "Country",
            "first_item": "Canada",
            "expected_values": ["Canada", "India", "United States"],
        },
    },
}
