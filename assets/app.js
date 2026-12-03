// Grow by jobbit.me: a static, data-driven training portal.
// Topics live in /topics/*.json and are listed in /topics/index.json.

const app = document.getElementById('app');
const JSPDF_URL = 'assets/vendor/jspdf.umd.min.js'; // jsPDF 2.5.2 (MIT), loaded only when a PDF is requested

// ---------- storage (per browser, per topic) ----------
const key = (topicId) => `grow:v1:${topicId}`;
function load(topicId) {
  try { return { done: {}, answers: {}, ...JSON.parse(localStorage.getItem(key(topicId)) || '{}') }; }
  catch { return { done: {}, answers: {} }; }
}
function save(topicId, state) {
  try { localStorage.setItem(key(topicId), JSON.stringify(state)); } catch { /* private mode: keep in memory */ }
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
const ICON_COPY = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>';
const CHEV = '<svg class="chev" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="m6 9 6 6 6-6"/></svg>';
const cache = {};
async function getJSON(path) {
  if (!cache[path]) cache[path] = fetch(path).then((r) => { if (!r.ok) throw new Error(path); return r.json(); });
  return cache[path];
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
const copyBtn = (kind, qid, disabled) =>
  `<button class="copy" type="button" data-copy="${kind}" data-qid="${qid}" ${disabled ? 'disabled' : ''} aria-label="Copy ${kind === 'mine' ? 'your answer' : 'model answer'}">${ICON_COPY}<span>Copy</span></button>`;

function stats(topic, state) {
  const items = topic.items.length;
  const done = topic.items.filter((i) => state.done[i.id]).length;
  const qs = topic.items.reduce((n, i) => n + i.qa.length, 0);
  const answered = topic.items.reduce((n, i) => n + i.qa.filter((q) => state.answers[q.id]?.revealed).length, 0);
  return { items, done, qs, answered, pct: items ? Math.round((done / items) * 100) : 0 };
}
const R = 27, C = 2 * Math.PI * R;
function meterHTML(s) {
  return `<div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${s.pct}" aria-label="Progress">
      <svg class="ring" viewBox="0 0 64 64"><defs><linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8B7CFF"/><stop offset="1" stop-color="#34D399"/></linearGradient></defs>
        <circle class="t" cx="32" cy="32" r="${R}"/><circle class="f" cx="32" cy="32" r="${R}" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - s.pct / 100)}"/>
        <text x="32" y="37" text-anchor="middle">${s.pct}%</text></svg>
      <div><b>${s.done} of ${s.items} lessons done</b><small>${s.answered} of ${s.qs} questions answered</small></div>
    </div>
    <div class="bar"><i style="width:${s.qs ? (s.answered / s.qs) * 100 : 0}%"></i></div>`;
}

// ---------- interactions shared by all views ----------
function enhance() {
  const io = 'IntersectionObserver' in window
    ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: 0.08 })
    : null;
  app.querySelectorAll('.rv').forEach((el, i) => {
    el.style.transitionDelay = `${Math.min(i, 8) * 40}ms`;
    io ? io.observe(el) : el.classList.add('in');
  });
}
document.addEventListener('pointermove', (e) => {
  const c = e.target.closest?.('.card'); if (!c) return;
  const r = c.getBoundingClientRect();
  c.style.setProperty('--x', `${e.clientX - r.left}px`); c.style.setProperty('--y', `${e.clientY - r.top}px`);
}, { passive: true });

// theme toggle + sticky header (same behaviour as jobbit.me)
document.querySelector('.theme').addEventListener('click', () => {
  const root = document.documentElement;
  const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  root.dataset.theme = dark ? 'light' : 'dark';
  try { localStorage.setItem('grow-theme', root.dataset.theme); } catch {}
});
const hdr = document.getElementById('hdr');
const onScroll = () => hdr.classList.toggle('stuck', scrollY > 8);
addEventListener('scroll', onScroll, { passive: true }); onScroll();

// ---------- views ----------
async function home() {
  document.title = 'Grow by jobbit.me · Free career training';
  const { topics } = await getJSON('topics/index.json');
  const live = topics.filter((t) => t.status === 'live');
  const loaded = await Promise.all(live.map((t) => getJSON(`topics/${t.id}.json`)));
  const totals = loaded.reduce((a, t) => ({ l: a.l + t.items.length, q: a.q + t.items.reduce((n, i) => n + i.qa.length, 0) }), { l: 0, q: 0 });

  const cards = topics.map((t) => {
    if (t.status !== 'live') {
      return `<div class="card soon rv"><div class="ic">${esc(t.icon || t.title[0])}</div><h3>${esc(t.title)}</h3><p>${esc(t.tagline)}</p><p style="margin-top:14px"><span class="chip soon">Coming soon</span></p></div>`;
    }
    const topic = loaded[live.indexOf(t)];
    return `<a class="card rv" href="#/t/${t.id}">
      <div style="display:flex;justify-content:space-between;align-items:center"><div class="ic">${esc(t.icon || t.title[0])}</div><span class="chip">${esc(t.level || 'Live')}</span></div>
      <h3>${esc(t.title)}</h3><p>${esc(t.tagline)}</p>
      <div style="margin-top:20px">${meterHTML(stats(topic, load(t.id)))}</div>
      <span class="go">Start learning →</span></a>`;
  }).join('');

  app.innerHTML = `
    <section class="hero">
      <span class="eyebrow rv"><i></i> Free career training by jobbit.me</span>
      <h1 class="rv">Learn it. Practise it. <span class="grad">Get hired.</span></h1>
      <p class="lede rv">Pick a skill and work through real code, short videos and interview questions. Answer in your own words first, then compare with the model answer.</p>
      <div class="stats rv">
        <div class="stat"><b>${live.length}</b><span>Topics</span></div>
        <div class="stat"><b>${totals.l}</b><span>Lessons</span></div>
        <div class="stat"><b>${totals.q}</b><span>Interview Qs</span></div>
      </div>
    </section>
    <section>
      <p class="kicker rv">Topics</p>
      <h2 class="rv">What do you want to grow in?</h2>
      <p class="muted rv" style="margin:0 0 24px">More topics are on the way.</p>
      <div class="grid">${cards}</div>
    </section>`;
  enhance();
}

async function topicView(id) {
  let topic;
  try { topic = await getJSON(`topics/${id}.json`); } catch { app.innerHTML = '<p style="padding:80px 0">Topic not found. <a href="#/">Back to topics</a></p>'; return; }
  document.title = `${topic.title} · Grow by jobbit.me`;
  const state = load(id);
  const openId = sessionStorage.getItem(`grow:open:${id}`);
  const allQ = topic.items.flatMap((i) => i.qa);
  let filter = 'all';

  const lessonMeta = (it) => {
    const n = it.qa.filter((q) => state.answers[q.id]?.revealed).length;
    return it.qa.length ? `${n}/${it.qa.length} answered` : '';
  };
  const lessonHTML = (it) => `
    <details class="card lesson rv ${state.done[it.id] ? 'done' : ''}" data-item="${it.id}" ${openId === it.id ? 'open' : ''}>
      <summary>
        <span class="no">${it.id === 'intro' ? '★' : esc(it.id)}</span>
        <h3>${esc(it.title)}</h3>
        <span class="meta" data-meta="${it.id}">${lessonMeta(it)}</span>
        <span style="display:flex;gap:10px;align-items:center"><span class="tick" aria-label="${state.done[it.id] ? 'Completed' : 'Not completed'}">${state.done[it.id] ? '✓' : ''}</span>${CHEV}</span>
      </summary>
      <div class="body">
        <p class="sum">${md(it.summary)}</p>
        <div class="links">
          ${it.code.map((c) => `<a class="btn ghost sm" href="${esc(c.url)}" target="_blank" rel="noopener"><span style="font-family:var(--mono)">{ }</span> ${esc(c.label)}</a>`).join('')}
          ${it.video ? `<a class="btn sm" href="${esc(it.video)}" target="_blank" rel="noopener">▶ Watch video</a>` : `<span class="btn ghost sm off" title="The video is being made">▶ Video coming soon</span>`}
        </div>
        ${it.qa.map((q, n) => qHTML(q, state.answers[q.id], n + 1)).join('')}
        <div class="lesson-foot"><button class="btn ${state.done[it.id] ? 'ghost' : ''} sm" data-toggle="${it.id}">${state.done[it.id] ? 'Mark as not done' : '✓ Mark lesson complete'}</button></div>
      </div>
    </details>`;

  app.innerHTML = `<a class="back" href="#/">← All topics</a>
    <section class="topic-head">
      <div>
        <p class="kicker rv">Topic</p>
        <h1 class="rv"><span class="grad">${esc(topic.title)}</span></h1>
        <p class="lede rv">${esc(topic.tagline)} All code lives in <a href="${esc(topic.repo)}" target="_blank" rel="noopener">${esc(topic.repo.replace('https://github.com/', ''))}</a>.</p>
      </div>
      <div class="card rv" id="prog">${meterHTML(stats(topic, state))}</div>
    </section>
    <div class="toolbar rv">
      <div class="filter" role="group" aria-label="Show lessons">
        <button aria-pressed="true" data-filter="all">All</button><button aria-pressed="false" data-filter="todo">To do</button><button aria-pressed="false" data-filter="done">Done</button>
      </div>
      <span class="sp"></span>
      <button class="btn ghost sm" data-dl="html">⬇ Q&A as HTML</button>
      <button class="btn ghost sm" data-dl="pdf">⬇ Q&A as PDF</button>
      <button class="btn ghost sm" data-reset>Reset</button>
    </div>
    <div id="lessons">${topic.items.map(lessonHTML).join('')}</div>`;
  enhance();

  const refresh = () => { document.getElementById('prog').innerHTML = meterHTML(stats(topic, state)); };
  const applyFilter = () => app.querySelectorAll('details.lesson').forEach((d) => {
    const done = !!state.done[d.dataset.item];
    d.hidden = (filter === 'done' && !done) || (filter === 'todo' && done);
  });

  app.querySelectorAll('details.lesson').forEach((d) => d.addEventListener('toggle', () => {
    if (d.open) sessionStorage.setItem(`grow:open:${id}`, d.dataset.item);
  }));

  app.oninput = (e) => {
    const ta = e.target.closest('textarea[data-q]'); if (!ta) return;
    const qid = ta.dataset.q;
    state.answers[qid] = { ...(state.answers[qid] || {}), text: ta.value, ts: Date.now() };
    save(id, state);
    const has = !!ta.value.trim();
    const btn = app.querySelector(`button[data-reveal="${qid}"]`); if (btn) btn.disabled = !has;
    const cp = ta.parentElement.querySelector('.copy'); if (cp) cp.disabled = !has;
  };

  app.onclick = async (e) => {
    const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.copy) {
      const qid = t.dataset.qid;
      const q = allQ.find((x) => x.id === qid);
      const text = t.dataset.copy === 'mine' ? (state.answers[qid]?.text || '') : bullets(q.a).map((b) => `• ${plain(b)}`).join('\n');
      if (text.trim()) { await copyText(text, t); }
    } else if (t.dataset.reveal) {
      const qid = t.dataset.reveal;
      const a = state.answers[qid];
      if (!a?.text?.trim()) return;
      a.revealed = true; save(id, state);
      const q = allQ.find((x) => x.id === qid);
      const box = t.closest('.q');
      box.outerHTML = qHTML(q, a, box.dataset.n);
      refresh();
      const it = topic.items.find((i) => i.qa.includes(q));
      app.querySelector(`[data-meta="${it.id}"]`).textContent = lessonMeta(it);
      const graded = await gradeAnswer({ topic: id, questionId: qid, question: q.q, modelAnswer: bullets(q.a).join(' '), answer: a.text });
      if (graded) { a.grade = graded; save(id, state); const b = app.querySelector(`.q[data-qbox="${qid}"]`); b.outerHTML = qHTML(q, a, b.dataset.n); }
    } else if (t.dataset.toggle) {
      const iid = t.dataset.toggle;
      state.done[iid] = !state.done[iid]; if (!state.done[iid]) delete state.done[iid];
      save(id, state);
      const d = t.closest('details');
      d.classList.toggle('done', !!state.done[iid]);
      d.querySelector('.tick').textContent = state.done[iid] ? '✓' : '';
      t.textContent = state.done[iid] ? 'Mark as not done' : '✓ Mark lesson complete';
      t.classList.toggle('ghost', !!state.done[iid]);
      refresh();
      if (state.done[iid]) {
        const s = stats(topic, state);
        toast(s.done === s.items ? `🎉 You finished ${topic.title}!` : `Nice! ${s.done} of ${s.items} lessons done`);
        // close this lesson and open the next unfinished one
        const next = [...app.querySelectorAll('details.lesson')].find((x) => !state.done[x.dataset.item] && x.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_PRECEDING);
        d.open = false;
        if (next) { next.open = true; setTimeout(() => next.scrollIntoView({ behavior: 'smooth', block: 'start' }), 120); }
      }
      applyFilter();
    } else if (t.dataset.filter) {
      filter = t.dataset.filter;
      app.querySelectorAll('[data-filter]').forEach((b) => b.setAttribute('aria-pressed', String(b === t)));
      applyFilter();
    } else if (t.dataset.dl === 'html') {
      downloadHTML(topic, state); toast('Downloaded HTML');
    } else if (t.dataset.dl === 'pdf') {
      t.disabled = true; const label = t.textContent; t.textContent = 'Preparing…';
      try { await downloadPDF(topic, state); toast('Downloaded PDF'); } catch (err) { console.error(err); toast('Could not create the PDF'); }
      t.disabled = false; t.textContent = label;
    } else if (t.hasAttribute('data-reset')) {
      if (t.dataset.armed) { try { localStorage.removeItem(key(id)); } catch {} toast('Progress reset'); topicView(id); return; }
      t.dataset.armed = '1'; t.textContent = 'Click again to reset';
      setTimeout(() => { if (t.isConnected) { delete t.dataset.armed; t.textContent = 'Reset'; } }, 3000);
    }
  };
}

function qHTML(q, a = {}, n = '') {
  const has = !!a.text?.trim();
  return `<div class="q" data-qbox="${q.id}" data-n="${n}">
    <h4><span class="qn">Q${n}</span><span>${md(q.q)}</span></h4>
    <div class="box">
      <textarea data-q="${q.id}" placeholder="Type your answer in your own words…" aria-label="Your answer">${esc(a.text || '')}</textarea>
      ${copyBtn('mine', q.id, !has)}
    </div>
    ${a.revealed
      ? `<div class="answer"><span class="label">Model answer</span>${ulHTML(q.a)}${copyBtn('model', q.id, false)}</div>
         ${a.grade ? `<div class="answer"><span class="label">Score ${esc(a.grade.score)}/10</span>${md(a.grade.feedback || '')}</div>` : ''}`
      : `<div class="row"><span class="hint">Write your answer first, then compare.</span>
         <button class="btn sm" data-reveal="${q.id}" ${has ? '' : 'disabled'}>Show model answer</button></div>`}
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
    <section><h2>${it.id === 'intro' ? '' : esc(it.id) + ' · '}${esc(it.title)}</h2>
    <p class="links">${it.code.map((c) => `<a href="${esc(c.url)}">${esc(c.label)}</a>`).join(' · ')}${it.video ? ` · <a href="${esc(it.video)}">Video</a>` : ''}</p>
    ${it.qa.map((q) => `<div class="q"><h3>${md(q.q)}</h3>${ulHTML(q.a)}
      ${state.answers[q.id]?.text ? `<p class="mine"><b>My answer:</b> ${esc(state.answers[q.id].text)}</p>` : ''}</div>`).join('')}
    </section>`).join('');
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(topic.title)} interview Q&amp;A · Grow by jobbit.me</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px;color:#0f172a;background:#fff}
h1{margin:0 0 4px;letter-spacing:-.02em}h2{margin:32px 0 4px;border-bottom:2px solid #8b7cff;padding-bottom:4px}h3{font-size:16px;margin:0 0 4px}
.q{margin:14px 0;padding:0 0 10px;border-bottom:1px solid #e6e3f5}ul{margin:4px 0;padding-left:20px}li::marker{color:#8b7cff}
code{background:#8b7cff1a;padding:.1em .35em;border-radius:4px;font-size:.9em}
.links{font-size:14px;color:#5b6478}.mine{background:#f6f5ff;padding:8px 10px;border-radius:8px}a{color:#4f46e5}</style></head>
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
  const write = (text, { size = 11, style = 'normal', color = [15, 23, 42], gap = 4, indent = 0, bullet = false } = {}) => {
    doc.setFont('helvetica', style); doc.setFontSize(size); doc.setTextColor(...color);
    doc.splitTextToSize(latin(text), maxW - indent).forEach((line, i) => {
      if (y + size > H - M) { doc.addPage(); y = M; }
      if (bullet && i === 0) doc.text('•', M + indent - 10, y + size);
      doc.text(line, M + indent, y + size); y += size * 1.35;
    });
    y += gap;
  };
  write(`${topic.title}: interview questions & answers`, { size: 20, style: 'bold', gap: 2 });
  write(`Grow by jobbit.me  |  ${topic.repo}`, { size: 10, color: [91, 100, 120], gap: 14 });
  for (const it of topic.items.filter((i) => i.qa.length)) {
    y += 8;
    write(`${it.id === 'intro' ? '' : it.id + '  '}${it.title}`, { size: 15, style: 'bold', color: [79, 70, 229], gap: 6 });
    for (const q of it.qa) {
      write(q.q, { size: 11.5, style: 'bold', gap: 3 });
      for (const b of bullets(q.a)) write(b, { size: 10.5, gap: 1, indent: 14, bullet: true });
      const mine = state.answers[q.id]?.text;
      if (mine) write(`My answer: ${mine}`, { size: 10, style: 'italic', color: [91, 100, 120], gap: 2 });
      y += 8;
    }
  }
  doc.save(fileName(topic, 'pdf'));
}

// ---------- router ----------
async function route() {
  const m = location.hash.match(/^#\/t\/([\w-]+)/);
  try { m ? await topicView(m[1]) : await home(); }
  catch (e) { console.error(e); app.innerHTML = '<p style="padding:80px 0">Something went wrong loading this page. Please refresh.</p>'; }
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
route();
