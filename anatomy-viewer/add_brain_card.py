# Run from V:\Anatomy\anatomy-viewer :  python add_brain_card.py
# Phase 6: brain control card (pill chips, fade, reset, visible list) + cinematic zoom.
import os, shutil, sys

MAIN, CSS = r"src\main.js", r"src\style.css"

def load(p):
    raw = open(p, encoding="utf-8", newline="").read()
    return raw.replace("\r\n", "\n"), "\r\n" in raw

def save(p, text, crlf):
    if crlf: text = text.replace("\n", "\r\n")
    open(p, "w", encoding="utf-8", newline="").write(text)

def backup(p):
    n = 8
    while os.path.exists(f"{p}.bak{n}"): n += 1
    shutil.copy(p, f"{p}.bak{n}")
    return f"{p}.bak{n}"

def once(m, a):
    if m.count(a) != 1: sys.exit("Anchor not found exactly once, nothing changed:\n" + a)

m, crlf = load(MAIN)
c, ccrlf = load(CSS)
if "brainEnter" in m or "PHASE6" in c:
    sys.exit("Phase 6 already applied, nothing changed.")

# ---------- main.js ----------
START = "const BRAIN_PARTS = ["
END = "\nlet savedMinD = null;"
once(m, START); once(m, END)
i, j = m.index(START), m.index(END)
old = m[i:j]
if "async function buildBrainUI()" not in old or "brainparts" not in old:
    sys.exit("Old brain UI block looks different, nothing changed.")

NEW = r"""const BRAIN_PARTS = [['cortex', 'Cortex', '#d9a3a0'], ['white', 'White matter', '#d6d1c4'], ['cerebellum', 'Cerebellum', '#c4967f'],
  ['stem', 'Brainstem', '#9fae9f'], ['ventricle', 'Ventricles', '#88a4b8'], ['deep', 'Deep nuclei', '#c8a86f']];
const bOn = {}, bList = {}, bCount = {};
let brainUI = null, brainFading = false, camTw = null, cineEl = null;

/* PHASE6: cinematic zoom = camera glide + vignette pulse */
const cine = () => (cineEl ??= $('#view').appendChild(el('div', 'cine')));
function cinePulse() { const c = cine(); c.classList.remove('go'); void c.offsetWidth; c.classList.add('go'); }
function camGo(pos, tgt) {
  if (reduceMotion.matches) { camera.position.copy(pos); controls.target.copy(tgt); return; }
  camTw = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos.clone(), t1: tgt.clone(), s: performance.now(), d: 1100 };
}
controls.addEventListener('start', () => { camTw = null; });

/* runs every frame from tick(): camera glide + per-mesh fade of hidden brain parts */
function brainTick(now, dt) {
  if (camTw) {
    const p = Math.min(1, (now - camTw.s) / camTw.d), k = easeInOut(p);
    camera.position.lerpVectors(camTw.p0, camTw.p1, k);
    controls.target.lerpVectors(camTw.t0, camTw.t1, k);
    if (p >= 1) camTw = null;
  }
  if (!brainFading) return;
  const rate = reduceMotion.matches ? 1 : Math.min(1, dt * 9);
  let busy = false;
  Object.keys(bList).forEach((k) => {
    const t = bOn[k] ? 1 : 0;
    bList[k].forEach((m) => {
      let f = m.userData.bf ?? 1;
      if (f === t) return;
      f += (t - f) * rate;
      if (Math.abs(f - t) < 0.01) f = t; else busy = true;
      m.userData.bf = f;
      const o = opacity[7] * f, tr = o < 0.999;
      if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; }
      m.material.opacity = o;
      m.visible = f > 0.01;
    });
  });
  brainFading = busy;
}

async function buildBrainUI() {
  if (brainUI) return brainUI;
  try { Object.assign(brainCat, await (await fetch(`${BASE}data/brain_groups.json`)).json()); } catch (e) { return null; }
  if (brainUI) return brainUI;
  BRAIN_PARTS.forEach(([k]) => { bOn[k] = true; bList[k] = []; bCount[k] = 0; });
  Object.entries(brainCat).forEach(([id, k]) => {
    if (!bList[k]) return;
    const tw = id.endsWith('_r') ? id.slice(0, -2) + '_l' : null;
    [meshes[id], tw && index[tw]?.mirrored ? meshes[tw] : null].forEach((m) => {
      if (m && !m.userData.other) { bList[k].push(m); bCount[k]++; }
    });
  });
  const parts = BRAIN_PARTS.filter(([k]) => bCount[k]);
  const card = el('section', 'bcard');
  card.id = 'brainCard';
  card.setAttribute('aria-label', 'Brain regions');
  const reset = el('button', 'bc-reset', 'Show all');
  reset.type = 'button';
  const head = el('div', 'bc-head');
  head.append(el('h3', 'bc-title', 'Brain'), reset);
  const chips = el('div', 'bc-chips');
  chips.setAttribute('role', 'group');
  chips.setAttribute('aria-label', 'Show or hide brain regions');
  const vis = el('ul', 'bc-vis');
  vis.setAttribute('aria-live', 'polite');
  const cnt = el('p', 'bc-count');
  const btn = {};
  const sync = () => {
    const on = parts.filter(([k]) => bOn[k]);
    parts.forEach(([k]) => btn[k].setAttribute('aria-pressed', String(bOn[k])));
    reset.disabled = on.length === parts.length;
    vis.replaceChildren(...(on.length
      ? on.map(([, l, col]) => { const li = el('li', '', l); li.style.setProperty('--dc', col); return li; })
      : [el('li', 'none', 'Nothing shown')]));
    cnt.textContent = `${on.reduce((n, [k]) => n + bCount[k], 0)} of ${parts.reduce((n, [k]) => n + bCount[k], 0)} structures`;
  };
  parts.forEach(([k, label, col]) => {
    const b = el('button', 'bchip');
    b.type = 'button';
    const dot = el('i', 'bdot');
    dot.style.setProperty('--dc', col);
    dot.setAttribute('aria-hidden', 'true');
    b.append(dot, el('span', '', label), el('em', '', String(bCount[k])));
    b.onclick = () => { bOn[k] = !bOn[k]; brainFading = true; sync(); };
    btn[k] = b;
    chips.append(b);
  });
  reset.onclick = () => { parts.forEach(([k]) => (bOn[k] = true)); brainFading = true; sync(); };
  card.append(head, chips, vis, cnt);
  $('#view').append(card);
  sync();
  brainUI = card;
  return card;
}
function brainShow(on) {
  if (!brainUI) return;
  void brainUI.offsetWidth;
  brainUI.classList.toggle('on', on);
}
function brainEnter(prev, l) {
  if (l === 7) buildBrainUI().then((u) => { if (u && state.level === 7) brainShow(true); });
  else brainShow(false);
  if ((l === 7) !== (prev === 7)) cinePulse();
}
"""
m = m[:i] + NEW + m[j:]

EDITS = [
  ("  if (l === 7) buildBrainUI().then((u) => { if (u) u.style.display = ''; });\n"
   "  else if (brainUI) brainUI.style.display = 'none';\n",
   "  brainEnter(prev, l);\n"),
  ("    camera.position.set(c.x, c.y, c.z + dist); controls.target.copy(c); focusTarget = null;\n",
   "    focusTarget = null; camGo(new THREE.Vector3(c.x, c.y, c.z + dist), c);\n"),
  ("    if (savedMinD != null) controls.minDistance = savedMinD;\n"
   "    camera.position.copy(home.pos); controls.target.copy(home.target); focusTarget = null;\n",
   "    if (savedMinD != null) controls.minDistance = savedMinD;\n"
   "    focusTarget = null; camGo(home.pos, home.target);\n"),
  ("    const tr = o < 0.999;\n"
   "    if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; }\n"
   "    m.material.opacity = o;\n",
   "    const oo = o * (m.userData.bf ?? 1), tr = oo < 0.999;\n"
   "    if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; }\n"
   "    m.material.opacity = oo;\n"),
  ("  if (focusTarget) { // eased glide of the orbit pivot",
   "  brainTick(now, dt);\n  if (focusTarget) { // eased glide of the orbit pivot"),
  ("!focusTarget && !reduceMotion.matches;", "!focusTarget && !camTw && !reduceMotion.matches;"),
]
for a, _ in EDITS: once(m, a)
for a, b in EDITS: m = m.replace(a, b)

# ---------- style.css ----------
CSS_ADD = r"""
/* ===== PHASE6 brain mode ===== */
@keyframes cine-v { 0% { opacity: 0; } 38% { opacity: 1; } 100% { opacity: 0; } }
.cine { position: absolute; inset: 0; z-index: 2; pointer-events: none; opacity: 0;
  background: radial-gradient(ellipse at 50% 50%, transparent 24%, rgba(5, 5, 6, .94) 100%); }
.cine.go { animation: cine-v 1100ms var(--ease-inout) both; }

#brainCard { position: absolute; top: 68px; right: var(--sp-4); width: min(300px, calc(100% - 32px)); z-index: var(--z-hud);
  padding: var(--sp-4); border-radius: var(--r-3); background: rgba(11, 11, 13, .78); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
  border: 1px solid var(--border); box-shadow: var(--shadow-2); color: var(--text);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-8px) scale(.98);
  transition: opacity var(--dur-3) var(--ease-out), transform var(--dur-3) var(--ease-out), visibility 0s linear var(--dur-3); }
#brainCard.on { opacity: 1; visibility: visible; pointer-events: auto; transform: none; transition-delay: 240ms, 240ms, 0s; }

.bc-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: var(--sp-3); }
.bc-title { display: flex; align-items: center; gap: var(--sp-2); margin: 0; font-family: var(--font-mono); font-size: var(--fs-1); font-weight: 500;
  letter-spacing: .1em; text-transform: uppercase; color: var(--text-2); }
.bc-title::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 10px var(--cyan-line); }
.bc-reset { padding: 3px 10px; border: 1px solid var(--border-strong); border-radius: var(--r-1); background: none; color: var(--text-2); font-size: var(--fs-2); cursor: pointer; }
.bc-reset:hover:not(:disabled) { background: var(--surface-3); color: var(--text); }
.bc-reset:disabled { opacity: .4; cursor: default; }

.bc-chips { display: flex; flex-wrap: wrap; gap: var(--sp-2); }
.bchip { display: inline-flex; align-items: center; gap: 6px; min-height: 34px; padding: 4px 10px 4px 9px; border-radius: var(--r-pill);
  border: 1px dashed var(--border-strong); background: transparent; color: var(--text-3); font-size: var(--fs-2); cursor: pointer;
  transition: background-color var(--dur-2) var(--ease-out), border-color var(--dur-2) var(--ease-out), color var(--dur-2) var(--ease-out), transform var(--dur-1) var(--ease-out); }
.bchip:hover { color: var(--text-2); border-color: var(--text-3); }
.bchip:active { transform: scale(.97); }
.bchip[aria-pressed="true"] { border-style: solid; border-color: var(--cyan-line); background: var(--cyan-soft); color: var(--text); }
.bchip em { font-style: normal; font-family: var(--font-mono); font-size: var(--fs-1); color: var(--text-3); }
.bdot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--dc, #888); opacity: .35;
  transition: opacity var(--dur-2) var(--ease-out), box-shadow var(--dur-2) var(--ease-out); }
.bchip[aria-pressed="true"] .bdot { opacity: 1; box-shadow: 0 0 8px var(--dc, #888); }

.bc-vis { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: var(--sp-3) 0 0; padding: var(--sp-3) 0 0; list-style: none;
  border-top: 1px solid var(--border); font-family: var(--font-mono); font-size: var(--fs-1); color: var(--text-2); }
.bc-vis li { animation: ui-in var(--dur-2) var(--ease-out) both; }
.bc-vis li::before { content: ""; display: inline-block; width: 5px; height: 5px; margin-right: 6px; vertical-align: middle; border-radius: 50%; background: var(--dc, var(--text-3)); }
.bc-vis li.none::before { display: none; }
.bc-count { margin: var(--sp-2) 0 0; font-family: var(--font-mono); font-size: var(--fs-1); color: var(--text-3); }

@media (hover: none) { .bchip { min-height: 44px; } }
@media (max-width: 760px) { #brainCard { top: 60px; right: var(--sp-3); left: var(--sp-3); width: auto; } .bc-vis, .bc-count { display: none; } }
"""

print("backup:", backup(MAIN)); save(MAIN, m, crlf)
print("backup:", backup(CSS)); save(CSS, c + CSS_ADD.replace("\r\n", "\n"), ccrlf)
print("DONE. Run: npm run dev")
