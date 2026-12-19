import shutil, sys

P = "src/main.js"
src = open(P, encoding="utf-8").read()

anchor = "  // ---- mirror right side to make the left side ----"
if src.count(anchor) != 1:
    sys.exit("Anchor not found exactly once - nothing changed.")
if "drop 3D group-label text" in src:
    sys.exit("Already patched.")

shutil.copy(P, "src/main.js.bak_floor")

add = (
    "  // drop 3D group-label text (ids ending _g) so it neither shows nor skews the framing box\n"
    "  Object.values(meshes).forEach((m) => {\n"
    "    if (/_g$/.test(m.userData.id) && m.parent) m.parent.remove(m);\n"
    "  });\n\n"
)
open(P, "w", encoding="utf-8").write(src.replace(anchor, add + anchor))
print("Patched. Backup: src/main.js.bak_floor")
