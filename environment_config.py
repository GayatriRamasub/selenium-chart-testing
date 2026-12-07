from urllib.parse import urljoin, urlsplit

from locators.pages import DEMO_PAGE, PAGE_PATHS
from project_config import CONFIG, ROOT


def page_url(page_name):
    base_url = "." if page_name == DEMO_PAGE else CONFIG["base_url"]
    if not urlsplit(base_url).scheme:
        base_url = (ROOT / base_url).resolve().as_uri()
    return urljoin(base_url.rstrip("/") + "/", PAGE_PATHS[page_name])


ENVIRONMENTS = {
    "local": {page_name: page_url(page_name) for page_name in PAGE_PATHS},
}
