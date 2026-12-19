# Run from V:\Anatomy\anatomy-viewer :  python add_brain.py
import glob, json, os, shutil, subprocess, sys
SRC = r"C:\Users\91896\anatomy_export_brain"
if not os.path.exists(SRC + r"\body_brain.glb"):
    sys.exit("Run brain_export.py in Blender first.")

raw = open(r"src\main.js", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
m = raw.replace("\r\n", "\n")
html = open("index.html", encoding="utf-8", newline="").read()
HOOK = """let savedMinD = null;
function brainZoom(prev, l) {
  if (!home || !groups[7]) return;
  if (l === 7 && prev !== 7) {
    const bb = new THREE.Box3().setFromObject(groups[7]);
    if (bb.isEmpty()) return;
    const c = bb.getCenter(new THREE.Vector3()), s = bb.getSize(new THREE.Vector3());
    const dist = Math.max(s.x, s.y, s.z) * 2.2;
    savedMinD = controls.minDistance;
    controls.minDistance = dist * 0.2;
    camera.position.set(c.x, c.y, c.z + dist); controls.target.copy(c); focusTarget = null;
  } else if (prev === 7 && l !== 7) {
    if (savedMinD != null) controls.minDistance = savedMinD;
    camera.position.copy(home.pos); controls.target.copy(home.target); focusTarget = null;
  }
}

"""
EDITS = [
 ("6: 'Nerves and vessels' };", "6: 'Nerves and vessels', 7: 'Brain' };"),
 ("6: 0xe0c050 };", "6: 0xe0c050, 7: 0xd9a3a0 };"),
 ("'body_nv']", "'body_nv', 'body_brain']"),
 ("[2, 3, 4, 5, 6].forEach((l) => { groups[l] = ", "[2, 3, 4, 5, 6, 7].forEach((l) => { groups[l] = "),
 ("  [2, 3, 4, 5, 6].forEach((l) => {\n    if (!groups[l]) return;", "  [2, 3, 4, 5, 6, 7].forEach((l) => {\n    if (!groups[l]) return;"),
 ("function setLevel(l) {\n  state.level = l;\n", HOOK + "function setLevel(l) {\n  const prevLevel = state.level;\n  state.level = l;\n  brainZoom(prevLevel, l);\n"),
]
if "body_brain" not in m:
    for a, _ in EDITS:
        if m.count(a) != 1: sys.exit("Anchor not found in main.js, nothing changed:\n" + a)
    if html.count('max="6"') != 1: sys.exit('Slider line not found in index.html, nothing changed')

os.makedirs("models_raw", exist_ok=True)
shutil.copy(SRC + r"\body_brain.glb", r"models_raw\body_brain.glb")
shutil.copy(SRC + r"\body_brain.glb", r"public\models\body_brain.glb")
subprocess.run(r"npx @gltf-transform/cli draco public\models\body_brain.glb public\models\body_brain.glb", shell=True)
print("body_brain.glb: %.2f MB" % (os.path.getsize(r"public\models\body_brain.glb") / 1e6))
idx_path = r"public\data\index.json"
index = json.load(open(idx_path, encoding="utf-8"))
have = {e["id"] for e in index}
tpl = index[0]
n = 0
for p in glob.glob(SRC + r"\data\*.json"):
    d = json.load(open(p, encoding="utf-8"))
    if d["id"] in have: continue
    shutil.copy(p, r"public\data\\" + os.path.basename(p))
    index.append({k: (d[k] if k in d else v.replace(tpl["id"], d["id"]) if isinstance(v, str) else v) for k, v in tpl.items()})
    n += 1
json.dump(index, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added", n, "structures to index.json")

if "body_brain" not in m:
    shutil.copy(r"src\main.js", r"src\main.js.bak6")
    shutil.copy("index.html", "index.html.bak6")
    for a, b in EDITS: m = m.replace(a, b)
    if crlf: m = m.replace("\n", "\r\n")
    open(r"src\main.js", "w", encoding="utf-8", newline="").write(m)
    open("index.html", "w", encoding="utf-8", newline="").write(html.replace('max="6"', 'max="7"'))
    print("main.js and index.html updated")
print("DONE. Run: npm run dev")
