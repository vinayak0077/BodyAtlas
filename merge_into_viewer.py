# Copies the full-body export into the viewer and keeps everything already written for the arm
# (function, nerve supply, verified flags, layers...). Run from V:\Anatomy:  python merge_into_viewer.py
import json, os, shutil, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.expanduser("~"), "anatomy_export_full")
PUB = os.path.join(HERE, "anatomy-viewer", "public")
DATA = os.path.join(PUB, "data")
MODELS = os.path.join(PUB, "models")
ARM_MUSCLES = {"acromial_part_of_deltoid_muscle_r", "clavicular_part_of_deltoid_muscle_r", "scapular_spinal_part_of_deltoid_muscle_r",
    "long_head_of_biceps_brachii_r", "short_head_of_biceps_brachii_r", "long_head_of_triceps_brachii_r",
    "lateral_head_of_triceps_brachii_r", "medial_head_of_triceps_brachii_r", "brachioradialis_muscle_r",
    "brachialis_muscle_r", "coracobrachialis_muscle_r", "anconeus_muscle_r"}   # their layers were set by hand
# Fixes to the automatic layer guess, checked against anatomy (by structure name)
TO_DEEP = {"Iliocostalis colli muscle", "Deep head of flexor pollicis brevis", "Dorsal interossei muscles of foot",
    "Transverse head of adductor pollicis", "Dorsal interossei muscles of hand", "Diaphragm", "Fibularis brevis muscle"}
TO_SUPERFICIAL = {"Sternocleidomastoid muscle", "Medial head of gastrocnemius", "(Abdominal part of pectoralis major muscle)",
    "Rectus femoris muscle", "Procerus muscle", "Extensor carpi radialis brevis", "Semitendinosus muscle",
    "Levator labii superioris", "Palmaris longus muscle", "Extensor hallucis brevis", "Vastus lateralis muscle",
    "Superficial head of flexor pollicis brevis", "Depressor anguli oris", "Flexor carpi radialis",
    "Flexor digiti minimi of hand", "Abductor hallucis", "Depressor labii inferioris", "Mentalis muscle",
    "Temporalis muscle", "Humeral head of extensor carpi ulnaris", "Ulnar head of extensor carpi ulnaris",
    "Abductor digiti minimi of hand", "Depressor septi nasi", "Adductor longus", "Extensor digiti minimi",
    "Sartorius muscle", "Serratus anterior muscle", "Vastus medialis muscle", "Ulnar head of flexor carpi ulnaris",
    "Humeral head of flexor carpi ulnaris", "Bucinator", "Pyramidalis muscle", "Teres major muscle",
    "Anterior belly of digastric muscle", "Sternohyoid muscle", "Gracilis muscle", "Superficial head of pronator teres",
    "Rectus abdominis muscle"}
NOT_MUSCLES = {"Linea alba", "Iliotibial tract", "Synovial sheaths of digits of hand"}   # shown as tendon / other
LAYER_NAMES = {2: "Superficial muscles", 3: "Deep muscles"}
KEEP = ["function", "nerve_supply", "blood_supply", "what_you_feel", "clinical_notes",
        "synergists", "antagonists", "layer", "layer_name"]

ML = {}
_mlp = os.path.join(os.path.expanduser("~"), "anatomy_export_full", "muscle_layers.json")
if os.path.exists(_mlp):
    with open(_mlp, encoding="utf-8") as _f: ML = json.load(_f)
    print("muscle layers loaded:", len(ML))

def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

for need in (os.path.join(SRC, "data", "index.json"), PUB):
    if not os.path.exists(need):
        raise SystemExit("Not found: " + need)
os.makedirs(DATA, exist_ok=True); os.makedirs(MODELS, exist_ok=True)

for g in glob.glob(os.path.join(SRC, "*.glb")):
    shutil.copy2(g, MODELS)
    print("model:", os.path.basename(g))

final, kept = {}, 0
for p in glob.glob(os.path.join(SRC, "data", "*.json")):
    name = os.path.basename(p)
    if name == "index.json": continue
    new = load(p)
    old_path = os.path.join(DATA, name)
    if os.path.exists(old_path):
        old = load(old_path); kept += 1
        for k in KEEP:
            if old.get(k): new[k] = old[k]
        for k in ("origin", "insertion"):
            if not new.get(k) and old.get(k): new[k] = old[k]
        if old.get("verified") is True: new["verified"] = True
    if new.get("type") == "muscle" and new["id"] in ML and new["id"] not in ARM_MUSCLES:
        new["layer"] = ML[new["id"]]["layer"]; new["layer_name"] = LAYER_NAMES[new["layer"]]
    if new["name"] in NOT_MUSCLES and new.get("type") == "muscle":
        new["type"] = "other"
    if new.get("type") == "muscle" and new["id"] not in ARM_MUSCLES:
        if new["name"] in TO_DEEP: new["layer"] = 3
        if new["name"] in TO_SUPERFICIAL: new["layer"] = 2
        new["layer_name"] = LAYER_NAMES.get(new["layer"], new.get("layer_name"))
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
    final[new["id"]] = new

idx = [{k: e[k] for k in ("id", "name", "layer", "type", "file")} for e in final.values()]
with open(os.path.join(DATA, "index.json"), "w", encoding="utf-8") as f:
    json.dump(idx, f, ensure_ascii=False, indent=2)
print(f"data: {len(final)} structures written ({kept} existing ones kept their content); index.json rebuilt")
