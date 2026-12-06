"""Build topics/cicd.json from the cicd-for-qe-class repo.

Usage: python3 scripts/build-cicd-topic.py ../cicd-for-qe-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-19: CI/CD for QEs, from the basics to agentic CI/CD, with the interview
    Q&A from the README. Lessons 00, 15 and 16 are concept lessons (no workflow).
  * "Build it": a step-by-step walkthrough of building the course's pipeline from an
    empty repo. Its text lives in BUILD below; its code snippets are cut from the real
    repo files, so they stay in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/cicd-for-qe-class"
BLOB = REPO + "/blob/main/"
W = ".github/workflows/"

LESSONS_SECTION = "CI/CD for QEs"
BUILD_SECTION = "Build it: a CI/CD pipeline from scratch"

# id, title, summary, snippets [(file, start regex, end regex or line count)], extra code links.
ITEMS = [
    ("00", "What CI/CD is, and where QE fits",
     "Concept lesson. **Continuous integration**, **continuous delivery** and **continuous deployment**, what a pipeline is, **shift left** and **shift right**, and what a tester owns when the tests are the release gate.",
     [], ["lessons/00-what-is-cicd/README.md"]),
    ("01", "Anatomy of a pipeline",
     "The five building blocks of every CI tool: **workflow**, **trigger**, **job**, **step** and **runner**. Jobs run in parallel unless one `needs` another; outputs pass data between them.",
     [(W + "01-hello-pipeline.yml", r"^jobs:", r"!  # Runs at the same time")], []),
    ("02", "Your first test pipeline",
     "Six steps run Playwright on every push and pull request: checkout, set up Node, `npm ci`, install browsers, run the tests, and always upload the report.",
     [(W + "02-first-test-pipeline.yml", r"^    steps:", r"!      # 6\.")], []),
    ("03", "Reading a failed run",
     "Plant a real bug, then debug the red run in the right order: summary and annotations, the first error, the exit code, the report and the **trace**, and classify the failure.",
     [(W + "03-reading-a-failed-run.yml", r"^  workflow_dispatch:", r"!permissions:"), (W + "03-reading-a-failed-run.yml", r"- name: Triage", 3)], []),
    ("04", "Pipeline stages and test strategy",
     "Cheapest checks first: static, unit, API, then UI and performance in parallel. `needs` makes the pipeline **fail fast**, and the test pyramid decides what runs on PRs, on main and at night.",
     [(W + "ci.yml", r"^  api:", r"!      - name: Triage")], [W + "ci.yml"]),
    ("05", "Matrix builds: browsers, OS and versions",
     "One job, many combinations: 3 operating systems x 3 browsers, with `exclude`, `fail-fast: false` and `max-parallel`, plus unit tests on three Node versions.",
     [(W + "05-matrix.yml", r"^    strategy:", r"!^    env:")], []),
    ("06", "Speed: caching, sharding and parallel jobs",
     "Cache npm and browsers, split the suite over **4 shards** on 4 machines, and merge the blob reports into one HTML report. Workers vs shards, explained.",
     [(W + "06-speed.yml", r"--shard=", 1), (W + "06-speed.yml", r"^  merge-reports:", r"merge-reports --reporter")], [".github/actions/setup-tests/action.yml"]),
    ("07", "Databases and services in CI",
     "A **Postgres service container** next to the job, a health check, schema and seed data loaded with `psql`, and data tests against a fresh database on every run.",
     [(W + "07-database.yml", r"^    services:", r"!^    env:"), (W + "07-database.yml", r"- name: Create the schema", 2)], []),
    ("08", "Secrets, variables and environments",
     "Encrypted **secrets**, plain **variables** and **environments** with their own settings. Secrets reach tests through env, are masked in logs, and tests skip cleanly when a secret is missing.",
     [(W + "08-secrets-and-environments.yml", r"environment: \$\{\{ inputs.target", r"ADMIN_TOKEN: \$\{\{ secrets"), ("tests/api/admin-secret.spec.ts", r"test\.skip", 1)], []),
    ("09", "Flaky tests in CI",
     "A real flaky test, on purpose. **Detect** it with repeated runs, see what **retries** hide, **quarantine** it with a tag, and fix the root cause: a hard wait.",
     [("tests/ui/flaky-checkout.spec.ts", r"waitForTimeout", 3), ("playwright.config.ts", r"grepInvert", 1), (W + "09-flaky-tests.yml", r"repeat-each=\$\{\{", 1)], []),
    ("10", "Quality gates",
     "Tests, a coverage floor and **k6 performance thresholds** as gates, one aggregate required check, and branch rules so a red PR cannot merge. A slow release only the performance gate catches.",
     [("perf/smoke.ts", r"^  thresholds:", r"^  \},"), (W + "ci.yml", r"^  all-green:", r"Every stage passed\. Safe")], []),
    ("11", "Reports and notifications",
     "Results where people look: the **job summary**, the HTML report as an artifact and on **GitHub Pages**, a PR comment, JUnit XML and chat alerts on failure only.",
     [(W + "11-reports-and-notifications.yml", r"- name: 4\. Comment on the pull request", r"!      - name: 5\.")], ["scripts/triage.mjs"]),
    ("12", "Scheduled, on-demand and reusable workflows",
     "Nightly runs with **cron**, a Run button with inputs, a **reusable workflow** for the test job, a **composite action** for setup, and running another repo's tests.",
     [(W + "12-scheduled-and-on-demand.yml", r"^on:", r"!permissions:"), (W + "12-scheduled-and-on-demand.yml", r"^  tests:", r"browser: \$\{\{ inputs.browser")], [W + "reusable-tests.yml"]),
    ("13", "Docker for QEs",
     "The app as an **image**, app + database + tests with **Docker Compose**, and the official Playwright image so tests run the same on a laptop and in CI.",
     [("docker-compose.yml", r"^  tests:", r"command:"), ("Dockerfile", r"^FROM", r"^CMD")], []),
    ("14", "Deploy then test: CD for testers",
     "Build once, deploy to staging, test the **deployed** app (version, smoke, performance), wait for an approval, deploy to production, smoke-test it and **roll back** automatically.",
     [(W + "14-deploy-then-test.yml", r"- name: Post-deploy smoke test", r"APP_VERSION=rollback")], []),
    ("15", "Release strategies",
     "Concept lesson. Rolling, **blue/green**, **canary**, **feature flags** and dark launches, rollback vs roll forward, and testing in production with synthetic monitoring.",
     [("tests/ui/feature-flag.spec.ts", r"^test\(", r"^\}\);")], ["lessons/15-release-strategies/README.md"]),
    ("16", "The same pipeline in Jenkins, GitLab CI and Azure DevOps",
     "Concept lesson. The course pipeline written for **Jenkins**, **GitLab CI** and **Azure DevOps**, and a name map so you can read any CI tool in an interview.",
     [("other-ci/Jenkinsfile", r"^  stages \{", r"!    stage\('Deploy"), ("other-ci/gitlab-ci.yml", r"^ui:", r"reports: \{ junit")], ["other-ci/azure-pipelines.yml"]),
    ("17", "Agentic CI: AI triage of failed runs",
     "After a red run, rule-based triage plus a **Claude Code** agent that reads the logs, report and code with read-only tools, and posts the likely root cause on the PR.",
     [(W + "17-ai-triage.yml", r"- name: 2\. AI triage", r"--max-turns")], []),
    ("18", "Agentic CI: AI fixes a flaky test",
     "Measure the pass rate, let an agent fix the **test** (not the app), prove it with 30 runs, and open a PR for a person to review. Measure, scope, prove, propose.",
     [(W + "18-ai-flaky-fix.yml", r"^          prompt: \|", r"!          claude_args"), (W + "18-ai-flaky-fix.yml", r"- name: 3\. Prove the fix", 2)], []),
    ("19", "Agentic CI: AI PR review and guardrails",
     "An AI reviewer with a tester's eye on every PR: missing tests, hard waits, edge cases, risky pipeline changes. And the **guardrails**: least privilege, allowed tools, untrusted input, human approval.",
     [(W + "19-ai-pr-review.yml", r"^permissions:", 3), (W + "19-ai-pr-review.yml", r"claude_args: \|", 3)], []),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

# ---------------------------------------------------------------------------
# The "Build it" section. Snippets: (file, start regex, end regex or line count).
# ---------------------------------------------------------------------------
BUILD = [
    {
        "id": "b1", "title": "Plan the pipeline",
        "summary": "Before any YAML, decide **what runs when**: which stages, in which order, on which triggers, and what blocks a merge. A plan on one page saves a pipeline nobody trusts.",
        "steps": [
            "List the checks you have: type-check, unit, API, UI, data, performance. Order them by how long they take.",
            "Decide the triggers: `pull_request` for the fast gate, `push` to main for the full suite, `schedule` for nightly, `workflow_dispatch` for manual runs.",
            "Pick the gate: which result blocks a merge, and which only reports.",
            "Set a time budget: the PR pipeline should finish in about 10 minutes.",
        ],
        "snippets": [(W + "ci.yml", r"^on:", r"!# A new push")],
        "qa": [
            ("How do you design a CI pipeline for an existing test suite?", "Start from the feedback people need: what must pass before merge, and how fast. Group the tests into stages by cost, run cheap ones first, keep the PR gate short and reliable, and move long suites to main or nightly runs."),
            ("Which tests block a merge?", "Fast, reliable tests that cover critical behaviour: static checks, unit, API and a smoke set of UI tests. Slow or less stable suites report on main or nightly, and only become blocking once they are fast and reliable."),
        ],
    },
    {
        "id": "b2", "title": "Make the project CI-ready",
        "summary": "A pipeline runs commands, so the project needs **commands that work on a clean machine**: a lock file, npm scripts, and a test config that changes behaviour when `CI=true`.",
        "steps": [
            "Commit `package-lock.json` so `npm ci` installs the exact same versions everywhere.",
            "Add npm scripts for every stage: `typecheck`, `test:unit`, `test:api`, `test:ui`.",
            "In `playwright.config.ts`, read `CI`: retries, `forbidOnly`, fewer workers, CI reporters (github, junit, json, html).",
            "Let the config start the app itself with `webServer`, or test a running one when `BASE_URL` is set.",
        ],
        "snippets": [("playwright.config.ts", r"^const CI", r"^  retries:")],
        "qa": [
            ("What makes a test suite easy to run in CI?", "One command per suite, no manual setup, pinned dependencies, the app started by the test config or the pipeline, settings from environment variables, and machine-readable reports. If a new teammate can run it with two commands, CI can too."),
            ("Why should test config change when CI=true?", "CI needs different trade-offs than a laptop: retries for infrastructure noise, forbidOnly so a forgotten test.only cannot pass silently, fewer workers on small runners, and reporters that annotate the run and write files."),
        ],
    },
    {
        "id": "b3", "title": "The first workflow",
        "summary": "One job, six steps: check out, set up Node, `npm ci`, install browsers, run the tests, upload the report. Push it and watch the first green tick.",
        "steps": [
            "Create `.github/workflows/tests.yml` with `on: [push, pull_request]`.",
            "Add the steps in order, with `timeout-minutes` on the job.",
            "Upload `playwright-report/` with `if: ${{ !cancelled() }}` so it survives failures.",
            "Break a test on a branch, open a PR, and check that the PR shows a red cross.",
        ],
        "snippets": [(W + "02-first-test-pipeline.yml", r"^    steps:", r"!      # 6\.")],
        "qa": [
            ("Why upload the test report even when tests fail?", "Because that is when you need it: the report, traces and screenshots explain the failure. Steps are skipped after a failure by default, so the upload step needs if: !cancelled() or if: always()."),
            ("How does a failing test turn a PR red?", "The test command exits with a non-zero code, the step fails, the job fails, and GitHub reports a failed status check on the commit, which the PR shows. With branch rules, that check blocks the merge."),
        ],
    },
    {
        "id": "b4", "title": "Split it into stages",
        "summary": "Turn one long job into **stages** with `needs`: static, unit, API, then UI and performance in parallel. A broken pricing function now fails in seconds instead of after the UI tests.",
        "steps": [
            "One job per stage, each with its own `timeout-minutes`.",
            "Chain them with `needs:`: unit needs static, API needs unit, UI and performance both need API.",
            "Add `concurrency` with `cancel-in-progress` so a new push cancels the old run.",
            "Run it with a planted bug and check that the expensive stages are skipped.",
        ],
        "snippets": [(W + "ci.yml", r"^  static:", r"!  api:")],
        "qa": [
            ("What is the trade-off of splitting a pipeline into many jobs?", "Faster feedback and parallelism, but every job starts a fresh machine and repeats checkout and install. Cache installs and group cheap checks so the overhead does not eat the gain."),
            ("What happens to jobs that need a failed job?", "They are skipped, unless their if: condition says otherwise (for example always() or failure()). That is what makes needs a fail-fast tool, and why a gate job must treat skipped as not passed."),
        ],
    },
    {
        "id": "b5", "title": "Reuse the setup",
        "summary": "Every job repeats Node, `npm ci` and browsers. Put those steps in a **composite action** with a browser input and a **browser cache**, and every job shrinks to two lines of setup.",
        "steps": [
            "Create `.github/actions/setup-tests/action.yml` with `runs: using: composite`.",
            "Inputs: `browsers` (or `none`) and `node-version`.",
            "Cache `~/.cache/ms-playwright` keyed on the Playwright version; on a cache hit install only the OS libraries.",
            "Use it with `uses: ./.github/actions/setup-tests` after the checkout step.",
        ],
        "snippets": [(".github/actions/setup-tests/action.yml", r"- name: Cache Playwright browsers", r"key: pw-")],
        "qa": [
            ("When do you use a composite action instead of a reusable workflow?", "A composite action bundles steps that run inside a job (setup, install, reporting). A reusable workflow is whole jobs called from other workflows. Setup that every job repeats belongs in a composite action."),
            ("Why key the browser cache on the Playwright version?", "Each Playwright version needs specific browser builds. With the version in the key, an upgrade misses the old cache and downloads the right browsers, instead of restoring ones that no longer match."),
        ],
    },
    {
        "id": "b6", "title": "Reports and triage",
        "summary": "Make failures easy to read: a **JSON report** from Playwright, a small **triage script** that groups failures by likely cause into the job summary, and artifacts with traces.",
        "steps": [
            "Add the `json` and `junit` reporters in CI.",
            "Write `scripts/triage.mjs`: read the JSON, apply rules on the error text (server error, timeout, wrong value, flaky), write a Markdown table.",
            "Append it to `$GITHUB_STEP_SUMMARY` in a step with `if: failure()`.",
            "Upload `playwright-report/` and `reports/` as artifacts.",
        ],
        "snippets": [("scripts/triage.mjs", r"^const RULES", r"^\];")],
        "qa": [
            ("How do you make CI failures faster to understand?", "Put the answer where people look: annotations on the failing lines, a summary table grouped by cause, links to the trace, and the first error in the log. Nobody should have to scroll 3,000 log lines."),
            ("What is a rule-based triage good and bad at?", "Good: instant, free, deterministic, consistent groupings like server errors vs timeouts. Bad: it only knows the patterns you wrote, and cannot read code or reason about a new kind of failure. That is where an AI agent helps."),
        ],
    },
    {
        "id": "b7", "title": "Quality gates and branch rules",
        "summary": "Add the **gates**: a coverage floor, k6 thresholds, and one `all-green` job that checks every stage. Then make it a **required status check** so nobody can merge a red PR.",
        "steps": [
            "Add `--test-coverage-lines=90` to the unit stage.",
            "Add a performance job: start the app, `grafana/setup-k6-action`, `k6 run perf/smoke.ts`.",
            "Add `all-green` with `if: always()` that fails when any needed job failed, was cancelled or skipped.",
            "Settings > Rules > Rulesets: require a PR and the `All checks passed` check on main.",
        ],
        "snippets": [(W + "ci.yml", r"^  all-green:", r"Every stage passed\. Safe")],
        "qa": [
            ("Why must the gate job run with if: always()?", "Without it, the gate is skipped when a stage fails, and a skipped required check can count as passing in some setups. With always(), the gate runs every time and fails explicitly."),
            ("Which gates would you add beyond tests?", "Coverage floors, performance thresholds, static analysis and linting, dependency and security scans, accessibility checks and visual diffs, chosen by risk, and only if they are fast and reliable enough to block."),
        ],
    },
    {
        "id": "b8", "title": "Services, secrets and environments",
        "summary": "Data tests need a database and some tests need credentials. Add a **Postgres service** with a health check, load seed data, and pass **secrets** through env, with tests that skip when a secret is missing.",
        "steps": [
            "Add `services: postgres` with `pg_isready` as the health check.",
            "Load `db/schema.sql` and `db/seed.sql` with `psql -v ON_ERROR_STOP=1`.",
            "Create the secret `ADMIN_TOKEN` and pass it with `env: ADMIN_TOKEN: ${{ secrets.ADMIN_TOKEN }}`.",
            "Create `staging` and `production` environments for environment-specific settings.",
        ],
        "snippets": [(W + "07-database.yml", r"^    services:", r"!^    env:")],
        "qa": [
            ("How do you give CI tests a database?", "Start one as a service or with Docker Compose for every run, wait for its health check, load a versioned schema and seed data, and point the tests at it through an environment variable. Never share one long-lived test database between runs."),
            ("How do tests get secrets in CI without leaking them?", "Secrets are stored encrypted in the CI settings and injected as environment variables at runtime. They are masked in logs, never committed, scoped to the environments that need them, and rotated if they leak."),
        ],
    },
    {
        "id": "b9", "title": "Deploy, then test the deployment",
        "summary": "Add CD: **build the image once**, deploy it to staging, check the version, run smoke and performance tests against the deployed URL, then production behind an approval, with an automatic rollback.",
        "steps": [
            "Build a Docker image in a `build` job and pass it on (a registry in real life, an artifact here).",
            "Staging job: deploy, wait for `/health`, check `/api/version`, run `@smoke` tests with `BASE_URL`.",
            "Production job with `environment: production` and required reviewers.",
            "Post-deploy smoke; on failure, roll back to the last good version and keep the run red.",
        ],
        "snippets": [(W + "14-deploy-then-test.yml", r"- name: Deploy to staging", r"!      - name: Smoke")],
        "qa": [
            ("Why check the version after a deploy?", "A deploy can succeed while the old version keeps serving traffic (a failed rollout, a cache, the wrong target). Checking a version endpoint proves the tests are about to run against what you just shipped."),
            ("What is in your post-deploy smoke suite?", "A handful of fast, read-mostly checks of the critical paths: the app loads, health is ok, login works, the key business flow works, with test accounts that are safe in production. It must run in a couple of minutes."),
        ],
    },
    {
        "id": "b10", "title": "Add an AI agent, safely",
        "summary": "Last step: an **agent** that triages failed runs. Trigger it with `workflow_run`, give it the evidence, **read-only tools** and a turn limit, and let the workflow (not the agent) post its answer.",
        "steps": [
            "Create the secret `ANTHROPIC_API_KEY`, and a step that skips the AI when it is missing.",
            "Trigger on `workflow_run` of CI with `if: conclusion == 'failure'`.",
            "Download the failed run's reports, run the rule-based triage, then `anthropics/claude-code-action@v1` with a clear prompt.",
            "Allow only `Read`, `Grep`, `Glob`, one `Write` and `gh run view`; post the result with your own step.",
        ],
        "snippets": [(W + "17-ai-triage.yml", r"- name: 2\. AI triage", r"--max-turns")],
        "qa": [
            ("What would you check before adding an AI agent to a pipeline?", "What it can read and write (permissions, tools), which secrets it can reach, whether untrusted input (fork PRs, logs) can steer it, how much it costs per run, and who reviews its output before anything merges or deploys."),
            ("Why let the workflow post the agent's result instead of the agent?", "The agent then needs no write access to GitHub at all. Fewer permissions mean less damage from a wrong answer or a prompt injection, and the posting logic stays predictable."),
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


LANG = {".ts": "ts", ".js": "ts", ".mjs": "ts", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".sh": "yaml", "": "ts"}


def snippet(rel, body):
    while body and not body[-1].strip():
        body.pop()
    ind = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    lang = "yaml" if rel.endswith("Dockerfile") else LANG.get(pathlib.Path(rel).suffix, "ts")
    return {"file": rel, "lang": lang, "code": "\n".join(l[ind:] for l in body)}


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
        "id": "intro", "section": LESSONS_SECTION, "title": "Why CI/CD for QEs",
        "summary": "Tests protect nothing until they run on every change. This track teaches what a tester needs from CI/CD with ready-made **GitHub Actions** pipelines: stages, matrix, sharding, flaky tests, quality gates, deploy-then-test, and **agentic CI** with AI agents. Fork the repo, open the Actions tab, and run any lesson with one click.",
        "code": [{"label": "cicd-for-qe-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, snips, extra in ITEMS:
        snippets = [cut(root, f, s, e) for f, s, e in snips]
        files = list(dict.fromkeys([s["file"] for s in snippets] + extra))
        code = [{"label": f.split("/")[-1] if not f.endswith("README.md") else "Lesson notes", "url": BLOB + f} for f in files]
        item = {"id": iid, "section": LESSONS_SECTION, "title": title, "summary": summary, "code": code,
                "video": VIDEOS.get(iid),
                "qa": [dict(x, id=f"{iid}-{i+1}") for i, x in enumerate(qa.get(iid, []))]}
        if snippets:
            item["snippets"] = snippets
        items.append(item)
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
    topic = {"id": "cicd", "title": "CI/CD for QEs",
             "tagline": "What testers need from CI/CD: GitHub Actions pipelines from the first test run to quality gates, deploy-then-test and agentic CI with AI agents.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "cicd.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
