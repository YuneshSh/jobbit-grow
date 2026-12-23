# Grow by jobbit.me

A free training portal to help people grow their tech careers. Live at **https://grow.jobbit.me**.

Each topic has lessons with working code, a short video, and interview questions. Learners type their own answer before the model answer is revealed, mark lessons complete, track progress, and download all Q&A as HTML or PDF.

It is a plain static site (HTML, CSS, JavaScript): no build step, no framework, no accounts. Progress and answers are saved in the learner's browser (`localStorage`).

## Run it locally

```bash
python3 -m http.server 8000   # then open http://localhost:8000
```

(Opening `index.html` directly from disk won't work, because the page loads the topic JSON files with `fetch`.)

## Project layout

```
index.html                 page shell
assets/app.js              router, progress tracking, Q&A, downloads, grading hook
assets/player.js           lesson video player: YouTube, with R2 copy + banner as fallback
assets/style.css           styles: light, sepia and dark themes, reading mode, code blocks
assets/vendor/jspdf…js     jsPDF 2.5.2 (MIT), loaded only when someone downloads a PDF
topics/index.json          list of topics shown on the home page
topics/<id>.json           one file per topic
topics/videos.json         SQL + Selenium video links, R2 file names, YouTube publish times
scripts/                   helpers that generate topic files
docs/DEPLOY.md             Cloudflare Pages + grow.jobbit.me setup
docs/VIDEOS.md             lesson videos: YouTube with a Cloudflare R2 backup
```

## Add a new topic

1. Create `topics/<id>.json`:

```json
{
  "id": "selenium",
  "title": "Selenium",
  "tagline": "Browser automation with Selenium WebDriver.",
  "repo": "https://github.com/you/selenium-class",
  "items": [
    {
      "id": "01",
      "title": "Locators",
      "summary": "How to find elements reliably.",
      "code": [{ "label": "LocatorsTest.java", "url": "https://github.com/..." }],
      "video": null,
      "qa": [{ "id": "01-1", "q": "Which locator is most stable?", "a": ["An ID or a dedicated test attribute.", "Avoid long CSS/XPath chains."] }]
    }
  ]
}
```

2. Add it to `topics/index.json` with `"status": "live"` (or `"soon"` to show it as Coming soon).
3. Commit and push. Cloudflare deploys it automatically.

Optional item fields:

- `section`: a heading. The sidebar and the page show a section header whenever it changes from the item before.
- `snippets`: a list of code blocks `{ "file", "lang", "code" }` (`lang`: `ts`, `java`, `sql`, `xml`, `yaml` or `json`). Older topics use a single `snippet`.
- `kind: "build"` with `step: 1, 2, ...` and `steps: ["...", "..."]`: a build-along step. It is labelled "Step n" and shows a numbered "What you build" list.

Rules: question `id`s must be unique within a topic and should never change, because saved answers and progress are keyed by them. Model answers are a list of bullet points (`a` is an array of strings; a single string also works) and support `inline code` and **bold**.

### Playwright topic

`topics/playwright.json` is generated from the README of [playwright-class](https://github.com/YuneshSh/playwright-class):

```bash
python3 scripts/build-playwright-topic.py ../playwright-class/README.md
```

To add a YouTube link, put it in `VIDEOS` in that script (for example `"01": "https://youtu.be/..."`) and re-run it. Lessons with no video show "Video coming soon".

### SQL & DB testing topic

`topics/sql.json` is generated from [sql-db-testing-class](https://github.com/YuneshSh/sql-db-testing-class): lessons 00-14 with the README Q&A, plus the "Build it: a DB test suite with Playwright" section (its text lives in `BUILD` in the script; its code is cut from the real repo files):

```bash
python3 scripts/build-sql-topic.py ../sql-db-testing-class/README.md
```

SQL lesson videos (YouTube link, R2 file, publish time) go in `topics/videos.json`, see `docs/VIDEOS.md`.

### Selenium with Java topic

`topics/selenium.json` is generated from [selenium-java-class](https://github.com/YuneshSh/selenium-java-class): lessons 00a-16 with the README Q&A, plus the "Build it: a Selenium framework from scratch" section (its text lives in `BUILD` in the script; its code is cut from the real repo files):

```bash
python3 scripts/build-selenium-topic.py ../selenium-java-class/README.md
```

Selenium lesson videos (YouTube link, R2 file, publish time) go in `topics/videos.json`, see `docs/VIDEOS.md`.

### Java for QEs topic

`topics/java.json` is generated from [java-for-qe-class](https://github.com/YuneshSh/java-for-qe-class): lessons 00-18 with the README Q&A, plus the "Build it: a mini test framework in Java" section (b1-b12, text in `BUILD` in the script, code cut from the real repo files):

```bash
python3 scripts/build-java-topic.py ../java-for-qe-class/README.md
```

### Performance testing with k6 topic

`topics/k6.json` is generated from [k6-performance-class](https://github.com/YuneshSh/k6-performance-class): lessons 00-15 with the README Q&A, plus the "Build it: a performance test suite with k6" section (b1-b10, text in `BUILD` in the script, code cut from the real repo files):

```bash
python3 scripts/build-k6-topic.py ../k6-performance-class/README.md
```

### CI/CD for QEs topic

`topics/cicd.json` is generated from [cicd-for-qe-class](https://github.com/YuneshSh/cicd-for-qe-class): lessons 00-19 with the README Q&A (00, 15 and 16 are concept lessons), plus the "Build it: a CI/CD pipeline from scratch" section (b1-b10, text in `BUILD` in the script, code cut from the real repo files):

```bash
python3 scripts/build-cicd-topic.py ../cicd-for-qe-class/README.md
```

### Python for QEs topic

`topics/python.json` is generated from [python-for-qe-class](https://github.com/YuneshSh/python-for-qe-class): lessons 00-19 with the README Q&A, plus the "Build it: a pytest framework from scratch" section (b1-b10, text in `BUILD` in the script, code cut from the real repo files). Python snippets use the `python` highlighter in `assets/app.js`.

```bash
python3 scripts/build-python-topic.py ../python-for-qe-class/README.md
```

### Accessibility Testing topic

`topics/a11y.json` is generated from [accessibility-testing-class](https://github.com/YuneshSh/accessibility-testing-class): lessons 00-18 with the README Q&A, plus the "Build it: your own accessibility test kit" section (b1-b10, text in `BUILD` in the script, code cut from the real repo files):

```bash
python3 scripts/build-a11y-topic.py ../accessibility-testing-class/README.md
```

## Study features

- Light, sepia and dark themes plus calm reading palettes (soft sage, morning mist, muted lavender, dusk blue), all WCAG AA for text, and A−/A+ text size (remembered per browser)
- Voice, using the browser's Web Speech API (no AI model): "Listen" reads a question or model answer aloud; "Answer by voice" dictates into the answer box. Chrome and Edge send dictated audio to their speech service; Safari runs it on the device; Firefox has no voice typing, so the button shows as unavailable
- Sidebar outline with ticks, time estimates and "Continue where you left off"
- Reading mode: one lesson at a time with previous/next
- Daily streak (a day counts when you reveal an answer or complete a lesson)
- Code snippet per lesson with highlighting and a copy button (`snippet` in the topic JSON)
- Search plus keyboard shortcuts: `/` search, `j`/`k` next/previous, `r` reading mode, `c` continue, `t` next palette, `p` palette menu, `+`/`-` text size, `?` help

## Answer grading (planned)

`assets/app.js` has a `gradeAnswer()` hook. Set `GRADER_URL` to an endpoint (for example a Cloudflare Pages Function at `/api/grade`) that receives `{ topic, questionId, question, modelAnswer, answer }` and returns `{ score, feedback }`. The score is shown under the model answer and saved with the learner's answer.
