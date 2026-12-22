// Grow by jobbit.me: a static, data-driven training portal.
// Topics live in /topics/*.json and are listed in /topics/index.json.

import { LOGOS } from './logos.js';
import { videoFor, openPlayer, playerOpen, isEarly, publicYouTube } from './player.js';
const app = document.getElementById('app');
const root = document.documentElement;
const JSPDF_URL = 'assets/vendor/jspdf.umd.min.js'; // jsPDF 2.5.2 (MIT), loaded only when a PDF is requested

// ---------- safe storage ----------
const ls = {
  get(k, d = null) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
  del(k) { try { localStorage.removeItem(k); } catch {} },
};
const key = (topicId) => `grow:v1:${topicId}`;
function load(topicId) {
  try { return { done: {}, answers: {}, last: null, ...JSON.parse(ls.get(key(topicId), '{}')) }; }
  catch { return { done: {}, answers: {}, last: null }; }
}
const save = (topicId, state) => ls.set(key(topicId), JSON.stringify(state));

// ---------- streaks: one entry per local day with study activity ----------
const today = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
function activityDays() { try { return JSON.parse(ls.get('grow:activity', '[]')); } catch { return []; } }
function logActivity() {
  const days = activityDays(); const t = today();
  if (!days.includes(t)) { days.push(t); ls.set('grow:activity', JSON.stringify(days.slice(-400))); }
}
function streak() {
  const set = new Set(activityDays());
  const d = new Date(); let n = 0;
  const studiedToday = set.has(today(d));
  if (!studiedToday) d.setDate(d.getDate() - 1); // streak still alive until the day ends
  while (set.has(today(d))) { n++; d.setDate(d.getDate() - 1); }
  return { n, studiedToday };
}
const FLAME = '<svg class="flame" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8.6 1.2c.3 2.1-.6 3.3-1.6 4.4-1 1.1-2 2.2-2 4a3 3 0 0 0 6 0c0-.9-.3-1.6-.7-2.3 1.4.6 2.4 2 2.4 3.6A4.7 4.7 0 0 1 8 15.5 4.9 4.9 0 0 1 3 10.6C3 6.4 7.5 5.2 8.6 1.2Z"/></svg>';
function streakHTML() {
  const s = streak();
  return `<span class="streak ${s.studiedToday ? 'today' : ''}" title="${s.studiedToday ? 'You studied today' : 'Answer a question today to keep your streak'}">${FLAME}<b>${s.n}-day</b> streak${s.studiedToday ? ' · today ✓' : ''}</span>`;
}

// ---------- grading hook (not active yet) ----------
// Later: set GRADER_URL to an endpoint (e.g. a Cloudflare Pages Function at /api/grade)
// that receives { topic, questionId, question, modelAnswer, answer } and returns
// { score: 0-10, feedback: "..." }. The result is stored in state.answers[qid].grade.
const GRADER_URL = null;
async function gradeAnswer(payload) {
  if (!GRADER_URL) return null;
  const res = await fetch(GRADER_URL, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) });
  return res.ok ? res.json() : null;
}

// ---------- helpers ----------
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const md = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
const plain = (s) => String(s).replace(/`([^`]+)`/g, '$1').replace(/\*\*([^*]+)\*\*/g, '$1');
const bullets = (a) => (Array.isArray(a) ? a : [a]);
const ulHTML = (a) => `<ul>${bullets(a).map((b) => `<li>${md(b)}</li>`).join('')}</ul>`;
// A lesson can carry one `snippet` (older topics) or a list of `snippets`.
const snips = (it) => it.snippets || (it.snippet ? [it.snippet] : []);
// Short tag for a lesson: "03", or "Step 2" for build-along items.
const tagOf = (it) => (it.kind === 'build' ? `Step ${it.step}` : it.id);
// Each topic card gets its own tint, rotated a little from the theme accent (same colour family).
const SHIFTS = [0, 38, -34, 72]; // hue steps (degrees)
const words = (s) => String(s || '').split(/\s+/).filter(Boolean).length;
const ICON_COPY = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>';
const cache = {};
function getJSON(path) {
  if (!cache[path]) cache[path] = fetch(path).then((r) => { if (!r.ok) throw new Error(path); return r.json(); });
  return cache[path];
}

// Reading-time estimate: reading at ~200 wpm, plus ~1 minute to write each answer and ~1 per 15 lines of code.
function minutes(it) {
  const w = words(it.summary) + (it.steps || []).reduce((n, x) => n + words(x), 0) + it.qa.reduce((n, q) => n + words(q.q) + bullets(q.a).reduce((m, b) => m + words(b), 0), 0);
  const code = snips(it).reduce((n, s) => n + s.code.split('\n').length, 0) / 15;
  return Math.max(2, Math.round(w / 200 + it.qa.length + code));
}
const fmtMin = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`);

// Tiny syntax highlighter for TypeScript, Java, Python, SQL, XML, JSON and YAML snippets (no dependencies).
const SQL_KW = 'select|from|where|and|or|not|in|is|null|as|on|join|left|right|full|inner|outer|cross|group|by|order|having|limit|offset|distinct|union|all|except|intersect|insert|into|values|update|set|delete|create|table|view|index|primary|key|foreign|references|unique|check|default|drop|alter|add|constraint|cascade|exists|case|when|then|else|end|with|recursive|over|partition|returning|begin|commit|rollback|savepoint|desc|asc|between|like|ilike|serial|text|int|integer|numeric|boolean|date|timestamptz|char|varchar|true|false|if|schema|function|procedure|trigger|call|explain|analyze';
const PY_KW = 'def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|import|from|as|with|try|except|finally|raise|yield|lambda|pass|break|continue|global|nonlocal|assert|del|async|await|self|cls';
const JAVA_KW = 'public|private|protected|static|final|abstract|class|interface|record|enum|extends|implements|new|return|if|else|for|while|do|switch|case|default|break|continue|try|catch|finally|throw|throws|void|int|long|double|boolean|char|byte|var|this|super|null|true|false|import|package|instanceof|yield|synchronized';
function highlight(code, lang) {
  // Python: comments, strings (with f/r/b prefixes and triple quotes), decorators (shown like keys), keywords, numbers, calls.
  if (lang === 'python') return paint(code, new RegExp(`(#.*$)|((?:[rRbBfF]{1,2})?(?:"""[\\s\\S]*?"""|'''[\\s\\S]*?'''|"(?:[^"\\\\\\n]|\\\\.)*"|'(?:[^'\\\\\\n]|\\\\.)*'))|(@[A-Za-z_][\\w.]*)|\\b(${PY_KW})\\b|\\b(\\d[\\d_]*(?:\\.\\d+)?)\\b|([A-Za-z_]\\w*)(?=\\s*\\()`, 'gm'), ['com', 'str', 'key', 'kw', 'num', 'fn']);
  // Java: comments, strings, annotations (shown like keys), keywords, numbers, method calls.
  if (lang === 'java') return paint(code, new RegExp(`(\\/\\/.*$|\\/\\*[\\s\\S]*?\\*\\/)|("(?:[^"\\\\\\n]|\\\\.)*"|'(?:[^'\\\\\\n]|\\\\.)')|(@[A-Za-z]\\w*)|\\b(${JAVA_KW})\\b|\\b(\\d[\\d_]*(?:\\.\\d+)?[LlFfDd]?)\\b|([A-Za-z_$][\\w$]*)(?=\\s*\\()`, 'gm'), ['com', 'str', 'key', 'kw', 'num', 'fn']);
  // XML (pom.xml, testng.xml): comments, attribute values, tag names.
  if (lang === 'xml') return paint(code, /(<!--[\s\S]*?-->)|("[^"\n]*")|(<\/?[\w:.-]+|\/?>)|(\$\{[\w.]+\})/gm, ['com', 'str', 'kw', 'num']);
  if (lang === 'sql') return paint(code, new RegExp(`(--.*$)|('(?:[^']|'')*')|\\b(${SQL_KW})\\b|\\b(\\d+(?:\\.\\d+)?)\\b|([A-Za-z_][\\w.]*)(?=\\s*\\()`, 'gmi'), ['com', 'str', 'kw', 'num', 'fn']);
  if (lang === 'json') return paint(code, /("(?:[^"\\\n]|\\.)*")(?=\s*:)|("(?:[^"\\\n]|\\.)*")|\b(true|false|null)\b|(-?\d+(?:\.\d+)?)/gm, ['key', 'str', 'kw', 'num']);
  const re = lang === 'yaml'
    ? /(#.*$)|("(?:[^"\\\n]|\\.)*"|'[^'\n]*')|(^[ \t]*-?[ \t]*[\w.-]+(?=:))|\b(\d+)\b/gm
    : /(\/\/.*$|\/\*[\s\S]*?\*\/)|(`(?:[^`\\]|\\.)*`|'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")|\b(import|from|export|const|let|var|await|async|return|if|else|for|of|in|new|function|true|false|null|undefined|typeof|default|type|interface|extends)\b|\b(\d+(?:\.\d+)?)\b|([A-Za-z_$][\w$]*)(?=\s*\()/gm;
  return paint(code, re, lang === 'yaml' ? ['com', 'str', 'key', 'num'] : ['com', 'str', 'kw', 'num', 'fn']);
}
function paint(code, re, cls) {
  let out = '', last = 0, m;
  while ((m = re.exec(code))) {
    if (!m[0]) { re.lastIndex++; continue; }
    const g = m.slice(1).findIndex((x) => x !== undefined);
    out += esc(code.slice(last, m.index)) + `<span class="tk-${cls[g]}">${esc(m[0])}</span>`;
    last = m.index + m[0].length;
  }
  return out + esc(code.slice(last));
}

let toastTimer;
function toast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
}
async function copyText(text, btn) {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const ta = Object.assign(document.createElement('textarea'), { value: text });
    ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove();
  }
  if (btn) {
    btn.classList.add('ok'); btn.lastChild.textContent = 'Copied';
    setTimeout(() => { btn.classList.remove('ok'); btn.lastChild.textContent = 'Copy'; }, 1500);
  }
}
const copyBtn = (kind, ref, disabled = false, label = 'Copy') =>
  `<button class="copy" type="button" data-copy="${kind}" data-ref="${ref}" ${disabled ? 'disabled' : ''} aria-label="${label} ${kind === 'mine' ? 'your answer' : kind === 'model' ? 'model answer' : 'code'}">${ICON_COPY}<span>Copy</span></button>`;

function stats(topic, state) {
  const items = topic.items.length;
  const done = topic.items.filter((i) => state.done[i.id]).length;
  const qs = topic.items.reduce((n, i) => n + i.qa.length, 0);
  const answered = topic.items.reduce((n, i) => n + i.qa.filter((q) => state.answers[q.id]?.revealed).length, 0);
  const left = topic.items.filter((i) => !state.done[i.id]).reduce((n, i) => n + minutes(i), 0);
  return { items, done, qs, answered, left, pct: items ? Math.round((done / items) * 100) : 0 };
}
function progHTML(s) {
  return `<div class="prog" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${s.pct}" aria-label="Lessons completed">
    <div class="row"><span><b>${s.done}/${s.items}</b> lessons</span><span>${s.pct}%</span></div>
    <div class="bar"><i style="width:${s.pct}%"></i></div>
    <div class="row"><span><b>${s.answered}/${s.qs}</b> questions</span><span>${s.left ? `≈ ${fmtMin(s.left)} left` : 'All done 🎉'}</span></div>
  </div>`;
}

// ---------- global UI: theme, font size, sticky nav, help ----------
const LOOKS = ['light', 'sepia', 'sage', 'mist', 'lavender', 'dusk', 'dark'];
const LOOK_NAMES = { light: 'Light', sepia: 'Warm paper', sage: 'Soft sage', mist: 'Morning mist', lavender: 'Muted lavender', dusk: 'Dusk blue', dark: 'Dark' };
function setLook(look, announce = false) {
  if (!LOOKS.includes(look)) look = 'light';
  root.setAttribute('data-look', look); ls.set('grow-look', look);
  document.querySelectorAll('[data-look]:not(html)').forEach((b) => b.setAttribute('aria-checked', String(b.dataset.look === look)));
  if (announce) toast(LOOK_NAMES[look]);
}
setLook(root.getAttribute('data-look') || 'light');
document.querySelector('.looks').addEventListener('click', (e) => { const b = e.target.closest('[data-look]'); if (b) setLook(b.dataset.look); });

// palette menu
const palBtn = document.querySelector('.pal-btn'), palMenu = document.getElementById('pal-menu');
const openPal = (open) => {
  palMenu.hidden = !open; palBtn.setAttribute('aria-expanded', String(open));
  if (open) (palMenu.querySelector('[aria-checked="true"]') || palMenu.querySelector('button')).focus();
};
palBtn.addEventListener('click', () => openPal(palMenu.hidden));
palMenu.addEventListener('click', (e) => { const b = e.target.closest('[data-look]'); if (b) { setLook(b.dataset.look); openPal(false); palBtn.focus(); } });
palMenu.addEventListener('keydown', (e) => {
  const items = [...palMenu.querySelectorAll('button')]; const i = items.indexOf(document.activeElement);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus(); }
  if (e.key === 'Escape') { e.stopPropagation(); openPal(false); palBtn.focus(); }
});
document.addEventListener('click', (e) => { if (!palMenu.hidden && !e.target.closest('.pal')) openPal(false); });
document.addEventListener('click', (e) => { // close the lesson picker on an outside click
  const nl = document.getElementById('now-list');
  if (nl && !nl.hidden && !e.target.closest('.now-bar')) { nl.hidden = true; document.querySelector('[data-now]')?.setAttribute('aria-expanded', 'false'); }
});

function setFont(delta) {
  const cur = parseFloat(getComputedStyle(root).getPropertyValue('--fs')) || 18;
  const next = Math.min(23, Math.max(15, cur + delta));
  root.style.setProperty('--fs', `${next}px`); ls.set('grow-fs', String(next));
  toast(`Text size ${next}px`);
}
document.querySelector('.fsz').addEventListener('click', (e) => { const b = e.target.closest('[data-fs]'); if (b) setFont(Number(b.dataset.fs)); });

// Replay the logo animation on hover/focus (it also plays once on load via the .play class).
const logo = document.querySelector('.logo');
const replayLogo = () => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  logo.classList.remove('play'); void logo.getBoundingClientRect(); logo.classList.add('play');
};
document.querySelector('.brand').addEventListener('mouseenter', replayLogo);
document.querySelector('.brand').addEventListener('focus', replayLogo);

const help = document.getElementById('help');
document.querySelector('[data-help]').addEventListener('click', () => help.showModal());

const nav = document.getElementById('top');
const onScroll = () => nav.classList.toggle('scrolled', scrollY > 8);
addEventListener('scroll', onScroll, { passive: true }); onScroll();

function reveal() {
  const io = 'IntersectionObserver' in window
    ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: 0.06 })
    : null;
  app.querySelectorAll('.rv').forEach((el, i) => { el.style.transitionDelay = `${Math.min(i, 6) * 50}ms`; io ? io.observe(el) : el.classList.add('in'); });
}

// The active view can register keyboard handlers.
let view = {};
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const typing = e.target.closest('input, textarea, select, [contenteditable]');
  if (playerOpen()) return; // the video dialog handles its own keys
  if (e.key === 'Escape') { if (typing) e.target.blur(); view.escape?.(); return; }
  if (typing) return;
  if (e.key === '?') { e.preventDefault(); help.open ? help.close() : help.showModal(); return; }
  if (e.key === 't') { setLook(LOOKS[(LOOKS.indexOf(root.getAttribute('data-look')) + 1) % LOOKS.length], true); return; }
  if (e.key === 'p') { e.preventDefault(); openPal(palMenu.hidden); return; }
  if (e.key === '+' || e.key === '=') { setFont(1); return; }
  if (e.key === '-' || e.key === '_') { setFont(-1); return; }
  const fn = { '/': view.search, j: view.next, k: view.prev, r: view.reading, c: view.resume }[e.key];
  if (fn) { e.preventDefault(); fn(); }
});

// ---------- home ----------
async function home() {
  view = {};
  document.body.classList.remove('reading');
  document.title = 'Grow by jobbit.me · Free career training';
  const { topics } = await getJSON('topics/index.json');
  const live = topics.filter((t) => t.status === 'live');
  const loaded = await Promise.all(live.map((t) => getJSON(`topics/${t.id}.json`)));
  const lessons = loaded.reduce((n, t) => n + t.items.length, 0);
  const qs = loaded.reduce((n, t) => n + t.items.reduce((m, i) => m + i.qa.length, 0), 0);

  const cards = topics.map((t, n) => {
    const logo = `<span class="t-logo">${LOGOS[t.logo] || `<b>${esc(t.icon || t.title.slice(0, 2))}</b>`}</span>`;
    if (t.status !== 'live') return `<div class="card soon rv" style="--shift:${SHIFTS[n % SHIFTS.length]}">
      <div class="card-top">${logo}<div><h3>${esc(t.title)}</h3><p>${esc(t.short || t.tagline)}</p></div></div><span class="card-btn off">Coming soon</span></div>`;
    const topic = loaded[live.indexOf(t)]; const st = load(t.id); const s = stats(topic, st);
    // "Started" = finished a lesson or answered/typed something. Continue goes back to the last lesson open.
    const started = Object.keys(st.done).length > 0 || Object.keys(st.answers).length > 0;
    const resume = started && st.last && topic.items.find((i) => i.id === st.last);
    const target = resume || topic.items[0];
    return `<a class="card rv" style="--shift:${SHIFTS[n % SHIFTS.length]}" href="#/t/${t.id}/${target.id}" aria-label="${started ? 'Continue' : 'Start'} ${esc(t.title)}">
      <div class="card-top">${logo}<div><h3>${esc(t.title)}</h3><p>${esc(t.short || t.tagline)}</p></div></div>
      <dl class="meta">
        <div><dt>Lessons</dt><dd>${topic.items.length}</dd></div>
        <div><dt>Questions</dt><dd>${s.qs}</dd></div>
        <div><dt>Learning time</dt><dd>≈ ${fmtMin(topic.items.reduce((m, i) => m + minutes(i), 0))}</dd></div>
      </dl>
      <div class="card-foot">
        ${started ? `<div class="mini" title="${s.done} of ${s.items} lessons done"><span><i style="width:${s.pct}%"></i></span><small>${s.pct}%</small></div>` : '<span></span>'}
        <span class="card-btn">${started ? 'Continue' : 'Start'}</span>
      </div></a>`;
  }).join('');

  app.innerHTML = `<div class="wrap">
    <section class="hero">
      <div class="eyebrow rv"><i></i>Free career training · grow.jobbit.me</div>
      <h1 class="rv"><span>Learn it.</span><span class="ghost">Practise it.</span><span class="acc">Get hired.</span></h1>
      <p class="lead rv">Pick a skill and work through <b>real code</b>, <b>short videos</b> and <b>interview questions</b>. Answer in your own words first, then compare with the model answer.</p>
      <div class="stats rv">
        <div class="stat"><b>${live.length}</b><span>topics</span></div>
        <div class="stat"><b>${lessons}</b><span>lessons</span></div>
        <div class="stat"><b>${qs}</b><span>interview questions</span></div>
        <div class="stat"><b>${streak().n}</b><span>day streak</span></div>
      </div>
    </section>
    <div class="section-h"><div><div class="eyebrow rv"><i></i>Topics</div><h2 class="rv">What do you want to grow in?</h2></div>${streakHTML()}</div>
    <div class="grid">${cards}</div></div>`;
  reveal();
}

// ---------- topic ----------
async function topicView(id, jumpTo) {
  let topic;
  try { topic = await getJSON(`topics/${id}.json`); } catch { app.innerHTML = '<div class="wrap"><p style="padding:140px 0">Topic not found. <a href="#/">Back to topics</a></p></div>'; return; }
  document.title = `${topic.title} · Grow by jobbit.me`;
  const [vids, stamps] = await Promise.all([getJSON('topics/videos.json').catch(() => ({})), getJSON('topics/timestamps.json').catch(() => ({}))]);
  topic.items.forEach((it) => {
    it.vid = videoFor(vids, id, it);
    // "explained in the video at 1:23": only when the lesson has a video to play
    it.qa.forEach((q) => { q.lid = it.id; q.t = it.vid ? stamps[id]?.[q.id] ?? null : null; });
  });
  const state = load(id);
  const items = topic.items;
  const allQ = items.flatMap((i) => i.qa.map((q) => ({ ...q, lesson: i })));
  const idx = (lid) => items.findIndex((i) => i.id === lid);
  let current = jumpTo && idx(jumpTo) >= 0 ? jumpTo : (state.last && idx(state.last) >= 0 ? state.last : items[0].id);
  let reading = ls.get('grow-reading') === '1';
  const label = (it) => (it.id === 'intro' ? 'START' : it.kind === 'build' ? `STEP ${it.step}` : `LESSON ${it.id}`);
  const answeredIn = (it) => it.qa.filter((q) => state.answers[q.id]?.revealed).length;

  const ICON_VID = '<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M5 3.5v9l7.5-4.5z"/></svg>';
  const secHead = (it, i) => (it.section && (i === 0 || items[i - 1].section !== it.section) ? `<li class="sec">${esc(it.section)}</li>` : '');
  const outlineHTML = () => items.map((it, i) => `${secHead(it, i)}<li><a href="#/t/${id}/${it.id}" data-go="${it.id}" class="${state.done[it.id] ? 'done' : ''} ${it.id === current ? 'cur' : ''}">
      <span class="n">${it.id === 'intro' ? '★' : it.kind === 'build' ? `S${it.step}` : esc(it.id)}</span><span>${esc(it.title)}</span><span class="tm">${minutes(it)}m</span></a>${it.vid
        ? `<button type="button" class="vid" data-play="${it.id}" title="Watch the ${esc(it.title)} video" aria-label="Watch the ${esc(it.title)} video">${ICON_VID}</button>`
        : `<span class="vid off" title="Video coming soon" aria-label="${esc(it.title)} video coming soon" role="img">${ICON_VID}</span>`}</li>`).join('');

  const codeHTML = (it) => snips(it).map((sn, k) => `<figure class="code">
      <div class="code-h"><a href="${esc(topic.repo)}/blob/main/${esc(sn.file)}" target="_blank" rel="noopener">${esc(sn.file)}</a>${copyBtn('code', `${it.id}|${k}`)}</div>
      <pre><code>${highlight(sn.code, sn.lang)}</code></pre></figure>`).join('');
  const stepsHTML = (it) => (it.steps?.length ? `<div class="steps"><p class="steps-h">What you build</p><ol>${it.steps.map((x) => `<li>${md(x)}</li>`).join('')}</ol></div>` : '');

  const lessonHTML = (it, i) => `
    ${it.section && (i === 0 || items[i - 1].section !== it.section) ? `<div class="sec-h" data-sec="${esc(it.section)}"><span>Section</span>${esc(it.section)}</div>` : ''}
    <article class="lesson ${state.done[it.id] ? 'done' : ''} ${it.id === current ? 'current' : ''}" id="l-${it.id}" data-lesson="${it.id}">
      <div class="lesson-h">
        <div class="kicker">${label(it)} <span>≈ ${minutes(it)} min</span> <span data-count="${it.id}">${it.qa.length ? `${answeredIn(it)}/${it.qa.length} answered` : ''}</span></div>
        <button type="button" class="done-badge" data-toggle="${it.id}" title="${state.done[it.id] ? 'Mark as not done' : 'Mark lesson complete'}">${state.done[it.id] ? '✓ done' : 'to do'}</button>
      </div>
      <h2>${esc(it.title)}</h2>
      <p class="sum">${md(it.summary)}</p>
      <div class="links">
        ${it.code.map((c) => `<a class="btn sm" href="${esc(c.url)}" target="_blank" rel="noopener"><span class="mono">{ }</span>${esc(c.label)}</a>`).join('')}
        ${it.vid ? `<button type="button" class="btn sm primary" data-play="${it.id}">▶ Watch video${isEarly(it.vid) ? ' <small class="early">early access</small>' : ''}</button>` : '<span class="btn sm off" title="The video is being made">▶ Video coming soon</span>'}
      </div>
      ${stepsHTML(it)}
      ${codeHTML(it)}
      ${it.qa.length ? `<p class="qs-h">Interview questions</p>${it.qa.map((q, n) => qHTML(q, state.answers[q.id], n + 1)).join('')}` : ''}
      <div class="lesson-foot">
        <button class="btn foot-toggle ${state.done[it.id] ? '' : 'primary'}" data-toggle="${it.id}">${state.done[it.id] ? 'Mark as not done' : '✓ Mark lesson complete'}</button>
      </div>
      <div class="pager">
        ${i > 0 ? `<button class="btn sm" data-go="${items[i - 1].id}">← ${esc(items[i - 1].title)}</button>` : '<span></span>'}
        ${i < items.length - 1 ? `<button class="btn sm" data-go="${items[i + 1].id}">${esc(items[i + 1].title)} →</button>` : ''}
      </div>
    </article>`;

  app.innerHTML = `<div class="wrap topic">
    <aside class="side" aria-label="Lesson outline">
      <a class="back" href="#/">← all topics</a>
      <div class="side-card"><div id="prog">${progHTML(stats(topic, state))}</div><div id="streak">${streakHTML()}</div></div>
      <button class="btn sm side-toggle" data-side aria-expanded="false">☰ Outline &amp; search</button>
      <div class="collapsible">
        <div class="search"><input id="search" type="search" placeholder="Search lessons and questions" aria-label="Search lessons and questions" autocomplete="off"><kbd>/</kbd></div>
        <div class="results" id="results" hidden></div>
        <ul class="outline" id="outline">${outlineHTML()}</ul>
      </div>
    </aside>
    <div class="main">
      <div class="now-bar" aria-label="Where you are">
        <button type="button" class="nb-arrow" data-nav="-1" aria-label="Previous lesson" title="Previous lesson (k)">←</button>
        <button type="button" class="nb-pick" data-now aria-expanded="false" aria-controls="now-list" title="Jump to a lesson"><span class="nb-tag" id="now-tag"></span><span class="nb-title" id="now-title"></span><span class="nb-caret" aria-hidden="true">▾</span></button>
        <button type="button" class="nb-arrow" data-nav="1" aria-label="Next lesson" title="Next lesson (j)">→</button>
        <ul class="outline now-list" id="now-list" hidden></ul>
      </div>
      <div class="reading-bar"><span class="mono muted" id="rpos"></span><button class="btn sm" data-reading>Exit reading mode</button></div>
      <header class="topic-head">
        <div class="eyebrow rv"><i></i>Topic · ${items.length} lessons</div>
        <h1 class="rv">${esc(topic.title)}</h1>
        <p class="lead rv">${esc(topic.tagline)} All code lives in <a href="${esc(topic.repo)}" target="_blank" rel="noopener">${esc(topic.repo.replace('https://github.com/', ''))}</a>.</p>
        <div class="toolbar rv">
          <button class="btn primary" data-resume>Continue: <span id="resume-title"></span></button>
          <button class="btn" data-reading aria-pressed="false">Reading mode</button>
          <button class="btn sm" data-dl="html">⬇ Q&amp;A HTML</button>
          <button class="btn sm" data-dl="pdf">⬇ Q&amp;A PDF</button>
          <button class="btn sm" data-reset>Reset</button>
        </div>
      </header>
      ${items.map(lessonHTML).join('')}
    </div></div>`;
  reveal();

  const $ = (s) => app.querySelector(s);
  const refreshSide = () => { $('#prog').innerHTML = progHTML(stats(topic, state)); $('#streak').innerHTML = streakHTML(); };
  const nextTodo = () => items.find((i) => !state.done[i.id] && idx(i.id) >= idx(current)) || items.find((i) => !state.done[i.id]) || items[idx(current)];
  const setCurrent = (lid) => {
    current = lid; state.last = lid; save(id, state);
    app.querySelectorAll('.outline a').forEach((a) => a.classList.toggle('cur', a.dataset.go === lid));
    app.querySelectorAll('.lesson').forEach((l) => l.classList.toggle('current', l.dataset.lesson === lid));
    $('#rpos').textContent = `${idx(lid) + 1} / ${items.length} · ${items[idx(lid)].title}`;
    const it = items[idx(lid)];
    $('#now-tag').textContent = `${it.section && items.some((x) => x.section !== it.section) ? `${it.section} · ` : ''}${label(it)}`;
    $('#now-title').textContent = it.title;
    $('#resume-title').textContent = nextTodo().title;
    history.replaceState(null, '', `#/t/${id}/${lid}`);
  };
  let quietUntil = 0; // ignore scroll-tracking while we scroll programmatically
  const goTo = (lid, smooth = true) => {
    if (idx(lid) < 0) return;
    quietUntil = Date.now() + 1200;
    setCurrent(lid);
    const el = $(`#l-${lid}`);
    if (reading) window.scrollTo({ top: 0, behavior: 'instant' });
    else el.scrollIntoView({ behavior: smooth ? 'smooth' : 'instant', block: 'start' });
    $('.side')?.classList.remove('open');
    const nl = $('#now-list'); if (nl && !nl.hidden) { nl.hidden = true; $('[data-now]').setAttribute('aria-expanded', 'false'); }
  };
  const setReading = (on) => {
    reading = on; ls.set('grow-reading', on ? '1' : '0');
    document.body.classList.toggle('reading', on);
    app.querySelectorAll('[data-reading][aria-pressed]').forEach((b) => b.setAttribute('aria-pressed', String(on)));
    goTo(current, false);
  };

  // Track the lesson in view (not in reading mode) to drive the outline and "continue".
  const io = new IntersectionObserver((es) => {
    if (reading || Date.now() < quietUntil) return;
    const vis = es.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    if (vis && vis.target.dataset.lesson !== current) setCurrent(vis.target.dataset.lesson);
  }, { rootMargin: '-20% 0px -70% 0px' });
  app.querySelectorAll('.lesson').forEach((l) => io.observe(l));

  // Search
  const input = $('#search'), results = $('#results'), outline = $('#outline');
  let sel = 0;
  const runSearch = () => {
    const q = input.value.trim().toLowerCase();
    if (q.length < 2) { results.hidden = true; outline.hidden = false; return; }
    const hit = (s) => String(s).toLowerCase().includes(q);
    const mark = (s) => esc(plain(s)).replace(new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'ig'), '<mark>$1</mark>');
    const found = [
      ...items.filter((i) => hit(i.title) || hit(i.summary)).map((i) => ({ go: i.id, q: '', small: label(i), text: i.title })),
      ...allQ.filter((x) => hit(x.q) || bullets(x.a).some(hit)).map((x) => ({ go: x.lesson.id, q: x.id, small: `${label(x.lesson)} · question`, text: x.q })),
    ].slice(0, 14);
    sel = 0; outline.hidden = true; results.hidden = false;
    results.innerHTML = found.length
      ? found.map((f, n) => `<a href="#" data-go="${f.go}" data-q="${f.q}" class="${n === 0 ? 'sel' : ''}"><small>${esc(f.small)}</small>${mark(f.text)}</a>`).join('')
      : '<p class="none">No matches. Try another word.</p>';
  };
  const openResult = (a) => {
    if (!a) return;
    goTo(a.dataset.go);
    if (a.dataset.q) setTimeout(() => { const b = $(`.q[data-qbox="${a.dataset.q}"]`); if (b) { b.scrollIntoView({ behavior: 'smooth', block: 'center' }); b.classList.remove('flash'); void b.offsetWidth; b.classList.add('flash'); } }, reading ? 50 : 450);
  };
  input.addEventListener('input', runSearch);
  input.addEventListener('keydown', (e) => {
    const links = [...results.querySelectorAll('a')];
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!links.length) return;
      sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links.forEach((l, n) => l.classList.toggle('sel', n === sel));
    } else if (e.key === 'Enter') { e.preventDefault(); openResult(links[sel]); }
  });

  view = {
    search: () => { $('.side').classList.add('open'); input.focus(); input.select(); },
    next: () => { const i = idx(current); if (i < items.length - 1) goTo(items[i + 1].id); },
    prev: () => { const i = idx(current); if (i > 0) goTo(items[i - 1].id); },
    reading: () => setReading(!reading),
    resume: () => goTo(nextTodo().id),
    escape: () => { if (input.value) { input.value = ''; runSearch(); } else if (reading) setReading(false); },
  };

  app.oninput = (e) => {
    const ta = e.target.closest('textarea[data-q]'); if (!ta) return;
    const qid = ta.dataset.q;
    state.answers[qid] = { ...(state.answers[qid] || {}), text: ta.value, ts: Date.now() };
    save(id, state);
    const has = !!ta.value.trim();
    const btn = app.querySelector(`button[data-reveal="${qid}"]`); if (btn) setFill(btn, ta.value);
    const cp = ta.parentElement.querySelector('.copy'); if (cp) cp.disabled = !has;
  };

  app.onclick = async (e) => {
    const t = e.target.closest('button, a[data-go]'); if (!t) return;
    if (t.dataset.go) { e.preventDefault(); if (t.closest('#results')) openResult(t); else goTo(t.dataset.go); return; }
    if (t.dataset.seek) { const it = items[idx(t.dataset.lesson)]; openPlayer(it.title, it.vid, { channel: vids.channel, start: +t.dataset.seek }); return; }
    if (t.hasAttribute('data-now')) {
      const list = $('#now-list'), open = list.hidden;
      if (open) { list.innerHTML = outlineHTML(); list.hidden = false; const c = list.querySelector('a.cur'); if (c) list.scrollTop = c.offsetTop - list.clientHeight / 2; }
      list.hidden = !open; t.setAttribute('aria-expanded', String(open)); return;
    }
    if (t.dataset.nav) { const i = idx(current) + +t.dataset.nav; if (items[i]) goTo(items[i].id); return; }
    if (t.dataset.play) { const it = items[idx(t.dataset.play)]; openPlayer(it.title, it.vid, { channel: vids.channel }); return; }
    if (t.dataset.say) {
      const q = allQ.find((x) => x.id === t.dataset.ref);
      speak(t.dataset.say === 'q' ? plain(q.q) : bullets(q.a).map(plain).join(' '), t); return;
    }
    if (t.dataset.dictate) { dictate(t.dataset.dictate, t); return; }
    if (t.dataset.dict === 'continue') { resumeDictation(); return; }
    if (t.dataset.dict === 'stop') { stopDictation(); return; }
    if (t.dataset.copy) {
      const ref = t.dataset.ref; let text = '';
      if (t.dataset.copy === 'code') { const [lid, k] = ref.split('|'); text = snips(items[idx(lid)])[+k || 0].code; }
      else if (t.dataset.copy === 'mine') text = state.answers[ref]?.text || '';
      else text = bullets(allQ.find((x) => x.id === ref).a).map((b) => `• ${plain(b)}`).join('\n');
      if (text.trim()) await copyText(text, t);
    } else if (t.dataset.reveal) {
      const qid = t.dataset.reveal; const a = state.answers[qid];
      if (fillOf(a?.text) < 1) return;
      a.revealed = true; save(id, state); logActivity();
      const q = allQ.find((x) => x.id === qid);
      if (dict && dict.btn.closest('.q') === t.closest('.q')) stopDictation();
      const box = t.closest('.q'); box.outerHTML = qHTML(q, a, box.dataset.n);
      $(`[data-count="${q.lesson.id}"]`).textContent = `${answeredIn(q.lesson)}/${q.lesson.qa.length} answered`;
      refreshSide();
      const graded = await gradeAnswer({ topic: id, questionId: qid, question: q.q, modelAnswer: bullets(q.a).join(' '), answer: a.text });
      if (graded) { a.grade = graded; save(id, state); const b = $(`.q[data-qbox="${qid}"]`); b.outerHTML = qHTML(q, a, b.dataset.n); }
    } else if (t.dataset.toggle) {
      const lid = t.dataset.toggle;
      state.done[lid] = !state.done[lid]; if (!state.done[lid]) delete state.done[lid];
      save(id, state);
      const art = $(`#l-${lid}`);
      art.classList.toggle('done', !!state.done[lid]);
      const badge = art.querySelector('.done-badge');
      badge.textContent = state.done[lid] ? '✓ done' : 'to do';
      badge.title = state.done[lid] ? 'Mark as not done' : 'Mark lesson complete';
      const foot = art.querySelector('.foot-toggle');
      foot.textContent = state.done[lid] ? 'Mark as not done' : '✓ Mark lesson complete';
      foot.classList.toggle('primary', !state.done[lid]);
      if (!state.done[lid]) toast('Marked as not done');
      outline.querySelector(`[data-go="${lid}"]`).classList.toggle('done', !!state.done[lid]);
      if (state.done[lid]) {
        logActivity();
        const s = stats(topic, state);
        toast(s.done === s.items ? `🎉 You finished ${topic.title}!` : `Nice! ${s.done} of ${s.items} lessons done`);
        const i = idx(lid); if (t === foot && i < items.length - 1) setTimeout(() => goTo(items[i + 1].id), 500);
      }
      refreshSide(); $('#resume-title').textContent = nextTodo().title;
    } else if (t.hasAttribute('data-resume')) { view.resume();
    } else if (t.hasAttribute('data-reading')) { setReading(!reading);
    } else if (t.hasAttribute('data-side')) {
      const side = $('.side'); side.classList.toggle('open'); t.setAttribute('aria-expanded', String(side.classList.contains('open')));
    } else if (t.dataset.dl === 'html') { downloadHTML(topic, state); toast('Downloaded HTML');
    } else if (t.dataset.dl === 'pdf') {
      t.disabled = true; const lbl = t.textContent; t.textContent = 'Preparing…';
      try { await downloadPDF(topic, state); toast('Downloaded PDF'); } catch (err) { console.error(err); toast('Could not create the PDF'); }
      t.disabled = false; t.textContent = lbl;
    } else if (t.hasAttribute('data-reset')) {
      if (t.dataset.armed) { ls.del(key(id)); toast('Progress reset'); topicView(id); return; }
      t.dataset.armed = '1'; t.textContent = 'Click again to reset';
      setTimeout(() => { if (t.isConnected) { delete t.dataset.armed; t.textContent = 'Reset'; } }, 3000);
    }
  };

  document.body.classList.toggle('reading', reading);
  app.querySelectorAll('[data-reading][aria-pressed]').forEach((b) => b.setAttribute('aria-pressed', String(reading)));
  quietUntil = Date.now() + 1200;
  setCurrent(current);
  if (reading) window.scrollTo(0, 0);
  else if (jumpTo || state.last) requestAnimationFrame(() => $(`#l-${current}`).scrollIntoView({ behavior: 'instant', block: 'start' }));
  else window.scrollTo(0, 0);
}

// ---------- voice (browser Web Speech API, no AI model) ----------
// Listening uses speechSynthesis (on-device voices). Voice typing uses SpeechRecognition,
// which Chrome and Edge run on their speech servers; Safari runs it on the device. Firefox has none.
const TTS = 'speechSynthesis' in window;
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const ICON_PLAY = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M2.5 6v4h2.5l3.5 3V3L5 6z"/><path d="M11 5.5a3.5 3.5 0 0 1 0 5M12.8 3.6a6 6 0 0 1 0 8.8" stroke-linecap="round"/></svg>';
const ICON_MIC = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="5.5" y="1.5" width="5" height="8.5" rx="2.5"/><path d="M3 7.5a5 5 0 0 0 10 0M8 12.5v2"/></svg>';
const ICON_MIC_OFF = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="5.5" y="1.5" width="5" height="8.5" rx="2.5"/><path d="M3 7.5a5 5 0 0 0 10 0M8 12.5v2"/><path d="M2 2l12 12" stroke-width="1.8"/></svg>';
const NO_SR_TIP = /firefox/i.test(navigator.userAgent)
  ? "Voice answers aren't supported in Firefox. Try Chrome, Edge or Safari."
  : "Voice answers aren't supported in this browser. Try Chrome, Edge or Safari.";
let speakingBtn = null;
function speak(text, btn) {
  if (!TTS) return;
  const again = speakingBtn === btn;
  speechSynthesis.cancel();
  if (speakingBtn) { speakingBtn.classList.remove('on'); speakingBtn.lastChild.textContent = speakingBtn.dataset.label; }
  speakingBtn = null;
  if (again) return; // second click stops
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'en-US'; u.rate = 0.98;
  const v = speechSynthesis.getVoices().find((x) => /^en(-|_)/i.test(x.lang) && /natural|google|samantha|daniel|aria|jenny/i.test(x.name));
  if (v) u.voice = v;
  u.onend = u.onerror = () => { if (speakingBtn === btn) { btn.classList.remove('on'); btn.lastChild.textContent = btn.dataset.label; speakingBtn = null; } };
  speakingBtn = btn; btn.classList.add('on'); btn.lastChild.textContent = 'Stop';
  speechSynthesis.speak(u);
}
// Dictation session: SpeechRecognition for the words, plus a live mic level meter
// (getUserMedia + AnalyserNode) for the "listening" animation and silence detection.
const SILENCE_MS = 6000;
let dict = null; // { qid, btn, ta, strip, rec, stream, ctx, raf, lastSound, paused }
function stopDictation() {
  const d = dict; if (!d) return; dict = null;
  if (d.rec) { d.rec.onend = null; try { d.rec.stop(); } catch {} }
  cancelAnimationFrame(d.raf);
  d.stream?.getTracks().forEach((t) => t.stop());
  d.ctx?.close().catch(() => {});
  d.btn.classList.remove('on'); d.btn.lastChild.textContent = 'Answer by voice';
  if (d.strip.isConnected) { d.strip.hidden = true; d.strip.classList.remove('paused', 'nolevel'); d.strip.querySelector('.ask').hidden = true; d.strip.querySelector('.heard').textContent = ''; }
}
function startRec(d) {
  const rec = new SR(); rec.lang = 'en-US'; rec.continuous = true; rec.interimResults = true;
  rec.onresult = (e) => {
    let live = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) {
        const t = r[0].transcript.trim(); if (!t) continue;
        const sep = d.ta.value && !/\s$/.test(d.ta.value) ? ' ' : '';
        d.ta.value += sep + t.charAt(0).toUpperCase() + t.slice(1) + (/[.?!]$/.test(t) ? '' : '.');
        d.ta.dispatchEvent(new Event('input', { bubbles: true }));
        d.ta.scrollTop = d.ta.scrollHeight;
      } else live += r[0].transcript;
      d.lastSound = performance.now();
    }
    d.strip.querySelector('.heard').textContent = live;
  };
  rec.onerror = (e) => {
    if (e.error === 'no-speech' || e.error === 'aborted') return; // handled by onend / silence prompt
    toast(e.error === 'not-allowed' ? 'Microphone access was blocked' : 'Voice typing stopped');
    stopDictation();
  };
  // Browsers end recognition after a pause; keep going unless we paused on purpose.
  rec.onend = () => { if (dict === d && !d.paused) { try { rec.start(); } catch { startRec(d); } } };
  d.rec = rec;
  try { rec.start(); } catch { stopDictation(); }
}
function pauseForSilence(d) {
  d.paused = true;
  if (d.rec) { d.rec.onend = null; try { d.rec.stop(); } catch {} d.rec = null; }
  d.strip.classList.add('paused');
  d.strip.querySelector('.heard').textContent = '';
  const ask = d.strip.querySelector('.ask'); ask.hidden = false; ask.querySelector('[data-dict="continue"]').focus({ preventScroll: true });
}
function resumeDictation() {
  const d = dict; if (!d) return;
  d.paused = false; d.lastSound = performance.now();
  d.strip.classList.remove('paused'); d.strip.querySelector('.ask').hidden = true;
  startRec(d);
}
async function dictate(qid, btn) {
  if (!SR) return;
  if (dict?.btn === btn) { stopDictation(); return; }
  stopDictation();
  const box = btn.closest('.q');
  const d = { qid, btn, ta: box.querySelector('textarea'), strip: box.querySelector('.listen'), lastSound: performance.now(), paused: false };
  dict = d;
  btn.classList.add('on'); btn.lastChild.textContent = 'Stop recording';
  d.strip.hidden = false;
  const bars = [...d.strip.querySelectorAll('.lvl i')];
  startRec(d);
  try {
    d.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    if (dict !== d) { d.stream.getTracks().forEach((t) => t.stop()); return; }
    d.ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = d.ctx.createAnalyser(); an.fftSize = 256; an.smoothingTimeConstant = 0.75;
    d.ctx.createMediaStreamSource(d.stream).connect(an);
    const freq = new Uint8Array(an.frequencyBinCount), wave = new Uint8Array(an.fftSize);
    const tick = () => {
      if (dict !== d) return;
      an.getByteFrequencyData(freq); an.getByteTimeDomainData(wave);
      let sum = 0; for (const v of wave) sum += (v - 128) * (v - 128);
      const rms = Math.sqrt(sum / wave.length) / 128;
      if (rms > 0.035) d.lastSound = performance.now();
      bars.forEach((b, i) => {
        const v = d.paused ? 0 : freq[2 + i * 2] / 255; // voice range bins
        b.style.transform = `scaleY(${(0.12 + v * 0.88).toFixed(3)})`;
      });
      if (!d.paused && performance.now() - d.lastSound > SILENCE_MS) pauseForSilence(d);
      d.raf = requestAnimationFrame(tick);
    };
    tick();
  } catch {
    // No level meter (mic denied for metering or unsupported): animate with CSS and detect silence from results.
    d.strip.classList.add('nolevel');
    const watch = () => {
      if (dict !== d) return;
      if (!d.paused && performance.now() - d.lastSound > SILENCE_MS + 2000) pauseForSilence(d);
      d.raf = requestAnimationFrame(watch);
    };
    watch();
  }
}
function voiceBar(q) {
  const play = TTS ? `<button type="button" class="vbtn" data-say="q" data-ref="${q.id}" data-label="Listen">${ICON_PLAY}<span>Listen</span></button>` : '';
  const mic = SR
    ? `<button type="button" class="vbtn rec" data-dictate="${q.id}">${ICON_MIC}<span>Answer by voice</span></button>`
    : `<button type="button" class="vbtn" disabled title="${NO_SR_TIP}" aria-label="Answer by voice is not available. ${NO_SR_TIP}">${ICON_MIC_OFF}<span>Answer by voice</span></button>`;
  return `<div class="voice">${play}${mic}</div>`;
}

// "Show model answer" unlocks once the learner has written a real attempt.
// The button fills like liquid from left to right as they type, then glows when full.
const UNLOCK_CHARS = 30;
const fillOf = (text) => Math.min(1, (text || '').trim().length / UNLOCK_CHARS);
function setFill(btn, text) {
  const f = fillOf(text), was = btn.classList.contains('ready');
  btn.style.setProperty('--fill', f.toFixed(3));
  btn.disabled = f < 1;
  btn.classList.toggle('ready', f >= 1);
  btn.classList.toggle('empty', f === 0);
  btn.setAttribute('aria-label', f >= 1 ? 'Show model answer' : `Show model answer, unlocks after ${UNLOCK_CHARS} characters (${Math.round(f * 100)}% written)`);
  if (f >= 1 && !was) { btn.classList.remove('pop'); void btn.offsetWidth; btn.classList.add('pop'); }
}
function revealBtn(q, a) {
  const f = fillOf(a.text);
  return `<button class="reveal ${f >= 1 ? 'ready' : ''} ${f === 0 ? 'empty' : ''}" data-reveal="${q.id}" style="--fill:${f.toFixed(3)}" ${f >= 1 ? '' : 'disabled'}><span class="liquid" aria-hidden="true"></span><span class="txt">Show model answer</span></button>`;
}

const clock = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;
function qHTML(q, a = {}, n = '') {
  const has = !!a.text?.trim();
  return `<div class="q" data-qbox="${q.id}" data-n="${n}">
    <h3><span class="qn">Q${n}</span><span>${md(q.q)}</span>${q.t != null ? `<button type="button" class="ts" data-seek="${q.t}" data-lesson="${esc(q.lid)}" title="Explained in the video at ${clock(q.t)}. Click to watch from there." aria-label="Watch the explanation in the video, from ${clock(q.t)}"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M5 3.5v9l7.5-4.5z"/></svg><span class="ts-l">Watch in video</span><b>${clock(q.t)}</b></button>` : ''}</h3>
    ${voiceBar(q)}
    <div class="box">
      <textarea data-q="${q.id}" placeholder="Type your answer in your own words…" aria-label="Your answer">${esc(a.text || '')}</textarea>
      ${copyBtn('mine', q.id, !has)}
    </div>
    <div class="listen" hidden aria-live="polite">
      <div class="lvl" aria-hidden="true">${'<i></i>'.repeat(16)}</div>
      <span class="state"><span class="on-txt">Listening…</span><span class="off-txt">Still there? No sound for a few seconds.</span></span>
      <span class="heard"></span>
      <span class="ask" hidden><button type="button" class="vbtn on" data-dict="continue">Continue</button><button type="button" class="vbtn" data-dict="stop">Stop</button></span>
    </div>
    ${a.revealed
      ? `<div class="answer"><div class="ans-h"><span class="label">Model answer</span><span class="ans-tools">${TTS ? `<button type="button" class="vbtn" data-say="a" data-ref="${q.id}" data-label="Listen to answer" aria-label="Listen to the model answer">${ICON_PLAY}<span>Listen to answer</span></button>` : ''}${copyBtn('model', q.id)}</span></div>${ulHTML(q.a)}</div>
         ${a.grade ? `<div class="answer"><span class="label">Score ${esc(a.grade.score)}/10</span>${md(a.grade.feedback || '')}</div>` : ''}`
      : `<div class="row"><span class="hint">Write at least a sentence, then compare.</span>${revealBtn(q, a)}</div>`}
  </div>`;
}

// ---------- downloads ----------
function fileName(topic, ext) { return `grow-${topic.id}-questions-and-answers.${ext}`; }
function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function downloadHTML(topic, state) {
  const body = topic.items.filter((i) => i.qa.length).map((it) => `
    <section><h2>${it.id === 'intro' ? '' : esc(tagOf(it)) + ' · '}${esc(it.title)}</h2>
    <p class="links">${it.code.map((c) => `<a href="${esc(c.url)}">${esc(c.label)}</a>`).join(' · ')}${publicYouTube(it.vid) ? ` · <a href="${esc(publicYouTube(it.vid))}">Video</a>` : ''}</p>
    ${it.qa.map((q) => `<div class="q"><h3>${md(q.q)}</h3>${ulHTML(q.a)}
      ${state.answers[q.id]?.text ? `<p class="mine"><b>My answer:</b> ${esc(state.answers[q.id].text)}</p>` : ''}</div>`).join('')}
    </section>`).join('');
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(topic.title)} interview Q&amp;A · Grow by jobbit.me</title>
<style>body{font:17px/1.7 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px;color:#0e100d;background:#fff}
h1{margin:0 0 4px;letter-spacing:-.02em}h2{margin:32px 0 4px;border-bottom:2px solid #c6f432;padding-bottom:4px}h3{font-size:17px;margin:0 0 4px}
.q{margin:14px 0;padding:0 0 10px;border-bottom:1px solid #e2e4de}ul{margin:4px 0;padding-left:20px}
code{background:#f0f2ec;padding:.1em .35em;border-radius:4px;font-size:.9em}
.links{font-size:14px;color:#596055}.mine{background:#f5f6f2;padding:8px 10px;border-radius:8px}a{color:#4a7300}</style></head>
<body><h1>${esc(topic.title)}: interview questions &amp; answers</h1><p>From Grow by jobbit.me · <a href="${esc(topic.repo)}">${esc(topic.repo)}</a></p>${body}</body></html>`;
  saveBlob(new Blob([html], { type: 'text/html' }), fileName(topic, 'html'));
}

function loadScript(src) {
  return new Promise((res, rej) => { const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s); });
}
// jsPDF's built-in fonts only cover Latin-1, so swap common symbols.
const latin = (s) => plain(s).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, '-').replace(/…/g, '...').replace(/→/g, '->').replace(/[^\x00-\xFF]/g, '');

async function downloadPDF(topic, state) {
  if (!window.jspdf) await loadScript(JSPDF_URL);
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  const W = doc.internal.pageSize.getWidth(), H = doc.internal.pageSize.getHeight(), M = 50, maxW = W - M * 2;
  let y = M;
  const write = (text, { size = 11, style = 'normal', color = [14, 16, 13], gap = 4, indent = 0, bullet = false } = {}) => {
    doc.setFont('helvetica', style); doc.setFontSize(size); doc.setTextColor(...color);
    doc.splitTextToSize(latin(text), maxW - indent).forEach((line, i) => {
      if (y + size > H - M) { doc.addPage(); y = M; }
      if (bullet && i === 0) doc.text('•', M + indent - 10, y + size);
      doc.text(line, M + indent, y + size); y += size * 1.35;
    });
    y += gap;
  };
  write(`${topic.title}: interview questions & answers`, { size: 20, style: 'bold', gap: 2 });
  write(`Grow by jobbit.me  |  ${topic.repo}`, { size: 10, color: [89, 96, 85], gap: 14 });
  for (const it of topic.items.filter((i) => i.qa.length)) {
    y += 8;
    write(`${it.id === 'intro' ? '' : tagOf(it) + '  '}${it.title}`, { size: 15, style: 'bold', color: [74, 115, 0], gap: 6 });
    for (const q of it.qa) {
      write(q.q, { size: 11.5, style: 'bold', gap: 3 });
      for (const b of bullets(q.a)) write(b, { size: 10.5, gap: 1, indent: 14, bullet: true });
      const mine = state.answers[q.id]?.text;
      if (mine) write(`My answer: ${mine}`, { size: 10, style: 'italic', color: [89, 96, 85], gap: 2 });
      y += 8;
    }
  }
  doc.save(fileName(topic, 'pdf'));
}

// ---------- router ----------
let lastRoute = '';
async function route() {
  if (TTS) speechSynthesis.cancel();
  stopDictation();
  const m = location.hash.match(/^#\/t\/([\w-]+)(?:\/([\w-]+))?/);
  const routeKey = m ? `t:${m[1]}` : 'home';
  if (routeKey === lastRoute && m) return; // in-topic hash changes are handled by the view
  lastRoute = routeKey;
  try { m ? await topicView(m[1], m[2]) : (await home(), window.scrollTo(0, 0)); }
  catch (e) { console.error(e); app.innerHTML = '<div class="wrap"><p style="padding:140px 0">Something went wrong loading this page. Please refresh.</p></div>'; }
}
window.addEventListener('hashchange', route);
route();

// ---------- daily visitor count ----------
// Once per browser per Colombo day, tells the uploader's Worker that someone visited. No id or personal data is
// sent, only the ping. The number shows on uploader.jobbit.me.
function countVisit() {
  if (location.hostname !== 'grow.jobbit.me' || document.visibilityState !== 'visible') return; // not on previews or localhost
  const day = new Date(Date.now() + 5.5 * 36e5).toISOString().slice(0, 10);
  if (countVisit.sending || ls.get('grow:visit') === day) return;
  countVisit.sending = true;
  fetch('https://uploader.jobbit.me/api/visit', { method: 'POST', keepalive: true })
    .then((r) => { if (r.ok) ls.set('grow:visit', day); })
    .catch(() => {}) // offline or blocked: try again next time
    .finally(() => { countVisit.sending = false; });
}
countVisit();
document.addEventListener('visibilitychange', countVisit); // a tab left open since yesterday counts when they come back
