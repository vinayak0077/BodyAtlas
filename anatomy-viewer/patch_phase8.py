"""Phase 8 patch: responsive + a11y. Run from the project folder: python patch_phase8.py
Backs up main.js -> main.js.bakN, style.css -> style.css.bakN, index.html -> index.html.bakN.
Every anchor must exist exactly once, otherwise nothing is changed."""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
P_HTML = os.path.join(ROOT, 'index.html')
P_JS = os.path.join(ROOT, 'src', 'main.js')
P_CSS = os.path.join(ROOT, 'src', 'style.css')


def rd(p):
    with open(p, encoding='utf-8', newline='') as f:
        return f.read()


def wr(p, s):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)


def backup(p, s):
    n = 1
    while os.path.exists(f'{p}.bak{n}'):
        n += 1
    wr(f'{p}.bak{n}', s)
    return f'{os.path.basename(p)}.bak{n}'


def apply(s, pairs, name):
    for a, b in pairs:
        c = s.count(a)
        assert c == 1, f'{name}: anchor found {c} times (need 1): {a[:70]}'
        s = s.replace(a, b)
    return s


# ---------------- index.html ----------------
html_pairs = [
    ('<meta name="viewport" content="width=device-width, initial-scale=1">',
     '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'),
    ('<div class="controls">', '<div class="controls" role="region" aria-label="Layer controls">'),
    ('<span id="lvlName"></span>', '<span id="lvlName" aria-live="polite"></span>'),
    ('<p id="lvlNote"></p>',
     '<p id="lvlNote"></p>\n        <button id="ctlMore" type="button" aria-expanded="false" aria-label="Layer options">'
     '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true">'
     '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg></button>'),
    ('<aside id="panel" aria-live="polite">', '<aside id="panel" aria-live="polite" aria-label="Structure details">'),
]

# ---------------- main.js ----------------
JS_BLOCK = r'''/* ---------- PHASE8: mobile bottom sheet + layer options ---------- */
const mqM = window.matchMedia('(max-width: 767.98px)');
const sheetEl = $('#panel');
const SHEET_PEEK = 88;
let sheetPos = 'peek', sheetDrag = null, sheetMoved = false;
const sheetGrip = el('button', 'sheet-grip');
sheetGrip.type = 'button';
sheetGrip.id = 'sheetGrip';
sheetGrip.setAttribute('aria-label', 'Resize details panel');
sheetGrip.setAttribute('aria-expanded', 'false');
sheetGrip.append(el('i'));
sheetEl.prepend(sheetGrip);
const SHEET_ORDER = ['peek', 'half', 'full'];
const sheetSnap = () => { const H = sheetEl.offsetHeight; return { peek: Math.max(0, H - SHEET_PEEK), half: Math.max(0, H - innerHeight * 0.46), full: 0 }; };
function sheetSet(pos) {
  sheetPos = pos;
  sheetEl.dataset.sheet = pos;
  sheetGrip.setAttribute('aria-expanded', String(pos !== 'peek'));
  sheetEl.style.setProperty('--sy', sheetSnap()[pos] + 'px');
}
function sheetAuto(id) { if (mqM.matches) sheetSet(id ? 'half' : 'peek'); }
const sheetY = () => parseFloat(sheetEl.style.getPropertyValue('--sy')) || 0;
sheetGrip.addEventListener('pointerdown', (e) => {
  sheetGrip.setPointerCapture(e.pointerId);
  sheetDrag = { y: e.clientY, s: sheetY(), t: e.timeStamp, moved: 0 };
  sheetMoved = false;
  sheetEl.classList.add('dragging');
});
sheetGrip.addEventListener('pointermove', (e) => {
  if (!sheetDrag) return;
  const dy = e.clientY - sheetDrag.y;
  sheetDrag.moved = Math.max(sheetDrag.moved, Math.abs(dy));
  sheetEl.style.setProperty('--sy', Math.min(sheetSnap().peek, Math.max(0, sheetDrag.s + dy)) + 'px');
});
const sheetEnd = (e) => {
  if (!sheetDrag) return;
  const d = sheetDrag;
  sheetDrag = null;
  sheetEl.classList.remove('dragging');
  if (d.moved < 6) return;
  sheetMoved = true;
  const snap = sheetSnap(), v = (e.clientY - d.y) / Math.max(1, e.timeStamp - d.t), aim = sheetY() + v * 180;
  sheetSet(SHEET_ORDER.reduce((a, b) => (Math.abs(snap[b] - aim) < Math.abs(snap[a] - aim) ? b : a)));
};
sheetGrip.addEventListener('pointerup', sheetEnd);
sheetGrip.addEventListener('pointercancel', sheetEnd);
sheetGrip.addEventListener('click', () => {
  if (sheetMoved) { sheetMoved = false; return; }
  sheetSet(sheetPos === 'peek' ? 'half' : sheetPos === 'half' ? 'full' : 'peek');
});
sheetGrip.addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
  e.preventDefault(); e.stopPropagation(); // do not also change the layer
  const i = SHEET_ORDER.indexOf(sheetPos) + (e.key === 'ArrowUp' ? 1 : -1);
  sheetSet(SHEET_ORDER[Math.min(2, Math.max(0, i))]);
});
new ResizeObserver(() => { if (!sheetDrag) sheetSet(sheetPos); }).observe(sheetEl);
sheetSet('peek');

const ctlBox = $('.controls'), ctlMore = $('#ctlMore');
ctlMore.addEventListener('click', () => {
  const on = ctlBox.classList.toggle('open');
  ctlMore.setAttribute('aria-expanded', String(on));
});
function stopReveal() {
  if (!mqM.matches) return;
  const b = document.querySelector('.stop[aria-pressed="true"]');
  if (b) b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reduceMotion.matches ? 'auto' : 'smooth' });
}

/* ---------- render loop ---------- */'''

js_pairs = [
    ('controls.enableDamping = true;',
     "controls.enableDamping = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;"),
    ('const cv = renderer.domElement;',
     "const cv = renderer.domElement;\n"
     "cv.setAttribute('role', 'img');\n"
     "cv.setAttribute('aria-label', 'Interactive 3D human body. Use the layer list and search to explore structures.');"),
    ("if (!id) return renderEmpty();",
     "if (!id) { sheetAuto(null); return renderEmpty(); }\n  sheetAuto(id);"),
    (".forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.l === l)));",
     ".forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.l === l)));\n  stopReveal();"),
    ("palBtn.type = 'button'; palBtn.title = 'Search (Ctrl+K or /)';",
     "palBtn.type = 'button'; palBtn.title = 'Search (Ctrl+K or /)'; palBtn.setAttribute('aria-label', 'Search anatomy');"),
    ('/* ---------- render loop ---------- */', JS_BLOCK),
]

# ---------------- style.css (appended) ----------------
CSS_MARK = '/* ===== PHASE8 responsive + a11y ===== */'
CSS_BLOCK = r'''

/* ===== PHASE8 responsive + a11y ===== */
/* contrast: text-3 raised so it keeps >= 4.5:1 on surface-1/2/3 (old #7c7c86 was 4.3:1 on surface-3) */
:root { --text-3: #8a8a94; }

/* focus rings */
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
.iso:has(input:focus-visible) { outline: 2px solid var(--cyan); outline-offset: 2px; border-radius: var(--r-1); }
.iso input:focus-visible { outline: none; box-shadow: var(--ring); }
.chip:focus-visible, .bchip:focus-visible, .close:focus-visible, #home:focus-visible, .bc-reset:focus-visible,
.credits-pop summary:focus-visible, .stop:focus-visible, #ctlMore:focus-visible, .sheet-grip:focus-visible { box-shadow: var(--ring); }
details.card > summary:focus-visible { outline-offset: -2px; border-radius: var(--r-3); }

/* new elements: hidden on desktop */
#ctlMore, .sheet-grip { display: none; }
.intro-card li { opacity: .72; }
@keyframes step-hl { 0%, 100% { opacity: .72; } 8%, 28% { opacity: 1; } 36% { opacity: .72; } }

/* reduced motion: no idle rotate (JS), no big transitions or loops */
@media (prefers-reduced-motion: reduce) {
  #panel, .pi, .cine, .intro-card, .controls, .bar { animation: none !important; transition: none !important; }
  .cine, #stops::after, .empty-ico { animation: none !important; }
  .intro-card li, .intro-card .ic { animation: none !important; opacity: 1; }
  .close:hover, .chip:hover:not(:disabled) { transform: none; }
}

/* ---------- phone / small tablet ---------- */
@media (max-width: 767.98px) {
  #app { grid-template-columns: 1fr; grid-template-rows: minmax(0, 1fr); }
  .hint { display: none; }

  /* top bar: search becomes an icon */
  .bar { height: 56px; padding: 0 var(--sp-3); }
  .search { flex: none; width: 44px; margin-left: auto; }
  .cmdk-btn { width: 44px; height: 44px; padding: 0; justify-content: center; }
  .cmdk-btn span, .cmdk-btn kbd { display: none; }
  .cmdk-btn svg { width: 18px; height: 18px; }
  .credits-pop summary { min-height: 44px; display: flex; align-items: center; }

  /* layer rail -> bottom bar (sits above the sheet's peek) */
  .controls { top: auto; bottom: calc(88px + var(--sp-2)); left: var(--sp-3); right: var(--sp-3); width: auto; max-height: calc(100dvh - 170px);
    display: flex; flex-wrap: wrap; align-items: center; padding: var(--sp-2); gap: 0; }
  .controls > .lvl-head { order: 1; width: 100%; padding: 0 var(--sp-2); }
  .controls > .iso { order: 2; width: 100%; min-height: 44px; padding: 0 var(--sp-2); }
  .controls > #lvlNote { order: 4; width: 100%; padding: 0 var(--sp-2); }
  .controls > #stops { order: 5; flex: 1 1 0; min-width: 0; flex-direction: row; padding: 0; margin: 0; overflow-x: auto; scroll-snap-type: x proximity; scrollbar-width: none; }
  .controls > #ctlMore { order: 6; }
  .controls:not(.open) > .lvl-head, .controls:not(.open) > .iso, .controls:not(.open) > #lvlNote { display: none; }
  #stops::-webkit-scrollbar { display: none; }
  #stops::before, #stops::after { display: none; }
  .stop { flex: 0 0 auto; width: auto; height: 44px; padding: 0 var(--sp-3); white-space: nowrap; scroll-snap-align: center; border-radius: var(--r-1); }
  .stop::before { position: static; flex: none; margin: 0 var(--sp-2) 0 0; }
  .stop[aria-pressed="true"] { text-indent: 0; box-shadow: inset 0 -2px 0 var(--cyan); }
  #ctlMore { display: grid; place-items: center; flex: none; width: 44px; height: 44px; margin-left: var(--sp-1); border: 1px solid var(--border-strong);
    border-radius: var(--r-1); background: transparent; color: var(--text-2); cursor: pointer; }
  #ctlMore[aria-expanded="true"] { color: var(--cyan); border-color: var(--cyan-line); }
  #home { min-height: 44px; min-width: 44px; padding: 0 var(--sp-3); }

  /* info panel -> draggable bottom sheet (JS sets --sy) */
  html #panel, html.intro #panel, html.booting #panel { animation: none; }
  #panel { position: fixed; left: 0; right: 0; bottom: 0; top: auto; height: 86dvh; z-index: var(--z-panel);
    border-left: 0; border-top: 1px solid var(--border-strong); border-radius: var(--r-3) var(--r-3) 0 0;
    transform: translateY(var(--sy, calc(100% - 88px))); transition: transform var(--dur-3) var(--ease-out);
    overscroll-behavior: contain; padding-bottom: env(safe-area-inset-bottom); }
  #panel.dragging { transition: none; }
  #info { padding-bottom: var(--sy, 0px); }
  .sheet-grip { position: sticky; top: 0; z-index: 3; display: grid; place-items: center; width: 100%; height: 44px; padding: 0; border: 0;
    background: var(--surface-1); border-radius: var(--r-3) var(--r-3) 0 0; cursor: grab; touch-action: none; }
  .sheet-grip i { width: 40px; height: 4px; border-radius: var(--r-pill); background: var(--border-strong); }
  .sheet-grip:hover i { background: var(--text-3); }
  #panel[data-sheet="peek"] .empty-ico, #panel[data-sheet="peek"] .keys { display: none; }
  #panel[data-sheet="peek"] .empty { padding-top: 0; }
  .pi { padding-top: var(--sp-2); }

  /* 44px touch targets */
  .close { width: 44px; height: 44px; }
  .chip { min-height: 44px; display: inline-flex; align-items: center; }
  .bchip, .bc-reset, .intro-card button, .ld-btn { min-height: 44px; }
  .pal-item { min-height: 44px; }
  details.card > summary { min-height: 48px; }
}
@media (hover: none) { .keys { display: none; } }
'''

# ---------------- run ----------------
html = rd(P_HTML)
js = rd(P_JS)
css = rd(P_CSS)
new_html = apply(html, html_pairs, 'index.html')
new_js = apply(js, js_pairs, 'main.js')
assert CSS_MARK not in css, 'style.css: Phase 8 block already present'
new_css = css.rstrip('\n') + CSS_BLOCK

for p, old, new in ((P_HTML, html, new_html), (P_JS, js, new_js), (P_CSS, css, new_css)):
    print('backup ->', backup(p, old))
    wr(p, new)
print('Phase 8 applied.')
