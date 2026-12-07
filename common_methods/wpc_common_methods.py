from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


FILTERS_TOGGLE_XPATH = "//button[.//span[normalize-space(.)='Filters']]"
DROPDOWN_CONTROLS = (
    "select, [role='combobox'], [aria-haspopup='listbox'], "
    "input[aria-autocomplete='list'], "
    "button[aria-expanded]:not([aria-haspopup='menu']):not([aria-haspopup='dialog'])"
)

def get_dropdown_values(driver, trigger_locator, item_locator, label, first_item):
    """Open the labeled dropdown and read from the first item through its siblings."""
    wait = WebDriverWait(driver, 10)

    def find_trigger(browser):
        for element in browser.find_elements(*trigger_locator):
            if element.is_displayed() and element.is_enabled() and element.text == label:
                return element
        return False

    def find_first_item(browser):
        for element in browser.find_elements(*item_locator):
            if element.is_displayed() and element.text == first_item:
                return element
        return False

    wait.until(find_trigger, f"Dropdown trigger missing: {label}").click()
    first = wait.until(find_first_item, f"Dropdown item missing: {first_item}")
    siblings = first.find_elements(By.XPATH, "following-sibling::*")
    return [item.text for item in [first, *siblings] if item.is_displayed()]


def sign_in(driver, login_url, settings, username, password, timeout):
    """Enter the user ID, continue to the password screen, and sign in."""
    wait = WebDriverWait(driver, timeout)
    driver.get(login_url)

    user_id = (By.CSS_SELECTOR, settings.get(
        "username", "input[type='email'], input[autocomplete='username']"
    ))
    next_button = (By.CSS_SELECTOR, settings["next"]) if settings.get("next") else (
        By.XPATH, "//button[normalize-space(.)='Next'] | //input[@value='Next']"
    )
    password_box = (By.CSS_SELECTOR, settings.get("password", "input[type='password']"))
    submit_button = (By.CSS_SELECTOR, settings.get("submit", "button[type='submit']"))

    try:
        username_box = wait.until(EC.element_to_be_clickable(user_id))
    except TimeoutException as exc:
        visible_inputs = [
            {key: field.get_dom_attribute(key) for key in ("id", "name", "placeholder", "type")}
            for field in driver.find_elements(By.TAG_NAME, "input")
            if field.is_displayed()
        ]
        raise AssertionError(
            f"Username selector: {user_id!r}. "
            f"Page title: {driver.title!r}. Visible inputs: {visible_inputs!r}"
        ) from exc

    username_box.send_keys(username)
    wait.until(EC.element_to_be_clickable(next_button)).click()
    wait.until(EC.element_to_be_clickable(password_box)).send_keys(password)
    wait.until(EC.element_to_be_clickable(submit_button)).click()

    try:
        wait.until(EC.url_matches(
            r"^https://www\.capitaliq\.spglobal\.com/web/client/?(?:[?#]|$)"
        ))
    except TimeoutException as exc:
        page = driver.current_url.split("?")[0].split("#")[0]
        raise AssertionError(
            f"After Sign in: page={page!r}, title={driver.title!r}. "
            "Expected the Capital IQ /web/client page."
        ) from exc


def go_to_page(driver, url):
    driver.get(url)


def wait_for_page_loading(driver, settings):
    wait = WebDriverWait(driver, settings["timeout"])
    wait.until(lambda browser: browser.execute_script("return document.readyState") == "complete")
    if settings.get("loading"):
        wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, settings["loading"])))
    try:
        wait.until(EC.visibility_of_element_located((By.XPATH, settings["heading"])))
    except TimeoutException as exc:
        page = driver.current_url.split("?")[0].split("#")[0]
        content_type = driver.execute_script("return document.contentType")
        raise AssertionError(
            f"Benchmarks heading not found. Page: {page!r}, "
            f"title: {driver.title!r}, content type: {content_type!r}"
        ) from exc


def open_outermost_sections(driver, settings):
    """Visit outer sections and open their collapsed panel controls."""
    wait = WebDriverWait(
        driver,
        settings["timeout"],
        ignored_exceptions=(StaleElementReferenceException,),
    )
    toggle_xpath = settings.get("section_toggle_xpath", FILTERS_TOGGLE_XPATH)
    if toggle_xpath:
        locator = (By.XPATH, toggle_xpath)
        toggle = wait.until(
            EC.element_to_be_clickable(locator),
            "The configured section toggle was not clickable.",
        )
        expanded = toggle.get_dom_attribute("aria-expanded")
        if expanded != "true":
            toggle.click()
        wait.until(
            lambda browser: browser.find_element(*locator).get_dom_attribute("aria-expanded") == "true",
            "The configured section toggle did not report an expanded state.",
        )
        print("Configured section toggle is open.")
        return

    root_selector = settings.get("section_root")
    expected_count = settings.get("section_count")
    groups = []

    def visible_sections(browser):
        nonlocal groups
        heading = browser.find_element(By.XPATH, settings["heading"])

        result = browser.execute_script(
            """
            const [heading, selector, count] = arguments;
            const root = selector
                ? document.querySelector(selector)
                : heading.closest("main, [role=main]") || document.body;
            if (!root) return {sections: [], groups: []};

            function sectionsUnder(parent) {
                return [...parent.children].filter(element =>
                    element.localName === "div" &&
                    !element.closest(".ag-root-wrapper, [role='grid'], [role='treegrid']") &&
                    !element.contains(heading) &&
                    (heading.compareDocumentPosition(element) &
                        Node.DOCUMENT_POSITION_FOLLOWING) &&
                    element.getClientRects().length > 0 &&
                    getComputedStyle(element).visibility === "visible"
                );
            }

            const parents = selector || count === null
                ? [root]
                : [root, ...root.querySelectorAll("*")];
            const candidates = parents.map(parent => ({
                parent,
                sections: sectionsUnder(parent)
            }));
            const matches = candidates.filter(({sections}) =>
                sections.length && (count === null || sections.length === count)
            );

            if (matches.length === 1) {
                return {sections: matches[0].sections, groups: []};
            }

            const groups = candidates
                .filter(({sections}) => sections.length > 1)
                .sort((a, b) => b.sections.length - a.sections.length)
                .slice(0, 12)
                .map(({parent, sections}) => ({
                    parent: parent.localName,
                    id: parent.id,
                    className: parent.getAttribute("class"),
                    count: sections.length
                }));

            return {sections: [], groups};
            """,
            heading,
            root_selector,
            expected_count,
        )
        groups = result["groups"]
        return result["sections"]

    try:
        sections = wait.until(visible_sections)
    except TimeoutException as exc:
        raise AssertionError(
            f"No unique group of {expected_count or 'visible'} section divs found "
            f"after the heading. Section groups: {groups!r}"
        ) from exc

    heading = driver.find_element(By.XPATH, settings["heading"])
    toggle_selector = settings.get("section_toggle_selector")

    def section_toggles(browser):
        return browser.execute_script(
            r"""
            const [heading, sections, rootSelector, toggleSelector] = arguments;
            const root = rootSelector
                ? document.querySelector(rootSelector)
                : heading.closest("main, [role=main]") || document.body;
            if (!root) return [];

            const visible = element =>
                element.getClientRects().length > 0 &&
                getComputedStyle(element).visibility === "visible";
            const grid = ".ag-root-wrapper, [role='grid'], [role='treegrid']";
            const panelToggle = "[aria-expanded][aria-controls]";
            const scopes = toggleSelector ? [root] : [...sections, root];
            const toggles = new Set();

            for (const scope of scopes) {
                for (const control of scope.querySelectorAll(toggleSelector || panelToggle)) {
                    if (!visible(control) || control.closest(grid) ||
                        control.matches(":disabled, [aria-disabled='true']") ||
                        !(heading.compareDocumentPosition(control) & Node.DOCUMENT_POSITION_FOLLOWING)) {
                        continue;
                    }

                    if (!toggleSelector) {
                        const ids = (control.getAttribute("aria-controls") || "").trim().split(/\s+/);
                        const controlsPanel = ids.some(id => {
                            const panel = document.getElementById(id);
                            return panel && scope.contains(panel) &&
                                !panel.matches("[role='menu'], [role='listbox'], [role='tree']");
                        });
                        if (!controlsPanel || control.matches("[role='tab'], [aria-haspopup]:not([aria-haspopup='false'])")) {
                            continue;
                        }
                    }
                    toggles.add(control);
                }
            }
            return [...toggles];
            """,
            heading,
            sections,
            root_selector,
            toggle_selector,
        )

    toggles = wait.until(
        section_toggles,
        "No section toggles found. Set section_toggle_selector for this page "
        "if its controls do not identify a panel with aria-controls.",
    )
    for toggle in toggles:
        if toggle.get_dom_attribute("aria-expanded") == "false":
            toggle.click()
            wait.until(
                lambda _: toggle.get_dom_attribute("aria-expanded") == "true",
                "The section toggle did not report an expanded state.",
            )


def _find_chart_svg(driver, settings):
    container = driver
    if settings.get("chart_container"):
        container = driver.find_element(By.CSS_SELECTOR, settings["chart_container"])
    marker = container.find_element(
        By.XPATH,
        "(.//*[local-name()='desc' and "
        "starts-with(normalize-space(.), 'Created with')])[1]",
    )
    return marker.find_element(By.XPATH, "ancestor::*[local-name()='svg'][1]")


def read_chart_paths(driver, settings):
    svg = _find_chart_svg(driver, settings)
    return tuple(
        path.get_dom_attribute("d")
        for path in svg.find_elements(By.CSS_SELECTOR, "path.highcharts-point[d]")
    )


def wait_for_chart_paths(driver, settings, before=None):
    def chart_paths(browser):
        paths = read_chart_paths(browser, settings)
        return paths if paths and paths != before else False

    message = "No SVG paths found." if before is None else "Chart SVG path d values did not change."
    return WebDriverWait(
        driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
    ).until(chart_paths, message)


def _filter_controls(browser, settings, inventory=False):
    toggle_xpath = settings.get("section_toggle_xpath", FILTERS_TOGGLE_XPATH)
    toggle = browser.find_element(By.XPATH, toggle_xpath)
    if toggle.get_dom_attribute("aria-expanded") != "true":
        return [] if inventory else {"controls": [], "apply": None}
    return browser.execute_script(
        r"""
        const [toggle, selector, inventory] = arguments;
        const isVisibleControl = control =>
                control !== toggle && control.getClientRects().length > 0 &&
                getComputedStyle(control).visibility === "visible" &&
                !control.matches(":disabled, [aria-disabled='true']") &&
                !control.closest("footer, [role='grid'], .ag-root-wrapper, .highcharts-container");
        const visibleControls = scope => [...scope.querySelectorAll(selector)]
            .filter(isVisibleControl);
        const ids = (toggle.getAttribute("aria-controls") || "").trim().split(/\s+/);
        const panels = ids.map(id => document.getElementById(id)).filter(Boolean);
        const boundary = toggle.closest("main, [role=main]") || document.body;
        if (inventory) {
            const scope = panels.length ? panels.flatMap(visibleControls) : visibleControls(boundary);
            return [...new Set(scope)].filter(control =>
                toggle.compareDocumentPosition(control) & Node.DOCUMENT_POSITION_FOLLOWING
            ).slice(0, 16).map(control => ({
                tag: control.localName,
                id: control.id,
                className: control.getAttribute("class"),
                label: control.getAttribute("aria-label"),
                role: control.getAttribute("role"),
                expanded: control.getAttribute("aria-expanded"),
                popup: control.getAttribute("aria-haspopup"),
                text: (control.innerText || "").trim().slice(0, 60)
            }));
        }
        // Without aria-controls, look beside the header and its wrappers.
        const scopes = new Set(panels);
        if (!scopes.size) {
            for (let header = toggle; header.parentElement && header.parentElement !== boundary;
                 header = header.parentElement) {
                for (let sibling = header.nextElementSibling; sibling;
                     sibling = sibling.nextElementSibling) {
                    scopes.add(sibling);
                }
            }
        }
        const inPageOrder = (a, b) => a === b ? 0 :
            a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1;
        const orderedScopes = [...scopes].sort(inPageOrder);

        // The Apply or Submit control identifies the filter group.
        // It may be disabled until a value changes.
        const controlGroups = new Map();
        for (const scope of orderedScopes) {
            const actions = scope.querySelectorAll(
                "button, [role='button'], input[type='submit']"
            );
            for (const action of actions) {
                const label = (action.getAttribute("aria-label") ||
                    action.innerText || action.value || "").trim();
                if (!/^(apply|submit)(?: filters?)?$/i.test(label) ||
                    !action.getClientRects().length ||
                    getComputedStyle(action).visibility !== "visible") continue;

                for (let parent = action.parentElement; parent && scope.contains(parent);
                     parent = parent.parentElement) {
                    if (!parent.matches("div, form, section")) continue;
                    const controls = visibleControls(parent);
                    if (controls.length) {
                        if (!controlGroups.has(action)) {
                            const methodology = [...parent.querySelectorAll(
                                "button:not([type='submit']), [role='button']"
                            )].filter(control => {
                                if (!isVisibleControl(control) ||
                                    control.matches("[aria-haspopup='dialog']") ||
                                    !(control.hasAttribute("aria-expanded") ||
                                      control.hasAttribute("aria-controls") ||
                                      control.getAttribute("aria-haspopup") === "listbox")) {
                                    return false;
                                }
                                const references = (control.getAttribute("aria-labelledby") || "")
                                    .trim().split(/\s+/).map(id => document.getElementById(id));
                                const names = [control.getAttribute("aria-label"), control.innerText,
                                    ...references.map(label => label && label.textContent)];
                                return names.some(name =>
                                    name && /^(?:benchmark\s+)?methodology\b/i.test(name.trim())
                                );
                            });
                            const dropdowns = [...new Set([...controls, ...methodology])];
                            controlGroups.set(action, dropdowns.sort(inPageOrder));
                        }
                        break;
                    }
                }
            }
        }
        const firstAction = [...controlGroups.keys()].sort(inPageOrder)[0];
        if (firstAction) {
            return {controls: controlGroups.get(firstAction), apply: firstAction};
        }

        // Some filters update immediately and have no Apply or Submit control.
        const controls = orderedScopes.map(visibleControls).find(items => items.length) || [];
        return {controls, apply: null};
        """,
        toggle,
        ("button, select, input, [tabindex], [role='combobox'], [aria-haspopup]"
         if inventory else settings.get("filter_control_selector", DROPDOWN_CONTROLS)),
        inventory,
    )

def _chart_filter_values(browser, control):
    if control.tag_name == "select":
        return [option.text for option in Select(control).all_selected_options]

    return browser.execute_script(
        r"""
        const [control] = arguments;
        const values = [control.value, control.getAttribute("aria-valuetext"),
            ...(control.innerText || "").split(/\n/)];
        for (const child of control.querySelectorAll("*")) {
            if (!child.children.length && child.getClientRects().length) {
                values.push(child.innerText);
            }
        }
        return values.filter(value => typeof value === "string" && value.trim());
        """,
        control,
    )


def _chart_filter_has_choice(values, choice, *, multiple=False):
    expected = " ".join(choice.split())
    for value in values:
        candidates = [value]
        if multiple:
            candidates.extend(value.split(","))
        if any(" ".join(candidate.split()) == expected for candidate in candidates):
            return True
    return False


def change_chart_control(driver, settings, previous_choice=None, *, requested_choice=None):
    wait = WebDriverWait(
        driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
    )

    toggle_xpath = settings.get("section_toggle_xpath", FILTERS_TOGGLE_XPATH)
    if toggle_xpath:
        expanded = wait.until(
            lambda browser: browser.find_element(By.XPATH, toggle_xpath)
            .get_dom_attribute("aria-expanded")
        )
        if expanded != "true":
            open_outermost_sections(driver, settings)

    def find_control(browser):
        if toggle_xpath:
            group = _filter_controls(browser, settings)
            controls = group["controls"]
            index = settings["control_index"]
            return (controls[index], group["apply"]) if index < len(controls) else False

        heading = browser.find_element(By.XPATH, settings["heading"])
        first_button = heading.find_element(By.XPATH, settings["first_button"])
        container = first_button.find_element(By.XPATH, "ancestor::div[2]")
        rows = container.find_elements(By.XPATH, "./div[.//button]")
        button = rows[settings["control_index"]].find_element(By.TAG_NAME, "button")
        return button, None

    option_selector = (
        f"{settings.get('options') or '.dropdown-item'}, "
        "[role='option'], [role='menuitemradio'], [data-select-option='true']"
    )

    def visible_options(browser):
        return [
            option for option in browser.find_elements(By.CSS_SELECTOR, option_selector)
            if option.is_displayed() and option.get_dom_attribute("data-select-option-hidden") != "true"
        ]

    def eligible_choice(text, excluded):
        value = " ".join(text.casefold().split())
        if requested_choice is not None:
            return value == " ".join(requested_choice.casefold().split())
        return bool(value) and value not in excluded

    def begin_selection(browser):
        result = find_control(browser)
        if not result:
            return False
        button, apply_control = result
        current_label = button.text.strip()
        control_label = button.get_dom_attribute("aria-label") or ""
        name = " ".join(f"{control_label} {current_label}".casefold().split())
        benchmark_region = "benchmark region" in name
        excluded_choices = {current_label, previous_choice}
        if benchmark_region:
            excluded_choices.add("All")
            excluded_choices.add("All Regions")
            if button.tag_name != "select":
                excluded_choices.update(_chart_filter_values(browser, button))
                # The rendered label and value can be concatenated, e.g. "Benchmark RegionAmericas".
                for value in tuple(excluded_choices):
                    if value and value.casefold().startswith("benchmark region"):
                        excluded_choices.add(value[len("Benchmark Region"):].strip())
        excluded_choices = {
            " ".join(value.casefold().split()) for value in excluded_choices if value
        }
        if button.tag_name == "select":
            dropdown = Select(button)
            for option in dropdown.options:
                text = option.text.strip()
                if (eligible_choice(text, excluded_choices) and option.is_enabled()
                        and not option.is_selected()):
                    option.click()
                    return apply_control, text, excluded_choices, set(), False, False
            raise AssertionError(f"No alternative option for {dropdown.first_selected_option.text!r}.")
        confirm_before_apply = apply_control is not None and (
            "public market equivalent" in name
        )
        before_ids = {option.id for option in visible_options(browser)}
        expects_popup = button.get_dom_attribute("aria-haspopup") in {"true", "listbox", "menu"}
        try:
            button.click()
        except ElementClickInterceptedException:
            return False
        return apply_control, None, excluded_choices, before_ids, expects_popup, confirm_before_apply

    try:
        (apply_control, native_choice, excluded_choices, before_ids,
         expects_popup, confirm_before_apply) = wait.until(begin_selection)
    except TimeoutException as exc:
        if not toggle_xpath:
            raise
        candidates = _filter_controls(driver, settings, inventory=True)
        raise AssertionError(
            f"Filters control candidates: {candidates!r}. "
            f"No dropdown matched at control_index={settings['control_index']}."
        ) from exc
    def apply_filter_change(choice):
        print(f"Selected chart filter option: {choice!r}.")
        if apply_control is not None:
            def enabled_apply(browser):
                action = _filter_controls(browser, settings)["apply"]
                if (
                    action is not None
                    and action.is_displayed()
                    and action.is_enabled()
                    and action.get_dom_attribute("aria-disabled") != "true"
                ):
                    try:
                        action.click()
                    except ElementClickInterceptedException:
                        return False
                    return True
                return False

            wait.until(
                enabled_apply,
                "Selected a filter option, but Apply or Submit did not become clickable.",
            )
            print("Applied the chart filter change.")
        return choice

    if native_choice is not None:
        return apply_filter_change(native_choice)

    def opened_options(browser):
        return [option for option in visible_options(browser) if option.id not in before_ids]

    def choose_option(browser):
        for option in opened_options(browser):
            if not option.is_enabled():
                continue
            text = option.text.strip()
            if not eligible_choice(text, excluded_choices):
                continue
            if any(option.get_dom_attribute(name) == "true" for name in (
                "aria-disabled", "aria-selected", "data-select-option-disabled"
            )):
                continue
            try:
                option.click()
            except ElementClickInterceptedException:
                return False
            return text
        return False

    def dismiss_option_popup(browser):
        try:
            if opened_options(browser):
                ActionChains(browser).send_keys(Keys.ESCAPE).perform()
        except StaleElementReferenceException:
            return False
        return True

    try:
        choice = wait.until(choose_option)
    except TimeoutException as exc:
        wait.until(dismiss_option_popup)
        if toggle_xpath or previous_choice is not None or expects_popup:
            raise AssertionError("No different selectable chart dropdown item appeared.") from exc
        return None  # A plain button may update the chart directly.

    if confirm_before_apply:
        observed_values = []

        def click_outside_popup(browser):
            if not opened_options(browser):
                return True
            heading = browser.find_element(By.XPATH, settings["heading"])
            if not heading.is_displayed():
                return False
            try:
                heading.click()
            except ElementClickInterceptedException:
                return False
            return True

        wait.until(
            click_outside_popup,
            f"Could not click outside the Public Market Equivalent menu after choosing {choice!r}.",
        )
        wait.until(
            lambda browser: not opened_options(browser),
            f"The Public Market Equivalent menu stayed open after choosing {choice!r}.",
        )

        toggle = driver.find_element(By.XPATH, toggle_xpath)
        if toggle.get_dom_attribute("aria-expanded") == "false":
            open_outermost_sections(driver, settings)

        def selection_is_displayed(browser):
            for control in _filter_controls(browser, settings)["controls"]:
                label = control.get_dom_attribute("aria-label") or ""
                if "public market equivalent" in f"{label} {control.text}".casefold():
                    observed_values[:] = _chart_filter_values(browser, control)
                    return _chart_filter_has_choice(observed_values, choice, multiple=True)
            return False

        try:
            wait.until(selection_is_displayed)
        except TimeoutException as exc:
            detail = (
                f"Dropdown showed {observed_values!r}."
                if observed_values else "No displayed value could be read from the dropdown."
            )
            raise AssertionError(
                f"Public Market Equivalent did not confirm {choice!r} before Apply. {detail}"
            ) from exc
        print(f"Public Market Equivalent accepted {choice!r} before Apply.")
    else:
        wait.until(dismiss_option_popup)
    wait.until(
        lambda browser: not opened_options(browser),
        "The dropdown popup stayed open after selecting an option.",
    )
    return apply_filter_change(choice)


def make_first_change_to_chart_control(driver, settings):
    """Capture the chart baseline, then change the control."""
    initial_paths = wait_for_chart_paths(driver, settings)
    first_choice = change_chart_control(driver, settings)
    return initial_paths, first_choice



def _wait_for_chart_content(driver, settings, before=None):
    """Compare visible chart geometry and displayed data or labels."""
    def chart_content(browser):
        svg = _find_chart_svg(browser, settings)
        snapshot = browser.execute_script(
            """
            const [svg] = arguments;
            const visible = element =>
                element.getClientRects().length > 0 &&
                getComputedStyle(element).visibility === "visible";

            const points = [...svg.querySelectorAll("path.highcharts-point[d]")].filter(visible);
            const labels = [...svg.querySelectorAll(
                ".highcharts-axis-labels text, .highcharts-data-label text, " +
                ".highcharts-legend-item:not(.highcharts-legend-item-hidden) text, " +
                "text.highcharts-title, text.highcharts-subtitle"
            )].filter(visible);
            return {
                "SVG paths": points.map(point => point.getAttribute("d")),
                "point data": points.map(point => point.getAttribute("aria-label") || ""),
                "chart labels": labels.map(label => label.textContent.trim()).filter(Boolean)
            };
            """,
            svg,
        )
        has_content = snapshot["SVG paths"] or snapshot["chart labels"]
        return snapshot if has_content and snapshot != before else False

    message = (
        "No visible chart content found." if before is None
        else "The chart's SVG paths, point data, and labels did not change."
    )
    return WebDriverWait(
        driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
    ).until(chart_content, message)


def _confirm_applied_chart_filter(driver, settings, choice):
    """Reopen Filters and check the selected value on the same indexed control."""
    if not choice:
        raise AssertionError("The dropdown did not return a selected value.")

    open_outermost_sections(driver, settings)
    index = settings["control_index"]

    observed_values = []

    def selection_matches(browser):
        controls = _filter_controls(browser, settings)["controls"]
        if index >= len(controls):
            return False
        control = controls[index]
        label = control.get_dom_attribute("aria-label") or ""
        multiple = "public market equivalent" in f"{label} {control.text}".casefold()
        observed_values[:] = _chart_filter_values(browser, control)
        return _chart_filter_has_choice(observed_values, choice, multiple=multiple)

    try:
        WebDriverWait(
            driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
        ).until(selection_matches)
    except TimeoutException as exc:
        raise AssertionError(
            f"Could not confirm that {choice!r} was retained after Apply. "
            f"Dropdown showed {observed_values!r}."
        ) from exc


def _benchmark_region_value(driver, settings):
    open_outermost_sections(driver, settings)
    index = settings["control_index"]

    def read_region(browser):
        controls = _filter_controls(browser, settings)["controls"]
        if index >= len(controls):
            return False
        values = _chart_filter_values(browser, controls[index])
        for value in values:
            if value.casefold().startswith("benchmark region"):
                region = value[len("Benchmark Region"):].strip(" :")
                if region:
                    return region
        return next((value for value in values if value.casefold() != "benchmark region"), False)

    return WebDriverWait(
        driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
    ).until(read_region, "Could not read the original Benchmark Region.")


def _retry_benchmark_region(driver, settings, original, empty_region):
    print(f"Benchmark Region {empty_region!r} left no visible chart. Trying another region.")
    choice = None
    try:
        choice = change_chart_control(driver, settings, previous_choice=original)
        after = _wait_for_chart_content(driver, settings)
        _confirm_applied_chart_filter(driver, settings, choice)
    except (AssertionError, WebDriverException) as exc:
        reason = (getattr(exc, "msg", None) or str(exc) or type(exc).__name__).splitlines()[0]
        attempt = f"region {choice!r}" if choice else "another named region"
        raise AssertionError(
            f"Could not verify {attempt} after {empty_region!r} left no visible chart. {reason}"
        ) from exc
    return choice, after


def _restore_benchmark_region(driver, settings, original):
    if _benchmark_region_value(driver, settings).casefold() != original.casefold():
        change_chart_control(driver, settings, requested_choice=original)
        _confirm_applied_chart_filter(driver, settings, original)
    _wait_for_chart_content(driver, settings)
    print(f"Restored Benchmark Region {original!r} before testing the remaining dropdowns.")


def verify_all_chart_dropdowns(driver, settings):
    """Check one change per dropdown and report how the result was verified."""
    wait = WebDriverWait(
        driver, settings["timeout"], ignored_exceptions=(StaleElementReferenceException,)
    )
    if not settings.get("section_toggle_xpath", FILTERS_TOGGLE_XPATH):
        raise ValueError("Set section_toggle_xpath to identify the Filters panel.")

    controls = wait.until(
        lambda browser: _filter_controls(browser, settings)["controls"],
        "No visible, enabled dropdowns found in the open Filters panel.",
    )
    labels = [
        control.get_dom_attribute("aria-label") or control.text.strip()
        for control in controls
    ]
    print(f"Testing {len(labels)} chart filter dropdowns.")
    failures = []
    chart_updates = 0
    confirmed_filters = 0

    indexed_labels = sorted(
        enumerate(labels), key=lambda item: "benchmark region" not in item[1].casefold()
    )
    for index, label in indexed_labels:
        description = f"Dropdown {index + 1}: {label or '(unlabeled)'}"
        print(f"Testing {description}")
        stage = "reading the current chart"
        original_region = None
        try:
            control_settings = dict(settings, control_index=index)
            before = _wait_for_chart_content(driver, control_settings)
            stage = "selecting and applying one option"
            if "benchmark region" in label.casefold():
                original_region = _benchmark_region_value(driver, control_settings)
            choice = change_chart_control(driver, control_settings)
            stage = f"checking the chart after applying {choice!r}"
            try:
                after = _wait_for_chart_content(driver, control_settings, before)
            except TimeoutException:
                stage = f"confirming the applied value {choice!r}"
                _confirm_applied_chart_filter(driver, control_settings, choice)
                stage = "checking that the chart is still available"
                try:
                    after = _wait_for_chart_content(driver, control_settings)
                except TimeoutException:
                    if original_region is None:
                        raise
                    stage = "trying another Benchmark Region after an empty chart"
                    choice, after = _retry_benchmark_region(
                        driver, control_settings, original_region, choice
                    )
            else:
                if original_region is not None or "public market equivalent" in label.casefold():
                    stage = f"confirming the applied value {choice!r}"
                    _confirm_applied_chart_filter(driver, control_settings, choice)

            changed = ", ".join(key for key in before if before[key] != after[key])
            if changed:
                chart_updates += 1
                print(f"PASS {description} ({changed} changed)")
            else:
                confirmed_filters += 1
                print(f"FILTER APPLIED, CHART UNCHANGED {description}: {choice!r}")
        except (AssertionError, WebDriverException) as exc:
            message = (getattr(exc, "msg", None) or str(exc) or type(exc).__name__).splitlines()[0]
            detail = f"{description} failed while {stage}: {message}"
            failures.append(detail)
            print(f"FAIL {detail}")
        finally:
            if original_region is not None:
                try:
                    _restore_benchmark_region(driver, control_settings, original_region)
                except (AssertionError, WebDriverException) as exc:
                    detail = f"Could not restore Benchmark Region {original_region!r}. {exc}"
                    failures.append(detail)
                    print(f"FAIL {detail}")

    print(f"Results: {chart_updates} chart updates, {confirmed_filters} confirmed filters "
          f"with unchanged charts, {len(failures)} failures.")
    if failures:
        raise AssertionError("Chart filter checks failed:\n" + "\n".join(failures))
