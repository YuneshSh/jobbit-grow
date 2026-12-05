"""Build topics/java.json from the java-for-qe-class repo.

Usage: python3 scripts/build-java-topic.py ../java-for-qe-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-18: Java for testers, with OOP taught through test framework code,
    and the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building the repo's mini test framework
    from an empty folder. Its text lives in BUILD below; its code snippets are cut from
    the real repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/java-for-qe-class"
BLOB = REPO + "/blob/main/"
LESSONS = "src/test/java/lessons/"
FW = "src/main/java/framework/"
TFW = "src/test/java/framework/"

LESSONS_SECTION = "Java for QEs"
BUILD_SECTION = "Build it: a mini test framework in Java"

# id, title, summary, test class, the method shown as the code example, extra snippets [(file, start, end)]
ITEMS = [
    ("00", "Setup and your first Java program", "JDK, Maven and an IDE, what `public static void main` means, and why a TestNG test needs no main method: the runner finds `@Test` methods and calls them.", "Lesson00SetupFirstProgramTest", "callAMethodAndCheckTheResult", [("src/main/java/basics/HelloQa.java", r"public static void main", r"^    \}")]),
    ("01", "Variables, types and operators", "The 8 primitives, wrappers and autoboxing, `==` vs `equals()`, the Integer cache trap, integer division, and why money is always `BigDecimal`.", "Lesson01VariablesTypesOperatorsTest", "neverUseDoubleForMoney", []),
    ("02", "Control flow and methods", "if/else and switch expressions for status codes, loops with break and continue, a simple retry loop, overloading, varargs, and pass-by-value.", "Lesson02ControlFlowMethodsTest", "whileLoopRetriesAFlakyAction", [(LESSONS + "Lesson02ControlFlowMethodsTest.java", r"static String statusName", r"^    \}"), (LESSONS + "Lesson02ControlFlowMethodsTest.java", r"static boolean retry\(", r"^    \}")]),
    ("03", "Strings and regex", "Immutable Strings, everyday checks, StringBuilder, text blocks, and regular expressions to pull an order id out of a message or mask dynamic values.", "Lesson03StringsRegexTest", "regexExtractsAnOrderId", []),
    ("04", "Classes and objects", "Classes, objects, fields, constructors and constructor chaining, `this`, `static`, references, and a readable `toString()`.", "Lesson04ClassesObjectsTest", "constructorChainingFillsDefaults", [(LESSONS + "Lesson04ClassesObjectsTest.java", r"static class TestAccount", r"^    \}")]),
    ("05", "OOP: Encapsulation", "Hide the details, expose a safe API: page objects with private locators and business actions, read-only config, immutable test data and read-only copies.", "Lesson05EncapsulationTest", "testsTalkToActionsNotLocators", [(FW + "pages/LoginPage.java", r"^public class LoginPage", r"!    public LoginPage\(Browser"), (FW + "pages/LoginPage.java", r"public ProductsPage loginAs\(User", r"^    \}")]),
    ("06", "OOP: Inheritance", "A BaseTest that every test extends and a BasePage that every page extends: `extends`, `super`, `protected`, overriding and covariant return types.", "Lesson06InheritanceTest", "childPageInheritsOpenAndHeading", [(TFW + "BaseTest.java", r"^public abstract class BaseTest", r"^\}")]),
    ("07", "OOP: Polymorphism", "One `Browser` interface, Chrome, Firefox and Remote implementations, and a DriverFactory: the same test runs on every browser. Overloading vs overriding, upcasting and downcasting.", "Lesson07PolymorphismTest", "oneTestEveryBrowser", [(FW + "browser/DriverFactory.java", r"public static Browser create\(BrowserType", r"^    \}")]),
    ("08", "OOP: Abstraction and interfaces", "Abstract classes (BasePage, FakeBrowser) vs interfaces (Browser, a reporter): default and static methods, constants, many interfaces on one class, and functional interfaces.", "Lesson08AbstractionInterfacesTest", "oneClassManyInterfaces", [(FW + "pages/BasePage.java", r"^public abstract class BasePage", r"!    public BasePage verifyLoaded")]),
    ("09", "Design patterns in test frameworks", "Factory, Singleton, Builder, Page Object, fluent page methods, composition with page components, and the template method in BasePage.", "Lesson09DesignPatternsTest", "fluentPageObjectsReadLikeATestCase", [("src/main/java/framework/data/Customer.java", r"public static final class Builder", r"^    \}")]),
    ("10", "Collections", "List, Set, Map and Deque for test data: sorted checks, duplicates, comparing UI and API lists in any order, `equals` and `hashCode`, and safe removal.", "Lesson10CollectionsTest", "compareTwoListsIgnoringOrder", [(LESSONS + "Lesson10CollectionsTest.java", r"static class Row \{", r"^    \}")]),
    ("11", "Exceptions", "Checked vs unchecked, try/catch/finally, try-with-resources, custom framework exceptions that name the problem, wrapping with a cause, and retries.", "Lesson11ExceptionsTest", "aMissingElementThrowsOurCustomException", [(FW + "exceptions/ElementNotFoundException.java", r"^public class", r"^\}")]),
    ("12", "Generics", "Generic classes and methods, a typed `ApiResponse<T>`, `<T extends BasePage>` for page navigation, wildcards and PECS, and type erasure.", "Lesson12GenericsTest", "boundedTypeReturnsTheRealPageType", [(FW + "pages/Pages.java", r"public static <T extends BasePage>", r"^    \}")]),
    ("13", "Lambdas, streams and Optional", "filter, map, collect, groupingBy, matching, sorting with comparators, reduce, Optional instead of null, and a custom wait that takes a lambda.", "Lesson13LambdasStreamsTest", "filterMapCollect", [(FW + "waits/Wait.java", r"public static <T> T forValue", r"^    \}")]),
    ("14", "Files, properties and JSON", "Properties files on the classpath, CSV rows into a DataProvider, Jackson JSON into records and trees, writing to JSON, and java.nio files.", "Lesson14FilesPropertiesJsonTest", "dataDrivenLogin", [(LESSONS + "Lesson14FilesPropertiesJsonTest.java", r"@DataProvider", r"^    \}")]),
    ("15", "Enums, records and dates", "Enums with data and behaviour, EnumMap, records with validation, java.time for dates and time zones, and a fixed Clock for repeatable date tests.", "Lesson15EnumsRecordsDatesTest", "aFixedClockMakesDateTestsRepeatable", [(LESSONS + "Lesson15EnumsRecordsDatesTest.java", r"enum Environment \{", r"^    \}")]),
    ("16", "Threads and parallel tests", "One browser per thread with ThreadLocal, parallel data providers, invocationCount with threadPoolSize, atomic counters, concurrent maps and CompletableFuture.", "Lesson16ThreadsParallelTest", "parallelLoginsDoNotInterfere", [(FW + "browser/DriverManager.java", r"private static final ThreadLocal", r"!    public static boolean hasBrowser")]),
    ("17", "API testing with plain Java", "java.net.http.HttpClient and Jackson: GET and POST, records as request and response bodies, negative cases, and checking that the API and the UI agree.", "Lesson17ApiTestingTest", "postALoginRequest", [(FW + "api/ApiClient.java", r"private <T> ApiResponse<T> send", r"^    \}")]),
    ("18", "Bonus: Maven and CI", "pom.xml, scopes and the lifecycle, Surefire and suites, `-D` properties, profiles and per-environment config, and a GitHub Actions workflow on two Java versions.", "Lesson18MavenCiTest", "eachEnvironmentOverridesOnlyWhatIsDifferent", [(".github/workflows/java-tests.yml", r"^jobs:", r"!      - name: Upload")]),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section. Snippets: (file, start regex, end regex or line count).
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Create the Maven project",
        "summary": "Start from an empty folder and a `pom.xml`. Maven downloads **TestNG**, **AssertJ** and **Jackson**, compiles the framework in `src/main/java` and the tests in `src/test/java`, and runs everything with `mvn test`.",
        "steps": [
            "Install Java 21 and Maven, then create `src/main/java`, `src/main/resources`, `src/test/java` and `src/test/resources`.",
            "Set `maven.compiler.release` to 21 and keep library versions in `<properties>`.",
            "Add `jackson-databind` with the default (compile) scope, because the framework uses it, and `testng` and `assertj-core` with `test` scope.",
            "Add `maven-surefire-plugin` 3.5.x and point `suiteXmlFiles` at a `${suite}` property that defaults to `testng.xml`.",
            "Run `mvn test` once: it downloads everything and reports zero tests.",
        ],
        "snippets": [("pom.xml", r"<dependencies>", r"</dependencies>")],
        "qa": [
            ("Why does the framework code go in src/main/java and the tests in src/test/java?", "Main code is the reusable framework: pages, browser handling, config, data and API helpers. Test code uses it. Maven compiles them separately, test-scope libraries such as TestNG stay out of the main code, and another project could depend on the framework without pulling in your tests."),
            ("What is a dependency scope?", "It says where a dependency is available. Compile (the default) is everywhere, test is only for compiling and running tests, provided is supplied by the runtime, and runtime is needed only when the code runs. Testing libraries belong in test scope."),
        ],
    },
    {
        "id": "b2", "title": "Give the tests an app to test",
        "summary": "The framework needs something stable to test. `DemoShop` holds products and users in memory, and `DemoApi` serves them as JSON with the JDK's built-in `HttpServer`. Tests start it on a free port, so they never depend on a website you do not control.",
        "steps": [
            "`DemoShop` holds two records, `Product` and `Account`, and the lists of products and users.",
            "`loginError(username, password)` returns null for a good login, or the exact error message the page shows.",
            "`DemoApi.start(0)` starts `GET /api/products`, `GET /api/products/{id}` and `POST /api/login` on any free port.",
            "Run `mvn compile exec:java` to try the API yourself at http://localhost:3300/api/products.",
        ],
        "snippets": [("src/main/java/demo/DemoShop.java", r"public static String loginError", r"^    \}")],
        "qa": [
            ("Why use a local demo app instead of a public practice website?", "A public site can change, go down or show different data, so tests fail for reasons unrelated to your code. A local app that the tests start themselves is fast, always the same, works offline and in CI, and you can plant the edge cases you want to test."),
            ("Why start a test server on port 0?", "Port 0 asks the operating system for any free port. Parallel runs and other programs never clash, and the test reads the real port back from the server to build its base URL."),
        ],
    },
    {
        "id": "b3", "title": "Define a Browser interface",
        "summary": "Tests should depend on **what** a browser can do, not **which** browser it is. The `Browser` interface is that contract, the same idea as Selenium's `WebDriver`. It extends `AutoCloseable`, so a browser works in try-with-resources.",
        "steps": [
            "List the actions tests need: `open`, `currentPath`, `heading`, `type`, `click`, `textOf`, `textsOf`, `isVisible`, `close`.",
            "Override `close()` without `throws Exception`, so callers do not need a catch block.",
            "Add a `default` method, `isOn(path)`, for a check every browser can share.",
            "From now on, tests and page objects only ever use the type `Browser`.",
        ],
        "snippets": [(FW + "browser/Browser.java", r"^public interface Browser", r"^\}")],
        "qa": [
            ("Why code against an interface instead of a concrete class?", "The code works with any implementation, so you can swap Chrome for Firefox, a remote grid or a test double without touching the callers. It also keeps dependencies small: callers see only the methods in the contract."),
            ("Why does Browser extend AutoCloseable?", "So try-with-resources can close it automatically, even when the test throws. It makes it hard to leak browser processes, which in a real framework means stuck Chrome instances on the CI machine."),
        ],
    },
    {
        "id": "b4", "title": "One abstract browser, many real ones",
        "summary": "`FakeBrowser` is an **abstract class** with all the shared logic: it shows the demo shop as pages and finds elements by locator. `ChromeBrowser`, `FirefoxBrowser` and `RemoteBrowser` extend it and only say who they are.",
        "steps": [
            "`FakeBrowser implements Browser` but leaves `name()` abstract, so it cannot be created on its own.",
            "Its state (current page, inputs, cart) is `private`; only its methods can change it.",
            "An unknown locator throws `ElementNotFoundException` with the locator and the page in the message.",
            "Each subclass is a few lines: a constructor and `name()`. `RemoteBrowser` refuses an empty grid URL.",
        ],
        "snippets": [(FW + "browser/ChromeBrowser.java", r"^public class", r"^\}"), (FW + "browser/RemoteBrowser.java", r"^public class", r"^\}")],
        "qa": [
            ("When do you choose an abstract class over an interface?", "When several classes share state and code, not only method signatures. An abstract class holds fields and real methods and leaves some methods abstract; an interface describes a capability any class can add. Here the interface is Browser and the shared implementation is the abstract FakeBrowser."),
            ("What does a subclass have to do when its parent has abstract methods?", "Implement every abstract method, or be declared abstract itself. The compiler enforces it, so a concrete browser cannot forget to say what its name is."),
        ],
    },
    {
        "id": "b5", "title": "A factory and a ThreadLocal manager",
        "summary": "`DriverFactory` turns a `BrowserType` into the right `Browser`, so no test ever writes `new ChromeBrowser()`. `DriverManager` keeps that browser in a **ThreadLocal**, so parallel tests each get their own.",
        "steps": [
            "`BrowserType` is an enum: CHROME, FIREFOX, REMOTE, with `from(\"Firefox\")` for config values.",
            "`DriverFactory.create(type)` uses a switch expression; the compiler checks that every enum value is handled.",
            "`DriverManager.start(type)` stores the browser for the current thread, `browser()` returns it, `quit()` closes it and calls `remove()`.",
            "Tests call `DriverManager.browser()` instead of passing a browser through every method.",
        ],
        "snippets": [(FW + "browser/DriverFactory.java", r"public static Browser create\(BrowserType", r"^    \}"), (FW + "browser/DriverManager.java", r"private static final ThreadLocal", r"!    public static boolean hasBrowser")],
        "qa": [
            ("What problem does a driver factory solve?", "Creating a browser involves choices: which browser, which options, local or remote. The factory keeps all of that in one place. Tests ask for a browser, and adding a new browser type is one change in one class."),
            ("What happens if you forget ThreadLocal.remove()?", "Thread pools reuse threads, so the next test on that thread still sees the old, closed browser. That leaks memory and causes confusing failures. Always remove the value after quitting."),
        ],
    },
    {
        "id": "b6", "title": "Read configuration from one place",
        "summary": "Browser, headless mode, timeouts and URLs come from `config.properties`, with `config-staging.properties` on top for another environment. A system property or environment variable beats both. `Config` is a **Singleton** with typed getters.",
        "steps": [
            "Put defaults in `src/main/resources/config.properties` and only the differences in `config-staging.properties`.",
            "`value(key)` checks `-Dkey` first, then the environment variable (`baseUrl` becomes `BASE_URL`), then the files.",
            "Typed getters (`browser()`, `headless()`, `timeout()`) mean tests never parse strings.",
            "`Config.get()` uses the holder idiom: lazy, created once, thread-safe without `synchronized`.",
        ],
        "snippets": [(FW + "config/Config.java", r"public String value\(String key\)", r"^    \}"), (FW + "config/Config.java", r"private static final class Holder", 8)],
        "qa": [
            ("How do you make a Singleton thread-safe?", "The simplest way is the holder idiom: a private static nested class with a static final instance. The JVM initializes it once, the first time get() is called, and class initialization is thread-safe. An enum with a single constant is another safe option."),
            ("Why should the command line override the config file?", "So the same code runs anywhere without edits. A developer can pass -Dbrowser=firefox for one run, and CI can pass the environment or headless mode, without anyone changing a shared file."),
        ],
    },
    {
        "id": "b7", "title": "BaseTest and BasePage",
        "summary": "Inheritance removes the repeated code. **BaseTest** starts a browser before every test and quits it after, even on failure. **BasePage** holds the browser and a template `open()` method; each page only says where it lives and how to tell it loaded.",
        "steps": [
            "`BaseTest` has `@BeforeMethod(alwaysRun = true)` to start the browser and `@AfterMethod(alwaysRun = true)` to quit it.",
            "Test classes write `extends BaseTest` and call `browser()`; they have no setup code of their own.",
            "`BasePage` keeps the browser in a `protected final` field and declares `path()` and `isLoaded()` as abstract.",
            "`open()` is the template: open the path, then check `isLoaded()`, or fail with a clear message.",
        ],
        "snippets": [(TFW + "BaseTest.java", r"^    @BeforeMethod", 9), (FW + "pages/BasePage.java", r"public BasePage open\(\)", r"!    public String heading")],
        "qa": [
            ("What belongs in a BaseTest, and what does not?", "Shared setup and teardown: start and stop the browser, read config, register listeners, small helpers. Not test steps or assertions for a specific feature, and not so many layers of base classes that nobody can tell where a setting comes from."),
            ("What is the template method pattern?", "A parent method defines the fixed steps of an algorithm and calls methods that subclasses fill in. BasePage.open() always opens the page and verifies it; each page only provides path() and isLoaded()."),
        ],
    },
    {
        "id": "b8", "title": "Page objects and components",
        "summary": "Every page gets a class with **private locators** and **public actions** that return the next page. Pieces of UI that appear on many pages, like the header with the cart badge, become **components** that pages hold.",
        "steps": [
            "`LoginPage` keeps `#username`, `#password` and `#login` as private constants.",
            "`loginAs(user)` returns a `ProductsPage`; `loginExpectingError()` stays on `LoginPage` for negative tests.",
            "`ProductsPage` converts what the page shows into types: `prices()` returns `List<BigDecimal>`.",
            "`HeaderComponent` is created inside `ProductsPage`: composition, not inheritance.",
        ],
        "snippets": [(FW + "pages/ProductsPage.java", r"COMPOSITION", r"^    \}"), (FW + "pages/components/HeaderComponent.java", r"^public class", r"^\}")],
        "qa": [
            ("Why put shared UI in a component instead of a base page?", "Not every page has the same parts, and Java allows only one parent class. A component can be added to exactly the pages that have it, tested on its own, and changed in one place. This is composition over inheritance."),
            ("What should a page object return?", "Actions that move to another page return that page object, so tests can chain steps. Actions that stay on the page return this. Getters return typed values (numbers, lists, dates), not raw elements."),
        ],
    },
    {
        "id": "b9", "title": "Test data: records, builders and files",
        "summary": "Test data is immutable and easy to read. `User` is a **record** with validation and a safe `toString()`. `Customer` uses a **Builder** with defaults. `TestData` reads CSV rows and JSON files from the classpath.",
        "steps": [
            "`record User(String username, String password)` gets equals, hashCode and accessors for free; the compact constructor rejects nulls.",
            "Static factories `User.standard()`, `User.admin()` and `User.locked()` name the common cases.",
            "`Customer.builder().firstName(\"Ama\").build()`: set only what the test cares about; `build()` validates.",
            "`TestData.csv(name)` returns rows of column to value; `TestData.json(name, type)` maps JSON with Jackson.",
        ],
        "snippets": [(FW + "data/User.java", r"^public record User", r"!    public static User admin"), (FW + "data/TestData.java", r"public static List<Map<String, String>> csv", r"^    \}")],
        "qa": [
            ("Why is immutable test data a good idea?", "A test cannot accidentally change data another test relies on, objects are safe to share between threads, and the value you see when you create the object is the value it has everywhere. Records and builders make immutability cheap."),
            ("Why read test files from the classpath?", "Maven copies resources to the classpath, so getResourceAsStream finds them the same way in the IDE, on any laptop and in CI. Absolute file paths work only on one machine."),
        ],
    },
    {
        "id": "b10", "title": "Waits, retries and clear failures",
        "summary": "Things on screen take time. `Wait` keeps calling a **lambda** until it returns what you expect, or fails with a clear `TimeoutException`. Every framework error extends one unchecked `FrameworkException`, and checked exceptions are wrapped **with their cause**.",
        "steps": [
            "`Wait.until(() -> browser.isVisible(\"#result\"), \"the result\")` polls with the configured interval and timeout.",
            "`Wait.forValue(supplier, predicate, ...)` is generic and returns the value it waited for.",
            "`FrameworkException` extends `RuntimeException`; `ElementNotFoundException` and `TimeoutException` extend it.",
            "Restore the interrupt flag when catching `InterruptedException`, and never swallow an exception.",
        ],
        "snippets": [(FW + "waits/Wait.java", r"public static <T> T forValue", r"^    \}")],
        "qa": [
            ("Why is a polling wait better than Thread.sleep?", "A fixed sleep always waits the full time, which makes tests slow, and is still too short on a slow machine, which makes them flaky. A polling wait continues as soon as the condition is true and fails with a clear message only after the timeout."),
            ("Why should framework exceptions be unchecked?", "Tests cannot do anything useful about a missing element except fail. Unchecked exceptions keep every page method free of throws clauses and try/catch noise, while a clear type and message still explain the failure in the report."),
        ],
    },
    {
        "id": "b11", "title": "A small generic API client",
        "summary": "`ApiClient` wraps `java.net.http.HttpClient` and Jackson: send a request, map the JSON into the type you ask for, and return a generic `ApiResponse<T>` with the status, headers, typed body and raw body.",
        "steps": [
            "`get(path, Product.class)` for one object, `get(path, new TypeReference<List<Product>>() {})` for generic types.",
            "`post(path, body, type)` serializes any object or record to JSON.",
            "Only map the body to `T` on a 2xx status; error bodies stay in `rawBody` for assertions.",
            "`BaseApiTest` starts `DemoApi` on a free port before the class and stops it after.",
        ],
        "snippets": [(FW + "api/ApiResponse.java", r"^public record ApiResponse", r"^\}"), (FW + "api/ApiClient.java", r"public <T> ApiResponse<T> get\(String path, Class", r"^    \}")],
        "qa": [
            ("Why wrap HttpClient in your own client class?", "Tests should say what they check, not how HTTP works. The wrapper keeps the base URL, timeouts, headers, JSON mapping and error handling in one place, so a test is one line per request and changes to auth or logging touch one class."),
            ("Why does Jackson need a TypeReference for List<Product>?", "Because of type erasure: at runtime a List does not know its element type. The anonymous TypeReference subclass keeps the full generic type, so Jackson can build Product objects instead of maps."),
        ],
    },
    {
        "id": "b12", "title": "Suites, groups and CI",
        "summary": "TestNG suite files choose **what runs and how**: every lesson in parallel by class, only the OOP group, or a smoke group. GitHub Actions runs the whole suite on every push on two Java versions and keeps the reports.",
        "steps": [
            "`testng.xml` runs the `lessons` package with `parallel=\"classes\"` and `thread-count=\"4\"`.",
            "`suites/oop.xml` and `suites/smoke.xml` include one group each; pick one with `-Dsuite=...`.",
            "Surefire passes `env` to the tests as a system property, so `-Denv=staging` or `-Pstaging` switches config.",
            "The workflow uses `setup-java` with a Maven cache and a matrix of Java 21 and 25, then uploads `target/surefire-reports`.",
        ],
        "snippets": [("testng.xml", r"^<suite", r"^</suite>"), (".github/workflows/java-tests.yml", r"^jobs:", r"!      - name: Upload")],
        "qa": [
            ("Why run CI on more than one Java version?", "To find out early when a new JDK changes behaviour or removes something you rely on, before the team upgrades. A matrix runs the same steps on each version in parallel at no extra effort."),
            ("How do TestNG groups help in CI?", "Mark tests with groups such as smoke or regression, and let suite files or -Dgroups pick them. A fast smoke run can gate every push, and the full suite can run nightly or before a release."),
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
        "id": "intro", "section": LESSONS_SECTION, "title": "Why Java for QEs",
        "summary": "Why testers need Java, JDK vs JRE vs JVM, the four pillars of OOP, and where each one shows up in a test framework. Clone the repo and run `mvn test`: no browser to install, every lesson runs in about two seconds.",
        "code": [{"label": "java-for-qe-class repo", "url": REPO}],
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
    topic = {"id": "java", "title": "Java for QEs", "tagline": "Java for testers: the basics, OOP through test framework examples, and the Java you use in tests every day.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "java.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
