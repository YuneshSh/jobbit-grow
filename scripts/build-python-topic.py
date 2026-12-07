"""Build topics/python.json from the python-for-qe-class repo.

Usage: python3 scripts/build-python-topic.py ../python-for-qe-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-19: Python for testers, from the first script to pytest, API and UI
    automation, CI and testing AI, with the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building the repo's pytest framework
    from an empty folder. Its text lives in BUILD below; its code snippets are cut from
    the real repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/python-for-qe-class"
BLOB = REPO + "/blob/main/"
L = "lessons/"
FW = "framework/"

LESSONS_SECTION = "Python for QEs"
BUILD_SECTION = "Build it: a pytest framework from scratch"

# Snippet specs: ("file", "def name") for a whole function or method with its decorators,
# or ("file", start regex, end regex | line count) for any other piece.
# id, title, summary, lesson file, the test shown as the code example, extra snippets
ITEMS = [
    ("00", "Setup and your first script", "Python 3.12+, a virtual environment with venv or uv, `pip install -r requirements.txt`, and a first script: a health check for the demo shop that prints PASS or FAIL and sets the exit code.", "test_00_setup.py", "test_the_script_runs_from_the_command_line", [("basics/hello_qa.py", "def check_health"), ("basics/hello_qa.py", r'^if __name__', r"sys.exit")]),
    ("01", "Types, variables and operators", "int, float, str, bool and None, why `0.1 + 0.2 != 0.3` matters for price checks, Decimal for money, converting text from a page, truthiness, and f-strings for readable messages.", "test_01_types_operators.py", "test_floats_are_not_exact", [(L + "test_01_types_operators.py", "def test_truthiness")]),
    ("02", "Control flow and functions", "if/elif/else, for and while loops, default and keyword-only arguments, the mutable default trap, `*args` and `**kwargs`, and a retry helper that takes a function as an argument.", "test_02_control_flow_functions.py", "test_mutable_default_argument_trap", [(FW + "retry.py", "def retry")]),
    ("03", "Collections and comprehensions", "list, dict, set and tuple for test data: finding duplicate users with Counter, diffing two API responses, comprehensions, sorting with a key, unpacking and the copy trap.", "test_03_collections.py", "test_diff_two_api_responses", [(L + "test_03_collections.py", "def diff")]),
    ("04", "Strings, regex and files", "Everyday string methods, regular expressions to pull an order number out of a message or errors out of a log, pathlib, and reading CSV and JSON test data.", "test_04_strings_regex_files.py", "test_regex_find_every_error_in_a_log_file", [(FW + "data.py", "def load_csv")]),
    ("05", "Errors, modules and packages", "try/except/else/finally, `pytest.raises`, custom exceptions with one base class, `raise ... from e`, modules and packages, and the `__main__` guard.", "test_05_errors_modules.py", "test_exception_chaining_keeps_the_cause", [(FW + "errors.py", "class ApiError")]),
    ("06", "Classes for test code", "Just enough OOP to read and build a framework: classes and `self`, properties, dunder methods, dataclasses for test data, a frozen User, and inheritance. For OOP in depth, see Java for QEs.", "test_06_classes.py", "test_frozen_dataclass_user_from_the_framework", [(FW + "data.py", r"^@dataclass", r"^STANDARD_USER")]),
    ("07", "pytest basics", "How pytest finds tests, plain asserts with readable diffs, `pytest.raises` and `approx`, skip and strict xfail, and selecting tests with `-k`, `-x` and `--lf`. Unit tests for the shop's cart rules.", "test_07_pytest_basics.py", "test_coupon_takes_ten_percent_off", [(L + "test_07_pytest_basics.py", "def test_half_coupon_should_give_free_shipping"), ("growshop/shop.py", "def cart_total")]),
    ("08", "Fixtures", "Setup and teardown with `yield`, fixture scopes, `conftest.py`, fixtures that use fixtures, a factory fixture that cleans up after itself, and the built-ins: tmp_path, monkeypatch, capsys, request.", "test_08_fixtures.py", "test_factory_fixture_makes_many_orders", [("conftest.py", "def fresh_user"), ("conftest.py", "def make_order")]),
    ("09", "Data-driven tests", "`@pytest.mark.parametrize` with readable ids, a login matrix from CSV, product data from JSON, coupons from YAML, stacked parametrize, boundary values with `pytest.param`, and Faker.", "test_09_data_driven.py", "test_login_matrix_from_csv", [(L + "test_09_data_driven.py", "def test_boundary_values_for_quantity")]),
    ("10", "Mocks and fakes", "Replace the slow payment gateway: Mock with return values and call checks, side_effect for timeouts, spec to catch typos, patch, monkeypatch, a handwritten fake, and freezegun for time.", "test_10_mocks_fakes.py", "test_mock_records_how_it_was_called", [("growshop/shop.py", "def checkout"), (L + "test_10_mocks_fakes.py", "def test_sale_is_active_one_minute_before_midnight")]),
    ("11", "Config, markers and plugins", "pytest settings in pyproject.toml, settings per environment with environment variables on top, a `--env` option, markers with `--strict-markers`, a hook that skips slow tests, and parallel runs with xdist.", "test_11_config_markers_plugins.py", "test_environment_variables_win", [(FW + "config.py", "def load_settings"), ("conftest.py", "def pytest_collection_modifyitems")]),
    ("12", "API testing with requests", "requests and Session, query parameters, auth tokens, create-read-update-delete on orders, response schemas with pydantic, an ApiClient with clear errors, response time and timeouts.", "test_12_api_testing.py", "test_crud_on_orders", [(FW + "api_client.py", "def request"), (FW + "models.py", "class Product")]),
    ("13", "Playwright for Python", "pytest-playwright's page fixture, role and label locators, auto-waiting `expect`, a full checkout, saved login state and traces, plus a TypeScript to Python cheat sheet for the Playwright track.", "test_13_playwright_python.py", "test_checkout_end_to_end", [(L + "test_13_playwright_python.py", "def test_saved_login_state")]),
    ("14", "Building a framework", "Page objects with locators and actions, a Header component shared by every page, chaining with `return self`, and API + UI together: create the order through the API, check it in the browser.", "test_14_framework.py", "test_create_data_by_api_check_it_in_the_ui", [(FW + "pages/products_page.py", r"^class ProductsPage", 20)]),
    ("15", "Database checks", "Check what the API really saved: order rows and line items in SQLite, money as Decimal, nothing saved after a failed request, hashed passwords, parameterised SQL vs injection, and rollback.", "test_15_database_checks.py", "test_line_items_add_up_to_the_subtotal", [(FW + "db_checks.py", "def query"), (L + "test_15_database_checks.py", "def test_parameters_stop_sql_injection")]),
    ("16", "Reports, logs and screenshots", "pytest-html and JUnit XML reports, caplog and your own loggers, and a `pytest_runtest_makereport` hook that saves a screenshot of every failed UI test into the HTML report.", "test_16_reports_logs.py", "test_logging_is_captured", [("conftest.py", "def pytest_runtest_makereport")]),
    ("17", "Running pytest in CI", "A GitHub Actions workflow: Python 3.12 and 3.14 matrix, pip cache, Chromium for Playwright, four parallel workers, reports uploaded even on failure, and a manual run with a planted bug.", "test_17_ci.py", "test_tests_do_not_depend_on_order", [(".github/workflows/python-tests.yml", r"^jobs:", r"!  planted-failure-report:")]),
    ("18", "Testing AI features", "An AI description writer gives different words every time, so test properties, not text: rule checks, an LLM as judge with a rubric, pass rates over many runs, a golden set and prompt injection.", "test_18_testing_ai_features.py", "test_pass_rate_over_many_runs", [(FW + "ai_eval.py", "def rule_problems"), (FW + "ai_eval.py", "def evaluate")]),
    ("19", "AI agents that help you test", "An agent turns a user story into structured test cases and drafts pytest code. Guardrails check the draft, it runs against the app, and a person reviews it before it joins the suite.", "test_19_ai_agents.py", "test_the_draft_actually_runs_and_passes", [(FW + "agent.py", "def review_generated_code")]),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section.
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Create the project and a virtual environment",
        "summary": "Start from an empty folder: a **virtual environment** for this project only, a pinned `requirements.txt`, and pytest settings in `pyproject.toml`. Then `pytest` runs and finds nothing, which is a good start.",
        "steps": [
            "Run `python -m venv .venv` (or `uv venv`) and activate it.",
            "Write `requirements.txt` with exact versions: pytest, requests, pydantic, PyYAML, Faker, pytest-playwright, pytest-xdist, pytest-html.",
            "Run `pip install -r requirements.txt`, then `python -m playwright install chromium`.",
            "Create `pyproject.toml` with a `[tool.pytest.ini_options]` table: `testpaths`, `addopts` and your markers.",
            "Add `.venv/`, `reports/` and `test-results/` to `.gitignore`.",
        ],
        "snippets": [("requirements.txt", r"^pytest==", r"^anthropic"), ("pyproject.toml", r"^\[tool.pytest.ini_options\]", r"^filterwarnings")],
        "qa": [
            ("Why pin exact versions in requirements.txt?", "So every laptop and every CI run tests with the same libraries. An unpinned install picks up new releases without warning, and a test that passed yesterday can fail today for reasons unrelated to your code."),
            ("Why does --strict-markers belong in addopts from day one?", "It turns a mistyped marker into an error. Without it, @pytest.mark.smok silently creates a new marker, and that test never runs in your smoke job."),
        ],
    },
    {
        "id": "b2", "title": "Give the tests an app to test",
        "summary": "The framework needs something stable to test. The **Grow Shop** is a small app in plain Python: a JSON API, four web pages and a SQLite file. Tests start it on a free port, so they never depend on a website you do not control.",
        "steps": [
            "`growshop/shop.py` holds the business rules as pure functions: prices, coupons, shipping.",
            "`growshop/app.py` serves the API and pages with the standard library's `ThreadingHTTPServer`.",
            "`start_in_background(port=0)` starts it on a thread on any free port and returns the server.",
            "Run `python -m growshop` to try it yourself at http://127.0.0.1:3400.",
        ],
        "snippets": [("growshop/app.py", "def start_in_background")],
        "qa": [
            ("Why test against a local demo app instead of a public practice site?", "A public site can change, go down or show different data, so tests fail for reasons unrelated to your code. A local app that the tests start themselves is fast, always the same, works offline and in CI, and you can plant the bugs you want to find."),
            ("Why start a test server on port 0?", "Port 0 asks the operating system for any free port. Parallel workers and other programs never clash, and the test reads the real port back from the server to build its base URL."),
        ],
    },
    {
        "id": "b3", "title": "Fixtures that start the app and clean up",
        "summary": "`conftest.py` is where the framework meets pytest. A **session** fixture starts the shop once per run, `base_url` tells every test where it is, and a **function** fixture creates a fresh user for each test and deletes it afterwards.",
        "steps": [
            "`shop` is `scope=\"session\"`: start the server, `yield` it, then shut it down.",
            "`base_url` overrides pytest-playwright's fixture, so `page.goto(\"/login\")` works too.",
            "`fresh_user` creates a unique user through the API, yields it, and deletes it in the teardown.",
            "`logged_in_api` builds on `api` and `fresh_user`: fixtures can use fixtures.",
        ],
        "snippets": [("conftest.py", "def shop"), ("conftest.py", "def fresh_user")],
        "qa": [
            ("How do you choose a fixture's scope?", "Use the widest scope that is still safe. Things that are expensive and never changed by tests, like starting the app, can be session-scoped. Anything a test changes, like a user or an API client with a token, should be function-scoped so every test starts clean."),
            ("Why is teardown after yield better than a cleanup step at the end of the test?", "Code after yield runs even when the test fails halfway. A cleanup line at the end of a test is skipped as soon as an assert fails, so the data piles up and breaks later tests."),
        ],
    },
    {
        "id": "b4", "title": "An API client and response models",
        "summary": "`ApiClient` wraps a `requests.Session`: one place for the base URL, timeout, token, logging and error handling. **pydantic** models check that every response has the right shape and types.",
        "steps": [
            "`request(method, path, expected=...)` sends the call, logs it, and raises `ApiError` with the body on an unexpected status.",
            "`login()` stores the token in the session headers, so every later call is authenticated.",
            "Business methods like `create_order()` return a validated `Order` model, not raw JSON.",
            "`Product` uses `extra=\"forbid\"`, so an undocumented new field fails the test.",
        ],
        "snippets": [(FW + "api_client.py", "def request"), (FW + "api_client.py", "def create_order")],
        "qa": [
            ("Why not call requests directly in every test?", "Tests should say what they check, not how HTTP works. The client keeps the base URL, auth, timeouts, logging and errors in one place, so a test is one readable line per step and a change to the API is fixed once."),
            ("What does pydantic add to an API test?", "It validates the whole response at once: required fields, types, ranges and allowed values, and it reports every problem with the field name. You get a schema check for free every time you call the client."),
        ],
    },
    {
        "id": "b5", "title": "Custom exceptions and a retry helper",
        "summary": "Clear failures save debugging time. Every framework error extends one `FrameworkError`, and `ApiError` carries the method, URL, status and body. A small `retry` helper handles things that are known to be eventually ready.",
        "steps": [
            "`FrameworkError` is the base class; `ApiError`, `ConfigError` and `TestDataError` extend it.",
            "`ApiError.__init__` builds the message from its fields, so the report shows exactly which call failed.",
            "`retry(action, attempts, delay, exceptions)` calls a function until it stops raising, then re-raises the last error.",
            "Use `wait_until(condition, timeout)` to poll instead of `time.sleep`.",
        ],
        "snippets": [(FW + "errors.py", r"^class FrameworkError", r"^class ConfigError"), (FW + "retry.py", "def retry")],
        "qa": [
            ("Why give framework exceptions a common base class?", "Callers can catch everything the framework raises on purpose with one except, without also catching unrelated errors, and the class name in a failure tells you which layer broke."),
            ("When is retrying acceptable in a test framework?", "Only for things that are known to be eventually consistent, like a service starting or an email arriving, with a small limit and a log of each retry. Retrying assertions or whole tests hides real bugs."),
        ],
    },
    {
        "id": "b6", "title": "Test data from files and Faker",
        "summary": "Test data lives in `data/`: CSV for tables like login cases, JSON for API bodies, YAML for rules. A frozen `User` dataclass keeps users read-only, and **Faker** makes unique, realistic users on demand.",
        "steps": [
            "`load_csv`, `load_json` and `load_yaml` find files in `data/` and raise `TestDataError` if one is missing.",
            "`User` is `@dataclass(frozen=True)` with `repr=False` on the password, so it never appears in reports.",
            "`User.from_row(row)` turns a CSV row into a User.",
            "`new_user(faker)` adds a random suffix, so parallel tests never collide.",
        ],
        "snippets": [(FW + "data.py", r"^@dataclass", r"^STANDARD_USER"), (FW + "data.py", "def new_user")],
        "qa": [
            ("Why keep test data in files instead of in the test code?", "Tables of cases are easier to read and review as data, anyone can add a case without touching code, and the same file can feed several tests. Keep tiny, test-specific values in the test itself."),
            ("Why must generated test data be unique?", "Tests run in parallel and are re-run after failures. Fixed usernames collide with data from another worker or an earlier run; a unique suffix makes every test independent."),
        ],
    },
    {
        "id": "b7", "title": "Page objects and a header component",
        "summary": "Every page gets a class with its **locators** and **actions**. `BasePage` holds the page and base URL and opens the page; the `Header` is a **component** that every page holds. Tests read like the user's steps.",
        "steps": [
            "`BasePage.open()` goes to `base_url + path` and returns `self`, so calls chain.",
            "`LoginPage` finds fields by label and role: `get_by_label(\"Username\")`, `get_by_role(\"button\", name=\"Log in\")`.",
            "`ProductsPage.add_to_cart(name, times)` hides how a product card is found.",
            "`Header` is created inside `BasePage`: composition, so every page gets `page.header.cart_count`.",
        ],
        "snippets": [(FW + "pages/base_page.py", r"^class BasePage", r"return self"), (FW + "pages/login_page.py", r"^class LoginPage", r"return self")],
        "qa": [
            ("Should page objects contain assertions?", "Usually not. Page objects expose locators and actions, and tests decide what to check. That keeps page objects reusable for many different checks, and the assertions stay visible in the test."),
            ("Why is the header a component and not part of a base page?", "It is a piece of UI with its own locators and actions. As a separate class it is written once, can be tested on its own, and pages that have it simply hold one."),
        ],
    },
    {
        "id": "b8", "title": "Settings per environment and markers",
        "summary": "The same tests run on your laptop, in CI and against staging. Settings come from `config/default.yaml`, then `config/<env>.yaml`, and environment variables win. A `--env` option and a hook make pytest aware of them.",
        "steps": [
            "`load_settings(env)` merges the two YAML files and `GROW_*` environment variables into a frozen `Settings`.",
            "Values are converted to the right type: `GROW_HEADLESS=false` becomes a real `False`.",
            "`pytest_addoption` adds `--env` and `--runslow`; the `settings` fixture reads `--env`.",
            "`pytest_collection_modifyitems` skips tests marked `slow` unless you pass `--runslow`.",
        ],
        "snippets": [(FW + "config.py", "def load_settings"), ("conftest.py", "def pytest_addoption")],
        "qa": [
            ("Why should environment variables override the config files?", "So CI and each developer can change a value, such as a URL, timeout or secret, without editing a shared file. Secrets in particular must never be committed, so they always arrive through the environment."),
            ("What is a pytest hook, and when do you write one?", "A function with a reserved name that pytest calls at a certain moment: adding options, changing the collected tests, building reports. Write one when a fixture is not enough, for example to skip a whole group of tests or attach evidence to a report."),
        ],
    },
    {
        "id": "b9", "title": "Database checks and failure screenshots",
        "summary": "Two kinds of evidence. `DbChecker` reads the database with **parameterised SQL** to prove what an API call saved. A `pytest_runtest_makereport` **hook** saves a screenshot and the page HTML for every failed UI test and puts the picture in the HTML report.",
        "steps": [
            "`DbChecker.query(sql, params)` always passes values as `?` parameters and returns dicts.",
            "Helpers like `order(order_id)` and `items_add_up(order_id)` keep SQL out of the tests.",
            "The hook wraps report creation: if the call phase failed and the test used `page`, save the evidence.",
            "Run `pytest --html=reports/report.html --self-contained-html` and open the report.",
        ],
        "snippets": [(FW + "db_checks.py", "def query"), ("conftest.py", "def pytest_runtest_makereport")],
        "qa": [
            ("Why check the database when the API already returned 201?", "The response only says what the API claims. A database check proves the order, its line items and its total were really stored correctly, and that a failed request left nothing behind."),
            ("What evidence should a failed UI test leave?", "A screenshot of the moment it failed, the page HTML or a Playwright trace, the error with expected and actual values, and the logs. With those, most failures can be diagnosed without re-running the test."),
        ],
    },
    {
        "id": "b10", "title": "Run it all in CI",
        "summary": "A GitHub Actions workflow runs the whole suite on every push and pull request, on an old and a new Python, with four parallel workers, and uploads the reports even when tests fail.",
        "steps": [
            "Use `actions/setup-python` with `cache: pip` and a matrix of `3.12` and `3.14`.",
            "Install the requirements, then `python -m playwright install --with-deps chromium`.",
            "Run `pytest -n 4 --dist loadfile --junitxml=... --html=...`.",
            "Upload `reports/` and `test-results/` with `if: always()`.",
            "Add a `workflow_dispatch` input to start a run with a planted bug and watch it go red.",
        ],
        "snippets": [(".github/workflows/python-tests.yml", r"^    steps:", r"!  planted-failure-report:")],
        "qa": [
            ("Why upload test reports with if: always()?", "Steps after a failed step are skipped by default, and a failed run is exactly when you need the report and screenshots. if: always() makes the upload run no matter what happened before."),
            ("What must be true before you run tests in parallel?", "Every test must be independent: its own data, no shared global state, no reliance on order, and unique names for anything it creates. Then pytest-xdist can spread tests across workers safely."),
        ],
    },
]


def bullets(text):
    """Model answers are shown as bullet points: one sentence per bullet."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`(*])", " ".join(text.split()))
    return [p.strip() for p in parts if p.strip()]


def parse(readme):
    text = readme.split("## Interview questions & answers", 1)[1].split("\n---", 1)[0]
    qa = {}
    for block in re.split(r"\n(?=### )", text):
        lines = block.strip().splitlines()
        if not lines or not lines[0].startswith("### "):
            continue
        head = lines[0][4:]
        m = re.search(r"\((\d\d[a-z]?)\)", head)
        sid = m.group(1) if m else ("general" if head.startswith("General") else None)
        for para in re.split(r"\n\s*\n", "\n".join(lines[1:]).strip()):
            m = re.match(r"\*\*(.+?)\*\*\s*(.*)", para.strip(), re.S)
            if m:
                qa.setdefault(sid, []).append({"q": m.group(1).strip(), "a": bullets(m.group(2))})
    return qa


LANG = {".py": "python", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".toml": "yaml", ".txt": "yaml"}


def snippet(rel, body):
    while body and not body[-1].strip():
        body.pop()
    ind = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    return {"file": rel, "lang": LANG.get(pathlib.Path(rel).suffix, "python"), "code": "\n".join(l[ind:] for l in body)}


def function(root, rel, name):
    """A whole function or method (`def name`), with its decorators, ending where the indentation does."""
    lines = (root / rel).read_text().splitlines()
    n = next((i for i, l in enumerate(lines) if re.match(r"\s*" + re.escape(name) + r"\(", l)), None)
    if n is None:
        raise SystemExit(f"function not found: {rel} {name}")
    indent = len(lines[n]) - len(lines[n].lstrip())
    # Walk up over decorators, including ones that span several lines.
    s = k = n
    while k > 0 and lines[k - 1].strip() and (
            len(lines[k - 1]) - len(lines[k - 1].lstrip()) > indent or lines[k - 1].lstrip().startswith((")", "]", "@"))):
        k -= 1
        if lines[k].lstrip().startswith("@") and len(lines[k]) - len(lines[k].lstrip()) == indent:
            s = k
    e = n + 1
    while e < len(lines) and (not lines[e].strip() or len(lines[e]) - len(lines[e].lstrip()) > indent
                              or lines[e].lstrip().startswith(")")):
        e += 1
    return snippet(rel, lines[s:e])


def cut(root, rel, start, end=None):
    """`def name` or `class Name` -> the whole function or class; otherwise lines from the first match of `start` up to `end`
    (a regex for the closing line, included; prefix it with "!" to exclude it) or a number of lines."""
    if end is None:
        return function(root, rel, start)
    lines = (root / rel).read_text().splitlines()
    i = next((n for n, l in enumerate(lines) if re.search(start, l)), None)
    if i is None:
        raise SystemExit(f"snippet start not found: {rel} /{start}/")
    if isinstance(end, int):
        return snippet(rel, lines[i:i + end])
    exclusive = end.startswith("!")
    pat = end[1:] if exclusive else end
    j = next((n for n in range(i + 1, len(lines)) if re.search(pat, lines[n])), None)
    if j is None:
        raise SystemExit(f"snippet end not found: {rel} /{end}/")
    return snippet(rel, lines[i:j] if exclusive else lines[i:j + 1])


def main():
    readme = pathlib.Path(sys.argv[1])
    root = readme.parent
    qa = parse(readme.read_text())
    items = [{
        "id": "intro", "section": LESSONS_SECTION, "title": "Why Python for QEs",
        "summary": "Why testers use Python, what pytest adds, and how this track fits with the others. Clone the repo, make a virtual environment, `pip install -r requirements.txt` and run `pytest`: about 200 tests against a demo shop the tests start themselves, in a few seconds.",
        "code": [{"label": "python-for-qe-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, test_file, shown, extra in ITEMS:
        rel = L + test_file
        snippets = [function(root, rel, "def " + shown)] + [cut(root, *spec) for spec in extra]
        code = [{"label": test_file, "url": BLOB + rel}]
        for f in dict.fromkeys(s["file"] for s in snippets[1:]):
            if f != rel:
                code.append({"label": f.split("/")[-1], "url": BLOB + f})
        items.append({"id": iid, "section": LESSONS_SECTION, "title": title, "summary": summary, "code": code,
                      "video": VIDEOS.get(iid), "snippets": snippets,
                      "qa": [dict(x, id=f"{iid}-{i+1}") for i, x in enumerate(qa.get(iid, []))]})
    for n, b in enumerate(BUILD, 1):
        snips = [cut(root, *spec) for spec in b["snippets"]]
        files = list(dict.fromkeys(s["file"] for s in snips))
        items.append({"id": b["id"], "section": BUILD_SECTION, "kind": "build", "step": n, "title": b["title"],
                      "summary": b["summary"], "steps": b["steps"],
                      "code": [{"label": f.split("/")[-1], "url": BLOB + f} for f in files],
                      "video": VIDEOS.get(b["id"]), "snippets": snips,
                      "qa": [{"id": f"{b['id']}-{i+1}", "q": q, "a": bullets(a)} for i, (q, a) in enumerate(b["qa"])]})
    missing = [i["id"] for i in items if not i["qa"]]
    if missing:
        raise SystemExit(f"no interview questions for: {missing}")
    topic = {"id": "python", "title": "Python for QEs",
             "tagline": "Python for testers: the basics, pytest in depth, API and UI automation, and testing AI.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "python.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
