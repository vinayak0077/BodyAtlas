# Run from V:\Anatomy\anatomy-viewer :  python patch_left_markers.py
import shutil, sys
P = 'src/main.js'
raw = open(P, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

A1 = "  const box = new THREE.Box3();\n  Object.values(groups)"
B1 = """  // ---- mirrored origin/insertion markers for the left side ----
  Object.keys(markers).forEach((k) => {
    if (k.endsWith('|L')) return;
    const m = markers[k];
    const c = m.clone();
    c.applyMatrix4(flip);
    c.visible = false;
    m.parent.add(c);
    markers[k + '|L'] = c;
  });

""" + A1
A2 = "    [...arr(d.origin_markers), ...arr(d.insertion_markers)].forEach((n) => { if (markers[n]) markers[n].visible = true; });"
B2 = """    const sfx = id.endsWith('_l') ? '|L' : '';
    [...arr(d.origin_markers), ...arr(d.insertion_markers)].forEach((n) => { if (markers[n + sfx]) markers[n + sfx].visible = true; });"""

if 'const flip' not in s:
    sys.exit('Run patch_left.py first. Nothing changed.')
for a in (A1, A2):
    if s.count(a) != 1:
        sys.exit('Anchor not found exactly once, nothing changed:\n' + a)
shutil.copy(P, P + '.bak2')
s = s.replace(A1, B1).replace(A2, B2)
if crlf: s = s.replace('\n', '\r\n')
open(P, 'w', encoding='utf-8', newline='').write(s)
print('OK: left markers added. Backup: src/main.js.bak2')
