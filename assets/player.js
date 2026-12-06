// Lesson video player: YouTube first, our own copy on Cloudflare R2 as the fallback.
//
// Each lesson's video comes from topics/videos.json ({ file, youtube, live }) or, for older
// topics, from the lesson's own `video` link (YouTube only). The rules:
//   * If the lesson has a YouTube link, always try YouTube first. Unlisted videos embed fine,
//     so they play from YouTube even before their publish time (`live`).
//   * If YouTube errors (scheduled videos are private until they publish, or removed, blocked,
//     or the API does not load), switch to the R2 copy. Before `live` the banner says when it
//     premieres; after it, the banner says YouTube isn't available right now.
//   * No YouTube link yet: play the R2 copy.
//   * No R2 copy and no YouTube link yet: the lesson shows "Video coming soon".

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const YT_TIMEOUT = 9000; // ms to wait for the YouTube player before falling back

// "https://youtu.be/ID", "https://www.youtube.com/watch?v=ID", ".../embed/ID" or a bare ID.
export function youtubeId(s) {
  if (!s) return null;
  const m = String(s).match(/(?:youtu\.be\/|[?&]v=|\/embed\/|\/shorts\/|\/live\/)([\w-]{11})/);
  if (m) return m[1];
  return /^[\w-]{11}$/.test(s) ? s : null;
}

// Combine a lesson with its entry in videos.json. Returns null when there is nothing to play.
export function videoFor(vids, topicId, item) {
  const e = vids?.topics?.[topicId]?.[item.id] || {};
  const ytUrl = e.youtube || item.video || null;
  const yt = youtubeId(ytUrl);
  const base = (vids?.r2Base || '').replace(/\/+$/, '');
  const r2 = e.file && base ? `${base}/${e.file.split('/').map(encodeURIComponent).join('/')}` : null;
  const t = e.live ? Date.parse(e.live) : NaN;
  const live = Number.isNaN(t) ? null : t;
  if (!yt && !r2) return null;
  return { yt, ytUrl: yt ? `https://youtu.be/${yt}` : null, r2, live };
}

export const isEarly = (v) => !!(v && v.r2 && (!v.yt || (v.live && Date.now() < v.live)));
// The YouTube link is only useful to share once the video is public.
export const publicYouTube = (v) => (v && v.yt && !(v.live && Date.now() < v.live) ? v.ytUrl : null);

const when = (ms) => new Intl.DateTimeFormat(undefined, {
  weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', timeZoneName: 'short',
}).format(new Date(ms));

// ---------- YouTube IFrame API (loaded once, on first use) ----------
let ytApi;
function loadYouTubeApi() {
  if (window.YT?.Player) return Promise.resolve(window.YT);
  if (!ytApi) {
    ytApi = new Promise((resolve, reject) => {
      const prev = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = () => { prev?.(); resolve(window.YT); };
      const s = document.createElement('script');
      s.src = 'https://www.youtube.com/iframe_api';
      s.onerror = () => { ytApi = null; reject(new Error('YouTube API blocked')); };
      document.head.appendChild(s);
    });
  }
  return ytApi;
}

// ---------- the dialog ----------
let dlg, stage, banner, title, extra, ytPlayer, timer, channel = 'https://www.youtube.com/@howitclicks-by';
let session = 0; // bumps on every open/close so late callbacks from an old video do nothing

// ---------- layouts: pop-up (default), side by side, mini ----------
// Switching layout never rebuilds the player, so the video keeps playing.
// On phones "side by side" pins the player to the top of the page instead.
const MODES = ['modal', 'side', 'mini'];
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
};
let mode = MODES.includes(store.get('grow-player-mode', 'modal')) ? store.get('grow-player-mode', 'modal') : 'modal';
let miniPos = null;
let playing = null; // { key, kind: 'r2' | 'yt' } of the video in the player
let skipClose = 0; // 'close' events caused by a layout switch (they fire later, as a task)
const phone = matchMedia('(max-width: 760px)');
const clamp = (n, a, b) => Math.min(Math.max(n, a), b);
const ICONS = {
  modal: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="3" width="16" height="14" rx="2"/><rect x="5.5" y="6.5" width="9" height="7" rx="1" fill="currentColor" stroke="none"/></svg>',
  side: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="3" width="16" height="14" rx="2"/><rect x="11" y="3" width="7" height="14" rx="1" fill="currentColor" stroke="none"/></svg>',
  mini: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="3" width="16" height="14" rx="2"/><rect x="10.5" y="10.5" width="6" height="5" rx="1" fill="currentColor" stroke="none"/></svg>',
};
const LABELS = { modal: 'Pop-up', side: 'Side by side', mini: 'Mini player' };

function build() {
  if (dlg) return;
  dlg = document.createElement('dialog');
  dlg.id = 'player';
  dlg.className = 'player';
  dlg.setAttribute('aria-labelledby', 'player-title');
  dlg.innerHTML = `
    <div class="player-grip" title="Drag to resize" aria-hidden="true"></div>
    <div class="player-h"><h2 id="player-title"></h2>
      <div class="player-modes" role="group" aria-label="Player layout">${MODES.map((m) => `<button type="button" data-mode="${m}" aria-label="${LABELS[m]}" title="${LABELS[m]}">${ICONS[m]}</button>`).join('')}</div>
      <button type="button" class="player-x" aria-label="Close video" title="Close">✕</button>
      <div class="player-tip" role="note" hidden><b>New: study while you watch.</b> Use <b>Side by side</b> to keep the questions next to the video, or the <b>Mini player</b> to float it in a corner. <button type="button" class="btn sm primary" data-tip-ok>Got it</button></div></div>
    <div class="player-stage"></div>
    <div class="player-corner" title="Drag to resize" aria-hidden="true"></div>
    <p class="player-banner" role="status" hidden></p>
    <div class="player-foot">
      <p class="sub-line">Enjoying the lessons? Subscribe to <b>How It Clicks</b> on YouTube so you never miss a new one.</p>
      <div class="player-links"><span class="player-extra"></span><a class="btn sm yt-sub" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8Z"/><path fill="#e62117" d="m9.8 15.1 5.8-3.1-5.8-3.1z"/></svg>Subscribe</a></div>
    </div>`;
  document.body.appendChild(dlg);
  stage = dlg.querySelector('.player-stage');
  banner = dlg.querySelector('.player-banner');
  title = dlg.querySelector('#player-title');
  extra = dlg.querySelector('.player-extra');
  dlg.querySelector('.player-x').addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', (e) => { if (mode === 'modal' && e.target === dlg) dlg.close(); }); // click on the backdrop
  dlg.addEventListener('close', () => { if (skipClose) { skipClose--; return; } teardown(); document.body.classList.remove('player-side', 'player-top', 'player-narrow'); });
  dlg.querySelector('.player-modes').addEventListener('click', (e) => { const b = e.target.closest('[data-mode]'); if (b) { hideTip(); setMode(b.dataset.mode); } });
  dlg.querySelector('[data-tip-ok]').addEventListener('click', hideTip);
  dragSideGrip(); dragMini(); resizeMini();
  phone.addEventListener('change', () => dlg.open && layout());
  addEventListener('resize', () => dlg.open && layout());
  new ResizeObserver(() => {
    if (!dlg.open) return;
    if (mode === 'side' && phone.matches) document.body.style.setProperty('--ph', `${dlg.offsetHeight}px`);
    if (mode === 'mini' && !dlg.classList.contains('dragging')) miniPos = placeMini(miniPos); // keep it on screen as the banner appears
  }).observe(dlg);
}

// One-time hint that points at the layout buttons.
function hideTip() { dlg.querySelector('.player-tip').hidden = true; store.set('grow-player-tip', 1); }
function maybeTip() { if (!store.get('grow-player-tip', 0) && mode === 'modal') dlg.querySelector('.player-tip').hidden = false; }

// Put the dialog in the right layer for the mode without touching the video inside it.
function setMode(m) {
  mode = m; store.set('grow-player-mode', m);
  if (dlg.open && (m === 'modal') !== dlg.matches(':modal')) {
    skipClose++; dlg.close(); m === 'modal' ? dlg.showModal() : dlg.show();
  }
  layout();
}

function layout() {
  const side = mode === 'side', top = side && phone.matches;
  dlg.classList.toggle('mode-modal', mode === 'modal');
  dlg.classList.toggle('mode-side', side && !top);
  dlg.classList.toggle('mode-top', top);
  dlg.classList.toggle('mode-mini', mode === 'mini');
  dlg.querySelectorAll('[data-mode]').forEach((b) => {
    b.setAttribute('aria-pressed', String(b.dataset.mode === mode));
    if (b.dataset.mode === 'side') { const t = phone.matches ? 'Pin to top' : 'Side by side'; b.title = t; b.setAttribute('aria-label', t); }
  });
  const body = document.body.classList;
  body.toggle('player-side', side && !top);
  body.toggle('player-top', top);
  if (side && !top) {
    const w = clamp(store.get('grow-player-pw', Math.round(innerWidth * 0.42)), 340, innerWidth * 0.7);
    document.body.style.setProperty('--pw', `${w}px`);
    body.toggle('player-narrow', innerWidth - w < 1020); // hide the lesson outline when space is tight
  } else body.remove('player-narrow');
  if (top) document.body.style.setProperty('--ph', `${dlg.offsetHeight}px`);
  if (mode === 'mini') miniPos = placeMini(store.get('grow-player-mini', null));
}

// Mini player position and size: { x, y, w } in px, kept inside the window.
function placeMini(p) {
  const w = clamp(p?.w ?? 380, 260, Math.min(760, innerWidth - 16));
  dlg.style.setProperty('--mw', `${w}px`);
  const h = dlg.offsetHeight || w * 0.75;
  const x = clamp(p?.x ?? innerWidth - w - 20, 8, innerWidth - w - 8);
  const y = clamp(p?.y ?? innerHeight - h - 20, 8, Math.max(8, innerHeight - h - 8));
  dlg.style.setProperty('--mx', `${x}px`); dlg.style.setProperty('--my', `${y}px`);
  return { x, y, w };
}

// Pointer drag helper; the video can't swallow the pointer while dragging.
function onDrag(el, start, move, end) {
  el.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || !start(e)) return;
    e.preventDefault(); el.setPointerCapture(e.pointerId); dlg.classList.add('dragging');
    const mv = (ev) => move(ev);
    const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up); dlg.classList.remove('dragging'); end?.(); };
    el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  });
}
function dragSideGrip() {
  const grip = dlg.querySelector('.player-grip'); let w;
  onDrag(grip, () => mode === 'side' && !phone.matches, (e) => {
    w = clamp(innerWidth - e.clientX, 340, innerWidth * 0.7);
    document.body.style.setProperty('--pw', `${w}px`);
    document.body.classList.toggle('player-narrow', innerWidth - w < 1020);
  }, () => w && store.set('grow-player-pw', Math.round(w)));
}
function dragMini() {
  const head = dlg.querySelector('.player-h'); let s, p;
  onDrag(head, (e) => {
    if (mode !== 'mini' || e.target.closest('button')) return false;
    const r = dlg.getBoundingClientRect(); s = { dx: e.clientX - r.left, dy: e.clientY - r.top, w: r.width }; return true;
  }, (e) => { miniPos = p = placeMini({ x: e.clientX - s.dx, y: e.clientY - s.dy, w: s.w }); }, () => p && store.set('grow-player-mini', p));
}
function resizeMini() {
  const corner = dlg.querySelector('.player-corner'); let s, p;
  onDrag(corner, (e) => {
    if (mode !== 'mini') return false;
    const r = dlg.getBoundingClientRect(); s = { x: r.left, y: r.top, w: r.width, cx: e.clientX }; return true;
  }, (e) => { miniPos = p = placeMini({ x: s.x, y: s.y, w: s.w + e.clientX - s.cx }); }, () => p && store.set('grow-player-mini', p));
}

function teardown() {
  session++;
  clearTimeout(timer);
  try { ytPlayer?.destroy(); } catch {}
  ytPlayer = null; playing = null;
  stage.innerHTML = '';
}

function setBanner(text) { banner.hidden = !text; banner.textContent = text || ''; }

function playR2(v, reason, id, start = 0) {
  if (id !== session) return;
  clearTimeout(timer);
  try { ytPlayer?.destroy(); } catch {}
  ytPlayer = null;
  stage.innerHTML = `<video controls playsinline autoplay preload="metadata" src="${esc(v.r2)}${start ? `#t=${start}` : ''}"></video>`;
  const video = stage.querySelector('video');
  playing = { key: vkey(v), kind: 'r2' };
  if (start) video.addEventListener('loadedmetadata', () => { if (video.currentTime < start - 1) video.currentTime = start; }, { once: true });
  video.addEventListener('error', () => {
    if (id !== session) return;
    stage.innerHTML = '<div class="player-msg">This video could not load right now. Please try again in a little while.</div>';
    setBanner('');
  });
  const early = v.live && Date.now() < v.live;
  if (early) setBanner(`Early access: this video premieres on YouTube on ${when(v.live)}. You're watching it here first.`);
  else if (reason === 'no-youtube') setBanner("Coming to YouTube soon. You're watching it here first.");
  else setBanner("YouTube isn't available for this video right now, so you're watching our own copy.");
  extra.innerHTML = '';
}

function playYouTube(v, id, start = 0) {
  playing = { key: vkey(v), kind: 'yt' };
  stage.innerHTML = '<div class="player-yt"></div>';
  const early = v.live && Date.now() < v.live;
  // Unlisted before its premiere: play it, but don't hand out the link yet.
  setBanner(early ? `Early access: this video premieres on YouTube on ${when(v.live)}. You're watching it here first.` : '');
  extra.innerHTML = early ? '' : `<a class="btn sm" href="${esc(v.ytUrl)}" target="_blank" rel="noopener">Open on YouTube ↗</a>`;
  const fail = () => {
    if (id !== session) return;
    if (v.r2) playR2(v, 'fallback', id, start);
    else { stage.innerHTML = `<div class="player-msg">This video can't play here right now. <a href="${esc(v.ytUrl)}" target="_blank" rel="noopener">Try it on YouTube ↗</a></div>`; }
  };
  timer = setTimeout(fail, YT_TIMEOUT);
  loadYouTubeApi().then((YT) => {
    if (id !== session) return;
    ytPlayer = new YT.Player(stage.querySelector('.player-yt'), {
      videoId: v.yt,
      playerVars: { autoplay: 1, rel: 0, playsinline: 1, modestbranding: 1, start: Math.floor(start) },
      events: {
        onReady: () => clearTimeout(timer),
        onError: fail, // 2 bad id, 5 HTML5 error, 100 private/removed, 101/150/153 embedding blocked
      },
    });
  }, fail);
}

const vkey = (v) => v.r2 || v.yt;

// Jump within the video that is already playing.
function seek(sec) {
  if (playing?.kind === 'r2') { const vid = stage.querySelector('video'); if (vid) { vid.currentTime = sec; vid.play().catch(() => {}); return true; } }
  if (playing?.kind === 'yt' && ytPlayer?.seekTo) { ytPlayer.seekTo(sec, true); ytPlayer.playVideo?.(); return true; }
  return false;
}

// Open the player for one lesson. v comes from videoFor(). opts.start = seconds to start at.
export function openPlayer(lessonTitle, v, opts = {}) {
  build();
  if (opts.channel) channel = opts.channel;
  const start = Math.max(0, +opts.start || 0);
  if (dlg.open && playing?.key === vkey(v) && opts.start != null && seek(start)) return;
  if (dlg.open) teardown();
  const id = ++session;
  title.textContent = lessonTitle;
  dlg.querySelector('.yt-sub').href = `${channel}?sub_confirmation=1`;
  if (!dlg.open) { mode === 'modal' ? dlg.showModal() : dlg.show(); layout(); maybeTip(); }
  if (v.yt) playYouTube(v, id, start); // YouTube first; falls back to R2 on error
  else playR2(v, 'no-youtube', id, start);
}

// True while the blurred pop-up is open (it owns the keyboard); side and mini leave the page usable.
export const playerOpen = () => !!dlg?.open && mode === 'modal';
