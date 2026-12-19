#!/usr/bin/env python3
"""Phase 7: first impression (loader, staggered intro, slow turn, hint card).
Run from the project root:  python patch_phase7.py
Backs up each file to <name>.bakN, asserts every anchor exists exactly once,
writes nothing unless ALL anchors pass. Only ADDS ids/classes; renames nothing."""
import os, sys

def find(*cands):
    for c in cands:
        if os.path.isfile(c):
            return c
    sys.exit('Cannot find any of: ' + ', '.join(cands) + '  (run from V:\\Anatomy\\anatomy-viewer)')

def read(p):
    with open(p, 'r', encoding='utf-8', newline='') as f:
        return f.read()

def write(p, s):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

def backup(p, s):
    n = 1
    while os.path.exists(f'{p}.bak{n}'):
        n += 1
    write(f'{p}.bak{n}', s)
    return f'{p}.bak{n}'

def patch(path, pairs, marker='PHASE7'):
    s = read(path)
    if marker in s:
        sys.exit(f'{path}: already patched ({marker} found). Nothing done.')
    eol = '\r\n' if '\r\n' in s else '\n'
    fix = lambda t: t.replace('\r\n', '\n').replace('\n', eol)
    out = s
    for old, new in pairs:
        old, new = fix(old), fix(new)
        c = out.count(old)
        assert c == 1, f'{path}: anchor found {c}x (need 1): {old[:70]!r}'
        out = out.replace(old, new)
    return s, out

# ---------------------------------------------------------------- main.js
JS_HELPERS = r'''/* ---------- PHASE7 first impression: loader progress, intro turn, hint card ---------- */
const ldBar = $('#ldBar');
const loadProg = (p) => { if (ldBar) ldBar.style.transform = `scaleX(${Math.max(0.04, Math.min(1, p))})`; };
const fileProg = {};
function setFileProg(f, v) {
  fileProg[f] = Math.max(fileProg[f] || 0, v);
  loadProg(0.06 + 0.88 * Object.values(fileProg).reduce((a, b) => a + b, 0) / FILES.length);
}
const loadFile = (ld, f) => ld
  .loadAsync(`${BASE}models/${f}.glb`, (ev) => setFileProg(f, ev.lengthComputable && ev.total ? (ev.loaded / ev.total) * 0.95 : 0))
  .then((g) => { setFileProg(f, 1); return g; });

const SEEN_KEY = 'anatomy-explorer:intro-seen';
const seenIntro = () => { try { return localStorage.getItem(SEEN_KEY) === '1'; } catch (e) { return false; } };
const markSeen = () => { try { localStorage.setItem(SEEN_KEY, '1'); } catch (e) { /* storage blocked: just show it again next time */ } };
const _io = new THREE.Vector3(), _iy = new THREE.Vector3(0, 1, 0);

function showHint() {
  const card = $('#intro');
  if (!card) return;
  card.hidden = false;
  view.classList.add('tips');
  let closed = false;
  const onAny = (e) => { if (!card.contains(e.target)) close(); };
  function close() {
    if (closed) return;
    closed = true;
    markSeen();
    document.removeEventListener('pointerdown', onAny, true);
    document.removeEventListener('wheel', close, true);
    card.classList.add('out');
    setTimeout(() => { card.hidden = true; view.classList.remove('tips'); }, 220);
  }
  $('#introClose').addEventListener('click', close);
  setTimeout(() => { // give people time to read before any click elsewhere dismisses it
    if (closed) return;
    document.addEventListener('pointerdown', onAny, true);
    document.addEventListener('wheel', close, { capture: true, passive: true });
  }, 3500);
}

function introStart() {
  const root = document.documentElement;
  root.classList.remove('booting');
  root.classList.add('intro');
  if (!seenIntro()) showHint();
  if (reduceMotion.matches || !home) return;
  const off = home.pos.clone().sub(home.target), t0 = performance.now(), DUR = 2600;
  let live = true;
  const stop = () => { live = false; };
  ['pointerdown', 'wheel', 'keydown', 'touchstart'].forEach((t) => document.addEventListener(t, stop, { capture: true, once: true, passive: true }));
  const step = (now) => { // slow ease-out turn into the front view (same direction as the idle auto-rotate)
    if (!live) return;
    const p = Math.min(1, (now - t0) / DUR), k = 1 - Math.pow(1 - p, 3);
    camera.position.copy(home.target).add(_io.copy(off).multiplyScalar(1 + 0.14 * (1 - k)).applyAxisAngle(_iy, 0.9 * (1 - k)));
    if (p < 1) requestAnimationFrame(step);
  };
  step(t0);
}

async function init() {'''

JS_PAIRS = [
    ('async function init() {', JS_HELPERS),
    ('FILES.map((f) => loader.loadAsync(`${BASE}models/${f}.glb`))',
     'FILES.map((f) => loadFile(loader, f))'),
    ("$('#loading').classList.add('done');",
     "loadProg(1);\n  $('#loading').classList.add('done');\n  introStart();"),
    ("  const l = $('#loading');\n  l.textContent = 'Could not load the models or data. Check that public/models has the 3 body_*.glb files and public/data has index.json, then reload.';",
     "  if (window.__loadFail) window.__loadFail(err);\n  else $('#loading').textContent = 'Could not load the models or data: ' + (err && err.message ? err.message : err);"),
]

# ---------------------------------------------------------------- index.html
HTML_LOADING = r'''<div id="loading" role="status" aria-live="polite">
      <div class="ld-wrap">
        <span class="ld-label" id="ldText">Loading anatomy</span>
        <div class="ld-track"><i id="ldBar"></i></div>
        <p class="ld-err" id="ldErr" hidden></p>
        <button id="ldRetry" class="ld-btn" type="button" hidden>Reload</button>
      </div>
    </div>'''

HTML_CARD = r'''<section id="intro" class="intro-card" role="region" aria-label="Quick tips" hidden>
      <ol>
        <li><i class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v6h-6"/></svg></i><span><b>01</b>Drag to rotate</span></li>
        <li><i class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M11 8v6M8 11h6"/></svg></i><span><b>02</b><span class="t-fine">Scroll</span><span class="t-touch">Pinch</span> to zoom</span></li>
        <li><i class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="m4 4 7 16 2.5-6.5L20 11z"/></svg></i><span><b>03</b>Click anything</span></li>
      </ol>
      <button id="introClose" type="button">Got it</button>
    </section>
    <div id="tip" hidden></div>'''

HTML_SCRIPT = r'''<script>
    /* PHASE7: show real errors on the loading screen (also if main.js itself fails to load) */
    (function () {
      var d = document, r = d.documentElement;
      window.__loadFail = function (err) {
        var m = err && err.message ? err.message : String(err || 'Unknown error');
        var l = d.getElementById('loading');
        if (!l) return;
        l.classList.remove('done'); l.classList.add('failed');
        d.getElementById('ldText').textContent = 'Loading failed';
        var e = d.getElementById('ldErr');
        e.textContent = 'Could not load the models or data. Check that public/models has the body_*.glb files and public/data has index.json, then reload.\n\n' + m;
        e.hidden = false;
        var b = d.getElementById('ldRetry'); b.hidden = false; b.onclick = function () { location.reload(); };
      };
      function early(err) { if (r.classList.contains('booting')) window.__loadFail(err); }
      window.addEventListener('error', function (ev) {
        var t = ev.target;
        if (t && t.tagName === 'SCRIPT') early('Could not load ' + (t.src || 'a script'));
        else if (ev.error) early(ev.error);
      }, true);
      window.addEventListener('unhandledrejection', function (ev) { early(ev.reason); });
    })();
  </script>
  <script type="module" src="/src/main.js"></script>'''

HTML_PAIRS = [
    ('<meta name="theme-color" content="#050506">',
     '<meta name="theme-color" content="#050506">\n  <script>document.documentElement.classList.add(\'booting\')</script><!-- PHASE7 -->'),
    ('<div id="loading">Loading models…</div>', HTML_LOADING),
    ('<div id="tip" hidden></div>', HTML_CARD),
    ('<script type="module" src="/src/main.js"></script>', HTML_SCRIPT),
]

# ---------------------------------------------------------------- style.css (appended)
CSS = r'''

/* ===== PHASE7 first impression ===== */
:root { --intro-d: 160ms; }
[hidden] { display: none !important; }

/* loading screen: full-window black, thin cyan line, fades out when .done is added */
#loading { position: fixed; inset: 0; z-index: var(--z-loading); display: grid; place-items: center; padding: var(--sp-5);
  background: var(--bg); transition: opacity var(--dur-3) var(--ease-out), visibility 0s linear var(--dur-3); }
#loading.done { display: grid; opacity: 0; visibility: hidden; pointer-events: none; }
.ld-wrap { display: flex; flex-direction: column; align-items: center; gap: var(--sp-4); max-width: 52ch; text-align: center; }
.ld-label { font-family: var(--font-mono); font-size: var(--fs-3); letter-spacing: .1em; text-transform: uppercase; color: var(--text-2);
  animation: ld-pulse 2s ease-in-out infinite; }
.ld-track { width: min(180px, 52vw); height: 2px; border-radius: var(--r-pill); background: var(--border); overflow: hidden; }
.ld-track i { display: block; width: 100%; height: 100%; background: var(--cyan); transform: scaleX(.04); transform-origin: left center;
  transition: transform var(--dur-3) var(--ease-out); }
.ld-err { margin: 0; white-space: pre-line; font-size: var(--fs-3); line-height: 1.6; color: var(--text-2); }
.ld-btn { padding: var(--sp-2) var(--sp-4); min-height: 36px; border: 1px solid var(--border-strong); border-radius: var(--r-1);
  background: var(--surface-2); color: var(--text); font-size: var(--fs-3); font-weight: 500; cursor: pointer;
  transition: color var(--dur-2) var(--ease-out), border-color var(--dur-2) var(--ease-out); }
.ld-btn:hover { color: var(--cyan); border-color: var(--cyan-line); }
.ld-btn:focus-visible, .intro-card button:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
#loading.failed .ld-label { color: var(--insert-c); animation: none; }
#loading.failed .ld-track i { background: var(--insert-c); transform: scaleX(1) !important; }
@keyframes ld-pulse { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }

/* intro: UI is held back while booting, then fades in staggered */
html.booting .bar, html.booting .controls, html.booting .hint, html.booting #panel { animation: none; opacity: 0; }
html.intro .bar      { animation: ui-in var(--dur-3) var(--ease-out) calc(var(--intro-d) + 0ms) both; }
html.intro .controls { animation: ui-in var(--dur-3) var(--ease-out) calc(var(--intro-d) + 120ms) both; }
html.intro #panel    { animation: ui-in var(--dur-3) var(--ease-out) calc(var(--intro-d) + 240ms) both; }
html.intro .hint     { animation: ui-in var(--dur-3) var(--ease-out) calc(var(--intro-d) + 360ms) both; }
#view.tips .hint { animation: none; opacity: 0; } /* the card says the same thing; the line fades back after it closes */

/* 3-step hint card */
.intro-card { position: absolute; left: 0; right: 0; bottom: var(--sp-5); margin-inline: auto; z-index: 14;
  width: min(540px, calc(100% - 32px)); display: flex; align-items: center; gap: var(--sp-4); padding: var(--sp-3) var(--sp-3) var(--sp-3) var(--sp-4);
  background: rgba(11, 11, 13, .82); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
  border: 1px solid var(--border); border-radius: var(--r-3); box-shadow: var(--shadow-3);
  animation: ui-in var(--dur-3) var(--ease-out) 1100ms both; }
.intro-card.out { animation: intro-out var(--dur-2) var(--ease-out) both; }
.intro-card ol { flex: 1; display: flex; gap: var(--sp-4); margin: 0; padding: 0; list-style: none; }
.intro-card li { display: flex; align-items: center; gap: var(--sp-2); font-size: var(--fs-3); color: var(--text); white-space: nowrap;
  opacity: .5; animation: step-hl 4.5s var(--ease-inout) infinite; }
.intro-card li:nth-child(2) { animation-delay: 1.5s; }
.intro-card li:nth-child(3) { animation-delay: 3s; }
.intro-card li > span b { margin-right: var(--sp-2); font: 500 var(--fs-1) var(--font-mono); letter-spacing: .08em; color: var(--text-3); }
.intro-card .ic { display: grid; place-items: center; width: 28px; height: 28px; flex: none; border: 1px solid var(--border); border-radius: var(--r-1);
  background: var(--surface-2); color: var(--text-3); animation: step-ic 4.5s var(--ease-inout) infinite; }
.intro-card li:nth-child(2) .ic { animation-delay: 1.5s; }
.intro-card li:nth-child(3) .ic { animation-delay: 3s; }
.intro-card button { flex: none; min-height: 36px; padding: 0 var(--sp-4); border: 0; border-radius: var(--r-1); background: var(--cyan); color: var(--on-cyan);
  font-size: var(--fs-3); font-weight: 600; cursor: pointer; transition: background-color var(--dur-2) var(--ease-out); }
.intro-card button:hover { background: var(--cyan-hover); }
.t-touch { display: none; }
@media (hover: none) { .t-fine { display: none; } .t-touch { display: inline; } .intro-card button { min-height: 44px; } }
@media (max-width: 760px) {
  .intro-card { bottom: auto; top: 64px; flex-direction: column; align-items: stretch; gap: var(--sp-3); padding: var(--sp-3); }
  .intro-card ol { flex-direction: column; gap: var(--sp-2); }
}
@keyframes intro-out { to { opacity: 0; transform: translateY(6px); } }
@keyframes step-hl { 0%, 100% { opacity: .5; } 8%, 28% { opacity: 1; } 36% { opacity: .5; } }
@keyframes step-ic { 0%, 100% { color: var(--text-3); border-color: var(--border); } 8%, 28% { color: var(--cyan); border-color: var(--cyan-line); } 36% { color: var(--text-3); border-color: var(--border); } }
'''

def main():
    js = find('src/main.js', 'main.js')
    html = find('index.html')
    css = find('src/style.css', 'style.css')

    jo, jn = patch(js, JS_PAIRS)
    ho, hn = patch(html, HTML_PAIRS)
    co = read(css)
    if 'PHASE7' in co:
        sys.exit(f'{css}: already patched.')
    eol = '\r\n' if '\r\n' in co else '\n'
    cn = co.rstrip() + CSS.replace('\n', eol)

    for p, o, n in ((js, jo, jn), (html, ho, hn), (css, co, cn)):
        b = backup(p, o)
        write(p, n)
        print(f'patched {p}  (backup: {b})')
    print('Done. Run: npm run dev')

if __name__ == '__main__':
    main()
