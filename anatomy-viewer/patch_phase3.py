# Phase 3: info panel redesign. Run from V:\Anatomy\anatomy-viewer:  python patch_phase3.py
import os, re, sys

MAIN, CSS = os.path.join('src', 'main.js'), os.path.join('src', 'style.css')

def backup(path):
    n = 1
    while os.path.exists(f'{path}.bak{n}'): n += 1
    with open(path, 'rb') as f, open(f'{path}.bak{n}', 'wb') as g: g.write(f.read())
    print('backup ->', f'{path}.bak{n}')

def once(s, a, label):
    c = s.count(a)
    assert c == 1, f'anchor "{label}" found {c} times (need 1) - nothing changed'
    return s.index(a)

# ---------------- main.js ----------------
JS = r'''function panelWrap(...kids) {
  const d = el('div', 'pi');
  d.append(...kids);
  $('#info').replaceChildren(d);
  $('#panel').scrollTop = 0;
  return d;
}

function renderEmpty() {
  const ico = el('div', 'empty-ico');
  ico.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="5" r="2.2"/><path d="M12 8v7M7 10.5l5-2.5 5 2.5M9.5 21l2.5-6 2.5 6"/></svg>';
  const keys = el('ul', 'keys');
  [['Drag', 'Rotate'], ['Scroll', 'Zoom'], ['Right-drag', 'Pan'], ['\u2191 \u2193', 'Change layer'], ['Esc', 'Close panel']].forEach(([k, t]) => {
    const li = el('li', '', t);
    li.append(el('kbd', '', k));
    keys.append(li);
  });
  const box = el('div', 'empty');
  box.append(ico, el('h2', '', 'Human body'),
    el('p', 'muted', 'Click a muscle or bone in the 3D view, or search above, to see what it is and how it connects to its neighbours.'), keys);
  panelWrap(box);
}

function renderSkeleton(e) {
  const box = el('div', 'skel-wrap');
  box.setAttribute('aria-busy', 'true');
  box.append(el('div', 'skel t'), el('div', 'skel s'), el('div', 'skel c'), el('div', 'skel c'), el('div', 'skel c'));
  panelWrap(box);
}

const chip = (label, id) => {
  const b = el('button', 'chip', label);
  b.type = 'button';
  if (id) b.onclick = () => select(id); else b.disabled = true;
  return b;
};
function attachRow(cls, label, names) {
  const r = el('div', 'arow');
  const l = el('span', 'albl');
  l.append(el('i', 'dot ' + cls), label);
  r.append(l);
  if (names.length) names.forEach((n) => r.append(chip(n, byName[n])));
  else r.append(el('span', 'muted', 'Not recorded'));
  return r;
}

function renderWiki(text, root) {
  let buf = [];
  const flush = () => { if (buf.length) { root.append(el('p', '', buf.join(' '))); buf = []; } };
  text.split(/\r?\n/).forEach((raw) => {
    const line = raw.trim();
    if (!line) return flush();
    const h = line.match(/^(=+)\s*(.*?)\s*\1$/);
    if (h) { flush(); if (h[2]) root.append(el(h[1].length > 2 ? 'h5' : 'h4', '', h[2])); return; }
    if (/^https?:\/\/\S+$/.test(line)) {
      flush();
      const a = el('a', '', 'Read the full article on Wikipedia');
      a.href = line; a.target = '_blank'; a.rel = 'noopener';
      const lp = el('p', ''); lp.append(a); root.append(lp);
      return;
    }
    buf.push(line);
  });
  flush();
}

function renderPanel(d) {
  const e = index[state.selected] || {};
  let n = 0;
  const card = (title, open) => {
    const c = el('details', 'card');
    c.open = !!open;
    c.style.setProperty('--d', n++ * 45 + 'ms');
    c.append(el('summary', '', title));
    c.body = el('div', 'card-body');
    c.append(c.body);
    return c;
  };
  const paras = (root, t) => txt(t).split('\n\n').filter(Boolean).forEach((s) => root.append(el('p', '', s)));
  const out = [];

  const close = el('button', 'close');
  close.type = 'button';
  close.title = 'Close (Esc)';
  close.setAttribute('aria-label', 'Close panel');
  close.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/></svg>';
  close.onclick = () => select(null);

  const title = el('div', 'p-title');
  title.append(el('h2', '', d.name));
  const latin = txt(d.latin_name || d.latin || d.latin_term || d.terminologia_anatomica);
  const side = e.mirrored ? 'Left' : txt(d.side) || (/\bright\b/i.test(d.name || '') ? 'Right' : '');
  const sub = [latin, side].filter(Boolean).join(' \u00b7 ');
  if (sub) title.append(el('p', 'p-sub', sub));
  const head = el('div', 'p-head');
  head.append(title, close);

  const tags = el('div', 'tags');
  const lt = el('span', 'tag');
  const ld = el('i', 'ldot');
  if (COLORS[e.layer]) ld.style.background = '#' + COLORS[e.layer].toString(16).padStart(6, '0');
  lt.append(ld, d.layer_name || LAYERS[e.layer] || '');
  tags.append(el('span', 'tag', d.type === 'bone' ? 'Bone' : d.type === 'other' ? 'Tendon / other' : 'Muscle'), lt);
  if (!d.verified) tags.append(el('span', 'tag warn', 'Not verified'));
  out.push(head, tags);

  const where = [txt(d.group), txt(arr(d.hierarchy)[0])].filter(Boolean);
  if (where.length || txt(d.description)) {
    const c = card('Description', true);
    if (where.length) c.body.append(el('p', 'where', 'Part of: ' + where.join(', ')));
    paras(c.body, d.description);
    out.push(c);
  }
  if (d.type === 'muscle') {
    const c = card('Origin / Insertion', true);
    c.body.append(attachRow('o', 'Origin', arr(d.origin).map(txt)), attachRow('i', 'Insertion', arr(d.insertion).map(txt)));
    out.push(c);
  }
  if (txt(d.function)) { const c = card('Function', true); paras(c.body, d.function); out.push(c); }
  const ns = txt(d.nerve_supply), bs = txt(d.blood_supply);
  if (ns || bs) {
    const c = card('Nerve / Blood supply', false);
    [['Nerve', ns], ['Blood', bs]].forEach(([k, v]) => {
      if (!v) return;
      const f = el('div', 'field');
      f.append(el('b', '', k), el('span', '', v));
      c.body.append(f);
    });
    out.push(c);
  }
  if (txt(d.what_you_feel)) { const c = card('What you feel', false); paras(c.body, d.what_you_feel); out.push(c); }
  if (txt(d.clinical_notes)) { const c = card('Clinical', false); paras(c.body, d.clinical_notes); out.push(c); }

  const rel = arr(d.related).filter((id) => index[id] && (d.type === 'bone' || index[id].type === 'muscle'));
  if (rel.length) {
    const c = card(d.type === 'bone' ? 'Muscles attached here' : 'Related \u00b7 same muscle group', true);
    const row = el('div', 'arow');
    rel.forEach((id) => row.append(chip(index[id].name, id)));
    c.body.append(row);
    out.push(c);
  }
  if (txt(d.wiki_text)) {
    const c = card('Read more', false);
    c.classList.add('wiki');
    renderWiki(txt(d.wiki_text), c.body);
    out.push(c);
  }
  panelWrap(...out);
}

/* Esc closes the panel (not while typing) */
document.addEventListener('keydown', (ev) => {
  if (ev.key !== 'Escape' || !state.selected) return;
  if (ev.target.closest && ev.target.closest('input, textarea')) return;
  select(null);
});

'''

raw = open(MAIN, 'rb').read().decode('utf-8')
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert 'PHASE3' not in s, 'main.js already patched'
a1, a2 = 'function renderEmpty() {', '/* ---------- search ---------- */'
i, j = once(s, a1, a1), once(s, a2, a2)
assert i < j
old_block = s[i:j]
rest = s[:i] + s[j:]
assert 'section(' not in rest, 'section() is used elsewhere - aborting'
a3 = '  try {\n    const d = await getData(id);'
once(s, a3, 'getData try')
s = s[:i] + '/* PHASE3 info panel */\n' + JS + s[j:]
s = s.replace(a3, '  if (!cache[id]) renderSkeleton(e);\n' + a3)
backup(MAIN)
open(MAIN, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
print('main.js patched')

# ---------------- style.css ----------------
CSSADD = r'''

/* ===== PHASE3 info panel ===== */
@keyframes slide-in { from { opacity: 0; transform: translateX(36px); } to { opacity: 1; transform: none; } }
@keyframes slide-up { from { opacity: 0; transform: translateY(28px); } to { opacity: 1; transform: none; } }
@keyframes card-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes body-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
@keyframes shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
@keyframes float { 50% { transform: translateY(-4px); } }

#panel { --spring: cubic-bezier(.34, 1.3, .64, 1); padding: 0; position: relative; z-index: var(--z-panel);
  background: radial-gradient(120% 55% at 100% 0%, rgba(34, 211, 238, .07), transparent 60%), linear-gradient(180deg, rgba(17, 17, 20, .9), rgba(8, 8, 10, .95));
  -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px);
  box-shadow: inset 1px 0 0 rgba(255, 255, 255, .04), -16px 0 40px rgba(0, 0, 0, .4); }
.pi { padding: var(--sp-5) var(--sp-5) var(--sp-6); animation: slide-in 560ms var(--spring) both; }

.p-head { display: flex; align-items: flex-start; gap: var(--sp-3); }
.p-title { flex: 1; min-width: 0; }
#panel h2 { margin: 0; line-height: 1.15; text-wrap: balance; overflow-wrap: anywhere; }
#panel .p-sub { margin: var(--sp-2) 0 0; font-family: var(--font-mono); font-size: var(--fs-2); color: var(--text-3); letter-spacing: .02em; }
.close { float: none; flex: none; display: grid; place-items: center; width: 32px; height: 32px; padding: 0; border-radius: var(--r-pill); cursor: pointer;
  transition: transform var(--dur-3) var(--spring), background-color var(--dur-2) var(--ease-out), border-color var(--dur-2) var(--ease-out), color var(--dur-2) var(--ease-out), box-shadow var(--dur-2) var(--ease-out); }
.close:hover { color: var(--cyan); border-color: var(--cyan-line); box-shadow: var(--ring); transform: rotate(90deg); }

.tags { gap: var(--sp-2); margin: var(--sp-4) 0 var(--sp-5); }
.tag { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; }
.ldot { width: 6px; height: 6px; border-radius: 50%; background: var(--text-3); }
.tag.warn::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: var(--insert-c); }

details.card { margin: 0 0 var(--sp-3); padding: 0; border: 1px solid var(--border); border-radius: var(--r-3); overflow: hidden;
  background: rgba(255, 255, 255, .02); animation: card-in var(--dur-3) var(--ease-out) var(--d, 0ms) both; }
details.card:hover { border-color: var(--border-strong); }
details.card[open] { background: rgba(255, 255, 255, .035); }
details.card > summary { list-style: none; display: flex; align-items: center; justify-content: space-between; gap: var(--sp-3); min-height: 44px; padding: var(--sp-3) var(--sp-4);
  cursor: pointer; user-select: none; font-family: var(--font-mono); font-size: var(--fs-1); font-weight: 500; letter-spacing: .1em; text-transform: uppercase; color: var(--text-2); }
details.card > summary::-webkit-details-marker { display: none; }
details.card > summary::after { content: ""; flex: none; width: 7px; height: 7px; border-right: 1.5px solid currentColor; border-bottom: 1.5px solid currentColor;
  transform: rotate(45deg) translateY(-2px); opacity: .7; transition: transform var(--dur-3) var(--spring); }
details.card[open] > summary { color: var(--text); }
details.card[open] > summary::after { transform: rotate(-135deg) translate(-1px, -1px); color: var(--cyan); }
.card-body { padding: 0 var(--sp-4) var(--sp-4); animation: body-in var(--dur-3) var(--ease-out) both; }
#panel .card-body p { margin: 0 0 var(--sp-3); max-width: none; color: var(--text-2); line-height: 1.65; font-size: var(--fs-4); }
#panel .card-body p:last-child { margin-bottom: 0; }
#panel .card-body .where { font-family: var(--font-mono); font-size: var(--fs-2); color: var(--text-3); }
.card-body .arow { margin-bottom: var(--sp-3); }
.card-body .arow:last-child { margin-bottom: 0; }
.albl { color: var(--text-2); font-size: var(--fs-3); }
.dot { box-shadow: 0 0 8px currentColor; color: var(--origin-c); }
.dot.i { color: var(--insert-c); }
.field + .field { margin-top: var(--sp-4); }
.field span { display: block; margin-top: 2px; color: var(--text-2); line-height: 1.6; }

.chip { padding: 4px 12px; border-radius: var(--r-pill); background: transparent; border: 1px solid var(--cyan-line); color: var(--cyan); font-size: var(--fs-3); cursor: pointer;
  transition: background-color var(--dur-2) var(--ease-out), border-color var(--dur-2) var(--ease-out), color var(--dur-2) var(--ease-out), box-shadow var(--dur-2) var(--ease-out), transform var(--dur-2) var(--ease-out); }
.chip:hover:not(:disabled) { background: var(--cyan-soft); color: var(--cyan-hover); border-color: var(--cyan); box-shadow: var(--glow); transform: translateY(-1px); }
.chip:active:not(:disabled) { transform: scale(.97); }

#panel .wiki h4 { margin: var(--sp-5) 0 var(--sp-2); font-size: var(--fs-4); font-weight: 600; letter-spacing: -.01em; color: var(--text); }
#panel .wiki h5 { margin: var(--sp-4) 0 var(--sp-2); font-family: var(--font-mono); font-size: var(--fs-1); font-weight: 500; letter-spacing: .08em; text-transform: uppercase; color: var(--text-3); }
#panel .wiki .card-body > :first-child { margin-top: 0; }

.skel-wrap { padding: var(--sp-5); }
.skel { border-radius: var(--r-2); background: linear-gradient(90deg, var(--surface-2) 25%, var(--surface-3) 50%, var(--surface-2) 75%); background-size: 200% 100%; animation: shimmer 1.5s linear infinite; }
.skel.t { height: 32px; width: 62%; }
.skel.s { height: 12px; width: 36%; margin-top: var(--sp-3); }
.skel.c { height: 84px; margin-top: var(--sp-3); border-radius: var(--r-3); }
.skel.t + .skel.s + .skel.c { margin-top: var(--sp-5); }

.empty { padding-top: var(--sp-5); }
.empty-ico { display: grid; place-items: center; width: 56px; height: 56px; margin-bottom: var(--sp-5); border-radius: 50%; color: var(--cyan);
  border: 1px solid var(--cyan-line); background: var(--cyan-soft); box-shadow: var(--glow); animation: float 4s ease-in-out infinite; }
.keys { list-style: none; margin: var(--sp-5) 0 0; padding: 0; display: grid; gap: var(--sp-2); }
.keys li { display: flex; justify-content: space-between; align-items: center; padding: var(--sp-3) var(--sp-4); border: 1px solid var(--border); border-radius: var(--r-2);
  background: rgba(255, 255, 255, .02); font-size: var(--fs-3); color: var(--text-2); transition: border-color var(--dur-2) var(--ease-out); }
.keys li:hover { border-color: var(--cyan-line); }
.keys kbd { font-family: var(--font-mono); font-size: var(--fs-2); color: var(--text); padding: 2px 8px; border: 1px solid var(--border-strong); border-radius: var(--r-1); background: var(--surface-3); }

@media (max-width: 760px) {
  .pi { animation-name: slide-up; padding: var(--sp-4); }
  #panel h2 { font-size: var(--fs-6); }
}
'''
c = open(CSS, 'rb').read().decode('utf-8')
assert 'PHASE3 info panel' not in c, 'style.css already patched'
backup(CSS)
nl = '\r\n' if '\r\n' in c else '\n'
open(CSS, 'wb').write((c.rstrip() + CSSADD.replace('\n', nl) + nl).encode('utf-8'))
print('style.css patched. Done.')
