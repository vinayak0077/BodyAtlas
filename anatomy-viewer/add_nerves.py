# Run from V:\Anatomy\anatomy-viewer :  python add_nerves.py
import glob, json, os, shutil, subprocess, sys
SRC = r"C:\Users\91896\anatomy_export_nv"
if not os.path.exists(SRC + r"\body_nv.glb"):
    sys.exit("Run nerves_export.py in Blender first.")

raw = open(r"src\main.js", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
m = raw.replace("\r\n", "\n")
html = open("index.html", encoding="utf-8", newline="").read()
EDITS = [
 ("5: 'Organs' };", "5: 'Organs', 6: 'Nerves and vessels' };"),
 ("5: 0xc27a6e };", "5: 0xc27a6e, 6: 0xe0c050 };"),
 ("'body_organs']", "'body_organs', 'body_nv']"),
 ("[2, 3, 4, 5].forEach((l) => { groups[l] = ", "[2, 3, 4, 5, 6].forEach((l) => { groups[l] = "),
 ("  [2, 3, 4, 5].forEach((l) => {\n    if (!groups[l]) return;", "  [2, 3, 4, 5, 6].forEach((l) => {\n    if (!groups[l]) return;"),
 ("color: e.type === 'other' ? 0xc9b99a : COLORS[e.layer]", "color: e.type === 'other' ? 0xc9b99a : e.type === 'vessel' ? 0x5a7fc0 : COLORS[e.layer]"),
]
if "body_nv" not in m:
    for a, _ in EDITS:
        if m.count(a) != 1: sys.exit("Anchor not found in main.js, nothing changed:\n" + a)
    if html.count('max="5"') != 1: sys.exit('Slider line not found in index.html, nothing changed')

os.makedirs("models_raw", exist_ok=True)
shutil.copy(SRC + r"\body_nv.glb", r"models_raw\body_nv.glb")
shutil.copy(SRC + r"\body_nv.glb", r"public\models\body_nv.glb")
subprocess.run(r"npx @gltf-transform/cli draco public\models\body_nv.glb public\models\body_nv.glb", shell=True)
print("body_nv.glb: %.2f MB" % (os.path.getsize(r"public\models\body_nv.glb") / 1e6))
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

if "body_nv" not in m:
    shutil.copy(r"src\main.js", r"src\main.js.bak5")
    shutil.copy("index.html", "index.html.bak5")
    for a, b in EDITS: m = m.replace(a, b)
    if crlf: m = m.replace("\n", "\r\n")
    open(r"src\main.js", "w", encoding="utf-8", newline="").write(m)
    open("index.html", "w", encoding="utf-8", newline="").write(html.replace('max="5"', 'max="6"'))
    print("main.js and index.html updated")
print("DONE. Run: npm run dev")
