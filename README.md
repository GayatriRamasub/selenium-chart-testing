# O1ACommonmethods

A Python, Selenium, and pytest starter project with one browser test against a local demo page.

## Run the test

Open Terminal in the extracted project folder. Use Python 3.11 and a Chrome or Chromium installation with a matching driver.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

Expected result: `1 passed`.

Selenium can manage the driver when Chrome is installed and driver downloads are available. If you already have a matching driver, set `CHROMEDRIVER` to its absolute path. Set `CHROME_BINARY` if Chrome or Chromium is installed in a nonstandard location. If browser setup blocks progress on Mojave, continue in Codespaces with Chrome or Chromium and its matching driver installed in the container.

## Where to start enhancing

- `tests/test_dropdown.py` contains the specific scenario and assertion.
- `tests/test_definitions.py` opens the configured page and calls the reusable method.
- `common_methods/vpc_common_methods.py` opens the dropdown and reads visible values from the first matching item through its following siblings.
- `locators/` contains page names, locators, and per-page settings.
- `environment_config.py` maps the demo page to its URL in the single local environment.
