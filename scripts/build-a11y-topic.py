"""Build topics/a11y.json from the accessibility-testing-class repo.

Usage: python3 scripts/build-a11y-topic.py ../accessibility-testing-class/README.md
Re-run after the README or the repo files change. Video links live in topics/videos.json.

The topic has two sections:
  * Lessons 00-18: accessibility testing, from WCAG 2.2 and the keyboard to axe, focus tests,
    screen readers, CI and audits, with the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building your own accessibility test kit. Its text
    lives in BUILD below; its code snippets are cut from the real repo files, so they stay
    in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/accessibility-testing-class"
BLOB = REPO + "/blob/main/"
L = "tests/lessons/"
FW = "framework/"

LESSONS_SECTION = "Accessibility Testing"
BUILD_SECTION = "Build it: your own accessibility test kit"

END_TEST = r"^\}\);"      # the end of a top-level test(...)
END_FN = r"^\}"           # the end of a top-level function


def t(file, name):
    """A whole top-level test from a lesson file."""
    return (L + file, r"^test\(['\"`]" + re.escape(name), END_TEST)


# id, title, summary, lesson file, snippets [(file, start regex, end regex | line count)], extra code links
ITEMS = [
    ("00", "What accessibility is, and why testers own part of it",
     "The quickest accessibility test needs no tool: **unplug the mouse** and try to buy something. In the good shop it works from the product page to \"Order placed\". With one fake button, a keyboard user cannot buy at all.",
     "00-what-is-accessibility.spec.ts", [t("00-what-is-accessibility.spec.ts", "with one fake button")], []),
    ("01", "WCAG 2.2 for testers",
     "The four principles, the levels **A, AA and AAA**, the 55 criteria behind \"WCAG 2.2 AA\", what 2.2 added, and the laws in the EU and the US. Then turn one criterion, accessible sign in, into **three test cases**.",
     "01-wcag-for-testers.spec.ts", [t("01-wcag-for-testers.spec.ts", "axe has rules for fewer than half"), t("01-wcag-for-testers.spec.ts", "2.5.8: buttons")], ["data/wcag22.json"]),
    ("02", "The accessibility tree",
     "The browser builds a second version of every page for assistive technology: **roles, names and states**. A real button and a clickable div look the same on the screen and nothing alike in the tree. `getByRole` searches that same tree.",
     "02-accessibility-tree.spec.ts", [t("02-accessibility-tree.spec.ts", "a clickable div looks the same"), t("02-accessibility-tree.spec.ts", "where a name comes from")], []),
    ("03", "ARIA without the traps",
     "ARIA changes what the tree says, not what the page does. Three traps: a wrong **aria-label** that replaces the visible text, a **role** without behaviour, and **aria-hidden** on something you can focus. First rule: use HTML if it does the job.",
     "03-aria-without-traps.spec.ts", [t("03-aria-without-traps.spec.ts", "trap 1"), t("03-aria-without-traps.spec.ts", "trap 2")], []),
    ("04", "Keyboard testing",
     "Four questions with the mouse put away: can I **reach** it, **see** where I am, **use** it, and **get out** again? Skip links, focus outlines, a cart that never lets you go, and focus hidden behind a sticky header.",
     "04-keyboard-testing.spec.ts", [t("04-keyboard-testing.spec.ts", "stuck: the cart")], [FW + "keyboard.ts"]),
    ("05", "Screen reader testing",
     "**NVDA** on Windows, **VoiceOver** on Mac and iPhone, TalkBack on Android. How people really move: by heading and landmark, not from top to bottom. Hear the good product page and the broken one side by side.",
     "05-screen-reader-testing.spec.ts", [t("05-screen-reader-testing.spec.ts", "the same page with ten barriers")], [FW + "screen-reader.ts"]),
    ("06", "Colour, zoom and motion",
     "**Contrast** is a number: 4.5 to 1 for normal text. A sale price must not be shown by colour alone. At **400% zoom** nothing may stick out to the side, text must survive more spacing, and \"reduce motion\" must really stop the motion.",
     "06-colour-zoom-motion.spec.ts", [t("06-colour-zoom-motion.spec.ts", "at 400% zoom"), (FW + "display.ts", r"^export function contrast", END_FN)], []),
    ("07", "Forms, errors and login",
     "Send the form empty. Do you learn **what** went wrong, **where**, and how to fix it? A good error summary next to one that fails in silence, plus placeholders used as labels, asking twice, and sign in without a memory test.",
     "07-forms-errors-login.spec.ts", [t("07-forms-errors-login.spec.ts", "an empty checkout"), t("07-forms-errors-login.spec.ts", "the silent version")], []),
    ("08", "Content and media",
     "Five \"Read more\" links, a file name as alt text, a heading that jumps from h1 to h4, a table without headers, a quote in another language and a video without **captions**. Small scripts find the suspicious ones, you judge them.",
     "08-content-and-media.spec.ts", [t("08-content-and-media.spec.ts", "five \"Read more\" links"), (FW + "checks.ts", r"^export async function headingProblems", END_FN)], []),
    ("09", "Your first axe scan",
     "Add **axe-core** to a Playwright test and scan a page with ten planted barriers. It finds five. It says nothing about the button you cannot reach with a keyboard, so you add a small check for that.",
     "09-first-axe-scan.spec.ts", [t("09-first-axe-scan.spec.ts", "axe finds five"), t("09-first-axe-scan.spec.ts", "the keyboard check catches")], []),
    ("10", "Scans that scale",
     "One **fixture**, a list of pages, and the states people really see. The page passes, but the **open cart** fails. \"Needs review\" is not a pass, and old problems go on a **known issues** list with a ticket and an end date.",
     "10-scans-that-scale.spec.ts", [t("10-scans-that-scale.spec.ts", "the page passes, but the open cart fails"), (FW + "a11y.ts", r"^export function onlyNew", END_FN)], ["data/known-issues.json"]),
    ("11", "Keyboard and focus tests",
     "The keyboard walk as code: the **Tab order** written down, focus **visible at every stop**, and focus that goes into a dialog, stays there and **comes back**. One check catches three kinds of broken cart.",
     "11-keyboard-and-focus-tests.spec.ts", [t("11-keyboard-and-focus-tests.spec.ts", "focus goes into the cart"), (FW + "keyboard.ts", r"^export async function tabOrder", END_FN)], []),
    ("12", "Names, roles and ARIA snapshots",
     "`toHaveRole` and `toHaveAccessibleName` for one element, **`toMatchAriaSnapshot`** for a whole part of the page. A redesign turns product names into plain text: it looks the same, axe stays green, and the snapshot fails.",
     "12-names-roles-aria-snapshots.spec.ts", [(L + "12-names-roles-aria-snapshots.spec.ts", r"^const CARD", r"^`;"), t("12-names-roles-aria-snapshots.spec.ts", "a redesign drops the heading")], []),
    ("13", "Dialogs, menus, tabs and live updates",
     "Every widget has its **keys and states**: arrows in a menu, `selected` on a tab. And every change without a page load must be **announced**: suggestions, \"Added to cart\", and a new screen in a single page app.",
     "13-dialogs-menus-live-updates.spec.ts", [t("13-dialogs-menus-live-updates.spec.ts", "\"Added to cart\" that nobody hears"), t("13-dialogs-menus-live-updates.spec.ts", "a new screen without a page load")], []),
    ("14", "Display settings in code",
     "Playwright can switch on what users switch on: a **320 px** screen (400% zoom), **reduced motion**, **forced colours** and more text spacing. One loop runs the same checks on every page, plus the 24 px target size.",
     "14-display-settings.spec.ts", [(L + "14-display-settings.spec.ts", r"^for \(const path of PAGES\)", r"^\}"), t("14-display-settings.spec.ts", "forced colours")], []),
    ("15", "Automating a screen reader",
     "A **virtual screen reader** runs inside the page on any machine, so you can check the exact words of the checkout form. For a few key journeys, **Guidepup** drives the real NVDA and VoiceOver.",
     "15-automating-a-screen-reader.spec.ts", [t("15-automating-a-screen-reader.spec.ts", "after a mistake"), ("examples/real-screen-reader/checkout.spec.ts", r"^test\(", END_TEST)], [FW + "screen-reader.ts"]),
    ("16", "Accessibility in CI",
     "Three nets: **lint rules** in the editor, **axe on every pull request** that blocks only new problems, and a known issues list that may only get shorter. Then axe, Lighthouse and Pa11y on the same page, and a Lighthouse score of **100 with five barriers left**.",
     "16-accessibility-in-ci.spec.ts", [t("16-accessibility-in-ci.spec.ts", "net 2"), t("16-accessibility-in-ci.spec.ts", "axe, Lighthouse and Pa11y")], ["eslint.config.mjs", "examples/react/ProductCard.jsx", "data/tool-comparison.json"]),
    ("17", "Bug reports and audits",
     "\"button-name, serious\" gets ignored. \"A customer cannot add a plant to the cart\" gets fixed. **Severity** from what the user cannot do, a bug template, choosing pages for an audit, and a **VPAT / ACR** that never says \"Supports\" for something nobody tested.",
     "17-bug-reports-and-audits.spec.ts", [(FW + "report.ts", r"^export function severity", END_FN), t("17-bug-reports-and-audits.spec.ts", "a conformance report never says")], [FW + "report.ts"]),
    ("18", "Capstone: audit Grow Shop",
     "Everything together: one **audit** with every check from the course, on every page. It catches **32 of 37** planted barriers, an axe scan alone catches 7. The report lists what it found, and what is still for a person.",
     "18-capstone-audit.spec.ts", [t("18-capstone-audit.spec.ts", "for comparison"), (FW + "audit.ts", r"^export async function audit", END_FN)], [FW + "audit.ts"]),
]

VIDEOS = {}  # links live in topics/videos.json

BUILD = [
    {
        "id": "b1", "title": "Set up the project and open the shop",
        "summary": "**Playwright Test**, TypeScript and one extra package: `@axe-core/playwright`. The config starts the shop for you, so `npx playwright test` is the only command you need.",
        "steps": [
            "`npm init -y`, then `npm i -D @playwright/test @axe-core/playwright axe-core typescript @types/node`.",
            "Run `npx playwright install chromium`.",
            "Copy the `app/` folder from the repo and start it: `node app/server.mjs`.",
            "Write `playwright.config.ts` with `baseURL` and a `webServer` that starts the app.",
            "Before any code: open `/products/1?bug=div-button` and try to buy the plant with the keyboard.",
        ],
        "snippets": [("playwright.config.ts", r"^  webServer:", 1)],
        "qa": [
            ("Why start with the keyboard and not with a tool?", "It shows what the problem means for a person. After that, a rule name in a scan result makes sense."),
            ("Why test against an app with planted barriers?", "You know what is wrong, so you can see which check finds it. A check you have never seen fail is not proven."),
        ],
    },
    {
        "id": "b2", "title": "Your first axe scan",
        "summary": "Scan one page for **WCAG 2.2 AA** and turn the result into short findings: rule, impact, criterion and the elements.",
        "steps": [
            "List the tags: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`.",
            "Write `scan(page, part?)`: build, set the tags, include one part of the page if asked, analyze.",
            "Map each violation to a `Finding`, and turn the tag `wcag143` into `1.4.3`.",
            "Test it on `/products/1` (no findings) and with `?bug=all` (five findings).",
        ],
        "snippets": [(FW + "a11y.ts", r"^export async function scan", END_FN)],
        "qa": [
            ("Why set the WCAG tags yourself?", "Then the scan matches the standard you promised. Without tags you also get best-practice rules, and the WCAG 2.2 target size rule stays off."),
            ("Why turn the raw result into your own type?", "The raw result is large. Your tests, known issues and reports only need the rule, the criterion and the elements."),
        ],
    },
    {
        "id": "b3", "title": "One shared fixture",
        "summary": "A `shop` fixture with two methods: `open(path, bug?)` and `expectAccessible()`. Every test gets the scan in one line, and the failure message says **what is wrong and where** in plain words.",
        "steps": [
            "Extend `test` with a `shop` fixture that remembers the current path.",
            "`open()` adds `?bug=` when you name a barrier.",
            "`expectAccessible()` scans, removes known issues, and attaches the findings to the report.",
            "Write `explain()` so the message shows impact, criterion and element.",
        ],
        "snippets": [(FW + "a11y.ts", r"^export const test = base", END_TEST)],
        "qa": [
            ("Why put the scan in a fixture?", "One place for tags, known issues and messages. If the standard changes, you change one line and not a hundred tests."),
            ("What makes a good failure message for accessibility?", "The page, the element, the criterion and what to do. A developer should be able to fix it without opening the report."),
        ],
    },
    {
        "id": "b4", "title": "Scan every page from a list",
        "summary": "One array of paths, one loop, **one test per page**. A new page needs one new line.",
        "steps": [
            "Export `PAGES` from the framework.",
            "Loop over it and create a test per page, so one failure does not hide the others.",
            "For a big site, read the paths from the sitemap and pick one page per template.",
        ],
        "snippets": [(L + "10-scans-that-scale.spec.ts", r"^for \(const path of PAGES\)", r"^\}")],
        "qa": [
            ("Why one test per page and not one test for all?", "You see every failing page in one run, they run in parallel, and you can re-run a single page."),
            ("Do you need to scan every page of a large site?", "No. One page per template finds most problems, because pages share components. Add the key journeys."),
        ],
    },
    {
        "id": "b5", "title": "Scan dialogs, menus and error states",
        "summary": "axe only checks **what is on the screen now**. Open the cart, the sort menu and the suggestions, send an empty form, and scan again after each step.",
        "steps": [
            "Open one state, wait for it with a web-first assertion, then call `expectAccessible()`.",
            "Do the same for menu, suggestions, cart and form errors.",
            "Switch on `cart-no-name` and see the page pass and the open cart fail.",
        ],
        "snippets": [t("10-scans-that-scale.spec.ts", "scan the open states")],
        "qa": [
            ("Which states do teams forget to scan?", "Error messages, open menus and dialogs, empty states, loading states, and pages after sign in."),
            ("Why wait for the state before you scan?", "Otherwise you scan the page before the dialog is there, and the test passes for the wrong reason."),
        ],
    },
    {
        "id": "b6", "title": "Keyboard and focus tests",
        "summary": "Three helpers cover most of it: **`tabOrder()`**, **`focusIsVisible()`** and **`focusIsHidden()`**. Then one check for dialogs: focus goes in, Escape closes, focus comes back.",
        "steps": [
            "`focused()` returns the role and name of the element with focus.",
            "`tabOrder()` presses Tab in a loop and writes down every stop.",
            "`focusIsVisible()` compares the style with and without focus.",
            "`cartProblems()` opens the cart with Enter and returns a list of what went wrong.",
        ],
        "snippets": [(FW + "keyboard.ts", r"^export async function focusIsVisible", END_FN), (FW + "checks.ts", r"^export async function cartProblems", END_FN)],
        "qa": [
            ("Why should a check return a list of problems and not true or false?", "The test can show what is wrong, the audit can put it in a report, and you can expect an exact problem when a barrier is on."),
            ("Why press real keys instead of calling focus()?", "Tab follows the real order and skips what cannot be reached. Calling focus() can hide the very problem you are looking for."),
        ],
    },
    {
        "id": "b7", "title": "ARIA snapshots for the key pages",
        "summary": "Save the structure of a product card and the cart as a **snapshot of the accessibility tree**. New colours do not break it. A lost heading or a changed name does.",
        "steps": [
            "Print `ariaSnapshot()` of the part you care about and copy it into the test.",
            "Remove lines that do not matter, and use patterns such as `/\\$\\d+/` for prices.",
            "Switch on `dropped-heading` and make sure the snapshot fails.",
        ],
        "snippets": [t("12-names-roles-aria-snapshots.spec.ts", "names can be patterns")],
        "qa": [
            ("How big should an ARIA snapshot be?", "One component or one part of the page. A snapshot of a whole page fails for every small change, and people stop reading it."),
            ("Can snapshots replace axe?", "No. A snapshot keeps the structure as it was, even if it was wrong. axe tells you about rules. Use both."),
        ],
    },
    {
        "id": "b8", "title": "Zoom, motion and target size",
        "summary": "Each user setting becomes a small function: **`sidewaysScroll()`** at 320 px, **`motionLeft()`** with reduced motion, **`clippedText()`** with more spacing, **`smallTargets()`** under 24 px.",
        "steps": [
            "Set the viewport to 320 px and compare `scrollWidth` with `clientWidth`.",
            "`emulateMedia({ reducedMotion: 'reduce' })`, then count the running animations.",
            "Add the spacing styles of WCAG 1.4.12 and look for text that is cut off.",
            "Use `expect.soft()`, so one page shows all its problems in one run.",
        ],
        "snippets": [(FW + "display.ts", r"^export async function sidewaysScroll", END_FN), (FW + "display.ts", r"^export async function clippedText", END_FN)],
        "qa": [
            ("Why use soft assertions here?", "The checks do not depend on each other. With expect.soft you see every problem of the page at once."),
            ("Can a machine decide every small target?", "No. The rule has exceptions, such as links inside a sentence or enough space around the target. Treat the list as things to look at."),
        ],
    },
    {
        "id": "b9", "title": "Known issues, so only new ones fail",
        "summary": "A real site starts with a long list. Write today's problems into `known-issues.json` with a **ticket** and an **end date**, and fail only on what is new.",
        "steps": [
            "One entry: page, rule, element, ticket, until.",
            "`onlyNew()` removes entries that match and are still in date.",
            "Write a test for the list itself: every entry has a ticket and is not out of date.",
            "Set a maximum length, and lower it each time you fix one.",
        ],
        "snippets": [(FW + "a11y.ts", r"^export function onlyNew", END_FN), t("10-scans-that-scale.spec.ts", "a known issue is hidden")],
        "qa": [
            ("What is the risk of a known issues list?", "It becomes a place to hide things. End dates, tickets and a maximum length keep it honest."),
            ("Why match the element and not only the rule?", "If you match only the rule, a new problem of the same kind on that page goes through unseen."),
        ],
    },
    {
        "id": "b10", "title": "GitHub Actions, with a report people can read",
        "summary": "Run everything on **each pull request**, and keep the HTML report with the findings attached. Then add your audit as the last test, with the list of what a person still has to check.",
        "steps": [
            "Install, type check, run the tests, and upload `playwright-report/` even when tests fail.",
            "Make the job a required check in the branch rules.",
            "Attach `audit-report.md` to the report with `testInfo.attach()`.",
            "Start the real screen reader job by hand or on a schedule. It is slow.",
        ],
        "snippets": [(".github/workflows/tests.yml", r"^    steps:", r"^          retention-days")],
        "qa": [
            ("Which accessibility checks should block a pull request?", "Fast and reliable ones: lint, axe on changed pages, keyboard tests on key journeys. Slow or uncertain checks run on a schedule and create tickets."),
            ("What must a report say besides the findings?", "What was tested, with which tools, and what still needs a person. Otherwise an empty report looks like a clean product."),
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


LANG = {".ts": "ts", ".jsx": "ts", ".js": "ts", ".mjs": "ts", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".md": "yaml"}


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
        "id": "intro", "section": LESSONS_SECTION, "title": "Why accessibility testing",
        "summary": "Test whether people with disabilities can use your product: with a **keyboard**, a **screen reader**, zoom and automated scans. Every lesson is a **Playwright + TypeScript** test against a small plant shop with 37 planted barriers. An axe scan alone catches 7 of them, the audit you build catches 32, and you learn to find the other five yourself.",
        "code": [{"label": "accessibility-testing-class repo", "url": REPO}],
        "video": VIDEOS.get("intro"),
        "qa": [dict(x, id=f"g-{i+1}") for i, x in enumerate(qa.get("general", []))],
    }]
    for iid, title, summary, test_file, snips, extra in ITEMS:
        snippets = [cut(root, f, s, e) for f, s, e in snips]
        files = list(dict.fromkeys([L + test_file] + [s["file"] for s in snippets] + extra))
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
    topic = {"id": "a11y", "title": "Accessibility Testing",
             "tagline": "Accessibility testing for QEs: WCAG 2.2, keyboard and screen reader testing by hand, then axe, focus tests, ARIA snapshots and CI with Playwright.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "a11y.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
