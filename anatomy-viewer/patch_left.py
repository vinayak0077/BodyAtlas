# Run from V:\Anatomy\anatomy-viewer :  python patch_left.py
import shutil, sys
P = 'src/main.js'
raw = open(P, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

A1 = "(cache[id] ??= fetch(`${BASE}data/${id}.json`)"
B1 = "(cache[id] ??= fetch(`${BASE}data/${id.endsWith('_l') ? id.slice(0, -2) + '_r' : id}.json`)"
A2 = "    .then((r) => { if (!r.ok) throw new Error(id); return r.json(); })\n"
B2 = A2 + "    .then((d) => (id.endsWith('_l') ? { ...d, id, name: index[id]?.name ?? d.name } : d))\n"
A3 = "  const box = new THREE.Box3();\n  Object.values(groups)"
B3 = """  // ---- mirror right side to make the left side ----
  const nameL = (t) => t.replace(/([._\\s])([rR])$/, (m, p, c) => p + (c === 'R' ? 'L' : 'l'));
  const mid = new THREE.Box3();
  Object.values(meshes).filter((m) => !m.userData.id.endsWith('_r') && m.userData.layer === 4).forEach((m) => mid.expandByObject(m));
  const mx = mid.isEmpty() ? 0 : (mid.min.x + mid.max.x) / 2;
  const flip = new THREE.Matrix4().makeTranslation(mx, 0, 0)
    .multiply(new THREE.Matrix4().makeScale(-1, 1, 1))
    .multiply(new THREE.Matrix4().makeTranslation(-mx, 0, 0));
  Object.values(meshes).filter((m) => m.userData.id.endsWith('_r')).forEach((m) => {
    const e = index[m.userData.id];
    const id = e.id.slice(0, -2) + '_l';
    const c = m.clone();
    c.material = m.material.clone();
    c.userData = { ...m.userData, id };
    c.applyMatrix4(flip);
    index[id] = { ...e, id, name: nameL(e.name) };
    byName[index[id].name] = id;
    groups[e.layer].add(c);
    meshes[id] = c;
  });

""" + A3

for a in (A1, A2, A3):
    if s.count(a) != 1:
        sys.exit('Anchor not found exactly once, nothing changed:\n' + a)
shutil.copy(P, P + '.bak')
s = s.replace(A1, B1).replace(A2, B2).replace(A3, B3)
if crlf: s = s.replace('\n', '\r\n')
open(P, 'w', encoding='utf-8', newline='').write(s)
print('OK: left side added. Backup: src/main.js.bak')
