"""Build topics/k6.json from the k6-performance-class repo.

Usage: python3 scripts/build-k6-topic.py ../k6-performance-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-15: performance testing with k6 and TypeScript, with the interview
    Q&A from the README.
  * "Build it": a step-by-step walkthrough of building the repo's performance test
    suite from an empty folder. Its text lives in BUILD below; its code snippets are
    cut from the real repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/k6-performance-class"
BLOB = REPO + "/blob/main/"
L = "lessons/"

LESSONS_SECTION = "Performance testing with k6"
BUILD_SECTION = "Build it: a performance test suite with k6"

# id, title, summary, snippets [(file, start regex, end regex or line count)]. The first file is the lesson's main script.
ITEMS = [
    ("00", "What performance testing is, and your first test",
     "Response time, throughput and error rate under load. Install k6, start the demo API, and run a **smoke test**: one virtual user, a few iterations, and checks that never stop the test.",
     [(L + "00-first-test/smoke.ts", r"^export const options", r"^\}"), (L + "00-first-test/smoke.ts", r"^export default function", r"^\}")]),
    ("01", "Anatomy of a k6 script",
     "The four stages: **init**, **setup**, the **default function** that every VU loops over, and **teardown**. VUs, iterations, duration and stages, and command-line flags that override options.",
     [(L + "01-script-anatomy/lifecycle.ts", r"^export function setup", r"^\}"), (L + "01-script-anatomy/lifecycle.ts", r"^export default function", r"^\}")]),
    ("02", "HTTP requests and checks",
     "GET with query parameters, POST with a JSON body, typed responses, `expectedStatuses` for answers like 401, parallel requests with `http.batch()`, and what is inside `res.timings`.",
     [(L + "02-http-and-checks/http-requests.ts", r"// POST with a JSON body", r"!  // An authenticated GET")]),
    ("03", "Thresholds: pass or fail",
     "SLOs as code: `p(95)<200`, `rate<0.01`, thresholds for one endpoint via tags, `abortOnFail`, and exit code **99** when a threshold fails.",
     [(L + "03-thresholds/thresholds.ts", r"^export const options", r"^\};")]),
    ("04", "Reading results: p90, p95, p99",
     "Why the average lies and the tail matters: a run where 1 request in 20 is slow, read line by line. Then `handleSummary()` to save JSON and Markdown reports.",
     [(L + "04-reading-results/percentiles.ts", r"^// /api/slow", r"^// and a user"), (L + "04-reading-results/custom-summary.ts", r"^export function handleSummary", r"!  const md")]),
    ("05", "Test types: smoke, load, stress, spike, soak, breakpoint",
     "One set of user journeys, six load shapes, six questions. The soak test finds a planted problem that only shows up with time, and the breakpoint test stops itself at the system's limit.",
     [(L + "05-test-types/load.ts", r"^export const options", r"^\};"), (L + "05-test-types/breakpoint.ts", r"^  scenarios:", r"^  \},")]),
    ("06", "Scenarios and executors",
     "Mix visitors, buyers and back-office reports in one test. The seven executors, and the most important choice: **closed model** (VUs) vs **open model** (arrival rate) and `dropped_iterations`.",
     [(L + "06-scenarios-executors/scenarios.ts", r"^  scenarios:", r"^  \},")]),
    ("07", "Test data",
     "`SharedArray` for CSV and JSON files (one copy for all VUs), the CSV module, picking a row per VU or per iteration, and unique data built from the VU id and iteration number.",
     [(L + "07-test-data/shared-array.ts", r"^const users = new SharedArray", r"^\}\);"), (L + "07-test-data/shared-array.ts", r"// Three ways to pick a row", r"!  const res")]),
    ("08", "Auth and correlation",
     "Log in once in `setup()`, once per VU, or every iteration, and when each one is right. Then **correlation**: take a token, a product id and an order id from responses and use them in the next requests.",
     [(L + "08-auth-correlation/login-once.ts", r"^// B: module-level", r"^\}"), (L + "08-auth-correlation/correlation.ts", r"// 4. checkout", r"!  // Not JSON")]),
    ("09", "Tags, groups and custom metrics",
     "The `name` tag for URLs with ids, groups for journey steps, thresholds per tag and group, and **Counter, Gauge, Rate and Trend** for business metrics like checkout success rate.",
     [(L + "09-tags-groups-metrics/tags-and-groups.ts", r"group\('view product'", r"^  \}\);"), (L + "09-tags-groups-metrics/custom-metrics.ts", r"^const ordersPlaced", r"^const lastCartSize")]),
    ("10", "Realistic user journeys: think time and pacing",
     "Think time makes VUs behave like people; without it, 20 VUs act like hundreds. A weighted journey mix from analytics, pacing with an arrival-rate executor or a sleep, and Little's Law.",
     [(L + "10-user-journeys/realistic-journey.ts", r"^export default function", r"!  if \(roll < 0.9\)"), (L + "10-user-journeys/pacing.ts", r"^export function pacedBySleep", r"^\}")]),
    ("11", "Finding bottlenecks",
     "Raise load in steps and watch each endpoint: a 2-connection pool queues up while fast endpoints stay flat. Rate limits (429 and `Retry-After`) and error rates that grow with load.",
     [(L + "11-bottlenecks/find-the-bottleneck.ts", r"^// Load grows", r"!import http"), (L + "11-bottlenecks/rate-limits.ts", r"^export function polite", r"^\}")]),
    ("12", "Live dashboards: Grafana and the HTML report",
     "The built-in web dashboard and HTML report, then the team setup: k6 pushes metrics with OpenTelemetry to Prometheus, and Grafana shows them next to the API's own metrics.",
     [("scripts/k6-grafana.sh", r"^export K6_OTEL_METRIC_PREFIX", r"^exec k6"), ("docker-compose.yml", r"^  prometheus:", r"!  grafana:")]),
    ("13", "Browser module: front-end performance",
     "A real Chromium driven from k6: log in, add to cart and check out while k6 records **Core Web Vitals** (LCP, CLS, INP). Then a hybrid test: HTTP load plus one browser user.",
     [(L + "13-browser/browser-test.ts", r"^export const options", r"^\};"), (L + "13-browser/browser-test.ts", r"await page.goto", r"!    // add a product")]),
    ("14", "Config and environments",
     "One script for local, CI and staging: profiles in JSON, `-e` overrides, the order of precedence for options, shared modules in `lib/`, and keeping secrets out of the repo.",
     [(L + "14-config-environments/environments.ts", r"^const profiles", r"^\};"), ("lib/slo.ts", r"^export const baseSlo", r"^\}")]),
    ("15", "CI with GitHub Actions",
     "A short, stable performance gate on every push: thresholds fail the build with exit code 99, a summary table on the job page, and the HTML report kept as an artifact.",
     [(L + "15-ci/ci-smoke.ts", r"^export const options", r"^\};"), (".github/workflows/k6.yml", r"^  gate:", r"!  lessons:")]),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section. Snippets: (file, start regex, end regex or line count).
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Set up k6 with TypeScript",
        "summary": "Install **k6**, create a folder with a `package.json` for the TypeScript types and a `tsconfig.json`. k6 runs `.ts` files directly, so there is no build step: TypeScript is only there to catch mistakes before a long test.",
        "steps": [
            "Install k6 2.x (`brew install k6`, `winget install k6`, or the Docker image) and check it with `k6 version`.",
            "Run `npm init -y` and `npm install -D @types/k6 typescript`: types for your editor and a type-check.",
            "In `tsconfig.json`, set `types: [\"k6\"]`, `noEmit`, and `allowImportingTsExtensions`, because k6 imports need the `.ts` extension.",
            "Add `\"typecheck\": \"tsc --noEmit\"` to the scripts and a `reports/` folder that Git ignores.",
        ],
        "snippets": [("tsconfig.json", r"\"compilerOptions\"", r"^  \}")],
        "qa": [
            ("Does k6 need a build step for TypeScript?", "No. k6 2.x strips the types itself when it loads a .ts file. You still run tsc --noEmit (or your editor) to check the types, because k6 does not type-check: it only removes the types."),
            ("Why type-check a load test script at all?", "A typo in a response field or a wrong option name may only show up minutes into a long test, or silently produce wrong numbers. TypeScript catches it before you start, and typed responses give you autocomplete."),
        ],
    },
    {
        "id": "b2", "title": "Build a safe system to test",
        "summary": "Never load test a site you do not own. A small **Node.js** API with no dependencies is the target: fast endpoints, and deliberately slow, flaky, CPU-heavy and rate-limited ones, so every lesson has something real to find.",
        "steps": [
            "Create `demo-api/server.js` with `node:http`: products, login with tokens, cart and orders, all in memory.",
            "Plant the problems: a 2-connection pool for the sales report, password hashing for login, 2% checkout failures, a 10 requests/second limit, and an orders list that scans every row.",
            "Expose `/metrics` in Prometheus format, so the server side can be watched too (lesson 12).",
            "Add a `Dockerfile`, and `npm run api` to start it on port 3333.",
        ],
        "snippets": [("demo-api/server.js", r"// LIMITED POOL", r"^  \}\],")],
        "qa": [
            ("Why is it dangerous to load test a public website?", "Without permission it looks like a denial-of-service attack, can break the site for real users and may be illegal. Load tests only target systems you own or have written permission to test, ideally a production-like test environment."),
            ("What makes a good load test environment?", "As close to production as possible: same versions, similar hardware and configuration, realistic data volumes, and the same dependencies or good stubs. Results from a much smaller environment do not scale linearly."),
        ],
    },
    {
        "id": "b3", "title": "One place for settings",
        "summary": "Every script reads the base URL and other settings from **environment variables** through one small module. The same script then runs on a laptop, in Docker and in CI without edits.",
        "steps": [
            "Create `lib/config.ts` and export `BASE_URL` from `__ENV.BASE_URL`, with `http://localhost:3333` as the default.",
            "Pass values with `k6 run -e BASE_URL=...` or a normal environment variable.",
            "Add a `SHOW_FAILURE` switch for examples that fail on purpose, so CI can leave them off.",
        ],
        "snippets": [("lib/config.ts", r"^export const BASE_URL", 1), ("lib/config.ts", r"^export const SHOW_FAILURE", 1)],
        "qa": [
            ("What is __ENV in k6?", "An object with the environment variables k6 was started with, plus anything passed with -e KEY=value. It is how scripts get settings like base URLs, credentials and load levels from outside the code."),
            ("Why not hard-code the base URL?", "The same test has to run against local, CI, staging and sometimes production-like environments. Hard-coded URLs mean edited copies of scripts, which drift apart and get committed by mistake."),
        ],
    },
    {
        "id": "b4", "title": "A typed API client",
        "summary": "Wrap the API in small functions: `login()`, `listProducts()`, `addToCart()`, `checkout()`. Each one sends the request with a **name tag**, checks it and returns typed data, so scripts read like the user's journey.",
        "steps": [
            "Describe the responses in `lib/types.ts`: `Product`, `ProductPage`, `LoginResponse`, `Order`.",
            "Each function in `lib/api.ts` tags its request (`name: 'GET /api/products/:id'`), so ids never split your results.",
            "`login()` calls `fail()` when it does not get a token: nothing after it could work anyway.",
            "`checkout()` returns `null` on the known flaky failure, so callers can count it.",
        ],
        "snippets": [("lib/api.ts", r"^export function login", r"^\}"), ("lib/api.ts", r"^export function checkout", r"^\}")],
        "qa": [
            ("Why wrap requests in functions instead of calling http.get everywhere?", "Tags, headers, checks and parsing live in one place, so every script measures the same thing the same way. When an endpoint changes, you fix one function instead of twenty scripts."),
            ("What does fail() do in k6?", "It throws an error that ends the current iteration (the VU starts the next one) and logs the message. Use it when the rest of the iteration depends on a step that failed, like login."),
        ],
    },
    {
        "id": "b5", "title": "User journeys",
        "summary": "A journey is what one user does in one iteration. `browse()` and `buy()` use the API client with **think time** between steps, and `shopperMix()` picks between them 80/20, like real traffic.",
        "steps": [
            "Add `thinkTime(min, max)` and `randomItem()` helpers in `lib/helpers.ts`; `THINK_TIME=0` turns pauses off while you write a script.",
            "Write `browse()`: list products, open one, search. Wrap it in `group('browse')` to time the whole step.",
            "Write `buy()`: log in, add one to three products, check out.",
            "`shopperMix()` sends 80% of iterations to browse and 20% to buy.",
        ],
        "snippets": [("lib/journeys.ts", r"^export function buy", r"^\}"), ("lib/journeys.ts", r"^export function shopperMix", r"^\}")],
        "qa": [
            ("Why separate journeys from load shapes?", "The same journey runs in a smoke, load, stress or soak test; only the number of users and the timing change. Keeping them apart means one place to update when the app changes, and tests that are easy to compare."),
            ("How do you decide the mix of journeys?", "From production data: analytics, access logs or APM show which pages and API calls happen and how often. If buyers are 5% of sessions, they are about 5% of iterations, not 50%."),
        ],
    },
    {
        "id": "b6", "title": "SLOs as shared thresholds",
        "summary": "The goals come from the product's SLOs, so define them **once** in `lib/slo.ts` and spread them into each test's thresholds. When a goal changes, every test follows.",
        "steps": [
            "`baseSlo`: under 2% failed requests and over 98% passing checks, whatever the load.",
            "`latencySlo(p95Ms)`: p95 and p99 for all requests and for the key endpoints, with the limit as a parameter.",
            "Use them with spread syntax: `thresholds: { ...baseSlo, ...latencySlo(300) }`.",
        ],
        "snippets": [("lib/slo.ts", r"^export const baseSlo", r"^\}$")],
        "qa": [
            ("Where should performance goals come from?", "From SLOs agreed with the product owner, based on what users need and what production does today, not from whatever the first test run measured. Write them down as thresholds, so a test can pass or fail against them."),
            ("Why define thresholds in a shared module?", "Different tests (smoke, load, CI gate) should judge the system by the same goals. A shared module keeps them consistent and gives one place to change a goal."),
        ],
    },
    {
        "id": "b7", "title": "One script per test type",
        "summary": "Now each test type is a few lines: import a journey, set a **load shape** with `stages` or an executor, and set thresholds. Smoke, load, stress, spike, soak and breakpoint all reuse the same journeys.",
        "steps": [
            "`smoke.ts`: 2 VUs for 20 seconds. Run it first, every time.",
            "`load.ts`: ramp up, hold at normal load, ramp down.",
            "`stress.ts` and `spike.ts`: higher steps, or a sudden jump.",
            "`soak.ts`: normal load for a long time, with the duration from `SOAK_DURATION`.",
            "`breakpoint.ts`: `ramping-arrival-rate` with `abortOnFail` thresholds, so it stops at the limit.",
        ],
        "snippets": [("lessons/05-test-types/load.ts", r"^export const options", r"^\}$")],
        "qa": [
            ("In what order do you run performance tests?", "Smoke first to check the script, then load at normal traffic, then stress, spike and soak as needed, and a breakpoint test when you need the real capacity. Each step only makes sense if the previous one passed."),
            ("Why do stress and load tests use stages?", "Ramping up gradually lets caches, connection pools and autoscaling warm up like real traffic does, and steps let you see at which level response times start to climb."),
        ],
    },
    {
        "id": "b8", "title": "Mixed traffic with scenarios",
        "summary": "Real traffic is a mix. One test runs **scenarios** in parallel, each with its own executor, start time, function and tags: visitors on constant VUs, buyers ramping up, and reports at a fixed **arrival rate**.",
        "steps": [
            "Export one function per kind of user (`visitor`, `buyer`, `salesReport`) and point each scenario at it with `exec`.",
            "Use `constant-arrival-rate` where the rate is fixed by the outside world (reports per second).",
            "Set thresholds per scenario with the automatic tag: `'http_req_duration{scenario:buyers}'`.",
            "Run one scenario alone with `--scenario buyers` while you work on it.",
        ],
        "snippets": [("lessons/06-scenarios-executors/scenarios.ts", r"^  thresholds:", r"^  \},")],
        "qa": [
            ("When should you use an arrival-rate executor?", "When you want a fixed throughput regardless of response times, like real users arriving on a website: requests per second from production, or a breakpoint test. VU-based executors are simpler but send less load when the system slows down."),
            ("How many VUs does an arrival-rate scenario need?", "Roughly rate x response time (Little's Law): 50 iterations per second that each take 2 seconds need about 100 VUs. Set preAllocatedVUs near that and maxVUs higher; dropped_iterations means it was not enough."),
        ],
    },
    {
        "id": "b9", "title": "A Grafana and Prometheus lab",
        "summary": "One `docker compose up -d` starts the API, **Prometheus** and **Grafana** with a ready-made dashboard. k6 pushes its metrics with **OpenTelemetry**; Prometheus also scrapes the API's own `/metrics`.",
        "steps": [
            "Start Prometheus with `--web.enable-otlp-receiver`, and scrape `api:3333` every 5 seconds.",
            "Provision Grafana with the Prometheus data source and the dashboard JSON, with anonymous access for the lab.",
            "Run k6 with `--out opentelemetry` and the `K6_OTEL_*` variables (wrapped in `scripts/k6-grafana.sh`).",
            "Graph p95 per endpoint with `histogram_quantile(0.95, sum by (le, name) (rate(k6_http_req_duration_milliseconds_bucket[$__rate_interval])))`.",
        ],
        "snippets": [("prometheus/prometheus.yml", r"^global:", r"^      - targets")],
        "qa": [
            ("Push or pull: how do k6 metrics reach Prometheus?", "k6 pushes them: a load test is short-lived, so there is nothing stable to scrape. It sends OpenTelemetry metrics to Prometheus's OTLP receiver. Long-running services like the API are pulled (scraped) instead."),
            ("Why put client and server metrics on one dashboard?", "Client metrics show what users feel and which endpoint is slow; server metrics (queues, CPU, pools) show why. Seeing them on the same time axis is how you tie a slowdown to its cause."),
        ],
    },
    {
        "id": "b10", "title": "A performance gate in CI",
        "summary": "Last step: a 30-second test with the shared SLOs runs on **every push**. A crossed threshold makes k6 exit with **99**, the job fails, and the summary and HTML report are kept for whoever looks into it.",
        "steps": [
            "Write `ci-smoke.ts`: low, fixed load, the shared SLOs, and an `abortOnFail` threshold to stop clearly broken runs early.",
            "In `handleSummary()`, write a Markdown table and, in GitHub Actions, add it to the job summary page.",
            "In the workflow: type-check, start the API, install k6 with `grafana/setup-k6-action`, run the gate, upload `reports/`.",
            "Keep long load, stress and soak tests for a schedule or a release, not every push.",
        ],
        "snippets": [(".github/workflows/k6.yml", r"^  gate:", r"!  lessons:")],
        "qa": [
            ("What makes a good CI performance gate?", "Short, stable and clear: a minute or two of fixed, modest load, thresholds with some headroom over normal results so a busy runner does not fail it, and reports saved as artifacts. A flaky gate gets ignored."),
            ("How do you catch slow drift that never crosses a threshold?", "Store results from every run (summary JSON or metrics in a time-series database) and chart p95 per endpoint over weeks. A gate catches big regressions; trends catch the slow ones."),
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


LANG = {".ts": "ts", ".js": "ts", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".sh": "yaml"}


def snippet(rel, body):
    while body and not body[-1].strip():
        body.pop()
    ind = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    return {"file": rel, "lang": LANG.get(pathlib.Path(rel).suffix, "ts"), "code": "\n".join(l[ind:] for l in body)}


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


def main():
    readme = pathlib.Path(sys.argv[1])
    root = readme.parent
    qa = parse(readme.read_text())
    items = [{
        "id": "intro", "section": LESSONS_SECTION, "title": "Why performance testing with k6",
        "summary": "What performance testing is, the numbers that matter (p95, throughput, error rate), SLOs, and why k6: tests as code in TypeScript, thresholds for pass/fail, and Grafana for live results. Clone the repo, run `npm run api`, then `k6 run lessons/00-first-test/smoke.ts`.",
        "code": [{"label": "k6-performance-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, snips in ITEMS:
        snippets = [cut(root, f, s, e) for f, s, e in snips]
        files = list(dict.fromkeys(s["file"] for s in snippets))
        code = [{"label": f.split("/")[-1], "url": BLOB + f} for f in files]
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
    topic = {"id": "k6", "title": "Performance testing with k6",
             "tagline": "Load, stress, spike and soak tests with k6 and TypeScript: thresholds, scenarios, p95 and p99, bottlenecks, Grafana dashboards and CI.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "k6.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
