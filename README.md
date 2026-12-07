# O1ACommonmethods

A Python browser automation project for testing how dashboard filters affect a chart. It uses Selenium WebDriver to interact with the page and pytest-bdd to define readable test scenarios.

The runnable scenario tests **Private Market Benchmarks** and requires access to an approved Capital IQ Pro environment.

## What the chart test checks

The test opens the Filters panel, finds the available dropdowns, and applies a different selectable value to each. It takes a snapshot of the chart before each change and compares the visible SVG geometry, chart labels, and available point data afterward.

Benchmark Region runs before Benchmark Strategy so the region check uses the original strategy. If a named region leaves the chart empty, the test tries another named region. It restores the original region before continuing with the other dropdowns. Public Market Equivalent supports multiple selected values, so the test checks whether the chosen value appears among the selections.

| Result in the log | Meaning |
| --- | --- |
| `PASS` | The test detected a change in the chart geometry, labels, or point data. |
| `FILTER APPLIED, CHART UNCHANGED` | The selected value was confirmed and the chart stayed visible with the same captured content. |
| `FAIL` | A required action or verification failed. The log identifies the dropdown and the step that failed. |

The test checks visible chart behavior. Validating financial values against a trusted data source requires a separate test.

## Install locally

Use Python 3.11 and Chrome with a compatible ChromeDriver. From the project root on macOS or Linux, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set `CHROMEDRIVER` if you manage the driver manually. Set `CHROME_BINARY` if Chrome is installed in a nonstandard location.

## Run the chart scenario

1. Use an approved Capital IQ Pro test environment and a tester account with access to Private Market Benchmarks.
2. Set the environment URL and page selectors in your local `config.yml`. Check the target page path in `locators/pages.py`. The test opens Chrome in a visible window.
3. Set `MI_USERNAME` and `MI_PASSWORD` in the terminal environment or in your local PyCharm run configuration. Keep credentials and environment-specific configuration out of the repository.
4. From the project root, run the chart scenario:

```bash
python -m pytest -q -s tests/test_dropdown.py::test_verify_chart_updates
```

The `-s` flag displays each dropdown result as the test runs. The test prints a summary at the end.

## Share tester feedback

Share the summary with the project maintainer. For a failure, include the affected dropdown, the selected value if you can share it, and the step that failed.

```text
Git commit or release:
Scenario: Chart filters
Operating system and browser:
Result summary:
Dropdown and failure step, if applicable:
Notes:
```

Use synthetic data and placeholders in the public repository. Keep credentials, private environment details, and screenshots or logs from restricted environments in approved private channels.

## Project layout

| Path | Purpose |
| --- | --- |
| `common_methods/wpc_common_methods.py` | WPC methods for dropdown selection and chart verification |
| `tests/test_definitions.py` | Shared pytest-bdd steps |
| `tests/wpc_ui/` | WPC Gherkin feature |
| `tests/test_dropdown.py` | pytest entry point |
| `locators/` and `config.yml` | Page paths, selectors, and run settings |
| `demo/demo.html` | Sample HTML page for local experimentation |


## Publish to GitHub

Create an empty repository on GitHub and copy its HTTPS or SSH clone URL. Leave GitHub's initialization options for README, license, and .gitignore unchecked. Choose the repository visibility before creating it.

From this project's root, run:

```bash
bash publish_to_github.sh https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
```

Git uses your local author identity and GitHub authentication. The script creates the initial commit when needed and pushes the `main` branch. Git rejects a push that would overwrite remote history.
