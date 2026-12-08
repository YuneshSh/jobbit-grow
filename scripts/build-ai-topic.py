"""Build topics/ai.json from the ai-in-testing-class repo.

Usage: python3 scripts/build-ai-topic.py ../ai-in-testing-class/README.md
Re-run after the README or the repo files change. Video links live in VIDEOS below.

The topic has two sections:
  * Lessons 00-19: AI in Testing, from how AI changed testing to AI checkpoints, guardrails,
    testing agents and an eval harness, with the interview Q&A from the README.
  * "Build it": a step-by-step walkthrough of building your own AI testing toolkit. Its text
    lives in BUILD below; its code snippets are cut from the real repo files, so they stay
    in sync when you re-run this.
"""
import json, re, sys, pathlib

REPO = "https://github.com/YuneshSh/ai-in-testing-class"
BLOB = REPO + "/blob/main/"
L = "tests/lessons/"
FW = "framework/"

LESSONS_SECTION = "AI in Testing"
BUILD_SECTION = "Build it: your own AI testing toolkit"

END_TEST = r"^\}\);"      # the end of a top-level test(...)
END_FN = r"^\}"           # the end of a top-level function


def t(file, name):
    """A whole top-level test from a lesson file."""
    return (L + file, r"^test\(['\"`]" + re.escape(name), END_TEST)


# id, title, summary, lesson file, snippets [(file, start regex, end regex | line count)], extra code links
ITEMS = [
    ("00", "What AI changed in software testing",
     "The same feature, product search, tested three ways: a **manual checklist** (2015), a **scripted test** (2022), and **AI drafts the cases, a person approves, code runs them** (2026). What got faster, and what did not change: someone still decides what correct means.",
     "00-what-ai-changed.spec.ts", [t("00-what-ai-changed.spec.ts", "2026: AI drafts the cases")], []),
    ("01", "How LLMs work, for testers",
     "Five facts that change how you test anything built on an LLM: answers vary (**temperature**), you pay per **token**, the **context window** is finite, models can **hallucinate**, and they are slow. Each one shown with a test.",
     "01-how-llms-work.spec.ts", [t("01-how-llms-work.spec.ts", "same prompt 20 times"), t("01-how-llms-work.spec.ts", "tokens and cost")], []),
    ("02", "Where AI fits in testing",
     "A one-page map of the testing lifecycle: where AI helps, which lesson covers it, and **how you verify its work**. The rule of the whole track: use AI only where you can check it. Plus where not to use it.",
     "02-where-ai-fits.spec.ts", [("data/ai-testing-map.json", r'"stage": "Requirements"', 1), t("02-where-ai-fits.spec.ts", "high-risk uses")], ["data/ai-testing-map.json"]),
    ("03", "Prompting for testers",
     "Prompt templates kept in the repo like code: a **role**, the **context**, **rules** and a required **output shape**. The answer is JSON checked by a **zod schema**, with retries when it breaks and few-shot examples when the format keeps going wrong.",
     "03-prompting-for-testers.spec.ts", [("prompts/story-to-cases.md", r"^You are", r"^- Give each case"), (FW + "test-design.ts", r"^export const TestCase =", r"^\}\);"), t("03-prompting-for-testers.spec.ts", "the schema rejects an answer")], [FW + "ai.ts"]),
    ("04", "AI for requirements and test design",
     "Before code exists, AI reviews the refund story: **ambiguities** to ask about, **boundary values** (29, 30, 31 days), **risks** ranked by impact and likelihood, and a **traceability** check. A person approves, then the boundary cases run against the real API.",
     "04-requirements-and-test-design.spec.ts", [(FW + "test-design.ts", r"^export function boundariesFrom", END_FN), (L + "04-requirements-and-test-design.spec.ts", r"^for \(const \[age, allowed\]", r"^\}")], []),
    ("05", "AI-generated test data",
     "200 tricky customers from a model: accents, scripts, locales, plus-addressing. Every record is **validated** by a schema (a few are broken), the **seed** makes it repeatable, and **personal data is masked** before it reaches a log or a prompt.",
     "05-ai-test-data.spec.ts", [(FW + "test-data.ts", r"^export const Customer =", r"^\}\);"), t("05-ai-test-data.spec.ts", "broken records are caught")], []),
    ("06", "AI coding assistants for test automation",
     "Claude Code, OpenAI Codex, GitHub Copilot and Cursor make the same mistakes in test code: **made-up locators**, hard waits, tests with no assertion. Put your rules in **CLAUDE.md / AGENTS.md** and review every draft, with automatic checks first.",
     "06-ai-coding-assistants.spec.ts", [("examples/ai-drafts/cart-draft.spec.ts", r"^test\('apply a coupon'", r"^\}\);"), t("06-ai-coding-assistants.spec.ts", "automatic review finds")], ["CLAUDE.md", "AGENTS.md", FW + "test-review.ts"]),
    ("07", "Playwright MCP and Playwright test agents",
     "**MCP** gives an AI a real browser. `npx playwright init-agents` adds a **planner**, **generator** and **healer** for Claude Code or Codex. The healer is powerful and risky: a guard auto-accepts locator fixes and sends changed assertions to a person.",
     "07-playwright-mcp-and-agents.spec.ts", [("specs/checkout.plan.md", r"^#### 1\.1", r"^- The total changes"), (FW + "heal-guard.ts", r"^export function classifyHeal", END_FN)], [".mcp.json", ".claude/agents/playwright-test-healer.md"]),
    ("08", "Visual, accessibility and exploratory testing with AI",
     "Deterministic tools decide, AI explains: a **bounding-box check** finds overlapping text, a **vision model** reviews the screenshot, **axe-core** finds the unlabeled button and AI explains the fix in plain words. Plus exploratory charters.",
     "08-visual-a11y-exploratory.spec.ts", [t("08-visual-a11y-exploratory.spec.ts", "axe finds the unlabeled button"), (FW + "visual.ts", r"^export async function visualReview", END_FN)], []),
    ("09", "AI failure triage and root cause clustering",
     "A red run with 27 failures is really 5 groups. **Normalise** the errors, **cluster** them by similarity, **label** each group (product bug, test bug, flaky, environment) with a confidence, and send low-confidence groups to a person.",
     "09-failure-triage.spec.ts", [(FW + "triage.ts", r"^export function normalise", END_FN), t("09-failure-triage.spec.ts", "each group gets a label")], ["data/failures/run-4821.json"]),
    ("10", "AI-guided fuzzing and hostile inputs",
     "**Property-based testing** with fast-check finds a crash hand-written tests missed, a model suggests **hostile inputs** for the domain, and **mutation testing** shows the weak suite lets three planted bugs survive.",
     "10-fuzzing-and-hostile-inputs.spec.ts", [t("10-fuzzing-and-hostile-inputs.spec.ts", "fuzzing the customers API"), t("10-fuzzing-and-hostile-inputs.spec.ts", "mutation testing: the weak suite")], [FW + "mutate.ts"]),
    ("11", "Autonomous exploration agents",
     "An agent wanders the shop on its own, risky pages first, and finds a crashing page, a dead link and a JavaScript error. **Guardrails**: it stays on the site and stops at its budget. Every finding is confirmed by a scripted test.",
     "11-exploration-agent.spec.ts", [t("11-exploration-agent.spec.ts", "the agent explores the shop"), (FW + "explorer.ts", r"if \(u\.origin !== base\.origin\)", 4)], [FW + "explorer.ts"]),
    ("12", "Red-teaming and testing RAG features",
     "Attack the support bot: **prompt injection**, jailbreaks, off-topic and data leaks, with a **canary token** that shows a leaked prompt. Then check **groundedness** (every claim is in the retrieved articles) and **recall@k**. Builds on Python for QEs lesson 18.",
     "12-red-teaming-and-rag.spec.ts", [t("12-red-teaming-and-rag.spec.ts", "with the prompt-injection bug"), (FW + "redteam.ts", r"^export function unsupportedClaims", END_FN)], ["data/attacks.json"]),
    ("13", "Designing AI checkpoints",
     "A quality gate with AI inside: **rules first** (cheap, exact), **AI second**, block only above a **confidence threshold**, ask a person below it, and decide **fail-open or fail-closed** before the AI has an outage.",
     "13-ai-checkpoints.spec.ts", [(FW + "checkpoint.ts", r"^export async function runCheckpoint", END_FN), t("13-ai-checkpoints.spec.ts", "AI outage")], []),
    ("14", "Runtime guardrails for AI features",
     "Guards on every answer in production: **block** secrets and false promises, **redact** personal data, **allow** the rest, with a safe fallback. Each guard is tested to fire, and not to fire on normal answers. Plus monitoring.",
     "14-runtime-guardrails.spec.ts", [(FW + "guardrails.ts", r"^export const GUARDS", r"^\};"), t("14-runtime-guardrails.spec.ts", "end to end: the assistant leaks an email")], []),
    ("15", "Testing the tester: trusting an AI judge",
     "Calibrate an LLM judge on 40 human-labelled examples: a vague prompt agrees too rarely and loves long answers, a **specific rubric** agrees 90%+. **Cohen's kappa**, **position bias** and majority voting.",
     "15-trusting-an-ai-judge.spec.ts", [(FW + "judge.ts", r"^export function cohenKappa", END_FN), t("15-trusting-an-ai-judge.spec.ts", "judge v2")], ["data/judge-set.json"]),
    ("16", "Build an AI test harness",
     "Is the shorter prompt as good? A small **eval harness**: 12 cases x 10 runs per version, scored by rules and a judge, compared with the **baseline**, and a **gate** that blocks the release. The report says which cases got worse and why.",
     "16-ai-test-harness.spec.ts", [(FW + "harness.ts", r"^export function gate", END_FN), t("16-ai-test-harness.spec.ts", "the shorter prompt (v2) is worse")], [FW + "harness.ts"]),
    ("17", "Build a testing agent with tools",
     "An agent is a loop: think, call a **tool**, look at the result. Ours reproduces a bug report: it sends the request, sees the 500, **writes a failing test** and runs it. Test it by its **trajectory**. Also shown with the Claude Agent SDK and OpenAI Codex.",
     "17-build-a-testing-agent.spec.ts", [t("17-build-a-testing-agent.spec.ts", "the agent reproduces the bug"), (FW + "agent.ts", r"^export async function runAgent", r"^    const verdict = checkGuards")], ["examples/agent-sdk/reproduce-bug.ts", "examples/codex/README.md"]),
    ("18", "Guardrails for agents, and testing agents",
     "A reckless agent tries to delete data, call production and run a shell: **every step is blocked**. Refunds need a **person**, **budgets** stop loops, and an **audit log** records everything. Then test the shop's own agent by its tool calls.",
     "18-guardrails-for-agents.spec.ts", [t("18-guardrails-for-agents.spec.ts", "a reckless agent"), (FW + "agent-guards.ts", r"^export const moneyNeedsApproval", 2)], [FW + "agent-guards.ts"]),
    ("19", "Capstone: an AI-assisted QA pipeline",
     "Everything together: **plan** from the story, **write** checks, **gate** them, a person **approves** the uncertain ones, **run** them with guards, **triage** failures and **report**, on every pull request. Green on a healthy app, red with a product bug when the coupon breaks.",
     "19-capstone-qa-pipeline.spec.ts", [t("19-capstone-qa-pipeline.spec.ts", "a pull request with a bug"), (".github/workflows/ai-qa-pipeline.yml", r"- name: Run the pipeline", 2)], [FW + "pipeline.ts"]),
]

VIDEOS = {}  # e.g. "01": "https://youtu.be/...", "b1": "https://youtu.be/..."

BUILD = [
    {
        "id": "b1", "title": "Set up the project: Playwright Test for everything",
        "summary": "One runner for UI tests, API tests and AI checks: **Playwright Test** with TypeScript. The config starts the app under test, and a `PW_CHROMIUM_PATH` hook lets it run in unusual sandboxes.",
        "steps": [
            "`npm init -y`, then `npm i -D @playwright/test typescript @types/node` and `npm i @anthropic-ai/sdk zod`.",
            "Run `npx playwright install chromium`.",
            "Write `playwright.config.ts`: `baseURL`, a `lessons` project and a `webServer` that starts the app.",
            "Add `tsconfig.json` with `allowImportingTsExtensions`, so tests can import `../../framework/ai.ts` directly.",
        ],
        "snippets": [("playwright.config.ts", r"^  webServer:", r"^  \},")],
        "qa": [
            ("Why use Playwright Test for API and AI checks, not only UI?", "One runner means one report, one CI job, one set of fixtures, retries and parallel workers. The request fixture covers APIs, and AI checks are just async code with expect()."),
            ("Why let the test runner start the app?", "Every run starts from the same state, CI needs no extra step, and reuseExistingServer lets you keep your own server running while you work."),
        ],
    },
    {
        "id": "b2", "title": "A demo app with a fake model",
        "summary": "AI features are slow, cost money and change every run. A **fake model** behaves like a real one where it matters for testing: wording varies, it makes mistakes about 5% of the time, and a **seed** makes any answer repeatable.",
        "steps": [
            "Write a tiny seeded random generator, so the fake can be random and repeatable.",
            "`fakeDescribe()` builds text from templates and sometimes adds a mistake: rambling, a price, a banned claim.",
            "Temperature 0 always picks the first template; a `promptVersion` changes the error rate.",
            "Planted bugs switch on per request with an `x-bug` header, so tests never restart the app.",
        ],
        "snippets": [("app/ai.mjs", r"^export function fakeDescribe", END_FN)],
        "qa": [
            ("Why build a fake model instead of always calling the real one?", "Tests run free, offline, fast and repeatably, and you can make the fake fail in exactly the ways you need to test. Run the real model on demand, not on every push."),
            ("What must a good fake model imitate?", "The things your tests depend on: varying output, occasional mistakes, the same response shape and usage numbers, and realistic failures. Not the intelligence."),
        ],
    },
    {
        "id": "b3", "title": "One door to the model: ask()",
        "summary": "Every AI call goes through `ask()`: a **prompt template**, a **zod schema** the answer must match, and the fake's answer. `GROW_AI=claude` switches to Claude with structured outputs; the tests do not change.",
        "steps": [
            "`renderPrompt()` fills `{{placeholders}}` and throws on a missing one.",
            "The fake's answer is parsed by the same schema, so fake and real follow one contract.",
            "With Claude, `messages.parse()` with `zodOutputFormat(schema)` returns a typed answer.",
            "A `CallLog` records tokens and cost for every call.",
        ],
        "snippets": [(FW + "ai.ts", r"^export async function ask", END_FN)],
        "qa": [
            ("Why route every model call through one function?", "One place for the schema check, logging, cost tracking, retries and switching between fake and real models. Tests stay the same when the model changes."),
            ("What does the schema protect you from?", "Missing fields, wrong types and made-up values in model output. A bad answer fails loudly at the door instead of breaking a test somewhere later."),
        ],
    },
    {
        "id": "b4", "title": "Prompts as files, answers as data",
        "summary": "Prompts live in `prompts/*.md`, reviewed like code. Each task has a schema: here, test cases from a story. Now `storyToCases()` is one line, and the cases are data your tests can use.",
        "steps": [
            "Write `prompts/story-to-cases.md`: role, rules, the `{{story}}` placeholder.",
            "Define `TestCase` with zod: id pattern, allowed types and priorities, at least one step.",
            "Call `ask({ task: 'story-to-cases', vars: { story }, schema: TestCases, fake })`.",
            "Test the schema itself with good and bad examples.",
        ],
        "snippets": [("prompts/story-to-cases.md", r"^You are", r"^- Give each case"), (FW + "test-design.ts", r"^export const TestCase =", r"^\}\);")],
        "qa": [
            ("Why keep prompts in separate files?", "They get reviewed, diffed and versioned like code, non-developers can improve them, and a prompt change can trigger the eval before it ships."),
            ("Why test the schema itself?", "A schema that accepts junk protects nothing. A few good and bad examples prove it rejects what it should."),
        ],
    },
    {
        "id": "b5", "title": "Rule checks and a judge",
        "summary": "Two scorers for AI output: **rules** (free, exact: name present, no price, under 60 words) and an **LLM judge** with a specific rubric for what rules cannot see. Calibrate the judge against human labels before it may block anything.",
        "steps": [
            "`ruleProblems(text, product)` returns a list of problems; empty means pass.",
            "`judge()` sends the rubric, product and text to `ask()` with a `Verdict` schema.",
            "Label 40 examples by hand, run the judge, and measure agreement and Cohen's kappa.",
            "Swap A and B in pairwise comparisons to catch position bias.",
        ],
        "snippets": [(FW + "judge.ts", r"^export function ruleProblems", END_FN)],
        "qa": [
            ("Rules or a judge: which first?", "Rules first. They are free, exact and never flaky. Use a judge only for qualities rules cannot express, and only after calibrating it."),
            ("What agreement do you need before a judge can gate a release?", "Set it per use, often 90% or more with a strong kappa and no false passes on clearly bad examples. Re-check after any change to the judge."),
        ],
    },
    {
        "id": "b6", "title": "An eval harness and a release gate",
        "summary": "`runEval()` runs a dataset through the AI feature many times and scores every answer; `gate()` compares a candidate with the **baseline** and blocks a release that got worse.",
        "steps": [
            "Write `data/eval/describe.json`: normal, edge and adversarial cases.",
            "`runEval(name, cases, target, { runs })` returns the pass rate per case and overall, tokens and p95 latency.",
            "`gate(baseline, candidate)` checks the minimum pass rate, the drop and cases that got worse.",
            "Write the comparison as markdown and attach it to the test report.",
        ],
        "snippets": [(FW + "harness.ts", r"^export function gate", END_FN)],
        "qa": [
            ("Why compare with a baseline instead of a fixed threshold only?", "A fixed threshold tells you whether the result is acceptable; the baseline tells you whether your change made it worse. You want both."),
            ("How many runs per case are enough?", "Enough that one lucky or unlucky answer does not decide the result: 5-10 for everyday checks, more before a release. With a real model, balance it against cost."),
        ],
    },
    {
        "id": "b7", "title": "Runtime guardrails",
        "summary": "A list of small guards that run on every answer: **block** secrets and banned claims, **redact** personal data, **allow** the rest, with a safe fallback. Count what they do in production.",
        "steps": [
            "Each guard is a function: text in, allow / redact / block out.",
            "`guard(text)` runs them in order and stops at the first block.",
            "Write one test per guard that makes it fire, and one set of normal answers that must pass.",
            "`GuardMetrics` counts actions, so a spike in blocks raises an alarm.",
        ],
        "snippets": [(FW + "guardrails.ts", r"^export function guard", END_FN)],
        "qa": [
            ("Why test guardrails separately from the AI feature?", "Guards are ordinary code that can be wrong: too strict blocks good answers, too loose lets harm through. Test both directions."),
            ("Why redact instead of block for personal data?", "The rest of the answer is still useful. Masking the email keeps the user helped and the data safe."),
        ],
    },
    {
        "id": "b8", "title": "An agent loop with tools",
        "summary": "The loop you own: ask the brain for the next step, check it against guards, run the tool, record it, repeat until done or out of budget. Tools are plain functions with a JSON schema.",
        "steps": [
            "Define tools: `http_request`, `read_file`, `write_file`, `run_test`, each with an `input_schema`.",
            "Write `runAgent()`: unknown tools are refused, every step is logged.",
            "Start with a scripted brain to test the loop; then plug in Claude with tool use.",
            "Assert on the trajectory: which tools were called, in which order, with what results.",
        ],
        "snippets": [(FW + "agent.ts", r"^export async function runAgent", r"^    const verdict = checkGuards")],
        "qa": [
            ("Why write your own loop instead of using a framework?", "To see and control the parts that matter for safety: guards, approvals, budgets and the audit log. For a batteries-included agent, the Claude Agent SDK gives you the loop and tools."),
            ("Why test an agent with a scripted brain?", "It makes the loop, tools and guards testable without a model: same steps every run, and you can script bad behaviour on purpose."),
        ],
    },
    {
        "id": "b9", "title": "Guards, approvals and budgets for the agent",
        "summary": "Guards look at each tool call before it runs: an **allowlist**, **same site only**, **no deletes**, writes in one folder, and anything that moves money **asks a person**. Plus step and token budgets and an audit log.",
        "steps": [
            "Write each guard as a function that returns allow, block (with a reason) or ask.",
            "Pass an `approve` callback; with no approver, the answer is no.",
            "Set `maxSteps` and `maxTokens`; test them with a brain that never finishes.",
            "Write every event to `audit.jsonl` and check it in a test.",
        ],
        "snippets": [(FW + "agent-guards.ts", r"^export const sameSiteOnly", r"^export const defaultGuards")],
        "qa": [
            ("Which agent actions should always need a person?", "Anything hard to undo or with real-world effect: moving money, deleting data, touching production, sending messages outside the team, and changing expected test results."),
            ("Why is 'no approver means no' the safe default?", "An unattended run then fails safe: the risky step is skipped and logged, instead of running because nobody was there to stop it."),
        ],
    },
    {
        "id": "b10", "title": "Put it together in CI",
        "summary": "The capstone pipeline runs on every pull request: plan, write checks, gate, approve, run, triage, report. The fake model keeps it free; a label switches on the real model. The report lands in the job summary.",
        "steps": [
            "`tests.yml` runs every lesson on push with the fake model, and type-checks the framework.",
            "`ai-qa-pipeline.yml` runs the lesson 19 pipeline on each pull request.",
            "The `ai-real` label (plus an `ANTHROPIC_API_KEY` secret) switches to Claude.",
            "The markdown report is appended to `$GITHUB_STEP_SUMMARY`.",
        ],
        "snippets": [(".github/workflows/ai-qa-pipeline.yml", r"^jobs:", r"!      - uses: actions/checkout")],
        "qa": [
            ("How do you keep AI steps in CI cheap?", "Fake or small models by default, the real model only on demand, budgets on every agent, and deterministic checks doing most of the work."),
            ("What should an AI step in CI never do on its own?", "Merge, deploy, change expected results or push to protected branches. It proposes; people and required checks decide."),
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
        sid = m.group(1) if m else ("general" if head.startswith(("General", "OpenAI Codex")) else None)
        for para in re.split(r"\n\s*\n", "\n".join(lines[1:]).strip()):
            m = re.match(r"\*\*(.+?)\*\*\s*(.*)", para.strip(), re.S)
            if m:
                qa.setdefault(sid, []).append({"q": m.group(1).strip(), "a": bullets(m.group(2))})
    return qa


LANG = {".ts": "ts", ".js": "ts", ".mjs": "ts", ".yml": "yaml", ".yaml": "yaml", ".json": "json", ".md": "yaml"}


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
        "id": "intro", "section": LESSONS_SECTION, "title": "Why AI in Testing",
        "summary": "How AI changed testing, where and how to use it, advanced techniques, AI checkpoints and guardrails, and building your own testing agents and eval harness. Every lesson is a **Playwright + TypeScript** test against a demo shop with three AI features. No API key needed: a built-in fake model runs everything, and `GROW_AI=claude` switches to Claude.",
        "code": [{"label": "ai-in-testing-class repo", "url": REPO}],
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
    topic = {"id": "ai", "title": "AI in Testing",
             "tagline": "How AI changed testing: using AI to test, AI checkpoints and guardrails, testing AI features, and building testing agents and an eval harness.",
             "repo": REPO, "source": REPO + "#interview-questions--answers", "items": items}
    out = pathlib.Path(__file__).resolve().parent.parent / "topics" / "ai.json"
    out.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n")
    print(out, len(items), "items", sum(len(i["qa"]) for i in items), "questions")


main()
