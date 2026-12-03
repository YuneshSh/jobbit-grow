"""Builds topics/playwright.json from the playwright-class README Q&A.
Usage: python3 scripts/build-playwright-topic.py path/to/playwright-class/README.md
Re-run after the README changes. Video links live in VIDEOS below."""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/playwright-class"
BLOB = REPO + "/blob/main/"
TREE = REPO + "/tree/main/"

# id, title, summary, code links
ITEMS = [
 ("00", "Config, projects & webServer", "How playwright.config.ts controls browsers, projects, timeouts, reporters and starting the app before tests.", [("playwright.config.ts", BLOB+"playwright.config.ts")]),
 ("01", "Locators & auto-waiting", "Find elements the way a user does (getByRole, getByLabel...) and let Playwright wait for them automatically.", [("01-locators-autowait.spec.ts", BLOB+"tests/01-locators-autowait.spec.ts")]),
 ("02", "Assertions", "Web-first assertions that retry, soft assertions, expect.poll, toPass and custom matchers.", [("02-assertions.spec.ts", BLOB+"tests/02-assertions.spec.ts")]),
 ("03", "Hooks, describe & test.step", "Group tests, run setup and cleanup with hooks, and make reports readable with steps.", [("03-hooks-and-grouping.spec.ts", BLOB+"tests/03-hooks-and-grouping.spec.ts")]),
 ("04", "Fixtures", "Reusable setup and teardown that tests ask for by name: built-in, custom, worker, auto and option fixtures.", [("04-fixtures.spec.ts", BLOB+"tests/04-fixtures.spec.ts"), ("fixtures/index.ts", BLOB+"fixtures/index.ts")]),
 ("05", "Page Object Model", "Keep locators and page actions in classes so tests read like user intent.", [("05-page-object-model.spec.ts", BLOB+"tests/05-page-object-model.spec.ts"), ("pages/", TREE+"pages")]),
 ("06", "API testing", "Call REST APIs with APIRequestContext, check status and JSON, and mix API setup with UI tests.", [("06-api-testing.api.spec.ts", BLOB+"tests/06-api-testing.api.spec.ts")]),
 ("07", "Network mocking", "Intercept requests with page.route to fake, change, block or wait for network traffic.", [("07-network-mocking.spec.ts", BLOB+"tests/07-network-mocking.spec.ts")]),
 ("08", "Authentication & storageState", "Log in once, save the session, and reuse it across tests and users.", [("08-authentication.spec.ts", BLOB+"tests/08-authentication.spec.ts"), ("auth.setup.ts", BLOB+"tests/auth.setup.ts")]),
 ("09", "Parallelism, sharding & retries", "Run tests fast with workers and shards, and handle flaky tests with retries.", [("09-parallelism-retries.spec.ts", BLOB+"tests/09-parallelism-retries.spec.ts")]),
 ("10", "Tags & annotations", "Tag tests like @smoke, and use skip, fixme and fail to control what runs.", [("10-tags-annotations.spec.ts", BLOB+"tests/10-tags-annotations.spec.ts")]),
 ("11", "Data-driven tests", "Run the same test over many inputs from arrays, JSON or CSV.", [("11-data-driven.spec.ts", BLOB+"tests/11-data-driven.spec.ts")]),
 ("12", "Debugging & reporting", "Trace Viewer, UI mode, screenshots, videos, reporters and attachments.", [("12-debugging-artifacts.spec.ts", BLOB+"tests/12-debugging-artifacts.spec.ts")]),
 ("13", "Visual & ARIA snapshots", "Catch visual changes with screenshot comparison and structure changes with ARIA snapshots.", [("13-visual-comparison.visual.spec.ts", BLOB+"tests/13-visual-comparison.visual.spec.ts")]),
 ("14", "Tabs, frames, dialogs & files", "Handle new tabs, iframes, alerts, downloads and uploads.", [("14-tabs-frames-dialogs-files.spec.ts", BLOB+"tests/14-tabs-frames-dialogs-files.spec.ts")]),
 ("15", "Emulation & clock", "Emulate phones, location, locale and time zone, and control time with page.clock.", [("15-emulation-clock.spec.ts", BLOB+"tests/15-emulation-clock.spec.ts")]),
 ("16", "CI with GitHub Actions", "Run the suite on every push with sharding, reports and artifacts.", [("playwright.yml", BLOB+".github/workflows/playwright.yml")]),
]
VIDEOS = {}  # e.g. "01": "https://www.youtube.com/watch?v=..."

def bullets(text):
    """Model answers are shown as bullet points: one sentence per bullet."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`(*])", " ".join(text.split()))
    return [p.strip() for p in parts if p.strip()]

def section_id(heading):
    m = re.search(r"\((\d\d)\)", heading)
    if m: return m.group(1)
    if heading.startswith("Config"): return "00"
    if heading.startswith("General"): return "general"
    return None

def parse(readme):
    text = readme.split("## Interview questions & answers", 1)[1].split("\n---", 1)[0]
    qa, cur = {}, None
    for block in re.split(r"\n(?=### )", text):
        lines = block.strip().splitlines()
        if not lines or not lines[0].startswith("### "): continue
        sid = section_id(lines[0][4:])
        body = "\n".join(lines[1:]).strip()
        for para in re.split(r"\n\s*\n", body):
            m = re.match(r"\*\*(.+?)\*\*\s*(.*)", para.strip(), re.S)
            if not m: continue
            qa.setdefault(sid, []).append({"q": m.group(1).strip(), "a": bullets(m.group(2))})
    return qa

def main():
    qa = parse(pathlib.Path(sys.argv[1]).read_text())
    items = []
    general = [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))]
    items.append({"id": "intro", "title": "Playwright basics", "summary": "What Playwright is, how it compares with Selenium and Cypress, and its core building blocks.",
                  "code": [("playwright-class repo", REPO)], "video": VIDEOS.get("intro"), "qa": general})
    for iid, title, summary, code in ITEMS:
        items.append({"id": iid, "title": title, "summary": summary, "code": code, "video": VIDEOS.get(iid),
                      "qa": [dict(x, id=f"{iid}-{i+1}") for i, x in enumerate(qa.get(iid, []))]})
    for it in items:
        it["code"] = [{"label": l, "url": u} for l, u in it["code"]]
    topic = {"id": "playwright", "title": "Playwright", "tagline": "End-to-end test automation with Playwright Test and TypeScript.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "playwright.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")

main()
