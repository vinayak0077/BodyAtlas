import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import './style.css';

/* ---------- PHASE4 look: every colour and tunable for the 3D scene lives here ---------- */
const LOOK = {
  colors: {
    muscle: '#B4584E', bone: '#D8D0BF', organ: '#C27A6E', nerve: '#E3C45A', vessel: '#4F8FE0', brain: '#B79AD6',
    other: '#C9B99A',                         // optional "other" structures
    origin: '#5FAE88', insertion: '#C9954A',  // attachment markers (same as --origin-c / --insert-c)
    cyan: '#22D3EE',                          // hover / selection glow, floor rings (same as --cyan)
  },
  bg: { center: '#0D1116', edge: '#050506' }, // faint radial gradient behind the body
  light: {
    ambientSky: '#9FB0C8', ambientGround: '#07080B', ambient: 0.32, // low ambient
    key: '#FFF3E8', keyI: 1.45,                                      // soft warm key, rides with the camera
    rim: '#3FD6EE', rimI: 2.1,                                       // cool cyan rim, always behind the subject
  },
  floor: { opacity: 0.55, radius: 0.5 },      // radius = fraction of body height
  fx: { hover: 0.22, selected: 0.7, dimTo: 0.62, rate: 9 }, // emissive strengths, brightness of dimmed meshes, ease speed (1/s)
  focusMs: [450, 1100],                       // camera glide time on select (short hop .. long hop)
  auto: { speed: 0.6, startDelayMs: 2500, resumeMs: 12000 }, // idle rotate; resumeMs: Infinity = never resume after interaction
  jitter: 0.025, deepMuscleL: -0.05,          // per-mesh lightness variation, deep-muscle shift
};

const BASE = import.meta.env.BASE_URL;
const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

const txt = (v) => (v == null ? '' : Array.isArray(v) ? v.map(txt).filter(Boolean).join('\n\n') : typeof v === 'object' ? Object.values(v).map(txt).filter(Boolean).join('\n\n') : String(v));
const arr = (v) => (v == null || v === '' ? [] : Array.isArray(v) ? v : [v]);

const LAYERS = { 2: 'Superficial muscles', 3: 'Deep muscles', 4: 'Skeleton', 5: 'Organs', 6: 'Nerves and vessels', 7: 'Brain' };
const LAYER_KEY = { 2: 'muscle', 3: 'muscle', 4: 'bone', 5: 'organ', 6: 'nerve', 7: 'brain' };
const COLORS = Object.fromEntries(Object.entries(LAYER_KEY).map(([l, k]) => [l, new THREE.Color(LOOK.colors[k]).getHex()]));
const FILES = ['body_muscles', 'body_bones', 'body_attachments', 'body_joints', 'body_organs', 'body_nv', 'body_brain'];

const state = { level: 2, isolate: false, selected: null, hovered: null, showOther: false };
const index = {}, byName = {}, meshes = {}, markers = {}, cache = {}, groups = {}, opacity = {};
let focusTarget = null, home = null;

/* ---------- 3D scene ---------- */
const view = $('#view');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
view.prepend(renderer.domElement);
const cv = renderer.domElement;
cv.setAttribute('role', 'img');
cv.setAttribute('aria-label', 'Interactive 3D human body. Use the layer list and search to explore structures.');

const scene = new THREE.Scene();
scene.background = makeBackdrop();
const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 50);
scene.add(camera);
scene.add(new THREE.HemisphereLight(LOOK.light.ambientSky, LOOK.light.ambientGround, LOOK.light.ambient));
const key = new THREE.DirectionalLight(LOOK.light.key, LOOK.light.keyI);
key.position.set(1.2, 1.6, 2.2);
camera.add(key);
scene.add(key.target);
const rim = new THREE.DirectionalLight(LOOK.light.rim, LOOK.light.rimI); // placed behind the subject every frame in tick()
scene.add(rim, rim.target);
const controls = new OrbitControls(camera, cv);
controls.enableDamping = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
controls.autoRotateSpeed = LOOK.auto.speed;

/* idle auto-rotate: off after any interaction, back after LOOK.auto.resumeMs of quiet */
let idleAt = Infinity, sceneR = 3;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const interact = () => { idleAt = performance.now() + LOOK.auto.resumeMs; controls.autoRotate = false; };
['pointerdown', 'wheel', 'keydown', 'touchstart'].forEach((t) => document.addEventListener(t, interact, { capture: true, passive: true }));
controls.addEventListener('start', () => { focusTarget = null; interact(); }); // dragging cancels a running camera glide

function makeBackdrop() {
  const W = 512, c = document.createElement('canvas');
  c.width = c.height = W;
  const g = c.getContext('2d'), grad = g.createRadialGradient(W / 2, W * 0.46, 0, W / 2, W * 0.46, W * 0.78);
  grad.addColorStop(0, LOOK.bg.center); grad.addColorStop(1, LOOK.bg.edge);
  g.fillStyle = grad; g.fillRect(0, 0, W, W);
  const img = g.getImageData(0, 0, W, W), d = img.data; // 1-level dither so the dark gradient doesn't band
  for (let i = 0; i < d.length; i += 4) { const n = Math.random() * 2 - 1; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  g.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/* faint ring + tick floor under the feet (not pickable, not part of the framing box) */
function addFloor(box, c, s) {
  const R = s.y * LOOK.floor.radius, S = 1024, h = S / 2, cvs = document.createElement('canvas');
  cvs.width = cvs.height = S;
  const g = cvs.getContext('2d'), n = parseInt(LOOK.colors.cyan.slice(1), 16);
  const rgba = (a) => `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  const glow = g.createRadialGradient(h, h, 0, h, h, h);
  glow.addColorStop(0, rgba(0.16)); glow.addColorStop(0.5, rgba(0.05)); glow.addColorStop(1, rgba(0));
  g.fillStyle = glow; g.fillRect(0, 0, S, S);
  g.lineWidth = 2;
  [[0.28, 0.3], [0.55, 0.24], [0.82, 0.4]].forEach(([r, a]) => { g.strokeStyle = rgba(a); g.beginPath(); g.arc(h, h, r * h, 0, Math.PI * 2); g.stroke(); });
  g.strokeStyle = rgba(0.4);
  for (let i = 0; i < 24; i++) {
    const a = (i * Math.PI) / 12, r1 = (i % 6 === 0 ? 0.9 : 0.86) * h;
    g.beginPath(); g.moveTo(h + Math.cos(a) * 0.82 * h, h + Math.sin(a) * 0.82 * h); g.lineTo(h + Math.cos(a) * r1, h + Math.sin(a) * r1); g.stroke();
  }
  g.globalCompositeOperation = 'destination-in'; // fade everything out toward the edge
  const mask = g.createRadialGradient(h, h, h * 0.7, h, h, h);
  mask.addColorStop(0, 'rgba(0,0,0,1)'); mask.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = mask; g.fillRect(0, 0, S, S);
  const tex = new THREE.CanvasTexture(cvs);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(R * 2, R * 2),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: LOOK.floor.opacity, depthWrite: false, toneMapped: false }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(c.x, box.min.y - s.y * 0.004, c.z);
  floor.renderOrder = -1;
  scene.add(floor);
}

new ResizeObserver(() => {
  const w = view.clientWidth, h = view.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}).observe(view);

/* ---------- data ---------- */
const getData = (id) =>
  (cache[id] ??= fetch(`${BASE}data/${index[id]?.mirrored ? id.slice(0, -2) + '_r' : id}.json`)
    .then((r) => { if (!r.ok) throw new Error(id); return r.json(); })
    .then((d) => (index[id]?.mirrored ? { ...d, id, name: index[id]?.name ?? d.name } : d))
    .catch((err) => { delete cache[id]; throw err; }));

/* ---------- PHASE7 first impression: loader progress, intro turn, hint card ---------- */
const ldBar = $('#ldBar');
const ldText = $('#ldText'), ldStage = $('#ldStage'), ldRoot = $('#loading');
const loadProg = (p) => { if (ldBar) ldBar.style.transform = `scaleX(${Math.max(0.04, Math.min(1, p))})`; };
const STAGE = { body_muscles: 'Muscles', body_bones: 'Bones', body_attachments: 'Attachments', body_joints: 'Joints', body_organs: 'Organs', body_nv: 'Nerves and vessels', body_brain: 'Brain' };
const ldActive = () => ldRoot && !ldRoot.classList.contains('done') && !ldRoot.classList.contains('failed');
const fileProg = {};
function setFileProg(f, v) {
  fileProg[f] = Math.max(fileProg[f] || 0, v);
  const frac = Object.values(fileProg).reduce((a, b) => a + b, 0) / FILES.length;
  loadProg(0.06 + 0.88 * frac);
  if (!ldActive()) return;
  if (ldText) ldText.textContent = `Loading anatomy ${Math.round(frac * 100)}%`;
  const next = FILES.find((x) => (fileProg[x] || 0) < 1);
  if (ldStage && next) ldStage.textContent = `${STAGE[next] || next}`;
}
// slow connection: tell people it is still working instead of leaving a frozen-looking bar
setTimeout(() => { if (ldActive() && ldStage) ldStage.textContent = 'Still working. The 3D models are large, slow connections take longer.'; }, 8000);
const loadFile = (ld, f) => ld
  .loadAsync(`${BASE}models/${f}.glb`, (ev) => setFileProg(f, ev.lengthComputable && ev.total ? (ev.loaded / ev.total) * 0.95 : 0))
  .then((g) => { setFileProg(f, 1); return g; })
  .catch((e) => { throw new Error(`${f}.glb: ${(e && e.message) || e}`); });

const SEEN_KEY = 'anatomy-explorer:intro-seen';
const seenIntro = () => { try { return localStorage.getItem(SEEN_KEY) === '1'; } catch (e) { return false; } };
const markSeen = () => { try { localStorage.setItem(SEEN_KEY, '1'); } catch (e) { /* storage blocked: just show it again next time */ } };
const _io = new THREE.Vector3(), _iy = new THREE.Vector3(0, 1, 0);

function showHint() {
  const card = $('#intro');
  if (!card) return;
  card.hidden = false;
  view.classList.add('tips');
  let closed = false;
  const onAny = (e) => { if (!card.contains(e.target)) close(); };
  function close() {
    if (closed) return;
    closed = true;
    markSeen();
    document.removeEventListener('pointerdown', onAny, true);
    document.removeEventListener('wheel', close, true);
    card.classList.add('out');
    setTimeout(() => { card.hidden = true; view.classList.remove('tips'); }, 220);
  }
  $('#introClose').addEventListener('click', close);
  setTimeout(() => { // give people time to read before any click elsewhere dismisses it
    if (closed) return;
    document.addEventListener('pointerdown', onAny, true);
    document.addEventListener('wheel', close, { capture: true, passive: true });
  }, 3500);
}

function introStart() {
  const root = document.documentElement;
  root.classList.remove('booting');
  root.classList.add('intro');
  if (!seenIntro()) showHint();
  if (reduceMotion.matches || !home) return;
  const off = home.pos.clone().sub(home.target), t0 = performance.now(), DUR = 2600;
  let live = true;
  const stop = () => { live = false; };
  ['pointerdown', 'wheel', 'keydown', 'touchstart'].forEach((t) => document.addEventListener(t, stop, { capture: true, once: true, passive: true }));
  const step = (now) => { // slow ease-out turn into the front view (same direction as the idle auto-rotate)
    if (!live) return;
    const p = Math.min(1, (now - t0) / DUR), k = 1 - Math.pow(1 - p, 3);
    camera.position.copy(home.target).add(_io.copy(off).multiplyScalar(1 + 0.14 * (1 - k)).applyAxisAngle(_iy, 0.9 * (1 - k)));
    if (p < 1) requestAnimationFrame(step);
  };
  step(t0);
}

async function init() {
  const res = await fetch(`${BASE}data/index.json`);
  if (!res.ok) throw new Error(`data/index.json: HTTP ${res.status}`);
  const list = await res.json();
  list.forEach((e) => { index[e.id] = e; byName[e.name] = e.id; });

  [2, 3, 4, 5, 6, 7].forEach((l) => { groups[l] = new THREE.Group(); opacity[l] = 1; scene.add(groups[l]); });
  const markerGroup = new THREE.Group();
  scene.add(markerGroup);

  const loader = new GLTFLoader();
  const draco = new DRACOLoader();
  draco.setDecoderPath(`${BASE}draco/`);
  loader.setDRACOLoader(draco);
  const gltfs = await Promise.all(FILES.map((f) => loadFile(loader, f)));
  let n = 0;
  gltfs.forEach((gl) => {
    const found = [];
    gl.scene.traverse((o) => { if (o.isMesh) found.push(o); });
    found.forEach((m) => {
      const e = index[m.name];
      if (e) {
        const base = e.type === 'other' ? LOOK.colors.other : e.type === 'vessel' ? LOOK.colors.vessel : LOOK.colors[LAYER_KEY[e.layer]];
        const mat = new THREE.MeshStandardMaterial({ color: base, roughness: 0.6, metalness: 0, side: THREE.DoubleSide });
        mat.color.offsetHSL(0, 0, ((n++) % 3 - 1) * LOOK.jitter + (e.layer === 3 ? LOOK.deepMuscleL : 0));
        m.material = mat;
        m.userData = { id: e.id, layer: e.layer, other: e.type === 'other' };
        if (e.type === 'other') m.visible = false;
        groups[e.layer].add(m);
        meshes[e.id] = m;
      } else {
        m.material = new THREE.MeshBasicMaterial({
          color: m.name.includes('__insertion') ? LOOK.colors.insertion : LOOK.colors.origin,
          transparent: true, opacity: 0.95, depthTest: false,
        });
        m.renderOrder = 10;
        m.visible = false;
        markerGroup.add(m);
        markers[m.name] = m;
      }
    });
  });

  // drop 3D group-label text (ids ending _g) so it neither shows nor skews the framing box
  Object.values(meshes).forEach((m) => {
    if (/_g$/.test(m.userData.id) && m.parent) m.parent.remove(m);
  });

  // ---- mirror right side to make the left side ----
  const nameL = (t) => t.replace(/([._\s])([rR])$/, (m, p, c) => p + (c === 'R' ? 'L' : 'l'));
  const mid = new THREE.Box3();
  Object.values(meshes).filter((m) => !m.userData.id.endsWith('_r') && m.userData.layer === 4 && !m.userData.other).forEach((m) => mid.expandByObject(m));
  const mx = mid.isEmpty() ? 0 : (mid.min.x + mid.max.x) / 2;
  const flip = new THREE.Matrix4().makeTranslation(mx, 0, 0)
    .multiply(new THREE.Matrix4().makeScale(-1, 1, 1))
    .multiply(new THREE.Matrix4().makeTranslation(-mx, 0, 0));
  Object.values(meshes).filter((m) => m.userData.id.endsWith('_r') && !index[m.userData.id.slice(0, -2) + '_l']).forEach((m) => {
    const e = index[m.userData.id];
    const id = e.id.slice(0, -2) + '_l';
    const c = m.clone();
    c.material = m.material.clone();
    c.userData = { ...m.userData, id };
    c.applyMatrix4(flip);
    index[id] = { ...e, id, name: nameL(e.name), mirrored: true };
    byName[index[id].name] = id;
    groups[e.layer].add(c);
    meshes[id] = c;
  });

  // ---- mirrored origin/insertion markers for the left side ----
  Object.keys(markers).forEach((k) => {
    if (k.endsWith('|L')) return;
    const m = markers[k];
    const c = m.clone();
    c.applyMatrix4(flip);
    c.visible = false;
    m.parent.add(c);
    markers[k + '|L'] = c;
  });

  const box = new THREE.Box3();
  Object.values(groups).forEach((g) => box.expandByObject(g));
  const c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  const dist = Math.max(s.x, s.y) * 1.7;
  sceneR = dist;
  addFloor(box, c, s);
  idleAt = performance.now() + LOOK.auto.startDelayMs;
  camera.near = dist / 100; camera.far = dist * 20; camera.updateProjectionMatrix();
  controls.minDistance = dist * 0.12; controls.maxDistance = dist * 3;
  camera.position.set(c.x, c.y, c.z + dist);
  controls.target.copy(c);
  home = { pos: camera.position.clone(), target: c.clone() };

  buildStops();
  setLevel(2);
  renderEmpty();
  loadProg(1);
  $('#loading').classList.add('done');
  introStart();
}

/* ---------- layers ---------- */
function buildStops() {
  const box = $('#stops');
  Object.entries(LAYERS).forEach(([l, name]) => {
    const b = el('button', 'stop', name);
    b.type = 'button';
    b.dataset.l = l;
    b.onclick = () => setLevel(+l);
    box.append(b);
  });
}

const brainCat = {};
const BRAIN_PARTS = [['cortex', 'Cortex', '#d9a3a0'], ['white', 'White matter', '#d6d1c4'], ['cerebellum', 'Cerebellum', '#c4967f'],
  ['stem', 'Brainstem', '#9fae9f'], ['ventricle', 'Ventricles', '#88a4b8'], ['deep', 'Deep nuclei', '#c8a86f']];
const bOn = {}, bList = {}, bCount = {};
let brainUI = null, brainFading = false, camTw = null, cineEl = null;

/* PHASE6: cinematic zoom = camera glide + vignette pulse */
const cine = () => (cineEl ??= $('#view').appendChild(el('div', 'cine')));
function cinePulse() { const c = cine(); c.classList.remove('go'); void c.offsetWidth; c.classList.add('go'); }
function camGo(pos, tgt) {
  if (reduceMotion.matches) { camera.position.copy(pos); controls.target.copy(tgt); return; }
  camTw = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos.clone(), t1: tgt.clone(), s: performance.now(), d: 1100 };
}
controls.addEventListener('start', () => { camTw = null; });

/* runs every frame from tick(): camera glide + per-mesh fade of hidden brain parts */
function brainTick(now, dt) {
  if (camTw) {
    const p = Math.min(1, (now - camTw.s) / camTw.d), k = easeInOut(p);
    camera.position.lerpVectors(camTw.p0, camTw.p1, k);
    controls.target.lerpVectors(camTw.t0, camTw.t1, k);
    if (p >= 1) camTw = null;
  }
  if (!brainFading) return;
  const rate = reduceMotion.matches ? 1 : Math.min(1, dt * 9);
  let busy = false;
  Object.keys(bList).forEach((k) => {
    const t = bOn[k] ? 1 : 0;
    bList[k].forEach((m) => {
      let f = m.userData.bf ?? 1;
      if (f === t) return;
      f += (t - f) * rate;
      if (Math.abs(f - t) < 0.01) f = t; else busy = true;
      m.userData.bf = f;
      const o = opacity[7] * f, tr = o < 0.999;
      if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; }
      m.material.opacity = o;
      m.visible = f > 0.01;
    });
  });
  brainFading = busy;
}

async function buildBrainUI() {
  if (brainUI) return brainUI;
  try { Object.assign(brainCat, await (await fetch(`${BASE}data/brain_groups.json`)).json()); } catch (e) { return null; }
  if (brainUI) return brainUI;
  BRAIN_PARTS.forEach(([k]) => { bOn[k] = true; bList[k] = []; bCount[k] = 0; });
  Object.entries(brainCat).forEach(([id, k]) => {
    if (!bList[k]) return;
    const tw = id.endsWith('_r') ? id.slice(0, -2) + '_l' : null;
    [meshes[id], tw && index[tw]?.mirrored ? meshes[tw] : null].forEach((m) => {
      if (m && !m.userData.other) { bList[k].push(m); bCount[k]++; }
    });
  });
  const parts = BRAIN_PARTS.filter(([k]) => bCount[k]);
  const card = el('section', 'bcard');
  card.id = 'brainCard';
  card.setAttribute('aria-label', 'Brain regions');
  const reset = el('button', 'bc-reset', 'Show all');
  reset.type = 'button';
  const head = el('div', 'bc-head');
  head.append(el('h3', 'bc-title', 'Brain'), reset);
  const chips = el('div', 'bc-chips');
  chips.setAttribute('role', 'group');
  chips.setAttribute('aria-label', 'Show or hide brain regions');
  const vis = el('ul', 'bc-vis');
  vis.setAttribute('aria-live', 'polite');
  const cnt = el('p', 'bc-count');
  const btn = {};
  const sync = () => {
    const on = parts.filter(([k]) => bOn[k]);
    parts.forEach(([k]) => btn[k].setAttribute('aria-pressed', String(bOn[k])));
    reset.disabled = on.length === parts.length;
    vis.replaceChildren(...(on.length
      ? on.map(([, l, col]) => { const li = el('li', '', l); li.style.setProperty('--dc', col); return li; })
      : [el('li', 'none', 'Nothing shown')]));
    cnt.textContent = `${on.reduce((n, [k]) => n + bCount[k], 0)} of ${parts.reduce((n, [k]) => n + bCount[k], 0)} structures`;
  };
  parts.forEach(([k, label, col]) => {
    const b = el('button', 'bchip');
    b.type = 'button';
    const dot = el('i', 'bdot');
    dot.style.setProperty('--dc', col);
    dot.setAttribute('aria-hidden', 'true');
    b.append(dot, el('span', '', label), el('em', '', String(bCount[k])));
    b.onclick = () => { bOn[k] = !bOn[k]; brainFading = true; sync(); };
    btn[k] = b;
    chips.append(b);
  });
  reset.onclick = () => { parts.forEach(([k]) => (bOn[k] = true)); brainFading = true; sync(); };
  card.append(head, chips, vis, cnt);
  $('#view').append(card);
  sync();
  brainUI = card;
  return card;
}
function brainShow(on) {
  if (!brainUI) return;
  void brainUI.offsetWidth;
  brainUI.classList.toggle('on', on);
}
function brainEnter(prev, l) {
  if (l === 7) buildBrainUI().then((u) => { if (u && state.level === 7) brainShow(true); });
  else brainShow(false);
  if ((l === 7) !== (prev === 7)) cinePulse();
}

let savedMinD = null;
function brainZoom(prev, l) {
  if (!home || !groups[7]) return;
  brainEnter(prev, l);
  if (l === 7 && prev !== 7) {
    const bb = new THREE.Box3().setFromObject(groups[7]);
    if (bb.isEmpty()) return;
    const c = bb.getCenter(new THREE.Vector3()), s = bb.getSize(new THREE.Vector3());
    const dist = Math.max(s.x, s.y, s.z) * 2.2;
    savedMinD = controls.minDistance;
    controls.minDistance = dist * 0.2;
    focusTarget = null; camGo(new THREE.Vector3(c.x, c.y, c.z + dist), c);
  } else if (prev === 7 && l !== 7) {
    if (savedMinD != null) controls.minDistance = savedMinD;
    focusTarget = null; camGo(home.pos, home.target);
  }
}

function setLevel(l) {
  const prevLevel = state.level;
  state.level = l;
  brainZoom(prevLevel, l);
  $('#level').value = l;
  $('#lvlName').textContent = LAYERS[l];
  $('#lvlNote').textContent = state.isolate
    ? 'Only this layer is shown.'
    : l === 2 ? 'All layers shown. Skin is not available yet.'
    : 'Layers above are peeled away; deeper layers stay visible.';
  document.querySelectorAll('.stop').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.l === l)));
  stopReveal();
}

const targetOpacity = (l) => (state.isolate ? (l === state.level ? 1 : 0) : l >= state.level ? 1 : 0);

function applyOpacity(l, o) {
  groups[l].visible = o > 0.01;
  groups[l].children.forEach((m) => {
    const oo = o * (m.userData.bf ?? 1), tr = oo < 0.999;
    if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; }
    m.material.opacity = oo;
  });
}

function applyOther() {
  Object.values(meshes).forEach((m) => { if (m.userData.other) m.visible = state.showOther; });
}
$('#other').addEventListener('change', (e) => { state.showOther = e.target.checked; applyOther(); });
$('#level').addEventListener('input', (e) => setLevel(+e.target.value));
$('#iso').addEventListener('change', (e) => { state.isolate = e.target.checked; setLevel(state.level); });
/* PHASE2: arrow up/down changes layer (ignored while typing or in form controls) */
document.addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || !home) return;
  if (e.target.closest && e.target.closest('input, textarea, select, summary, .search, [contenteditable]')) return;
  const n = Math.min(7, Math.max(2, state.level + (e.key === 'ArrowDown' ? 1 : -1)));
  if (n === state.level) return;
  e.preventDefault();
  setLevel(n);
});
$('#home').addEventListener('click', () => {
  if (!home) return;
  camera.position.copy(home.pos); controls.target.copy(home.target); focusTarget = null;
});

/* ---------- picking ---------- */
let pickAll = null;
const ray = new THREE.Raycaster();
const ndc = new THREE.Vector2();
function pick(ev) {
  const r = cv.getBoundingClientRect();
  ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const list = (home ? (pickAll ??= Object.values(meshes)) : Object.values(meshes)).filter((m) => m.visible && opacity[m.userData.layer] > 0.6);
  const hit = ray.intersectObjects(list, false)[0];
  return hit ? hit.object.userData.id : null;
}

/* PHASE4: hover / selected / dimmed are eased per mesh in updateFx() (run from tick); paint() just flags work */
const fxMap = new WeakMap();
const GLOW = new THREE.Color(LOOK.colors.cyan);
let fxDirty = true;
function fxOf(m) {
  let f = fxMap.get(m);
  if (!f) {
    f = { base: m.material.color.clone(), h: 0, s: 0, d: 0 };
    m.material.emissive.copy(GLOW);
    m.material.emissiveIntensity = 0;
    fxMap.set(m, f);
  }
  return f;
}
function paint() { fxDirty = true; }

const fxStep = (v, t, k) => (Math.abs(t - v) < 0.004 ? t : v + (t - v) * k);
function updateFx(dt) {
  if (!fxDirty) return;
  const F = LOOK.fx, k = 1 - Math.exp(-dt * F.rate), hasSel = !!state.selected;
  let moving = false;
  for (const id in meshes) {
    const m = meshes[id], f = fxOf(m);
    const sel = id === state.selected, hov = id === state.hovered;
    const tS = sel ? 1 : 0, tH = hov && !sel ? 1 : 0, tD = hasSel && !sel ? (hov ? 0.35 : 1) : 0;
    const s = fxStep(f.s, tS, k), h = fxStep(f.h, tH, k), d = fxStep(f.d, tD, k);
    if (s !== f.s || h !== f.h || d !== f.d) {
      f.s = s; f.h = h; f.d = d;
      m.material.emissiveIntensity = h * F.hover + s * F.selected;
      m.material.color.copy(f.base).multiplyScalar(1 - d * (1 - F.dimTo));
    }
    if (s !== tS || h !== tH || d !== tD) moving = true;
  }
  fxDirty = moving;
}

let down = null, moveQueued = false;
cv.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; });
cv.addEventListener('pointerup', (e) => {
  if (down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 5) select(pick(e));
  down = null;
});
cv.addEventListener('pointermove', (e) => {
  const tip = $('#tip');
  if (e.buttons) { setHover(null); tip.hidden = true; return; }
  if (moveQueued) return;
  moveQueued = true;
  requestAnimationFrame(() => {
    moveQueued = false;
    const id = pick(e);
    setHover(id);
    tip.hidden = !id;
    if (id) { tip.textContent = index[id].name; tip.style.left = e.clientX + 14 + 'px'; tip.style.top = e.clientY + 14 + 'px'; }
  });
});
cv.addEventListener('pointerleave', () => { setHover(null); $('#tip').hidden = true; });

function setHover(id) {
  if (state.hovered === id) return;
  const prev = state.hovered;
  state.hovered = id;
  if (prev) paint(prev);
  if (id) paint(id);
  cv.style.cursor = id ? 'pointer' : 'grab';
}

/* ---------- selection and panel ---------- */
async function select(id) {
  const prev = state.selected;
  state.selected = id;
  if (prev) paint(prev);
  Object.values(markers).forEach((m) => (m.visible = false));
  if (!id) { sheetAuto(null); return renderEmpty(); }
  sheetAuto(id);
  paint(id);
  const e = index[id];
  if (e.type === 'other' && !state.showOther) { state.showOther = true; $('#other').checked = true; applyOther(); }
  if (state.isolate ? e.layer !== state.level : e.layer < state.level) setLevel(e.layer);
  focusTarget = new THREE.Box3().setFromObject(meshes[id]).getCenter(new THREE.Vector3());
  if (!cache[id]) renderSkeleton(e);
  try {
    const d = await getData(id);
    if (state.selected !== id) return;
    const sfx = index[id]?.mirrored ? '|L' : '';
    [...arr(d.origin_markers), ...arr(d.insertion_markers)].forEach((n) => { if (markers[n + sfx]) markers[n + sfx].visible = true; });
    renderPanel(d);
  } catch (err) {
    console.error('Panel failed for', id, err);
    if (state.selected !== id) return;
    $('#info').replaceChildren(el('h2', '', e.name), el('p', 'muted', `Could not show details: ${err && err.message ? err.message : err}`));
  }
}

/* PHASE3 info panel */
function panelWrap(...kids) {
  const d = el('div', 'pi');
  d.append(...kids);
  $('#info').replaceChildren(d);
  $('#panel').scrollTop = 0;
  return d;
}

function renderEmpty() {
  const ico = el('div', 'empty-ico');
  ico.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="5" r="2.2"/><path d="M12 8v7M7 10.5l5-2.5 5 2.5M9.5 21l2.5-6 2.5 6"/></svg>';
  const keys = el('ul', 'keys');
  [['Drag', 'Rotate'], ['Scroll', 'Zoom'], ['Right-drag', 'Pan'], ['\u2191 \u2193', 'Change layer'], ['Esc', 'Close panel']].forEach(([k, t]) => {
    const li = el('li', '', t);
    li.append(el('kbd', '', k));
    keys.append(li);
  });
  const box = el('div', 'empty');
  box.append(ico, el('h2', '', 'Human body'),
    el('p', 'muted', 'Click a muscle or bone in the 3D view, or search above, to see what it is and how it connects to its neighbours.'), keys);
  panelWrap(box);
}

function renderSkeleton(e) {
  const box = el('div', 'skel-wrap');
  box.setAttribute('aria-busy', 'true');
  box.append(el('div', 'skel t'), el('div', 'skel s'), el('div', 'skel c'), el('div', 'skel c'), el('div', 'skel c'));
  panelWrap(box);
}

const chip = (label, id) => {
  const b = el('button', 'chip', label);
  b.type = 'button';
  if (id) b.onclick = () => select(id); else b.disabled = true;
  return b;
};
function attachRow(cls, label, names) {
  const r = el('div', 'arow');
  const l = el('span', 'albl');
  l.append(el('i', 'dot ' + cls), label);
  r.append(l);
  if (names.length) names.forEach((n) => r.append(chip(n, byName[n])));
  else r.append(el('span', 'muted', 'Not recorded'));
  return r;
}

function renderWiki(text, root) {
  let buf = [];
  const flush = () => { if (buf.length) { root.append(el('p', '', buf.join(' '))); buf = []; } };
  text.split(/\r?\n/).forEach((raw) => {
    const line = raw.trim();
    if (!line) return flush();
    const h = line.match(/^(=+)\s*(.*?)\s*\1$/);
    if (h) { flush(); if (h[2]) root.append(el(h[1].length > 2 ? 'h5' : 'h4', '', h[2])); return; }
    if (/^https?:\/\/\S+$/.test(line)) {
      flush();
      const a = el('a', '', 'Read the full article on Wikipedia');
      a.href = line; a.target = '_blank'; a.rel = 'noopener';
      const lp = el('p', ''); lp.append(a); root.append(lp);
      return;
    }
    buf.push(line);
  });
  flush();
}

function renderPanel(d) {
  const e = index[state.selected] || {};
  let n = 0;
  const card = (title, open) => {
    const c = el('details', 'card');
    c.open = !!open;
    c.style.setProperty('--d', n++ * 45 + 'ms');
    c.append(el('summary', '', title));
    c.body = el('div', 'card-body');
    c.append(c.body);
    return c;
  };
  const paras = (root, t) => txt(t).split('\n\n').filter(Boolean).forEach((s) => root.append(el('p', '', s)));
  const out = [];

  const close = el('button', 'close');
  close.type = 'button';
  close.title = 'Close (Esc)';
  close.setAttribute('aria-label', 'Close panel');
  close.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/></svg>';
  close.onclick = () => select(null);

  const title = el('div', 'p-title');
  title.append(el('h2', '', d.name));
  const latin = txt(d.latin_name || d.latin || d.latin_term || d.terminologia_anatomica);
  const side = e.mirrored ? 'Left' : txt(d.side) || (/\bright\b/i.test(d.name || '') ? 'Right' : '');
  const sub = [latin, side].filter(Boolean).join(' \u00b7 ');
  if (sub) title.append(el('p', 'p-sub', sub));
  const head = el('div', 'p-head');
  head.append(title, close);

  const tags = el('div', 'tags');
  const lt = el('span', 'tag');
  const ld = el('i', 'ldot');
  if (COLORS[e.layer]) ld.style.background = '#' + COLORS[e.layer].toString(16).padStart(6, '0');
  lt.append(ld, d.layer_name || LAYERS[e.layer] || '');
  tags.append(el('span', 'tag', d.type === 'bone' ? 'Bone' : d.type === 'other' ? 'Tendon / other' : 'Muscle'), lt);
  if (!d.verified) tags.append(el('span', 'tag warn', 'Not verified'));
  out.push(head, tags);

  const where = [txt(d.group), txt(arr(d.hierarchy)[0])].filter(Boolean);
  if (where.length || txt(d.description)) {
    const c = card('Description', true);
    if (where.length) c.body.append(el('p', 'where', 'Part of: ' + where.join(', ')));
    paras(c.body, d.description);
    out.push(c);
  }
  if (d.type === 'muscle') {
    const c = card('Origin / Insertion', true);
    c.body.append(attachRow('o', 'Origin', arr(d.origin).map(txt)), attachRow('i', 'Insertion', arr(d.insertion).map(txt)));
    out.push(c);
  }
  if (txt(d.function)) { const c = card('Function', true); paras(c.body, d.function); out.push(c); }
  const ns = txt(d.nerve_supply), bs = txt(d.blood_supply);
  if (ns || bs) {
    const c = card('Nerve / Blood supply', false);
    [['Nerve', ns], ['Blood', bs]].forEach(([k, v]) => {
      if (!v) return;
      const f = el('div', 'field');
      f.append(el('b', '', k), el('span', '', v));
      c.body.append(f);
    });
    out.push(c);
  }
  if (txt(d.what_you_feel)) { const c = card('What you feel', false); paras(c.body, d.what_you_feel); out.push(c); }
  if (txt(d.clinical_notes)) { const c = card('Clinical', false); paras(c.body, d.clinical_notes); out.push(c); }

  const rel = arr(d.related).filter((id) => index[id] && (d.type === 'bone' || index[id].type === 'muscle'));
  if (rel.length) {
    const c = card(d.type === 'bone' ? 'Muscles attached here' : 'Related \u00b7 same muscle group', true);
    const row = el('div', 'arow');
    rel.forEach((id) => row.append(chip(index[id].name, id)));
    c.body.append(row);
    out.push(c);
  }
  if (txt(d.wiki_text)) {
    const c = card('Read more', false);
    c.classList.add('wiki');
    renderWiki(txt(d.wiki_text), c.body);
    out.push(c);
  }
  panelWrap(...out);
}

/* Esc closes the panel (not while typing) */
document.addEventListener('keydown', (ev) => {
  if (ev.key !== 'Escape' || !state.selected) return;
  if (ev.target.closest && ev.target.closest('input, textarea')) return;
  select(null);
});

/* ---------- search ---------- */
const q = $('#q'), results = $('#results');
function runSearch() {
  const t = q.value.trim().toLowerCase();
  results.replaceChildren();
  results.hidden = !t;
  if (!t) return [];
  const hits = Object.values(index).filter((e) => e.name.toLowerCase().includes(t)).slice(0, 8);
  hits.forEach((e) => {
    const li = el('li');
    const b = el('button');
    b.type = 'button';
    b.append(el('span', '', e.name), el('small', '', LAYERS[e.layer]));
    b.onclick = () => { select(e.id); q.value = ''; results.hidden = true; };
    li.append(b);
    results.append(li);
  });
  if (!hits.length) { const li = el('li', 'muted', 'No match'); li.style.padding = '8px 10px'; results.append(li); }
  return hits;
}
q.addEventListener('input', runSearch);
q.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { q.value = ''; results.hidden = true; }
  if (e.key === 'Enter') { const h = runSearch()[0]; if (h) { select(h.id); q.value = ''; results.hidden = true; } }
});
document.addEventListener('click', (e) => { if (!e.target.closest('.search')) results.hidden = true; });

/* ---------- PHASE5 command palette (Ctrl/Cmd+K or "/") ---------- */
const palSvg = (d) => `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const PAL_SEARCH = palSvg('<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>');
const PAL_ICO = {
  bone: palSvg('<path d="M9 9l6 6"/><circle cx="6.5" cy="8" r="1.8"/><circle cx="8" cy="5.5" r="1.8"/><circle cx="17.5" cy="16" r="1.8"/><circle cx="16" cy="18.5" r="1.8"/>'),
  muscle: palSvg('<path d="M3 12c4-6 14-6 18 0-4 6-14 6-18 0z"/><path d="M8 12h8"/>'),
  organ: palSvg('<path d="M12 4c4 0 7 3 7 7 0 5-4 9-7 9s-7-4-7-9c0-4 3-7 7-7z"/><path d="M12 8v5"/>'),
  nerve: palSvg('<path d="M12 21V11M12 11L6 5M12 11l6-6M12 16l-4-3"/><circle cx="6" cy="5" r="1"/><circle cx="18" cy="5" r="1"/><circle cx="8" cy="13" r="1"/>'),
  vessel: palSvg('<path d="M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z"/>'),
  brain: palSvg('<path d="M9.5 4A3 3 0 0 0 6 7a3 3 0 0 0-2 3 3 3 0 0 0 1.5 5A3 3 0 0 0 9.5 20zM14.5 4A3 3 0 0 1 18 7a3 3 0 0 1 2 3 3 3 0 0 1-1.5 5 3 3 0 0 1-4 5z"/>'),
  other: palSvg('<path d="M4 12h16M4 9v6M20 9v6"/>'),
};
const palKind = (e) => (e.type === 'other' ? 'other' : e.type === 'vessel' ? 'vessel' : e.layer === 7 ? 'brain' : e.layer === 6 ? 'nerve' : e.layer === 5 ? 'organ' : e.type === 'bone' || e.layer === 4 ? 'bone' : 'muscle');
const palMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
const pal = { root: null, input: null, list: null, count: null, items: [], hits: [], sel: 0, open: false, prev: null, timer: 0 };

function palMark(name, toks) {
  const lc = name.toLowerCase(), on = new Array(name.length).fill(false);
  toks.forEach((t) => { let i = lc.indexOf(t); while (i > -1) { for (let k = i; k < i + t.length; k++) on[k] = true; i = lc.indexOf(t, i + t.length); } });
  const f = document.createDocumentFragment();
  for (let s = 0, n = 0; s < name.length; s = n) {
    n = s; while (n < name.length && on[n] === on[s]) n++;
    if (on[s]) f.append(el('mark', '', name.slice(s, n))); else f.append(name.slice(s, n));
  }
  return f;
}

function palSet(i, scroll) {
  const old = pal.list.children[pal.sel];
  if (old) old.setAttribute('aria-selected', 'false');
  pal.sel = i;
  const cur = pal.list.children[i];
  if (!cur) return pal.input.removeAttribute('aria-activedescendant');
  cur.setAttribute('aria-selected', 'true');
  pal.input.setAttribute('aria-activedescendant', cur.id);
  if (scroll) cur.scrollIntoView({ block: 'nearest' });
}

function palRender() {
  const toks = pal.input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  pal.list.replaceChildren();
  pal.hits = [];
  pal.input.removeAttribute('aria-activedescendant');
  const msg = (a, b) => { const d = el('li', 'pal-empty'); d.append(el('strong', '', a), b); pal.list.append(d); };
  if (!pal.items.length) { pal.count.textContent = ''; return msg('Still loading', 'The models are not ready yet.'); }
  if (!toks.length) { pal.count.textContent = `${pal.items.length} structures`; return msg('Search the whole body', 'Try \u201Cbiceps\u201D, \u201Cfemur\u201D or \u201Cliver\u201D.'); }
  const all = [];
  for (const it of pal.items) {
    if (!toks.every((t) => it.lc.includes(t))) continue;
    const i = it.lc.indexOf(toks[0]);
    all.push({ e: it.e, s: i === 0 ? 0 : /[\s\-(]/.test(it.lc[i - 1]) ? 1 : 2 });
  }
  all.sort((a, b) => a.s - b.s || a.e.name.length - b.e.name.length || a.e.name.localeCompare(b.e.name));
  pal.hits = all.slice(0, 30).map((h) => h.e);
  pal.count.textContent = all.length ? (all.length > 30 ? `30 of ${all.length}` : `${all.length} result${all.length > 1 ? 's' : ''}`) : '';
  if (!pal.hits.length) return msg('No results', `Nothing matches \u201C${pal.input.value.trim()}\u201D.`);
  pal.hits.forEach((e, i) => {
    const li = el('li', 'pal-item');
    li.id = `pal-o-${i}`; li.dataset.i = i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
    const ico = el('span', 'pal-ico'); ico.innerHTML = PAL_ICO[palKind(e)];
    const nm = el('span', 'pal-name'); nm.append(palMark(e.name, toks));
    li.append(ico, nm, el('span', 'pal-tag', LAYERS[e.layer] || ''));
    pal.list.append(li);
  });
  palSet(0, false);
}

function palBuild() {
  if (pal.root) return;
  const root = el('div', 'pal'); root.hidden = true;
  const box = el('div', 'pal-box');
  box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Search structures');
  const row = el('div', 'pal-in'); row.innerHTML = PAL_SEARCH;
  const input = el('input', 'pal-input');
  input.type = 'text'; input.placeholder = 'Search a muscle, bone, organ, nerve\u2026'; input.autocomplete = 'off'; input.spellcheck = false;
  input.setAttribute('role', 'combobox'); input.setAttribute('aria-expanded', 'true'); input.setAttribute('aria-controls', 'pal-list');
  input.setAttribute('aria-autocomplete', 'list'); input.setAttribute('aria-label', 'Search structures');
  row.append(input, el('kbd', '', 'Esc'));
  const list = el('ul', 'pal-list'); list.id = 'pal-list'; list.setAttribute('role', 'listbox');
  const foot = el('div', 'pal-foot'), count = el('span', 'pal-count');
  const hint = (keys, t) => { const s = el('span'); keys.forEach((k) => s.append(el('kbd', '', k))); s.append(t); return s; };
  foot.append(hint(['\u2191', '\u2193'], 'navigate'), hint(['\u21B5'], 'select'), count);
  box.append(row, list, foot); root.append(box);
  document.body.append(root);
  Object.assign(pal, { root, input, list, count });
  input.addEventListener('input', () => { clearTimeout(pal.dt); pal.dt = setTimeout(() => { pal.dt = 0; palRender(); }, 60); });
  list.addEventListener('pointermove', (ev) => { const li = ev.target.closest('.pal-item'); if (li && +li.dataset.i !== pal.sel) palSet(+li.dataset.i, false); });
  list.addEventListener('click', (ev) => { const li = ev.target.closest('.pal-item'); if (li) palPick(+li.dataset.i); });
  root.addEventListener('pointerdown', (ev) => { if (!box.contains(ev.target)) palClose(true); });
}

function palOpen() {
  if (pal.open) return;
  palBuild();
  pal.items = Object.values(index).map((e) => ({ e, lc: e.name.toLowerCase() }));
  pal.prev = document.activeElement;
  pal.input.value = '';
  palRender();
  clearTimeout(pal.timer);
  pal.root.hidden = false;
  void pal.root.offsetWidth;
  pal.root.classList.add('open');
  pal.open = true;
  pal.input.focus();
}

function palClose(restore) {
  if (!pal.open) return;
  pal.open = false;
  pal.root.classList.remove('open');
  pal.timer = setTimeout(() => { pal.root.hidden = true; }, 220);
  if (restore && pal.prev && pal.prev.focus) pal.prev.focus({ preventScroll: true });
}

function palPick(i) {
  const e = pal.hits[i];
  if (!e) return;
  palClose(true);
  select(e.id);
}

document.addEventListener('keydown', (e) => {
  const k = e.key;
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && k.toLowerCase() === 'k') { e.preventDefault(); e.stopPropagation(); pal.open ? palClose(true) : palOpen(); return; }
  if (!pal.open) {
    if (k === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target.closest && e.target.closest('input, textarea, select, [contenteditable]'))) { e.preventDefault(); palOpen(); }
    return;
  }
  if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); palClose(true); }
  else if (k === 'ArrowDown' || k === 'ArrowUp') {
    e.preventDefault(); e.stopPropagation();
    const n = pal.hits.length;
    if (n) palSet((pal.sel + (k === 'ArrowDown' ? 1 : n - 1)) % n, true);
  } else if (k === 'Enter') { if (e.isComposing) return; e.preventDefault(); e.stopPropagation(); if (pal.dt) { clearTimeout(pal.dt); pal.dt = 0; palRender(); } palPick(pal.sel); }
  else if (k === 'Tab') { e.preventDefault(); e.stopPropagation(); }
}, true);

/* the old search box stays in the DOM (main.js still reads #q / #results) but is replaced by a button */
const palBtn = el('button', 'cmdk-btn');
palBtn.type = 'button'; palBtn.title = 'Search (Ctrl+K or /)'; palBtn.setAttribute('aria-label', 'Search anatomy');
palBtn.innerHTML = PAL_SEARCH;
palBtn.append(el('span', '', 'Search anatomy'), el('kbd', '', palMac ? '\u2318K' : 'Ctrl K'));
palBtn.addEventListener('click', palOpen);
q.hidden = true; results.hidden = true; q.after(palBtn);

/* ---------- PHASE8: mobile bottom sheet + layer options ---------- */
const mqM = window.matchMedia('(max-width: 767.98px)');
const sheetEl = $('#panel');
const SHEET_PEEK = 88;
let sheetPos = 'peek', sheetDrag = null, sheetMoved = false;
const sheetGrip = el('button', 'sheet-grip');
sheetGrip.type = 'button';
sheetGrip.id = 'sheetGrip';
sheetGrip.setAttribute('aria-label', 'Resize details panel');
sheetGrip.setAttribute('aria-expanded', 'false');
sheetGrip.append(el('i'));
sheetEl.prepend(sheetGrip);
const SHEET_ORDER = ['peek', 'half', 'full'];
const sheetSnap = () => { const H = sheetEl.offsetHeight; return { peek: Math.max(0, H - SHEET_PEEK), half: Math.max(0, H - innerHeight * 0.46), full: 0 }; };
function sheetSet(pos) {
  sheetPos = pos;
  sheetEl.dataset.sheet = pos;
  sheetGrip.setAttribute('aria-expanded', String(pos !== 'peek'));
  sheetEl.style.setProperty('--sy', sheetSnap()[pos] + 'px');
}
function sheetAuto(id) { if (mqM.matches) sheetSet(id ? 'half' : 'peek'); }
const sheetY = () => parseFloat(sheetEl.style.getPropertyValue('--sy')) || 0;
sheetGrip.addEventListener('pointerdown', (e) => {
  sheetGrip.setPointerCapture(e.pointerId);
  sheetDrag = { y: e.clientY, s: sheetY(), t: e.timeStamp, moved: 0 };
  sheetMoved = false;
  sheetEl.classList.add('dragging');
});
sheetGrip.addEventListener('pointermove', (e) => {
  if (!sheetDrag) return;
  const dy = e.clientY - sheetDrag.y;
  sheetDrag.moved = Math.max(sheetDrag.moved, Math.abs(dy));
  sheetEl.style.setProperty('--sy', Math.min(sheetSnap().peek, Math.max(0, sheetDrag.s + dy)) + 'px');
});
const sheetEnd = (e) => {
  if (!sheetDrag) return;
  const d = sheetDrag;
  sheetDrag = null;
  sheetEl.classList.remove('dragging');
  if (d.moved < 6) return;
  sheetMoved = true;
  const snap = sheetSnap(), v = (e.clientY - d.y) / Math.max(1, e.timeStamp - d.t), aim = sheetY() + v * 180;
  sheetSet(SHEET_ORDER.reduce((a, b) => (Math.abs(snap[b] - aim) < Math.abs(snap[a] - aim) ? b : a)));
};
sheetGrip.addEventListener('pointerup', sheetEnd);
sheetGrip.addEventListener('pointercancel', sheetEnd);
sheetGrip.addEventListener('click', () => {
  if (sheetMoved) { sheetMoved = false; return; }
  sheetSet(sheetPos === 'peek' ? 'half' : sheetPos === 'half' ? 'full' : 'peek');
});
sheetGrip.addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
  e.preventDefault(); e.stopPropagation(); // do not also change the layer
  const i = SHEET_ORDER.indexOf(sheetPos) + (e.key === 'ArrowUp' ? 1 : -1);
  sheetSet(SHEET_ORDER[Math.min(2, Math.max(0, i))]);
});
new ResizeObserver(() => { if (!sheetDrag) sheetSet(sheetPos); }).observe(sheetEl);
sheetSet('peek');

const ctlBox = $('.controls'), ctlMore = $('#ctlMore');
ctlMore.addEventListener('click', () => {
  const on = ctlBox.classList.toggle('open');
  ctlMore.setAttribute('aria-expanded', String(on));
});
function stopReveal() {
  if (!mqM.matches) return;
  const b = document.querySelector('.stop[aria-pressed="true"]');
  if (b) b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reduceMotion.matches ? 'auto' : 'smooth' });
}

/* ---------- render loop ---------- */
const _bx = new THREE.Vector3(), _by = new THREE.Vector3(), _bz = new THREE.Vector3();
const easeInOut = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
let lastT = performance.now(), focusFrom = null, focusTo = null, focusT0 = 0, focusDur = 600;

function tick() {
  requestAnimationFrame(tick);
  const now = performance.now(), dt = Math.min(0.1, (now - lastT) / 1000);
  lastT = now;
  [2, 3, 4, 5, 6, 7].forEach((l) => {
    if (!groups[l]) return;
    const t = targetOpacity(l);
    let o = opacity[l];
    if (Math.abs(o - t) > 0.002) {
      o += (t - o) * 0.15;
      if (Math.abs(o - t) < 0.01) o = t;
      opacity[l] = o;
      applyOpacity(l, o);
    }
  });
  brainTick(now, dt);
  if (focusTarget) { // eased glide of the orbit pivot (ease-in-out, duration grows with distance)
    if (focusTo !== focusTarget) {
      focusTo = focusTarget; focusFrom = controls.target.clone(); focusT0 = now;
      const hop = focusFrom.distanceTo(focusTo) / Math.max(1e-6, camera.position.distanceTo(controls.target));
      focusDur = reduceMotion.matches ? 1 : Math.min(LOOK.focusMs[1], LOOK.focusMs[0] + hop * 900);
    }
    const p = Math.min(1, (now - focusT0) / focusDur);
    controls.target.lerpVectors(focusFrom, focusTo, easeInOut(p));
    if (p >= 1) focusTarget = focusTo = null;
  } else focusTo = null;
  key.target.position.copy(controls.target);
  controls.autoRotate = now >= idleAt && !state.selected && !state.hovered && !focusTarget && !camTw && !reduceMotion.matches;
  controls.update();
  // cyan rim: behind the subject, up and to the camera's left, so it always edge-lights the silhouette
  camera.updateMatrixWorld();
  camera.matrixWorld.extractBasis(_bx, _by, _bz);
  rim.position.copy(controls.target).addScaledVector(_bz, -sceneR).addScaledVector(_bx, -sceneR * 0.7).addScaledVector(_by, sceneR * 0.55);
  rim.target.position.copy(controls.target);
  updateFx(dt);
  renderer.render(scene, camera);
}

init().then(tick).catch((err) => {
  console.error(err);
  if (window.__loadFail) window.__loadFail(err);
  else $('#loading').textContent = 'Could not load the models or data: ' + (err && err.message ? err.message : err);
  tick();
});
