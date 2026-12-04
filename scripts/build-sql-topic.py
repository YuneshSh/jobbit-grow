"""Build topics/sql.json from the sql-db-testing-class repo.

Usage: python3 scripts/build-sql-topic.py ../sql-db-testing-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-14: SQL and database testing, with the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building the repo's DB test suite
    with Playwright Test. Its text lives in BUILD below; its code snippets are
    cut from the real repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/sql-db-testing-class"
BLOB = REPO + "/blob/main/"

LESSONS_SECTION = "SQL & database testing"
BUILD_SECTION = "Build it: a DB test suite with Playwright"

# id, title, summary, sql file, spec file, video script
ITEMS = [
    ("00", "SQL basics for testers", "SELECT, WHERE, ORDER BY, NULL handling and the order a query really runs in: the everyday SQL a tester needs to check data.", "00-sql-basics.sql", "00-sql-basics.spec.ts"),
    ("01", "Joins", "INNER, LEFT, RIGHT, FULL, SELF and CROSS joins, and the anti join that finds rows with no match (orphans, customers who never ordered).", "01-joins.sql", "01-joins.spec.ts"),
    ("02", "Aggregates & GROUP BY", "COUNT, SUM, AVG with GROUP BY, WHERE vs HAVING, and the classic duplicate check with GROUP BY ... HAVING COUNT(*) > 1.", "02-aggregates.sql", "02-aggregates.spec.ts"),
    ("03", "Subqueries & CTEs", "Nested, correlated and recursive queries, and the 2nd and Nth highest salary questions solved three ways.", "03-subqueries-ctes.sql", "03-subqueries-ctes.spec.ts"),
    ("04", "Window functions", "ROW_NUMBER, RANK, DENSE_RANK, LAG/LEAD and running totals: analyse rows without collapsing them.", "04-window-functions.sql", "04-window-functions.spec.ts"),
    ("05", "Data validation (migrations)", "Prove a migration lost, duplicated or changed nothing: counts, EXCEPT both ways, field-by-field compares, checksums and quality checks.", "05-data-validation.sql", "05-data-validation.spec.ts"),
    ("06", "Constraints & data integrity", "Primary and foreign keys, UNIQUE, NOT NULL, CHECK and ON DELETE rules, and how to test that the database really enforces them.", "06-constraints.sql", "06-constraints.spec.ts"),
    ("07", "Transactions & ACID", "COMMIT, ROLLBACK, savepoints, isolation levels and the anomalies they prevent, tested with two real connections.", "07-transactions.sql", "07-transactions.spec.ts"),
    ("08", "Stored procedures, triggers & views", "How to test database code like any other code: arrange, act, assert every side effect and every rule.", "08-procs-triggers-views.sql", "08-procs-triggers-views.spec.ts"),
    ("09", "Indexes & performance", "What an index is, reading EXPLAIN plans, and catching a slow query before it reaches production.", "09-indexes-performance.sql", "09-indexes-performance.spec.ts"),
    ("10", "Test data management", "Seeding, rollback isolation, factories, masking and cleanup: test data that is known, isolated, repeatable and safe.", "10-test-data-management.sql", "10-test-data-management.spec.ts"),
    ("11", "DB testing in automation (Playwright)", "UI to DB, API to DB and DB to UI: drive the app with Playwright, then prove the database agrees.", "11-db-testing-in-automation.sql", "11-db-testing-in-automation.spec.ts"),
    ("12", "ETL / data warehouse testing", "Test an ETL job end to end: row counts, rejected rows, transformations, duplicates and the star schema.", "12-etl-testing.sql", "12-etl-testing.spec.ts"),
    ("13", "NoSQL basics (MongoDB)", "Documents, collections, find and aggregate, and what changes for a tester when there is no fixed schema.", "13-nosql-mongodb.js", "13-nosql-mongodb.spec.ts"),
    ("14", "DB testing in CI", "Run the whole database suite on every push with GitHub Actions and throwaway Postgres and MongoDB service containers.", "14-db-testing-in-ci.sql", "14-ci-smoke.spec.ts"),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section. Snippets: (file, start regex, end regex or line count).
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Plan the project and pick the tools",
        "summary": "Before writing a test, decide what the suite must do and which tools do it. Here **Playwright Test** is the test runner: most tests never open a browser, they just talk to the database, and the same runner then drives the UI and API tests for free.",
        "steps": [
            "Create an empty folder, run `npm init -y`, then `npm i -D @playwright/test typescript @types/node @types/pg mongodb` and `npm i pg`.",
            "Why Playwright Test for database tests? You get fixtures, parallel workers, retries, tags, HTML reports and `expect` out of the box, and one runner covers DB, API and UI checks.",
            "`pg` (node-postgres) is the driver that sends SQL to Postgres; `mongodb` is the official driver for the NoSQL lesson.",
            "Add npm scripts for every daily action, so nobody has to remember long commands: start the databases, reset them, run all tests or only the DB tests, open the report.",
            "Plan the folders: `db/` builds the database, `sql/` holds the queries, `tests/` proves them, `tests/helpers/` holds the shared plumbing.",
        ],
        "snippets": [("package.json", r'"scripts"', r'^\s*\},?$')],
        "qa": [
            ("Can you use Playwright for database testing?", "Yes. Playwright Test is a general TypeScript test runner, not only a browser tool. A test can import a database driver such as `pg`, run SQL and assert the result with `expect`, without ever opening a browser. You still get fixtures, parallel workers, reporting and CI support, and the same suite can mix in UI and API tests that check the database afterwards."),
            ("Why keep database tests in the same framework as the UI tests?", "One runner, one report and one CI job for the whole team. Helpers such as the database fixture can be shared, so a UI test can check the database in two lines. Testers only learn one tool, and a failure shows up in the same place whatever layer broke."),
        ],
    },
    {
        "id": "b2", "title": "Run the databases in Docker",
        "summary": "Every tester, and CI, needs the same database version with the same settings. A `docker-compose.yml` starts **PostgreSQL 16** and **MongoDB 7** with one command, and health checks tell you when they are really ready.",
        "steps": [
            "Pin exact image versions (`postgres:16-alpine`, `mongo:7`) so everyone runs the same engine.",
            "Set the user, password and database name with environment variables; they are test-only values, never real secrets.",
            "Mount `./db` into `/docker-entrypoint-initdb.d`: Postgres runs those files in name order the first time the volume is created.",
            "Add a `healthcheck` (`pg_isready`, `mongosh ping`), then start with `docker compose up -d --wait` so the command returns only when both are healthy.",
            "`docker compose down -v` throws everything away: the next start is a clean database again.",
        ],
        "snippets": [("docker-compose.yml", r"^services:", 30)],
        "qa": [
            ("Why run the test database in Docker instead of a shared server?", "Each person and each CI job gets its own database, so nobody's tests break somebody else's data. The version and settings are pinned in a file, so 'works on my machine' goes away. It starts in seconds and can be thrown away and rebuilt at any time, which makes tests repeatable."),
            ("What does a health check add to a database container?", "A container can be running while the database inside is still starting up. The health check (for Postgres, `pg_isready`) tells Docker when the database really accepts connections, and `docker compose up --wait` blocks until then. Without it, the first tests can fail with connection errors that look like flaky tests."),
        ],
    },
    {
        "id": "b3", "title": "Design the schema and plant the test data",
        "summary": "Three SQL files build the whole database: the **schema** (tables, keys, constraints), a small **deterministic seed** with edge cases planted on purpose, and the **objects** (views, functions, procedures, triggers, the ETL job).",
        "steps": [
            "`01-schema.sql` starts by dropping everything, so it is safe to re-run any time.",
            "Model a small but realistic domain: HR (departments, employees with a manager), sales (customers, products, orders, payments), finance (accounts), plus `legacy`, `staging` and `dw` schemas for migration and ETL lessons.",
            "`02-seed.sql` inserts hand-written rows with fixed ids, so every expected number in a test can be checked by hand.",
            "Plant the edge cases each lesson needs: an empty department, employees with no department, salary ties, customers who never ordered, NULL phones, duplicates and orphans in `legacy`.",
            "`03-objects.sql` adds the database code under test: views, functions, procedures, triggers and the ETL job.",
        ],
        "snippets": [("db/01-schema.sql", r"^CREATE TABLE employees", r"^\);"), ("db/02-seed.sql", r"^-- =+", 17)],
        "qa": [
            ("What makes good seed data for automated tests?", "It is small, hand-written and deterministic: fixed ids and values, so every expected result can be worked out by hand and never changes between runs. It contains the edge cases on purpose, such as NULLs, ties, empty groups, orphans and duplicates, so each tricky behaviour has data that proves it. It holds no real customer data."),
            ("Why plant edge cases in the seed instead of creating them in each test?", "Read-only query tests (joins, aggregates, windows) need a stable, rich data set to run against, and building it per test would be slow and repetitive. Planting them once documents the cases in one file. Tests that change data still create their own rows with factories."),
        ],
    },
    {
        "id": "b4", "title": "Reset the database before every run",
        "summary": "A test run must always start from the same known state. A small Node script rebuilds the database from `db/*.sql`, and Playwright's **globalSetup** runs it once before every test run.",
        "steps": [
            "`scripts/reset-db.mjs` connects with `pg`, then runs every `.sql` file in `db/` in name order: schema, seed, objects.",
            "It reads `DATABASE_URL` from the environment, with a local default, so the same script works on a laptop and in CI.",
            "On failure it prints a helpful hint (`Is Postgres running? Try: npm run db:up`) instead of a bare stack trace.",
            "`global-setup.ts` calls the same script; point `globalSetup` at it in `playwright.config.ts`.",
            "Expose it as `npm run db:reset` too, so you can put the data back by hand after exploring in psql.",
        ],
        "snippets": [("scripts/reset-db.mjs", r"^export async function resetDatabase", r"^\}"), ("global-setup.ts", r"^import", 8)],
        "qa": [
            ("What is globalSetup in Playwright and when would you use it?", "A file that Playwright runs once before all tests, in its own process. It is the right place for one-time work such as resetting and seeding a database, starting a service or logging in and saving the session. Per-test setup belongs in fixtures or hooks instead."),
            ("How do you make a database test run repeatable?", "Start every run from the same known state by rebuilding the schema and seed before the run. Keep each test isolated, for example by rolling back its transaction, so tests cannot leave data behind for others. Avoid depending on time, random values or the order tests run in, and give generated data unique values."),
        ],
    },
    {
        "id": "b5", "title": "Write a tiny database wrapper",
        "summary": "Raw driver calls make tests noisy. A 40-line `Db` class gives tests four readable methods: `rows()`, `one()`, `value()` and `error()`, and fixes a classic type gotcha on the way.",
        "steps": [
            "`rows(sql, params)` returns all rows; `one()` returns exactly one row and fails loudly otherwise; `value()` returns the first column of the only row, perfect for `COUNT(*)`.",
            "`error(sql)` runs SQL that SHOULD fail and returns the Postgres error, using a SAVEPOINT so the test's transaction stays usable.",
            "Always pass values as parameters (`$1`, `$2`), never by building SQL strings: it prevents SQL injection and handles names like O'Brien.",
            "node-postgres returns NUMERIC and BIGINT (what `COUNT` and `SUM` produce) as strings. Register type parsers so `expect(count).toBe(12)` works.",
        ],
        "snippets": [("tests/helpers/db.ts", r"^export class Db", r"^\}")],
        "qa": [
            ("Why does COUNT(*) come back as a string in node-postgres?", "COUNT and SUM return BIGINT or NUMERIC, which can hold values larger or more precise than a JavaScript number. To avoid silently losing precision, node-postgres returns them as strings. In a test project with small values you can register a type parser to convert them to numbers; in a money system you keep strings or use a decimal library."),
            ("How do you test that the database rejects bad data?", "Run the bad statement and assert the error, for example its constraint name or SQLSTATE code such as 23505 for a unique violation. Inside a transaction, wrap it in a SAVEPOINT and roll back to it, because a failed statement otherwise aborts the whole transaction. Then also assert that nothing was written."),
        ],
    },
    {
        "id": "b6", "title": "Fixtures: roll back every test",
        "summary": "The heart of the suite. A custom Playwright fixture gives each test a connection inside a transaction and **rolls it back** afterwards, so tests can insert, update and delete freely, run in parallel, and leave nothing behind.",
        "steps": [
            "Extend Playwright's `test` with `base.extend()` and export your own `test` and `expect` from `tests/helpers/fixtures.ts`.",
            "`pool` is **worker-scoped**: one connection pool per worker process, reused by all its tests and closed when the worker ends.",
            "`db` is **test-scoped**: take a client from the pool, run `BEGIN`, hand the test a `Db`, then `ROLLBACK` and release it in `finally`.",
            "`dbCommit` is a plain connection with no wrapping transaction, for the few tests whose data must really be committed (another connection or the app must see it). Those tests clean up after themselves.",
            "Specs import `test` from the helper instead of `@playwright/test`, then ask for `{ db }` by name.",
        ],
        "snippets": [("tests/helpers/fixtures.ts", r"^type TestFixtures", r"^\}\);")],
        "qa": [
            ("How do you isolate database tests from each other?", "The fastest way is to run each test inside a transaction and roll it back at the end, so every test sees the original data and nothing needs cleaning up. Tests that must commit create uniquely tagged data and delete it afterwards. Rebuilding the database before each run guarantees a clean start."),
            ("What is the difference between a test-scoped and a worker-scoped fixture?", "A test-scoped fixture is set up and torn down for every test, which suits things each test must own, like a rolled-back transaction. A worker-scoped fixture is created once per worker process and shared by all its tests, which suits expensive things like a connection pool. Playwright handles the order and the teardown for both."),
            ("When can a rollback-per-test strategy not be used?", "When something outside the test's own connection must see the data: the application under test, a second connection in a concurrency test, or a background job. Uncommitted rows are invisible to them. Those tests commit for real and clean up with tagged data, or reset the database afterwards."),
        ],
    },
    {
        "id": "b7", "title": "Keep SQL in .sql files and load it by name",
        "summary": "Every answer query lives in `sql/NN-*.sql` under a `-- name:` line. You can run the file in psql or DBeaver, and a 40-line loader hands the same queries to the tests, so the SQL is written once and proven by a test.",
        "steps": [
            "In the SQL file, put `-- Q:` (the question) and `-- name: some_name` above each query.",
            "`loadQueries('03-subqueries-ctes')` reads the file and returns `{ some_name: 'SELECT ...' }`.",
            "The spec runs `q.some_name` through the `db` fixture and asserts the exact answer worked out from the seed.",
            "One file per lesson keeps queries easy to find; the test name says in plain words what the query proves.",
        ],
        "snippets": [("sql/03-subqueries-ctes.sql", r"^-- Q: Find the 2nd highest", r"^\s*$"), ("tests/03-subqueries-ctes.spec.ts", r"^const q", 7)],
        "qa": [
            ("Where should SQL live in a test automation project?", "Somewhere a person can read and run it outside the tests, such as .sql files or a query module, not scattered as long strings inside test bodies. Named queries can be reviewed like code, run by hand in a SQL client when debugging, and reused by several tests."),
            ("How do you verify that a SQL query returns the right answer?", "Run it against data you control and compare with an expected result you worked out by hand from that data. Cover the edge cases the data was built for, such as ties, NULLs and empty groups. Keeping that check as an automated test means the query stays proven when the schema or the data changes."),
        ],
    },
    {
        "id": "b8", "title": "Factories and tag-and-sweep cleanup",
        "summary": "Tests that change data should create their own rows instead of relying on the seed. Small **factory** functions create a valid row with sensible defaults in one line, and tag every row so committed test data can be swept away safely.",
        "steps": [
            "`createCustomer(db, { country: 'GB' })`: defaults for every column, override only what the test cares about.",
            "Give every UNIQUE column a unique value (`qa+<random>@shop.test`, `QA-<random>`) so tests never collide, even in parallel.",
            "Tag all test data (`qa+` emails, `QA-` SKUs). `sweepTestData()` then deletes only tagged rows, children first.",
            "Inside the rollback fixture there is nothing to clean; with `dbCommit`, call the sweep in `afterEach`.",
        ],
        "snippets": [("tests/helpers/factories.ts", r"^export async function createCustomer", r"^\}"), ("tests/helpers/factories.ts", r"^/\*\* Delete every committed row", r"^\}")],
        "qa": [
            ("What is a test data factory?", "A small function that creates a valid record with sensible defaults, for example `createCustomer()`, and lets the test override only the fields that matter to it. Tests stay short and readable, they do not depend on what happens to be in the seed, and generated unique values let them run in parallel without clashing."),
            ("How do you clean up test data that was committed?", "Tag everything tests create, for example an email prefix or SKU prefix, and delete only tagged rows after the test, children before parents so foreign keys are respected. Because the tag never matches real or seed data, the sweep is safe. Rebuilding the database before each run catches anything a crashed test left behind."),
        ],
    },
    {
        "id": "b9", "title": "Configure Playwright: db and e2e projects",
        "summary": "`playwright.config.ts` ties it together: global setup, no retries for DB tests, a **db** project with no browser and an **e2e** project for the UI lesson, and a **webServer** that starts the demo app automatically.",
        "steps": [
            "`globalSetup` resets and seeds the database once per run.",
            "`retries: 0`: a database test should be deterministic, so a retry would only hide a real problem.",
            "Two projects: `db` runs every spec except lesson 11 with no browser; `e2e` runs lesson 11 in Desktop Chrome with a `baseURL`.",
            "`webServer` starts `demo-app/server.js` and waits for `/api/health`; locally it reuses a server you already started.",
            "Run just one side with `npx playwright test --project=db`, which is what `npm run test:db` does.",
        ],
        "snippets": [("playwright.config.ts", r"^export default defineConfig", r"^\}\);")],
        "qa": [
            ("What are projects in playwright.config.ts used for?", "A project is a named group of tests with its own settings. Here they split database-only tests, which need no browser, from end-to-end tests that run in Chrome. Projects are also used to run the same tests on several browsers or devices, or to add a setup project that other projects depend on. You run one with `--project=<name>`."),
            ("Should database tests have retries?", "Usually no. A query against a known, isolated database is deterministic, so a failure means a real bug, a data problem or a broken isolation. Retries would hide those. If a database test is flaky, find the shared state, timing or ordering problem instead."),
        ],
    },
    {
        "id": "b10", "title": "Check the database from UI and API tests",
        "summary": "A tiny Node shop (`demo-app/`) shares the course database. Lesson 11 tests it in three directions: **UI to DB**, **API to DB** and **DB to UI**, so a green screen is backed by proof that the data is right.",
        "steps": [
            "The demo app is plain Node + `pg`: a product list, a sign-up form and a few JSON endpoints, nothing to distract from testing.",
            "UI to DB: fill the sign-up form with Playwright, then query `customers` and check every column, including normalised values.",
            "API to DB: `request.post('/api/orders')`, then check the order, its lines and the stock change; for a rejected order check that nothing changed.",
            "DB to UI: insert a product with a factory, then check the page shows it, including edge cases like zero stock.",
            "The app must see the data, so these tests use `dbCommit` and sweep tagged rows in `afterEach`.",
        ],
        "snippets": [("tests/11-db-testing-in-automation.spec.ts", r"^test\('UI -> DB: signing up", r"^\}\);")],
        "qa": [
            ("Why check the database in a UI test when the UI already shows success?", "The UI only shows what the application chooses to show. A success message can appear while the data was saved wrongly, partly, twice or not at all. Querying the database proves the real effect: the right row, the right values, and nothing extra. It also helps pinpoint whether a bug is in the UI, the API or the data."),
            ("How do you test that a failed operation changed nothing?", "Record the relevant state before (counts, stock, balances), trigger the failure, assert the error the user or API returns, and then assert the state is exactly the same as before. This proves the operation was atomic and that no half-written data was left behind."),
        ],
    },
    {
        "id": "b11", "title": "Run it all in CI with service containers",
        "summary": "The last step: run the whole suite on every push and pull request. GitHub Actions starts Postgres and MongoDB as **service containers** next to the job, waits for their health checks, and throws them away afterwards.",
        "steps": [
            "Declare `services:` with the same images and health checks as docker-compose.",
            "Pass `DATABASE_URL` and `MONGO_URL` as job environment variables; the reset script and fixtures already read them.",
            "Steps: checkout, set up Node with npm cache, `npm ci`, type check, `npm run db:reset`, install Chromium for lesson 11, run `npx playwright test`.",
            "Always upload the HTML report as an artifact (`if: !cancelled()`), so a failure can be investigated without re-running.",
        ],
        "snippets": [(".github/workflows/db-tests.yml", r"^\s*services:", 24)],
        "qa": [
            ("How do you run database tests in CI?", "Start a throwaway database next to the job, for example GitHub Actions service containers or docker compose, and wait for its health check. Build the schema and seed, run the tests against it, and publish the report. Each run gets a fresh database, so results are repeatable and runs never interfere with each other."),
            ("What are service containers in GitHub Actions?", "Docker containers that GitHub starts alongside a job, such as a database or a cache. You set the image, environment, ports and a health check in the workflow, the job waits until they are healthy, and they are removed when the job ends. They give every CI run its own clean dependencies."),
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
        m = re.search(r"\((\d\d)\)", head)
        sid = m.group(1) if m else ("general" if head.startswith("General") else None)
        for para in re.split(r"\n\s*\n", "\n".join(lines[1:]).strip()):
            m = re.match(r"\*\*(.+?)\*\*\s*(.*)", para.strip(), re.S)
            if m:
                qa.setdefault(sid, []).append({"q": m.group(1).strip(), "a": bullets(m.group(2))})
    return qa


LANG = {".sql": "sql", ".ts": "ts", ".mjs": "ts", ".js": "ts", ".json": "json", ".yml": "yaml"}


def cut(root, rel, start, end):
    """Lines of a repo file from the first line matching `start` up to `end`
    (a regex for the closing line, included) or a number of lines."""
    lines = (root / rel).read_text().splitlines()
    i = next((n for n, l in enumerate(lines) if re.search(start, l)), None)
    if i is None:
        raise SystemExit(f"snippet start not found: {rel} /{start}/")
    if isinstance(end, int):
        body = lines[i:i + end]
    else:
        j = next((n for n in range(i + 1, len(lines)) if re.search(end, lines[n])), None)
        if j is None:
            raise SystemExit(f"snippet end not found: {rel} /{end}/")
        body = lines[i:j] if end == r"^\s*$" else lines[i:j + 1]
    while body and not body[-1].strip():
        body.pop()
    ind = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    ext = pathlib.Path(rel).suffix
    return {"file": rel, "lang": LANG.get(ext, "ts"), "code": "\n".join(l[ind:] for l in body)}


QUERY = {"08": "view_vs_tables", "12": "reconcile_counts"}  # better first examples


def first_query(root, rel, name=None):
    """The first (or the given) named query of a lesson's SQL file, with its question comment."""
    lines = (root / rel).read_text().splitlines()
    n = next(i for i, l in enumerate(lines) if re.match(r"--\s*name:\s*" + (re.escape(name) + r"\b" if name else ""), l))
    s = n
    while s > 0 and lines[s - 1].startswith("--") and not lines[s - 1].startswith("-- ==") and not re.match(r"-- \d\.|-- -{3,}", lines[s - 1]):
        s -= 1
    e = next((i for i in range(n + 1, len(lines)) if not lines[i].strip()), len(lines))
    return {"file": "sql/" + rel.split("/")[-1], "lang": "sql", "code": "\n".join(lines[s:e]).rstrip()}


def first_test(root, rel):
    lines = (root / rel).read_text().splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(r"\s*test(\.\w+)?\(['\"`]", l) and "describe" not in l), None)
    if start is None:
        return None
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith(" " * indent + "})") and len(lines[j]) - len(lines[j].lstrip()) == indent), start + 30)
    return {"file": rel, "lang": "ts", "code": "\n".join(l[indent:] for l in lines[start:min(end + 1, start + 32)]).rstrip()}


def main():
    readme = pathlib.Path(sys.argv[1])
    root = readme.parent
    qa = parse(readme.read_text())
    items = [{
        "id": "intro", "section": LESSONS_SECTION, "title": "Why SQL and database testing",
        "summary": "Why testers need SQL, what database testing covers, SQL vs NoSQL, and the four kinds of SQL commands. Clone the repo, run `npm run db:up`, then `npm test`.",
        "code": [{"label": "sql-db-testing-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, sql, spec in ITEMS:
        sqldir = "sql/" + sql
        snippets = []
        if iid == "13":
            snippets.append(cut(root, sqldir, r"^db\.orders\.find\(\{ status", 4))
        elif iid == "14":
            snippets.append(cut(root, ".github/workflows/db-tests.yml", r"^\s*services:", 13))
        else:
            snippets.append(first_query(root, sqldir, QUERY.get(iid)))
        t = first_test(root, "tests/" + spec)
        if t:
            snippets.append(t)
        code = [{"label": sql, "url": BLOB + sqldir}, {"label": spec, "url": BLOB + "tests/" + spec}]
        if iid == "14":
            code.insert(0, {"label": "db-tests.yml", "url": BLOB + ".github/workflows/db-tests.yml"})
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
    topic = {"id": "sql", "title": "SQL & DB testing", "tagline": "SQL for testers and database testing with PostgreSQL, MongoDB and Playwright Test.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "sql.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
