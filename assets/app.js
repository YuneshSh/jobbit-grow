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
// Tiny markdown: `code` and **bold**
const md = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
const plain = (s) => String(s).replace(/`([^`]+)`/g, '$1').replace(/\*\*([^*]+)\*\*/g, '$1');
const cache = {};
async function getJSON(path) {
  if (!cache[path]) cache[path] = fetch(path).then((r) => { if (!r.ok) throw new Error(path); return r.json(); });
  return cache[path];
}

function stats(topic, state) {
  const items = topic.items.length;
  const done = topic.items.filter((i) => state.done[i.id]).length;
  const qs = topic.items.reduce((n, i) => n + i.qa.length, 0);
  const answered = topic.items.reduce((n, i) => n + i.qa.filter((q) => state.answers[q.id]?.revealed).length, 0);
  return { items, done, qs, answered, pct: items ? Math.round((done / items) * 100) : 0 };
}
function progressHTML(s) {
  return `<div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${s.pct}">
    <div class="bar"><i style="width:${s.pct}%"></i></div>
    <p><b>${s.pct}%</b> · ${s.done} of ${s.items} lessons completed · ${s.answered} of ${s.qs} questions answered</p></div>`;
}

// ---------- views ----------
async function home() {
  document.title = 'Grow by jobbit.me';
  const { topics } = await getJSON('topics/index.json');
  const cards = await Promise.all(topics.map(async (t) => {
    if (t.status !== 'live') return `<div class="card soon"><span class="tag">Coming soon</span><h2>${esc(t.title)}</h2><p class="muted">${esc(t.tagline)}</p></div>`;
    const topic = await getJSON(`topics/${t.id}.json`);
    return `<a class="card" href="#/t/${t.id}"><span class="tag">${esc(t.level || 'Topic')}</span>
      <h2 style="margin-top:10px">${esc(t.title)}</h2><p class="muted" style="margin:0">${esc(t.tagline)}</p>
      ${progressHTML(stats(topic, load(t.id)))}</a>`;
  }));
  app.innerHTML = `<h1>Grow your career, one skill at a time.</h1>
    <p class="lead">Pick something to study. Each topic has working code, short videos and interview questions you answer in your own words before seeing the model answer.</p>
    <div class="grid">${cards.join('')}</div>`;
}

async function topicView(id) {
  let topic;
  try { topic = await getJSON(`topics/${id}.json`); } catch { app.innerHTML = '<p>Topic not found. <a href="#/">Back to topics</a></p>'; return; }
  document.title = `${topic.title} · Grow by jobbit.me`;
  const state = load(id);
  const openId = sessionStorage.getItem(`grow:open:${id}`);

  const itemHTML = (it, n) => `
    <details class="card item ${state.done[it.id] ? 'done' : ''}" data-item="${it.id}" ${openId === it.id ? 'open' : ''}>
      <summary><span class="num">${it.id === 'intro' ? '★' : esc(it.id)}</span><h2>${esc(it.title)}</h2><span class="check" aria-label="${state.done[it.id] ? 'Completed' : 'Not completed'}">${state.done[it.id] ? '✓' : ''}</span></summary>
      <div class="body">
        <p style="margin:0">${md(it.summary)}</p>
        <div class="links">
          ${it.code.map((c) => `<a class="btn pill" href="${esc(c.url)}" target="_blank" rel="noopener">{ } ${esc(c.label)}</a>`).join('')}
          ${it.video ? `<a class="btn pill" href="${esc(it.video)}" target="_blank" rel="noopener">▶ Watch video</a>` : `<span class="btn pill off" title="Video is being published">▶ Video coming soon</span>`}
        </div>
        ${it.qa.length ? `<b>Questions (${it.qa.length})</b>` : ''}
        ${it.qa.map((q) => qHTML(q, state.answers[q.id])).join('')}
        <div class="mark-row"><button class="${state.done[it.id] ? '' : 'primary'}" data-toggle="${it.id}">${state.done[it.id] ? 'Mark as not done' : 'Mark lesson complete'}</button></div>
      </div>
    </details>`;

  app.innerHTML = `<a class="back" href="#/">← All topics</a>
    <h1>${esc(topic.title)}</h1><p class="lead">${esc(topic.tagline)} Code: <a href="${esc(topic.repo)}" target="_blank" rel="noopener">${esc(topic.repo.replace('https://', ''))}</a></p>
    <div class="card" id="prog">${progressHTML(stats(topic, state))}</div>
    <div class="toolbar">
      <button data-dl="html">⬇ Download Q&A (HTML)</button>
      <button data-dl="pdf">⬇ Download Q&A (PDF)</button>
      <button data-reset>Reset my progress</button>
    </div>
    ${topic.items.map(itemHTML).join('')}`;

  const refresh = () => { document.getElementById('prog').innerHTML = progressHTML(stats(topic, state)); };

  app.querySelectorAll('details.item').forEach((d) => d.addEventListener('toggle', () => {
    if (d.open) sessionStorage.setItem(`grow:open:${id}`, d.dataset.item);
  }));

  app.oninput = (e) => {
    const ta = e.target.closest('textarea[data-q]'); if (!ta) return;
    const qid = ta.dataset.q;
    state.answers[qid] = { ...(state.answers[qid] || {}), text: ta.value, ts: Date.now() };
    save(id, state);
    const btn = app.querySelector(`button[data-reveal="${qid}"]`);
    if (btn) btn.disabled = !ta.value.trim();
  };

  app.onclick = async (e) => {
    const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.reveal) {
      const qid = t.dataset.reveal;
      const a = state.answers[qid];
      if (!a?.text?.trim()) return;
      a.revealed = true; save(id, state);
      const q = topic.items.flatMap((i) => i.qa).find((x) => x.id === qid);
      const box = t.closest('.q');
      box.outerHTML = qHTML(q, a);
      refresh();
      const graded = await gradeAnswer({ topic: id, questionId: qid, question: q.q, modelAnswer: q.a, answer: a.text });
      if (graded) { a.grade = graded; save(id, state); app.querySelector(`.q[data-qbox="${qid}"]`).outerHTML = qHTML(q, a); }
    } else if (t.dataset.toggle) {
      const iid = t.dataset.toggle;
      state.done[iid] = !state.done[iid]; if (!state.done[iid]) delete state.done[iid];
      save(id, state);
      const d = t.closest('details');
      d.classList.toggle('done', !!state.done[iid]);
      const c = d.querySelector('.check'); c.textContent = state.done[iid] ? '✓' : '';
      t.textContent = state.done[iid] ? 'Mark as not done' : 'Mark lesson complete';
      t.classList.toggle('primary', !state.done[iid]);
      refresh();
    } else if (t.dataset.dl === 'html') {
      downloadHTML(topic, state);
    } else if (t.dataset.dl === 'pdf') {
      t.disabled = true; t.textContent = 'Preparing PDF…';
      try { await downloadPDF(topic, state); } catch (err) { console.error(err); }
      t.disabled = false; t.textContent = '⬇ Download Q&A (PDF)';
    } else if (t.hasAttribute('data-reset')) {
      t.textContent = 'Click again to confirm';
      if (t.dataset.armed) { try { localStorage.removeItem(key(id)); } catch {} topicView(id); }
      t.dataset.armed = '1';
    }
  };
}

function qHTML(q, a = {}) {
  const shown = a.revealed;
  return `<div class="q" data-qbox="${q.id}">
    <h3>${md(q.q)}</h3>
    <textarea data-q="${q.id}" placeholder="Type your answer in your own words…" aria-label="Your answer">${esc(a.text || '')}</textarea>
    ${shown ? `<div class="answer"><b class="label">Model answer</b>${md(q.a)}</div>
      ${a.grade ? `<div class="answer"><b class="label">Score ${esc(a.grade.score)}/10</b>${md(a.grade.feedback || '')}</div>` : ''}`
      : `<div class="row"><span class="hint">Write something first, then you can check the answer.</span>
         <button class="primary" data-reveal="${q.id}" ${a.text?.trim() ? '' : 'disabled'}>Show answer</button></div>`}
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
    ${it.qa.map((q) => `<div class="q"><h3>${md(q.q)}</h3><p>${md(q.a)}</p>
      ${state.answers[q.id]?.text ? `<p class="mine"><b>My answer:</b> ${esc(state.answers[q.id].text)}</p>` : ''}</div>`).join('')}
    </section>`).join('');
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(topic.title)} interview Q&amp;A · Grow by jobbit.me</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px;color:#14181f;background:#fff}
h1{margin:0 0 4px}h2{margin:32px 0 4px;border-bottom:2px solid #0f766e;padding-bottom:4px}h3{font-size:16px;margin:0 0 4px}
.q{margin:14px 0;padding:0 0 10px;border-bottom:1px solid #e3e6e8}code{background:#e3f3f1;padding:.1em .35em;border-radius:4px;font-size:.9em}
.links{font-size:14px;color:#5d6673}.mine{background:#f7f8f6;padding:8px 10px;border-radius:8px}a{color:#0f766e}</style></head>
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
  const write = (text, { size = 11, style = 'normal', color = [20, 24, 31], gap = 4 } = {}) => {
    doc.setFont('helvetica', style); doc.setFontSize(size); doc.setTextColor(...color);
    for (const line of doc.splitTextToSize(latin(text), maxW)) {
      if (y + size > H - M) { doc.addPage(); y = M; }
      doc.text(line, M, y + size); y += size * 1.35;
    }
    y += gap;
  };
  write(`${topic.title}: interview questions & answers`, { size: 20, style: 'bold', gap: 2 });
  write(`Grow by jobbit.me  |  ${topic.repo}`, { size: 10, color: [93, 102, 115], gap: 14 });
  for (const it of topic.items.filter((i) => i.qa.length)) {
    y += 8;
    write(`${it.id === 'intro' ? '' : it.id + '  '}${it.title}`, { size: 15, style: 'bold', color: [15, 118, 110], gap: 6 });
    for (const q of it.qa) {
      write(q.q, { size: 11.5, style: 'bold', gap: 2 });
      write(q.a, { size: 10.5, gap: 4 });
      const mine = state.answers[q.id]?.text;
      if (mine) write(`My answer: ${mine}`, { size: 10, style: 'italic', color: [93, 102, 115], gap: 4 });
      y += 6;
    }
  }
  doc.save(fileName(topic, 'pdf'));
}

// ---------- router ----------
async function route() {
  const m = location.hash.match(/^#\/t\/([\w-]+)/);
  try { m ? await topicView(m[1]) : await home(); }
  catch (e) { console.error(e); app.innerHTML = '<p>Something went wrong loading this page. Please refresh.</p>'; }
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
route();
