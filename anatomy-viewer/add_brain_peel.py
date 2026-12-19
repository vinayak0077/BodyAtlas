# Run from V:\Anatomy\anatomy-viewer :  python add_brain_peel.py
import glob, json, os, shutil, sys

# ---- 1. which part of the brain is each structure? (from the data files) ----
def cat(d):
    name = d["name"].lower()
    chain = (name + " | " + " | ".join(d.get("hierarchy") or [])).lower()
    if "cerebell" in chain: return "cerebellum"
    if any(k in chain for k in ("brainstem", "midbrain", "pons", "medulla", "cerebral peduncle")): return "stem"
    if "gyrus" in name or "sulcus" in name or "cortex" in name: return "cortex"
    if "white matter" in name: return "white"
    if "ventric" in chain: return "ventricle"
    return "deep"

groups = {}
for p in glob.glob(r"public\data\br_*.json"):
    d = json.load(open(p, encoding="utf-8"))
    groups[d["id"]] = cat(d)
if not groups: sys.exit("No brain data files found. Run add_brain.py first.")
json.dump(groups, open(r"public\data\brain_groups.json", "w", encoding="utf-8"))
from collections import Counter
print("brain parts:", dict(Counter(groups.values())))

# ---- 2. viewer code ----
raw = open(r"src\main.js", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
m = raw.replace("\r\n", "\n")
UI = """const brainCat = {};
const BRAIN_PARTS = [['cortex', 'Cortex (gyri and sulci)'], ['white', 'White matter'], ['cerebellum', 'Cerebellum'],
  ['stem', 'Brainstem'], ['ventricle', 'Ventricles'], ['deep', 'Deep structures']];
let brainUI = null;
async function buildBrainUI() {
  if (brainUI) return brainUI;
  try { Object.assign(brainCat, await (await fetch(`${BASE}data/brain_groups.json`)).json()); } catch (e) { return null; }
  brainUI = el('div', 'brainparts');
  brainUI.style.cssText = 'margin-top:8px;display:none';
  BRAIN_PARTS.forEach(([k, label]) => {
    const row = el('label', '');
    row.style.cssText = 'display:block;font-size:14px;margin:3px 0';
    const cb = document.createElement('input');
    cb.type = 'checkbox'; cb.checked = true; cb.style.marginRight = '8px';
    cb.addEventListener('change', () => Object.entries(brainCat).forEach(([id, c]) => {
      if (c !== k) return;
      if (meshes[id]) meshes[id].visible = cb.checked;
      const twin = id.endsWith('_r') ? meshes[id.slice(0, -2) + '_l'] : null;
      if (twin && index[twin.userData.id]?.mirrored) twin.visible = cb.checked;
    }));
    row.append(cb, label);
    brainUI.append(row);
  });
  $('#lvlNote').parentNode.append(brainUI);
  return brainUI;
}

"""
A1 = "let savedMinD = null;"
A2 = "function brainZoom(prev, l) {\n  if (!home || !groups[7]) return;\n"
B2 = A2 + "  if (l === 7) buildBrainUI().then((u) => { if (u) u.style.display = ''; });\n  else if (brainUI) brainUI.style.display = 'none';\n"
if "buildBrainUI" not in m:
    for a in (A1, A2):
        if m.count(a) != 1: sys.exit("Anchor not found in main.js, nothing changed:\n" + a)
    shutil.copy(r"src\main.js", r"src\main.js.bak7")
    m = m.replace(A2, B2).replace(A1, UI + A1)
    if crlf: m = m.replace("\n", "\r\n")
    open(r"src\main.js", "w", encoding="utf-8", newline="").write(m)
    print("main.js updated")
print("DONE. Run: npm run dev")
