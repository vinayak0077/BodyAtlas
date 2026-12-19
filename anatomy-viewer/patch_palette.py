"""Phase 5: command palette. Run from the project root:  python patch_palette.py
Backs up src/main.js -> main.js.bakN and src/style.css -> style.css.bakN, asserts anchors, then patches."""
import shutil, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
MAIN, CSS = SRC / "main.js", SRC / "style.css"


def backup(p):
    n = 1
    while p.with_name(f"{p.name}.bak{n}").exists():
        n += 1
    b = p.with_name(f"{p.name}.bak{n}")
    shutil.copy2(p, b)
    print("backup:", b.name)


def read(p):
    with open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


JS = r"""/* ---------- PHASE5 command palette (Ctrl/Cmd+K or "/") ---------- */
const palSvg = (d) => `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const PAL_SEARCH = palSvg('<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>');
const PAL_ICO = {
  bone: palSvg('<path d="M9 9l6 6"/><circle cx="6.5" cy="8" r="1.8"/><circle cx="8" cy="5.5" r="1.8"/><circle cx="17.5" cy="16" r="1.8"/><circle cx="16" cy="18.5" r="1.8"/>'),
  muscle: palSvg('<path d="M3 12c4-6 14-6 18 0-4 6-14 6-18 0z"/><path d="M8 12h8"/>'),
  organ: palSvg('<path d="M12 4c4 0 7 3 7 7 0 5-4 9-7 9s-7-4-7-9c0-4 3-7 7-7z"/><path d="M12 8v5"/>'),
  nerve: palSvg('<path d="M12 21V11M12 11L6 5M12 11l6-6M12 16l-4-3"/><circle cx="6" cy="5" r="1"/><circle cx="18" cy="5" r="1"/><circle cx="8" cy="13" r="1"/>'),
  vessel: palSvg('<path d="M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z"/>'),
  brain: palSvg('<path d="M9.5 4A3 3 0 0 0 6 7a3 3 0 0 0-2 3 3 3 0 0 0 1.5 5A3 3 0 0 0 9.5 20zM14.5 4A3 3 0 0 1 18 7a3 3 0 0 1 2 3 3 3 0 0 1-1.5 5 3 3 0 0 1-4 5z"/>'),
  other: palSvg('<path d="M4 12h16M4 9v6M20 9v6"/>'),
};
const palKind = (e) => (e.type === 'other' ? 'other' : e.type === 'vessel' ? 'vessel' : e.layer === 7 ? 'brain' : e.layer === 6 ? 'nerve' : e.layer === 5 ? 'organ' : e.type === 'bone' || e.layer === 4 ? 'bone' : 'muscle');
const palMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
const pal = { root: null, input: null, list: null, count: null, items: [], hits: [], sel: 0, open: false, prev: null, timer: 0 };

function palMark(name, toks) {
  const lc = name.toLowerCase(), on = new Array(name.length).fill(false);
  toks.forEach((t) => { let i = lc.indexOf(t); while (i > -1) { for (let k = i; k < i + t.length; k++) on[k] = true; i = lc.indexOf(t, i + t.length); } });
  const f = document.createDocumentFragment();
  for (let s = 0, n = 0; s < name.length; s = n) {
    n = s; while (n < name.length && on[n] === on[s]) n++;
    if (on[s]) f.append(el('mark', '', name.slice(s, n))); else f.append(name.slice(s, n));
  }
  return f;
}

function palSet(i, scroll) {
  const old = pal.list.children[pal.sel];
  if (old) old.setAttribute('aria-selected', 'false');
  pal.sel = i;
  const cur = pal.list.children[i];
  if (!cur) return pal.input.removeAttribute('aria-activedescendant');
  cur.setAttribute('aria-selected', 'true');
  pal.input.setAttribute('aria-activedescendant', cur.id);
  if (scroll) cur.scrollIntoView({ block: 'nearest' });
}

function palRender() {
  const toks = pal.input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  pal.list.replaceChildren();
  pal.hits = [];
  pal.input.removeAttribute('aria-activedescendant');
  const msg = (a, b) => { const d = el('li', 'pal-empty'); d.append(el('strong', '', a), b); pal.list.append(d); };
  if (!pal.items.length) { pal.count.textContent = ''; return msg('Still loading', 'The models are not ready yet.'); }
  if (!toks.length) { pal.count.textContent = `${pal.items.length} structures`; return msg('Search the whole body', 'Try \u201Cbiceps\u201D, \u201Cfemur\u201D or \u201Cliver\u201D.'); }
  const all = [];
  for (const it of pal.items) {
    if (!toks.every((t) => it.lc.includes(t))) continue;
    const i = it.lc.indexOf(toks[0]);
    all.push({ e: it.e, s: i === 0 ? 0 : /[\s\-(]/.test(it.lc[i - 1]) ? 1 : 2 });
  }
  all.sort((a, b) => a.s - b.s || a.e.name.length - b.e.name.length || a.e.name.localeCompare(b.e.name));
  pal.hits = all.slice(0, 30).map((h) => h.e);
  pal.count.textContent = all.length ? (all.length > 30 ? `30 of ${all.length}` : `${all.length} result${all.length > 1 ? 's' : ''}`) : '';
  if (!pal.hits.length) return msg('No results', `Nothing matches \u201C${pal.input.value.trim()}\u201D.`);
  pal.hits.forEach((e, i) => {
    const li = el('li', 'pal-item');
    li.id = `pal-o-${i}`; li.dataset.i = i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
    const ico = el('span', 'pal-ico'); ico.innerHTML = PAL_ICO[palKind(e)];
    const nm = el('span', 'pal-name'); nm.append(palMark(e.name, toks));
    li.append(ico, nm, el('span', 'pal-tag', LAYERS[e.layer] || ''));
    pal.list.append(li);
  });
  palSet(0, false);
}

function palBuild() {
  if (pal.root) return;
  const root = el('div', 'pal'); root.hidden = true;
  const box = el('div', 'pal-box');
  box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Search structures');
  const row = el('div', 'pal-in'); row.innerHTML = PAL_SEARCH;
  const input = el('input', 'pal-input');
  input.type = 'text'; input.placeholder = 'Search a muscle, bone, organ, nerve\u2026'; input.autocomplete = 'off'; input.spellcheck = false;
  input.setAttribute('role', 'combobox'); input.setAttribute('aria-expanded', 'true'); input.setAttribute('aria-controls', 'pal-list');
  input.setAttribute('aria-autocomplete', 'list'); input.setAttribute('aria-label', 'Search structures');
  row.append(input, el('kbd', '', 'Esc'));
  const list = el('ul', 'pal-list'); list.id = 'pal-list'; list.setAttribute('role', 'listbox');
  const foot = el('div', 'pal-foot'), count = el('span', 'pal-count');
  const hint = (keys, t) => { const s = el('span'); keys.forEach((k) => s.append(el('kbd', '', k))); s.append(t); return s; };
  foot.append(hint(['\u2191', '\u2193'], 'navigate'), hint(['\u21B5'], 'select'), count);
  box.append(row, list, foot); root.append(box);
  document.body.append(root);
  Object.assign(pal, { root, input, list, count });
  input.addEventListener('input', palRender);
  list.addEventListener('pointermove', (ev) => { const li = ev.target.closest('.pal-item'); if (li && +li.dataset.i !== pal.sel) palSet(+li.dataset.i, false); });
  list.addEventListener('click', (ev) => { const li = ev.target.closest('.pal-item'); if (li) palPick(+li.dataset.i); });
  root.addEventListener('pointerdown', (ev) => { if (!box.contains(ev.target)) palClose(true); });
}

function palOpen() {
  if (pal.open) return;
  palBuild();
  pal.items = Object.values(index).map((e) => ({ e, lc: e.name.toLowerCase() }));
  pal.prev = document.activeElement;
  pal.input.value = '';
  palRender();
  clearTimeout(pal.timer);
  pal.root.hidden = false;
  void pal.root.offsetWidth;
  pal.root.classList.add('open');
  pal.open = true;
  pal.input.focus();
}

function palClose(restore) {
  if (!pal.open) return;
  pal.open = false;
  pal.root.classList.remove('open');
  pal.timer = setTimeout(() => { pal.root.hidden = true; }, 220);
  if (restore && pal.prev && pal.prev.focus) pal.prev.focus({ preventScroll: true });
}

function palPick(i) {
  const e = pal.hits[i];
  if (!e) return;
  palClose(true);
  select(e.id);
}

document.addEventListener('keydown', (e) => {
  const k = e.key;
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && k.toLowerCase() === 'k') { e.preventDefault(); e.stopPropagation(); pal.open ? palClose(true) : palOpen(); return; }
  if (!pal.open) {
    if (k === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target.closest && e.target.closest('input, textarea, select, [contenteditable]'))) { e.preventDefault(); palOpen(); }
    return;
  }
  if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); palClose(true); }
  else if (k === 'ArrowDown' || k === 'ArrowUp') {
    e.preventDefault(); e.stopPropagation();
    const n = pal.hits.length;
    if (n) palSet((pal.sel + (k === 'ArrowDown' ? 1 : n - 1)) % n, true);
  } else if (k === 'Enter') { if (e.isComposing) return; e.preventDefault(); e.stopPropagation(); palPick(pal.sel); }
  else if (k === 'Tab') { e.preventDefault(); e.stopPropagation(); }
}, true);

/* the old search box stays in the DOM (main.js still reads #q / #results) but is replaced by a button */
const palBtn = el('button', 'cmdk-btn');
palBtn.type = 'button'; palBtn.title = 'Search (Ctrl+K or /)';
palBtn.innerHTML = PAL_SEARCH;
palBtn.append(el('span', '', 'Search anatomy'), el('kbd', '', palMac ? '\u2318K' : 'Ctrl K'));
palBtn.addEventListener('click', palOpen);
q.hidden = true; results.hidden = true; q.after(palBtn);

"""

CSS_ADD = """
/* ===== PHASE5 command palette ===== */
.search #q, .search #results { display: none !important; }
.cmdk-btn { display: flex; align-items: center; gap: var(--sp-2); width: 100%; padding: 7px 10px 7px 12px; font-size: var(--fs-3); color: var(--text-2);
  background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--r-2); cursor: pointer; text-align: left;
  transition: border-color var(--dur-2) var(--ease-out), color var(--dur-2) var(--ease-out), box-shadow var(--dur-2) var(--ease-out); }
.cmdk-btn:hover { border-color: var(--border-strong); color: var(--text); }
.cmdk-btn:focus-visible { outline: none; border-color: var(--cyan); box-shadow: var(--ring); }
.cmdk-btn svg { flex: none; width: 14px; height: 14px; }
.cmdk-btn span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cmdk-btn kbd, .pal kbd { font-family: var(--font-mono); font-size: var(--fs-1); line-height: 1.5; color: var(--text-2); padding: 1px 6px;
  border: 1px solid var(--border-strong); border-radius: var(--r-1); background: var(--surface-3); }
@media (hover: none) { .cmdk-btn kbd { display: none; } }

.pal { position: fixed; inset: 0; z-index: 100; display: flex; justify-content: center; align-items: flex-start; padding: 14vh var(--sp-3) var(--sp-3); }
.pal[hidden] { display: none; }
.pal::before { content: ""; position: absolute; inset: 0; background: rgba(5, 5, 6, .55); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px);
  opacity: 0; transition: opacity var(--dur-2) var(--ease-out); }
.pal.open::before { opacity: 1; }
.pal-box { position: relative; width: min(640px, 100%); max-height: min(520px, 72vh); display: flex; flex-direction: column; overflow: hidden;
  border-radius: var(--r-3); background: rgba(17, 17, 20, .78); border: 1px solid var(--border-strong);
  -webkit-backdrop-filter: blur(24px) saturate(140%); backdrop-filter: blur(24px) saturate(140%); box-shadow: var(--shadow-3);
  opacity: 0; transform: translateY(-8px) scale(.98); transition: opacity var(--dur-2) var(--ease-out), transform var(--dur-3) var(--ease-out); }
.pal.open .pal-box { opacity: 1; transform: none; }

.pal-in { position: relative; display: flex; align-items: center; gap: var(--sp-3); padding: 0 var(--sp-4); border-bottom: 1px solid var(--border); }
.pal-in svg { flex: none; width: 18px; height: 18px; color: var(--text-2); transition: color var(--dur-2) var(--ease-out); }
.pal-in:focus-within svg { color: var(--cyan); }
.pal-in::after { content: ""; position: absolute; left: 0; right: 0; bottom: -1px; height: 1px; background: var(--cyan);
  transform: scaleX(0); transition: transform var(--dur-3) var(--ease-out); }
.pal-in:focus-within::after { transform: scaleX(1); }
.pal-input { flex: 1; min-width: 0; height: 58px; padding: 0; border: 0; background: none; outline: none; color: var(--text); font-size: 1.125rem; }
.pal-input::placeholder { color: var(--text-3); }

.pal-list { list-style: none; margin: 0; padding: var(--sp-2); overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: var(--border-strong) transparent; }
.pal-item { position: relative; display: flex; align-items: center; gap: var(--sp-3); padding: 9px var(--sp-3); border-radius: var(--r-2);
  font-size: var(--fs-4); color: var(--text); cursor: pointer; transition: background var(--dur-1) var(--ease-out); }
.pal-item::before { content: ""; position: absolute; left: 0; top: 9px; bottom: 9px; width: 2px; border-radius: 2px; background: var(--cyan);
  opacity: 0; transition: opacity var(--dur-1) var(--ease-out); }
.pal-item[aria-selected="true"] { background: var(--surface-3); }
.pal-item[aria-selected="true"]::before { opacity: 1; }
.pal-ico { flex: none; display: grid; place-items: center; width: 28px; height: 28px; border-radius: var(--r-1); color: var(--text-2);
  border: 1px solid var(--border); background: rgba(255, 255, 255, .02); transition: color var(--dur-1) var(--ease-out), border-color var(--dur-1) var(--ease-out); }
.pal-item[aria-selected="true"] .pal-ico { color: var(--cyan); border-color: var(--cyan-line); }
.pal-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pal-name mark { background: none; color: var(--cyan); font-weight: 600; }
.pal-tag { flex: none; font-family: var(--font-mono); font-size: var(--fs-1); color: var(--text-2); }
.pal-empty { padding: var(--sp-6) var(--sp-4); text-align: center; font-size: var(--fs-3); color: var(--text-2); }
.pal-empty strong { display: block; margin-bottom: var(--sp-1); font-weight: 500; font-size: var(--fs-4); color: var(--text); }

.pal-foot { display: flex; align-items: center; gap: var(--sp-4); padding: var(--sp-2) var(--sp-4); border-top: 1px solid var(--border); font-size: var(--fs-1); color: var(--text-2); }
.pal-foot span { display: inline-flex; align-items: center; gap: var(--sp-1); }
.pal-foot .pal-count { margin-left: auto; font-family: var(--font-mono); }
@media (max-width: 760px) { .pal { padding-top: 8vh; } }
@media (hover: none) { .pal-foot span:not(.pal-count) { display: none; } }
"""

ANCHOR = "/* ---------- render loop ---------- */"


def main():
    for p in (MAIN, CSS):
        if not p.exists():
            sys.exit(f"Not found: {p}  (run this script from the project root)")
    js = read(MAIN)
    css = read(CSS)
    eol = "\r\n" if "\r\n" in js else "\n"
    if "PHASE5 command palette" in js or "PHASE5 command palette" in css:
        sys.exit("Already patched. Nothing changed.")
    n = js.count(ANCHOR)
    assert n == 1, f"anchor found {n} times in main.js (expected 1)"
    backup(MAIN)
    backup(CSS)
    write(MAIN, js.replace(ANCHOR, JS.replace("\n", eol) + ANCHOR))
    ceol = "\r\n" if "\r\n" in css else "\n"
    write(CSS, css.rstrip() + ceol + CSS_ADD.replace("\n", ceol))
    print("Done. main.js and style.css patched.")


main()
