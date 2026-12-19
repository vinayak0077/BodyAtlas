# Run from V:\Anatomy\anatomy-viewer :  python add_joints.py
import glob, json, os, shutil, subprocess, sys
SRC = r"C:\Users\91896\anatomy_export_joints"
if not os.path.exists(SRC + r"\body_joints.glb"):
    sys.exit("Run joints_export.py in Blender first.")
os.makedirs("models_raw", exist_ok=True)
shutil.copy(SRC + r"\body_joints.glb", r"models_raw\body_joints.glb")
shutil.copy(SRC + r"\body_joints.glb", r"public\models\body_joints.glb")
subprocess.run(r"npx @gltf-transform/cli draco public\models\body_joints.glb public\models\body_joints.glb", shell=True)
print("body_joints.glb: %.2f MB" % (os.path.getsize(r"public\models\body_joints.glb") / 1e6))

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

m = open(r"src\main.js", encoding="utf-8", newline="").read()
if "body_joints" not in m:
    a = "'body_attachments']"
    if m.count(a) != 1: sys.exit("FILES line not found in main.js")
    shutil.copy(r"src\main.js", r"src\main.js.bak3")
    open(r"src\main.js", "w", encoding="utf-8", newline="").write(m.replace(a, "'body_attachments', 'body_joints']"))
    print("main.js updated")
print("DONE. Run: npm run dev")
