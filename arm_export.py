# Anatomy Explorer: right-arm export for Blender 4.1 + Z-Anatomy
# Run: Text > New, paste, Alt+P. Output: ~/anatomy_export (GLBs + data/*.json). Report appears in the text editor.
import bpy, os, re, json, traceback

SIDE = "r"   # "r" = right arm, "l" = left arm
OUT = os.path.join(os.path.expanduser("~"), "anatomy_export")

STRUCTS = [  # (Z-Anatomy name, layer, muscle group)
 ("Acromial part of deltoid muscle", "sup", "Deltoid muscle"),
 ("Clavicular part of deltoid muscle", "sup", "Deltoid muscle"),
 ("Scapular spinal part of deltoid muscle", "sup", "Deltoid muscle"),
 ("Long head of biceps brachii", "sup", "Biceps brachii muscle"),
 ("Short head of biceps brachii", "sup", "Biceps brachii muscle"),
 ("Long head of triceps brachii", "sup", "Triceps brachii muscle"),
 ("Lateral head of triceps brachii", "sup", "Triceps brachii muscle"),
 ("Brachioradialis muscle", "sup", None),
 ("Brachialis muscle", "deep", None),
 ("Coracobrachialis muscle", "deep", None),
 ("Medial head of triceps brachii", "deep", "Triceps brachii muscle"),
 ("Anconeus muscle", "deep", None),
 ("Humerus", "bone", None), ("Radius", "bone", None), ("Ulna", "bone", None),
 ("Scapula", "bone", None), ("Clavicle", "bone", None),
]
LAYER = {"sup": (2, "Superficial muscles"), "deep": (3, "Deep muscles"), "bone": (4, "Skeleton")}
FILES = {"sup": "arm_muscles_superficial.glb", "deep": "arm_muscles_deep.glb",
         "bone": "arm_bones.glb", "att": "arm_attachments.glb"}
MK = re.compile(r"^(.+)\.([oe])(\d?)([lr])$")

def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
def base(n): return n.rsplit(".", 1)[0]

def chain(o):
    out, p = [], o.parent
    while p and len(out) < 4:
        out.append(base(p.name)); p = p.parent
    return out

def wiki(*names):
    for n in names:
        t = bpy.data.texts.get(n) if n else None
        if t:
            ps = [p.strip() for p in t.as_string().split("\n") if p.strip()]
            if ps and ps[0].lower() == n.lower():
                ps = ps[1:]
            if ps:
                return n, ps
    return None, []

log = []
tmp = bpy.data.collections.new("_export_tmp")
bpy.context.scene.collection.children.link(tmp)

def baked(o, new_name):
    # temporary copy with modifiers applied and world position baked in
    hv = o.hide_viewport
    try: hg = o.hide_get()
    except RuntimeError: hg = None
    try:
        o.hide_viewport = False
        if hg is not None: o.hide_set(False)
    except RuntimeError:
        pass
    bpy.context.view_layer.update()
    try:
        me = bpy.data.meshes.new_from_object(
            o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    except Exception:
        me = None
    if me is None or len(me.vertices) == 0:
        me = o.data.copy()
    try:
        if hg is not None: o.hide_set(hg)
        o.hide_viewport = hv
    except RuntimeError:
        pass
    me.transform(o.matrix_world)
    me.materials.clear()
    ob = bpy.data.objects.new(new_name, me)
    tmp.objects.link(ob)
    return ob

def export(objs, fname):
    for o in list(bpy.context.view_layer.objects):
        try: o.select_set(False)
        except RuntimeError: pass
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, fname)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
        export_apply=False, export_materials='NONE', export_cameras=False,
        export_lights=False, export_yup=True)
    return os.path.getsize(path)

try:
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    mcol = bpy.data.collections.get("2: Muscular insertions")
    mk = {}
    for o in (mcol.objects if mcol else []):
        m = MK.match(o.name)
        if not m or o.type != 'MESH' or len(o.data.vertices) <= 2:
            continue
        # Z-Anatomy sometimes mislabels marker sides (e.g. ".ol" parented to Scapula.r),
        # so trust the parent bone's side when it has one
        ps = o.parent.name.rsplit(".", 1)[-1] if o.parent and "." in o.parent.name else ""
        if (ps if ps in ("l", "r") else m.group(4)) == SIDE:
            mk.setdefault(m.group(1), []).append((o, m))

    groups = {k: [] for k in FILES}
    entries, missing, done = {}, [], set()
    for name, lk, grp in STRUCTS:
        o = bpy.data.objects.get(f"{name}.{SIDE}")
        if o is None or o.type != 'MESH':
            missing.append(name); continue
        sid = f"{slug(name)}_{SIDE}"
        groups[lk].append(baked(o, sid))
        src, ps = wiki(name, grp)
        e = {"id": sid, "name": name, "layer": LAYER[lk][0], "layer_name": LAYER[lk][1],
             "type": "bone" if lk == "bone" else "muscle", "side": SIDE,
             "region": "upper limb", "file": FILES[lk], "node": sid,
             "group": grp, "hierarchy": chain(o),
             "text_from": src, "description": "\n\n".join(ps[:2]),
             "wiki_text": "\n\n".join(ps[2:]),
             "origin": [], "insertion": [], "origin_markers": [], "insertion_markers": [],
             "function": "", "nerve_supply": "", "blood_supply": "",
             "synergists": [], "antagonists": [], "related": [],
             "what_you_feel": "", "clinical_notes": "",
             "sources": [{"name": "Z-Anatomy 3D atlas (CC BY-SA 4.0); definitions from Wikipedia (CC BY-SA 3.0)",
                          "url": "https://www.z-anatomy.com/"}],
             "verified": False}
        for b in filter(None, (name, grp)):
            for mo, m in mk.get(b, []):
                kind = "origin" if m.group(2) == "o" else "insertion"
                mid = f"{slug(b)}__{kind}{m.group(3)}_{SIDE}"
                if mo.name not in done:
                    done.add(mo.name); groups["att"].append(baked(mo, mid))
                e[kind].append(base(mo.parent.name) if mo.parent else "?")
                e[kind + "_markers"].append(mid)
        entries[sid] = e

    for e in entries.values():
        e["origin"] = sorted(set(e["origin"])); e["insertion"] = sorted(set(e["insertion"]))
    for e in entries.values():
        if e["type"] != "muscle": continue
        for bone in set(e["origin"] + e["insertion"]):
            bid = f"{slug(bone)}_{SIDE}"
            if bid in entries:
                e["related"].append(bid); entries[bid]["related"].append(e["id"])
        for x in entries.values():
            if x is not e and x["type"] == "muscle" and x["group"] and x["group"] == e["group"]:
                e["related"].append(x["id"])
    for e in entries.values():
        e["related"] = sorted(set(e["related"]))

    log.append(f"Output folder: {OUT}\nSide: {SIDE}\n")
    for k, objs in groups.items():
        if objs:
            size = export(objs, FILES[k])
            vt = sum(len(x.data.vertices) for x in objs)
            log.append(f"{FILES[k]}: {len(objs)} objects, {vt:,} verts, {size/1024:.0f} KB")
    for e in entries.values():
        with open(os.path.join(OUT, "data", e["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(e, f, ensure_ascii=False, indent=2)
    idx = [{k: e[k] for k in ("id", "name", "layer", "type", "file")} for e in entries.values()]
    with open(os.path.join(OUT, "data", "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)

    log.append(f"\nMISSING (name not found): {missing}")
    log.append("\nPER STRUCTURE:")
    for e in entries.values():
        log.append(f"{e['name']}: origin={e['origin']} insertion={e['insertion']} "
                   f"| text={e['text_from']} ({len(e['description'])+len(e['wiki_text'])} chars)")
except Exception:
    log.append("ERROR:\n" + traceback.format_exc())
finally:
    for ob in list(tmp.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp)
    t = bpy.data.texts.new("arm_report")
    t.write("\n".join(log))
    for area in bpy.context.screen.areas:
        if area.type == 'TEXT_EDITOR':
            area.spaces.active.text = t
