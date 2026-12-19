# Run from V:\Anatomy\anatomy-viewer :  python add_organs.py
import glob, json, os, shutil, subprocess, sys
SRC = r"C:\Users\91896\anatomy_export_organs"
if not os.path.exists(SRC + r"\body_organs.glb"):
    sys.exit("Run organs_export.py in Blender first.")

# ---- 1. check all code anchors first, change nothing if one is missing ----
raw = open(r"src\main.js", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
m = raw.replace("\r\n", "\n")
html = open("index.html", encoding="utf-8", newline="").read()
EDITS = [
 ("4: 'Skeleton' };", "4: 'Skeleton', 5: 'Organs' };"),
 ("4: 0xe4d9bf };", "4: 0xe4d9bf, 5: 0xc27a6e };"),
 ("'body_joints']", "'body_joints', 'body_organs']"),
 ("[2, 3, 4].forEach((l) => { groups[l] = ", "[2, 3, 4, 5].forEach((l) => { groups[l] = "),
 ("  [2, 3, 4].forEach((l) => {\n    if (!groups[l]) return;", "  [2, 3, 4, 5].forEach((l) => {\n    if (!groups[l]) return;"),
 (".filter((m) => m.userData.id.endsWith('_r')).forEach((m) => {", ".filter((m) => m.userData.id.endsWith('_r') && !index[m.userData.id.slice(0, -2) + '_l']).forEach((m) => {"),
 ("index[id] = { ...e, id, name: nameL(e.name) };", "index[id] = { ...e, id, name: nameL(e.name), mirrored: true };"),
 ("${id.endsWith('_l') ? id.slice(0, -2) + '_r' : id}", "${index[id]?.mirrored ? id.slice(0, -2) + '_r' : id}"),
 ("(id.endsWith('_l') ? { ...d, id,", "(index[id]?.mirrored ? { ...d, id,"),
 ("const sfx = id.endsWith('_l') ? '|L' : '';", "const sfx = index[id]?.mirrored ? '|L' : '';"),
]
if "body_organs" not in m:
    for a, _ in EDITS:
        if m.count(a) != 1: sys.exit("Anchor not found in main.js, nothing changed:\n" + a)
    if html.count('min="2" max="4"') != 1: sys.exit('Slider line not found in index.html, nothing changed')

# ---- 2. model and data ----
os.makedirs("models_raw", exist_ok=True)
shutil.copy(SRC + r"\body_organs.glb", r"models_raw\body_organs.glb")
shutil.copy(SRC + r"\body_organs.glb", r"public\models\body_organs.glb")
subprocess.run(r"npx @gltf-transform/cli draco public\models\body_organs.glb public\models\body_organs.glb", shell=True)
print("body_organs.glb: %.2f MB" % (os.path.getsize(r"public\models\body_organs.glb") / 1e6))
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

# ---- 3. code ----
if "body_organs" not in m:
    shutil.copy(r"src\main.js", r"src\main.js.bak4")
    shutil.copy("index.html", "index.html.bak4")
    for a, b in EDITS: m = m.replace(a, b)
    if crlf: m = m.replace("\n", "\r\n")
    open(r"src\main.js", "w", encoding="utf-8", newline="").write(m)
    open("index.html", "w", encoding="utf-8", newline="").write(html.replace('min="2" max="4"', 'min="2" max="5"'))
    print("main.js and index.html updated")
print("DONE. Run: npm run dev")
