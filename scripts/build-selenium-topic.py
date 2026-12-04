"""Build topics/selenium.json from the selenium-java-class repo.

Usage: python3 scripts/build-selenium-topic.py ../selenium-java-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00a-16: Selenium WebDriver with Java and TestNG, with the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building the repo's test framework from an
    empty folder. Its text lives in BUILD below; its code snippets are cut from the real
    repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/selenium-java-class"
BLOB = REPO + "/blob/main/"
LESSONS = "src/test/java/lessons/"
FW = "src/test/java/framework/"

LESSONS_SECTION = "Selenium with Java"
BUILD_SECTION = "Build it: a Selenium framework from scratch"

# id, title, summary, test class, the method shown as the code example, extra snippets [(file, start, end)]
ITEMS = [
    ("00a", "Setup and your first test", "How Selenium WebDriver talks to a real browser, Selenium Manager, and a first test with no framework: open a page, log in, wait for the result, quit.", "Lesson00aFirstTest", "logsIn", []),
    ("00b", "Project structure, Maven and config", "pom.xml, Surefire, testng.xml, config.properties and how to run one suite, class, method or group, with settings overridden from the command line.", "Lesson00bProjectStructureTest", "systemPropertyOverridesTheFile", [(FW + "Config.java", r"public static String get\(", r"^    \}")]),
    ("01", "Locators", "The 8 locator strategies, CSS vs XPath, dynamic ids, XPath axes and Selenium 4 relative locators.", "Lesson01LocatorsTest", "xpathWithTextAndAxes", []),
    ("02", "Interactions: inputs, dropdowns, checkboxes", "Typing, clearing, the Select class, multi-selects, radios, checkboxes, custom dropdowns, and reading values the right way.", "Lesson02InteractionsTest", "selectDropdown", []),
    ("03", "Waits", "Implicit, explicit and fluent waits, ExpectedConditions, custom conditions, and why StaleElementReferenceException happens.", "Lesson03WaitsTest", "staleElementAfterReRender", []),
    ("04", "TestNG essentials", "Annotation order, priority, groups, dependsOnMethods, hard vs soft asserts, timeOut, invocationCount and expected exceptions.", "Lesson04TestNgEssentialsTest", "softAssertCollectsEveryFailure", []),
    ("05", "Page Object Model", "One class per page: private locators, user actions as methods, assertions in tests. Plain By locators and PageFactory side by side.", "Lesson05PageObjectModelTest", "buyTwoProducts", [(FW + "pages/LoginPage.java", r"public AccountPage loginAs", r"^    \}")]),
    ("06", "Data-driven testing", "@DataProvider with inline rows, CSV and JSON files, JSON into Java records, and @Parameters from testng.xml.", "Lesson06DataDrivenTest", "invalidLoginsShowTheRightError", [(LESSONS + "Lesson06DataDrivenTest.java", r'@DataProvider\(name = "invalidLogins"\)', r"^    \}")]),
    ("07", "Alerts, frames and windows", "switchTo() for JavaScript alerts and prompts, iframes and nested frames, new tabs and popups.", "Lesson07AlertsFramesWindowsTest", "switchToANewTab", []),
    ("08", "Actions and JavaScriptExecutor", "Hover, drag and drop, double and right click, keyboard shortcuts, scrolling, and when a JavaScript click is the wrong fix.", "Lesson08ActionsAndJavaScriptTest", "clickInterceptedByAnOverlay", []),
    ("09", "Screenshots, listeners and reports", "Page and element screenshots, a TestNG listener that captures every failure, and an Extent HTML report.", "Lesson09ScreenshotsAndReportsTest", "elementScreenshotIsSmaller", [(FW + "listeners/ScreenshotListener.java", r"public void afterInvocation", r"^    \}")]),
    ("10", "Cross-browser and headless", "One test on Chrome, Firefox or Edge, browser options, and why a test can pass headed but fail headless.", "Lesson10CrossBrowserHeadlessTest", "headlessStillHasAWindowSize", [(FW + "DriverFactory.java", r'case "chrome" -> \{', r'^            \}')]),
    ("11", "Parallel runs and ThreadLocal", "parallel classes and methods, threadPoolSize, parallel data providers, and a ThreadLocal driver so each thread has its own browser.", "Lesson11ParallelThreadLocalTest", "eachThreadHasItsOwnBrowser", [(FW + "DriverManager.java", r"private static final ThreadLocal", r"!^    public static void set")]),
    ("12", "Selenium Grid and RemoteWebDriver", "Grid 4 components, a Docker Grid with one command, RemoteWebDriver, and what changes when the browser runs on another machine.", "Lesson12SeleniumGridTest", "loginThroughTheGrid", [("docker-compose.grid.yml", r"^services:", 23)]),
    ("13", "Uploads, downloads and cookies", "Upload with sendKeys, download to a known folder and check the file, and reuse a login with a session cookie.", "Lesson13FilesAndCookiesTest", "reuseALoginWithACookie", []),
    ("14", "Flaky tests and retries", "Common causes of flakiness, waiting for animations to finish, and IRetryAnalyzer as a last resort.", "Lesson14FlakyTestsTest", "waitForAnimationToFinish", [(FW + "listeners/RetryAnalyzer.java", r"public class RetryAnalyzer", r"^\}")]),
    ("15", "Selenium 4 BiDi: console and network", "WebDriver BiDi: capture console logs and JavaScript errors, listen to requests, and mock or fail an API response.", "Lesson15BiDiTest", "mockAnApiResponse", []),
    ("16", "Bonus: CI with GitHub Actions", "Run every lesson headless on each push, a Firefox job, a Selenium Grid service container, and reports uploaded as artifacts.", "Lesson16CiSmokeTest", "criticalPathStillWorks", [(".github/workflows/selenium-tests.yml", r"^  chrome:", r"!^      - name: Upload reports")]),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section. Snippets: (file, start regex, end regex or line count).
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Create the Maven project",
        "summary": "Start from an empty folder and a `pom.xml`. Maven downloads **Selenium**, **TestNG** and the reporting library, compiles the code and runs the tests with one command, the same way on every laptop and in CI.",
        "steps": [
            "Install Java 21 and Maven, then create the standard layout: `src/main/java`, `src/test/java`, `src/test/resources`.",
            "In `pom.xml` set `maven.compiler.release` to 21 and add `selenium-java`, `testng` (test scope), `extentreports` and `jackson-databind`.",
            "Keep versions in `<properties>` so an upgrade is a one-line change.",
            "Add `maven-surefire-plugin` and point `suiteXmlFiles` at a `${suite}` property that defaults to `testng.xml`. Stay on Surefire 3.5.x: 3.6+ no longer reads TestNG suite files.",
            "Run `mvn test` once: Maven downloads everything and reports zero tests. The project builds.",
        ],
        "snippets": [("pom.xml", r"<!-- Selenium 4", 6), ("pom.xml", r"<!-- Surefire runs TestNG", r"</plugin>")],
        "qa": [
            ("Why use Maven (or Gradle) for a Selenium project?", "It manages every dependency with an exact version, gives a standard folder layout, and runs the tests the same way everywhere with one command, including CI. Without it, every tester would download jars by hand and versions would drift."),
            ("What is the role of the Surefire plugin?", "Surefire runs the tests during Maven's test phase. With TestNG on the classpath it runs TestNG, either from a suite XML file or from the classes and methods named with -Dtest. It also writes the reports to target/surefire-reports."),
        ],
    },
    {
        "id": "b2", "title": "Give the tests an app to test",
        "summary": "A framework needs a stable target. The repo ships a tiny **demo shop**: plain HTML pages served by the JDK's built-in `HttpServer`, plus a few JSON endpoints for login, products and downloads. Tests start it on a free port, so they never depend on a website you do not control.",
        "steps": [
            "Put the pages in `src/main/resources/demo-app/`: login, shop, cart, forms, waits, frames, files and more, each built for a lesson.",
            "`DemoServer` (about 200 lines) serves those files and a few endpoints: `/api/login` sets a session cookie, `/api/products` returns JSON, `/download/orders.csv` sends a file.",
            "`DemoApp.baseUrl()` starts it once on port 0, which means any free port, so parallel runs never clash.",
            "If `baseUrl` is set in config, tests skip the built-in app and run against that URL instead, for example a staging server.",
            "Run `mvn compile exec:java` to click around in it yourself on http://localhost:3200.",
        ],
        "snippets": [(FW + "DemoApp.java", r"public static synchronized String baseUrl", r"^    \}")],
        "qa": [
            ("Why not practise or test against a public demo website?", "A public site can change, go down, rate-limit you or show different data each day, so tests fail for reasons that have nothing to do with your code. A local app that the tests start themselves is fast, always the same, works offline and in CI, and lets you plant the exact edge cases you want to test."),
            ("How do you make tests runnable against different environments?", "Never hard-code the URL. Read a base URL from configuration that the command line or CI can override, and build every page URL from it. The same tests then run against a local app, a test server or staging."),
        ],
    },
    {
        "id": "b3", "title": "Read configuration from one place",
        "summary": "Browser, headless mode, timeouts, base URL and Grid URL all come from `config.properties`, and a JVM system property or environment variable can override any of them. One tiny `Config` class does the lookup.",
        "steps": [
            "Create `src/test/resources/config.properties` with `browser`, `headless`, `timeout`, `baseUrl`, `appHost` and `gridUrl`.",
            "`Config.get(key)` checks a system property first (`-Dbrowser=firefox`), then an environment variable (`BROWSER`), then the file.",
            "Add typed helpers like `browser()`, `headless()` and `timeoutSeconds()` so tests never parse strings.",
            "Secrets (passwords, API keys) only ever come from environment variables, never from the file in Git.",
        ],
        "snippets": [(FW + "Config.java", r"public static String get\(", r"^    \}")],
        "qa": [
            ("How do you manage configuration in a Selenium framework?", "Keep defaults in a properties (or YAML) file, and let system properties and environment variables override them. Code asks a Config class for values instead of hard-coding them. CI changes the browser, environment or headless mode with flags, and secrets come from environment variables or a vault."),
            ("Why should system properties override the config file?", "So the same code runs anywhere without edits: a developer can run mvn test -Dheadless=false to watch a test, and CI can pass -Dbrowser=firefox to a matrix job. Editing a shared file for a one-off run is error-prone and ends up committed by accident."),
        ],
    },
    {
        "id": "b4", "title": "Build a driver factory",
        "summary": "One class turns a browser name into a ready `WebDriver`: the right **Options** class, headless mode, window size, download folder, BiDi, and a `RemoteWebDriver` when a Grid URL is set. Selenium Manager finds the drivers, so there is no driver setup code at all.",
        "steps": [
            "`options(browser, headless, bidi)` builds `ChromeOptions`, `FirefoxOptions` or `EdgeOptions` with a `switch` and throws for unknown names.",
            "Always set a window size: headless browsers start at 800x600 otherwise.",
            "Set the download folder through browser preferences so download tests know where to look.",
            "`create()` returns `new RemoteWebDriver(gridUrl, options)` when `gridUrl` is set, otherwise the local driver class.",
            "Keep the implicit wait at 0: the framework uses explicit waits everywhere.",
        ],
        "snippets": [(FW + "DriverFactory.java", r"public static WebDriver create\(String browser", r"^    \}")],
        "qa": [
            ("What is the factory pattern in a Selenium framework?", "A class with one job: create the WebDriver. Tests ask it for a driver instead of calling new ChromeDriver themselves, so browser choice, options, headless mode and Grid support live in one place. Adding a browser or changing an option is one edit."),
            ("Do you still need WebDriverManager?", "Not with Selenium 4.6 or newer. Selenium Manager is built in: it detects the installed browser, downloads the matching driver and caches it. WebDriverManager is still fine in older projects, and you can pin a driver path when a machine has no internet access."),
        ],
    },
    {
        "id": "b5", "title": "One driver per thread with ThreadLocal",
        "summary": "Tests will run in parallel, so a single `static WebDriver` is not an option. `DriverManager` keeps the driver in a **ThreadLocal**: every test thread gets and quits its own browser.",
        "steps": [
            "`private static final ThreadLocal<WebDriver> DRIVER = new ThreadLocal<>();`",
            "`set(driver)` stores the current thread's browser, `get()` returns it and fails with a clear message if none was created.",
            "`quit()` quits the browser and then calls `remove()` in a `finally`, because thread pools reuse threads.",
            "Page objects and listeners call `DriverManager.get()` instead of passing a driver through every method.",
        ],
        "snippets": [(FW + "DriverManager.java", r"private static final ThreadLocal", r"!^\}")],
        "qa": [
            ("How do you make a Selenium framework thread-safe?", "Give each thread its own WebDriver with ThreadLocal, create it in @BeforeMethod and quit it in @AfterMethod, and avoid static mutable state elsewhere: no shared page objects, counters or test data between tests. Each test should also create its own data."),
            ("Why call ThreadLocal.remove() after quitting the driver?", "Test runners use thread pools, so the same thread runs the next test. Without remove(), the thread keeps a reference to a dead driver, which leaks memory and can make the next test use a quit session and fail with confusing errors."),
        ],
    },
    {
        "id": "b6", "title": "A BaseTest that every test extends",
        "summary": "`BaseTest` hides the setup: start the demo app once per suite, open a **fresh browser before every test**, close it after, even when the test failed, and offer small helpers like `open(\"login.html\")` and `waitFor()`.",
        "steps": [
            "`@BeforeSuite(alwaysRun = true)` starts the demo app once.",
            "`@BeforeMethod(alwaysRun = true)` creates the driver. It reads a `browser` parameter from the suite XML first, so one suite can run several browsers.",
            "`@AfterMethod(alwaysRun = true)` quits it. `alwaysRun` makes setup and teardown run even when you filter by group.",
            "Register the screenshot listener with `@Listeners` on the class, so every test gets it.",
            "A new browser per test costs a second, but it means no test can leak cookies or state into another.",
        ],
        "snippets": [(FW + "BaseTest.java", r"^    @BeforeSuite", 20)],
        "qa": [
            ("What goes into a base test class?", "Shared setup and teardown: starting and quitting the browser, reading config, opening the start page, and registering listeners, plus small helpers every test uses. It should not contain test steps or assertions for a specific feature."),
            ("Why use alwaysRun = true on configuration methods?", "When you run only some groups, TestNG skips configuration methods that do not belong to those groups. alwaysRun = true makes setup and teardown run for every test anyway. On @AfterMethod it also makes the browser close after a failure."),
        ],
    },
    {
        "id": "b7", "title": "Page objects with a BasePage",
        "summary": "Each page gets a class with **private locators** and **public user actions** that return the next page. A `BasePage` holds the driver, a `WebDriverWait`, and helpers that wait before they click or type, so page methods stay short and never flaky.",
        "steps": [
            "`BasePage(driver)` creates one `WebDriverWait` with the configured timeout.",
            "Helpers `visible(By)`, `click(By)` and `type(By, text)` wait first, then act; `type` also clears the field.",
            "`LoginPage.loginAs()` fills the form, waits for the account URL and returns an `AccountPage`; `loginExpectingError()` stays on the login page.",
            "Assertions stay in tests. Pages only report what they show (`errorMessage()`, `total()`).",
            "Optional: `ShopPage` shows the PageFactory style with `@FindBy` fields for comparison.",
        ],
        "snippets": [(FW + "pages/BasePage.java", r"protected BasePage\(", r"!^    protected void type"), (FW + "pages/LoginPage.java", r"public AccountPage loginAs", r"^    \}")],
        "qa": [
            ("Should page objects contain assertions?", "Generally no. A page object describes what a user can do and see; the test decides what is correct. Keeping assertions in tests makes pages reusable for positive and negative cases and keeps the reason for a failure in the test. Small checks that the right page loaded are a common exception."),
            ("Why should page methods return page objects?", "Returning the page you land on lets tests chain steps like a user journey (login, go shopping, add to cart, open cart) and makes the flow readable. It also makes the navigation explicit: if a method returns AccountPage, the test knows where it is."),
        ],
    },
    {
        "id": "b8", "title": "Keep test data in files",
        "summary": "Data-driven tests read their rows from **CSV** and **JSON** files in `src/test/resources/data`. A small `TestData` helper loads them, and `@DataProvider` methods turn them into test runs.",
        "steps": [
            "`login-cases.csv`: username, password and the expected error, one case per line, header first.",
            "`TestData.csv(file)` reads lines and splits them with `split(\",\", -1)` so empty cells stay as empty strings.",
            "`TestData.json(file, Product.class)` uses Jackson to map a JSON array straight into Java records.",
            "A `@DataProvider` returns `Iterator<Object[]>` or `Object[][]`; each row becomes one test run in the report.",
        ],
        "snippets": [(FW + "data/TestData.java", r"public static List<String\[\]> csv", r"^    \}"), (LESSONS + "Lesson06DataDrivenTest.java", r'@DataProvider\(name = "invalidLogins"\)', r"^    \}")],
        "qa": [
            ("How do you read Excel test data in Java?", "With Apache POI: open the workbook with WorkbookFactory, take a sheet, loop over rows and read each cell with a DataFormatter so numbers and dates come back as the text you see. Return the rows as Object[][] from a @DataProvider. CSV and JSON need no extra library beyond Jackson, which is why many teams prefer them."),
            ("Why keep test data outside the test code?", "Non-programmers can add and review cases, the same test logic covers many inputs, and changing data does not mean changing code. It also keeps test methods short and makes the data visible in reviews."),
        ],
    },
    {
        "id": "b9", "title": "Listeners: screenshots and an HTML report",
        "summary": "Two listeners make failures easy to investigate: one saves a **screenshot whenever a test fails**, the other writes an **Extent HTML report** with every test, its timing and its screenshot.",
        "steps": [
            "`ScreenshotListener` implements `IInvokedMethodListener`: `afterInvocation` runs right after the test method, before `@AfterMethod` closes the browser.",
            "It saves `target/screenshots/<Class>.<method>.png` and stores the path on the `ITestResult`.",
            "`ExtentReportListener` implements `ITestListener`: create a report entry on start, mark pass, fail (with the screenshot) or skip, and `flush()` at the end.",
            "Register the report listener in `testng.xml`, so it covers the whole suite; register the screenshot listener on `BaseTest`.",
            "Keep state in thread-safe maps: tests run in parallel.",
        ],
        "snippets": [(FW + "listeners/ScreenshotListener.java", r"public void afterInvocation", r"^    \}")],
        "qa": [
            ("Where do you take the failure screenshot, and why does it matter?", "It must happen before the browser is quit. ITestListener.onTestFailure works when teardown runs later, but IInvokedMethodListener.afterInvocation runs straight after the test method and before @AfterMethod, so the page is guaranteed to still be open."),
            ("How do you register TestNG listeners?", "Three ways: the @Listeners annotation on a test class (or a base class), <listeners> in testng.xml, or a ServiceLoader file under META-INF/services for every run. Suite-wide reporters usually go in testng.xml."),
        ],
    },
    {
        "id": "b10", "title": "Suites: what runs, and how",
        "summary": "TestNG XML files decide **which tests run and how**: the default suite runs every class in parallel, a smoke suite runs only `groups = \"smoke\"`, and a cross-browser suite runs the same tests on Chrome and Firefox side by side.",
        "steps": [
            "`testng.xml`: package `lessons`, `parallel=\"classes\"`, `thread-count=\"4\"`, the Extent listener and an `environment` parameter.",
            "`suites/smoke.xml`: the same package filtered with `<groups><run><include name=\"smoke\"/></run></groups>`.",
            "`suites/cross-browser.xml`: two `<test>` blocks with `<parameter name=\"browser\">`, run with `parallel=\"tests\"`.",
            "Pick one with `mvn test -Dsuite=suites/smoke.xml`, or run a single class with `-Dtest=ClassName`.",
        ],
        "snippets": [("testng.xml", r"^<suite", r"^</suite>"), ("suites/cross-browser.xml", r"^<suite", r"^</suite>")],
        "qa": [
            ("Why have several TestNG suite files?", "Different runs need different selections: a fast smoke suite on every push, full regression nightly, a cross-browser run before release. Suites choose classes, groups, parallel mode, listeners and parameters without touching test code."),
            ("How do you run the same tests on two browsers in parallel with TestNG?", "Create one <test> block per browser in the suite XML, each with a browser parameter, and set parallel=\"tests\". The base class reads the parameter in @BeforeMethod and creates that browser, and a ThreadLocal driver keeps the two runs apart."),
        ],
    },
    {
        "id": "b11", "title": "Run it all in CI",
        "summary": "The last step: run the framework on every push and pull request with **GitHub Actions**. One job runs every lesson on headless Chrome, one runs the cross-browser lesson on Firefox, and one runs the Grid lesson against a Selenium **service container**.",
        "steps": [
            "`actions/setup-java` with `distribution: temurin`, `java-version: 21` and `cache: maven`.",
            "`mvn -B test`: GitHub's Ubuntu runners already have Chrome and Firefox, and Selenium Manager gets the drivers.",
            "Upload `target/extent-report.html`, `target/surefire-reports` and `target/screenshots` with `actions/upload-artifact` and `if: !cancelled()`, so failures can be investigated.",
            "The Grid job starts `selenium/standalone-chrome` as a service, waits for `/status`, and passes `-DgridUrl` and `-DappHost=host.docker.internal`.",
        ],
        "snippets": [(".github/workflows/selenium-tests.yml", r"^  chrome:", r"^          retention-days")],
        "qa": [
            ("How do you run Selenium tests in GitHub Actions?", "Check out the code, set up Java with a Maven cache, and run mvn test headless; the hosted Ubuntu runners include Chrome and Firefox. Upload the reports and screenshots as artifacts even when tests fail. For more browsers or more parallelism, add a matrix or a Selenium Grid service container."),
            ("A test passes locally but fails in CI. What do you check?", "The artifacts first: screenshot, report and logs. Then the differences: headless and window size, slower machines (timing and waits), test data and environment URLs, time zone and locale, and parallel runs sharing state. Reproduce locally with the same flags (headless, same browser) before changing the test."),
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


LANG = {".java": "java", ".xml": "xml", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".properties": "yaml"}


def snippet(rel, body):
    while body and not body[-1].strip():
        body.pop()
    ind = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    return {"file": rel, "lang": LANG.get(pathlib.Path(rel).suffix, "java"), "code": "\n".join(l[ind:] for l in body)}


def cut(root, rel, start, end):
    """Lines of a repo file from the first line matching `start` up to `end`
    (a regex for the closing line, included; prefix it with "!" to exclude it) or a number of lines."""
    lines = (root / rel).read_text().splitlines()
    i = next((n for n, l in enumerate(lines) if re.search(start, l)), None)
    if i is None:
        raise SystemExit(f"snippet start not found: {rel} /{start}/")
    if isinstance(end, int):
        return snippet(rel, lines[i:i + end])
    exclusive = end.startswith("!")  # "!pattern": stop BEFORE the matching line
    pat = end[1:] if exclusive else end
    j = next((n for n in range(i + 1, len(lines)) if re.search(pat, lines[n])), None)
    if j is None:
        raise SystemExit(f"snippet end not found: {rel} /{end}/")
    return snippet(rel, lines[i:j] if exclusive else lines[i:j + 1])


def method(root, rel, name):
    """A whole test method, with its annotations, from a lesson class."""
    lines = (root / rel).read_text().splitlines()
    n = next((i for i, l in enumerate(lines) if re.search(r"\b(void|[\w<>\[\]]+)\s+" + re.escape(name) + r"\(", l)), None)
    if n is None:
        raise SystemExit(f"method not found: {rel} {name}")
    s = n
    while s > 0 and lines[s - 1].strip().startswith("@"):
        s -= 1
    ind = " " * (len(lines[n]) - len(lines[n].lstrip()))
    e = next(j for j in range(n + 1, len(lines)) if lines[j] == ind + "}")
    return snippet(rel, lines[s:e + 1])


def main():
    readme = pathlib.Path(sys.argv[1])
    root = readme.parent
    qa = parse(readme.read_text())
    items = [{
        "id": "intro", "section": LESSONS_SECTION, "title": "Why Selenium with Java",
        "summary": "What Selenium is and is not, how it compares with Playwright and Cypress, and why TestNG sits next to it. Clone the repo, then run `mvn test`: the demo app starts by itself.",
        "code": [{"label": "selenium-java-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, cls, shown, extra in ITEMS:
        rel = LESSONS + cls + ".java"
        snippets = [method(root, rel, shown)] + [cut(root, f, s, e) for f, s, e in extra]
        code = [{"label": cls + ".java", "url": BLOB + rel}]
        for f in dict.fromkeys(s["file"] for s in snippets[1:]):
            if f != rel:
                code.append({"label": f.split("/")[-1], "url": BLOB + f})
        items.append({"id": iid, "section": LESSONS_SECTION, "title": title, "summary": summary, "code": code,
                      "video": VIDEOS.get(iid), "snippets": snippets,
                      "qa": [dict(x, id=f"{iid}-{i+1}") for i, x in enumerate(qa.get(iid, []))]})
    for n, b in enumerate(BUILD, 1):
        snips = [cut(root, f, s, e) for f, s, e in b["snippets"]]
        files = list(dict.fromkeys(s["file"] for s in snips))
        items.append({"id": b["id"], "section": BUILD_SECTION, "kind": "build", "step": n, "title": b["title"],
                      "summary": b["summary"], "steps": b["steps"],
                      "code": [{"label": f.split("/")[-1], "url": BLOB + f} for f in files],
                      "video": VIDEOS.get(b["id"]), "snippets": snips,
                      "qa": [{"id": f"{b['id']}-{i+1}", "q": q, "a": bullets(a)} for i, (q, a) in enumerate(b["qa"])]})
    missing = [i["id"] for i in items if not i["qa"]]
    if missing:
        raise SystemExit(f"no interview questions for: {missing}")
    topic = {"id": "selenium", "title": "Selenium with Java", "tagline": "Selenium WebDriver with Java, TestNG and Maven, from the first test to Grid, BiDi and CI.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "selenium.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
