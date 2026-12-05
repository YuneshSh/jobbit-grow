// Lesson video player: YouTube first, our own copy on Cloudflare R2 as the fallback.
//
// Each lesson's video comes from topics/videos.json ({ file, youtube, live }) or, for older
// topics, from the lesson's own `video` link (YouTube only). The rules:
//   * Before the YouTube publish time (`live`), play the R2 copy and say when it premieres.
//   * After it, embed YouTube. If YouTube errors (private, removed, blocked, or the API does
//     not load), switch to the R2 copy and say so in a banner on the site.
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

function build() {
  if (dlg) return;
  dlg = document.createElement('dialog');
  dlg.id = 'player';
  dlg.className = 'player';
  dlg.setAttribute('aria-labelledby', 'player-title');
  dlg.innerHTML = `
    <div class="player-h"><h2 id="player-title"></h2><button type="button" class="player-x" aria-label="Close video" title="Close (Esc)">✕</button></div>
    <div class="player-stage"></div>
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
  dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); }); // click on the backdrop
  dlg.addEventListener('close', teardown);
}

function teardown() {
  session++;
  clearTimeout(timer);
  try { ytPlayer?.destroy(); } catch {}
  ytPlayer = null;
  stage.innerHTML = '';
}

function setBanner(text) { banner.hidden = !text; banner.textContent = text || ''; }

function playR2(v, reason, id) {
  if (id !== session) return;
  clearTimeout(timer);
  try { ytPlayer?.destroy(); } catch {}
  ytPlayer = null;
  stage.innerHTML = `<video controls playsinline autoplay preload="metadata" src="${esc(v.r2)}"></video>`;
  const video = stage.querySelector('video');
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

function playYouTube(v, id) {
  stage.innerHTML = '<div class="player-yt"></div>';
  setBanner('');
  extra.innerHTML = `<a class="btn sm" href="${esc(v.ytUrl)}" target="_blank" rel="noopener">Open on YouTube ↗</a>`;
  const fail = () => {
    if (id !== session) return;
    if (v.r2) playR2(v, 'fallback', id);
    else { stage.innerHTML = `<div class="player-msg">This video can't play here right now. <a href="${esc(v.ytUrl)}" target="_blank" rel="noopener">Try it on YouTube ↗</a></div>`; }
  };
  timer = setTimeout(fail, YT_TIMEOUT);
  loadYouTubeApi().then((YT) => {
    if (id !== session) return;
    ytPlayer = new YT.Player(stage.querySelector('.player-yt'), {
      videoId: v.yt,
      playerVars: { autoplay: 1, rel: 0, playsinline: 1, modestbranding: 1 },
      events: {
        onReady: () => clearTimeout(timer),
        onError: fail, // 2 bad id, 5 HTML5 error, 100 private/removed, 101/150/153 embedding blocked
      },
    });
  }, fail);
}

// Open the player for one lesson. v comes from videoFor().
export function openPlayer(lessonTitle, v, opts = {}) {
  build();
  if (opts.channel) channel = opts.channel;
  if (dlg.open) teardown();
  const id = ++session;
  title.textContent = lessonTitle;
  dlg.querySelector('.yt-sub').href = `${channel}?sub_confirmation=1`;
  dlg.showModal();
  if (isEarly(v)) playR2(v, v.yt ? 'early' : 'no-youtube', id);
  else playYouTube(v, id);
}

export const playerOpen = () => !!dlg?.open;
