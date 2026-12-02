// St. George History: datasets (modules) of places, events and old maps, draped over real terrain.
import * as THREE from "three";
import { MapControls } from "three/addons/controls/MapControls.js";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const store = {   // per-viewer conveniences only; the page works without it
  get(k, d) { try { const v = localStorage.getItem("sgh:" + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem("sgh:" + k, JSON.stringify(v)); } catch { /* private mode */ } },
};

const [S, MOD] = await Promise.all([fetch("data/scene.json").then((r) => r.json()), fetch("data/modules.json").then((r) => r.json())]);
const [E0, N0, E1, N1] = S.bounds, [GW, GH] = S.grid;
const Ec = (E0 + E1) / 2, Nc = (N0 + N1) / 2;
const H = new Int16Array(await (await fetch("data/terrain.bin")).arrayBuffer());
const elevAt = (E, N) => {   // bilinear from the baked grid
  const fx = (E - E0) / (E1 - E0) * (GW - 1), fy = (N1 - N) / (N1 - N0) * (GH - 1);
  const x = Math.max(0, Math.min(GW - 2, Math.floor(fx))), y = Math.max(0, Math.min(GH - 2, Math.floor(fy)));
  const tx = fx - x, ty = fy - y, g = (i, j) => H[j * GW + i] / 10;
  return (g(x, y) * (1 - tx) + g(x + 1, y) * tx) * (1 - ty) + (g(x, y + 1) * (1 - tx) + g(x + 1, y + 1) * tx) * ty;
};
const MODULES = MOD.modules;
const modById = Object.fromEntries(MODULES.map((m) => [m.id, m]));

// ---------- three
const canvas = $("c"), view = $("view");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setClearColor(0x000000, 0);
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));   // 1.5x looks the same on terrain and draws far fewer pixels than 2x
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 50, 500000);
const controls = new MapControls(camera, canvas);
controls.enableDamping = !reduced; controls.dampingFactor = 0.12;
controls.maxPolarAngle = Math.PI * 0.47; controls.minDistance = 60; controls.maxDistance = 140000;
controls.screenSpacePanning = false;
let exag = 2;
const world = new THREE.Group(); scene.add(world);
const maxTex = renderer.capabilities.maxTextureSize;

const loader = new THREE.TextureLoader();
const prepTex = (t) => { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; return t; };
const loadTex = (u) => new Promise((ok, no) => loader.load(u, (t) => {
  const im = t.image;   // shrink anything bigger than this GPU allows
  if (im && Math.max(im.width, im.height) > maxTex) {
    const k = maxTex / Math.max(im.width, im.height), c = document.createElement("canvas");
    c.width = Math.floor(im.width * k); c.height = Math.floor(im.height * k); c.getContext("2d").drawImage(im, 0, 0, c.width, c.height); t.image = c;
  }
  ok(prepTex(t)); }, undefined, () => no(new Error("couldn't load " + u))));
const baseTex = await loadTex("data/base.jpg");
const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); blank.needsUpdate = true;

// ---------- map slots: up to MAXS maps drape at once; each slot has its own texture and settings
const MAXS = 8;
const v4 = () => new THREE.Vector4();
const uni = {
  uBase: { value: baseTex }, uExt: { value: new THREE.Vector4(E0 - Ec, N0 - Nc, E1 - E0, N1 - N0) }, uExag: { value: exag }, uFrames: { value: 1 },
  uMO: { value: Array.from({ length: MAXS }, v4) }, uMU: { value: Array.from({ length: MAXS * 3 }, v4) }, uMV: { value: Array.from({ length: MAXS * 3 }, v4) },
  uMS: { value: Array.from({ length: MAXS }, v4) }, uMT: { value: Array.from({ length: MAXS }, v4) }, uSwipe: { value: new THREE.Vector4() },
  // satellite: cubic scene(10 km units from centre) -> z16 mercator px from centre, then two tile mosaics
  uSatOn: { value: 0 }, uSatLo: { value: blank }, uSatHi: { value: blank }, uHiMask: { value: blank },
  uSX: { value: [v4(), v4(), v4()] }, uSY: { value: [v4(), v4(), v4()] },
  uLoRect: { value: new THREE.Vector4(0, 0, 1, 1) }, uHiRect: { value: new THREE.Vector4(0, 0, 1, 1) }, uHiOn: { value: 0 },
};
for (let i = 0; i < MAXS; i++) uni["uT" + i] = { value: blank };
const pack3 = (c, arr, i0) => { arr[i0].set(c[0], c[1], c[2], c[3]); arr[i0 + 1].set(c[4], c[5], c[6], c[7]); arr[i0 + 2].set(c[8], c[9], 0, 0); };
pack3(S.sat.cx, uni.uSX.value, 0); pack3(S.sat.cy, uni.uSY.value, 0);

const slotCalls = Array.from({ length: MAXS }, (_, i) => `col = drape(col, uT${i}, ${i});`).join("\n      ");
const mat = new THREE.ShaderMaterial({
  uniforms: uni,
  vertexShader: /* glsl */`
    uniform float uExag; varying vec2 vEN; varying vec3 vN;
    void main() { vec4 w = modelMatrix * vec4(position, 1.0); vEN = vec2(w.x, -w.z);
      vN = normalize(vec3(normal.x, normal.y / uExag, normal.z));   // world normal under the y-only scale
      gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`
    uniform sampler2D uBase, uSatLo, uSatHi, uHiMask;
    uniform sampler2D ${Array.from({ length: MAXS }, (_, i) => "uT" + i).join(", ")};
    uniform vec4 uExt, uLoRect, uHiRect, uSwipe; uniform float uFrames, uSatOn, uHiOn;
    uniform vec4 uMO[${MAXS}], uMU[${MAXS * 3}], uMV[${MAXS * 3}], uMS[${MAXS}], uMT[${MAXS}], uSX[3], uSY[3];
    varying vec2 vEN; varying vec3 vN;
    vec3 toLinear(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
    void basis(vec2 d, out vec4 b0, out vec4 b1, out vec4 b2) {
      b0 = vec4(1.0, d.x, d.y, d.x * d.x); b1 = vec4(d.x * d.y, d.y * d.y, d.x * d.x * d.x, d.x * d.x * d.y); b2 = vec4(d.x * d.y * d.y, d.y * d.y * d.y, 0.0, 0.0); }
    vec3 satellite(vec3 base) {
      vec4 b0, b1, b2; basis(vEN / 10000.0, b0, b1, b2);
      vec2 p = vec2(dot(uSX[0], b0) + dot(uSX[1], b1) + dot(uSX[2], b2), dot(uSY[0], b0) + dot(uSY[1], b1) + dot(uSY[2], b2));   // z16 px from centre
      vec4 s = texture2D(uSatLo, clamp((p - uLoRect.xy) / uLoRect.zw, 0.0, 1.0));
      vec3 col = mix(base, toLinear(s.rgb), s.a);
      if (uHiOn > 0.5) {
        vec2 hi = (p - uHiRect.xy) / uHiRect.zw; vec2 m = min(hi, 1.0 - hi);
        if (min(m.x, m.y) > 0.0) { vec4 h = texture2D(uSatHi, hi); float ready = texture2D(uHiMask, hi).r; col = mix(col, toLinear(h.rgb), h.a * ready * smoothstep(0.0, 0.06, min(m.x, m.y))); }
      }
      float sun = max(dot(normalize(vN), normalize(vec3(-0.55, 1.0, -0.45))), 0.0);
      return col * (0.62 + 0.48 * sun);
    }
    // one old map: cubic warp from the ground to the image, then a style
    //   uMO: centre offset (xy), scale (z), on (w)   uMS: strength, mode (0 colour, 1 multiply, 2 ink), black point, white point
    //   uMT: ink colour (rgb), outline (w)
    vec3 drape(vec3 col, sampler2D t, int i) {
      vec4 o = uMO[i];
      if (o.w < 0.5) return col;
      if (uSwipe.x > 0.5 && abs(uSwipe.z - float(i)) < 0.5 && gl_FragCoord.x > uSwipe.y) return col;
      vec4 b0, b1, b2; basis((vEN - o.xy) * o.z, b0, b1, b2);
      vec2 uv = vec2(dot(uMU[i * 3], b0) + dot(uMU[i * 3 + 1], b1) + dot(uMU[i * 3 + 2], b2), dot(uMV[i * 3], b0) + dot(uMV[i * 3 + 1], b1) + dot(uMV[i * 3 + 2], b2));
      if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return col;
      vec4 s = texture2D(t, uv); vec4 st = uMS[i];
      vec3 g = pow(max(s.rgb, vec3(0.0)), vec3(1.0 / 2.2));           // back to display values for the levels
      g = clamp((g - st.z) / max(st.w - st.z, 0.02), 0.0, 1.0);
      float lum = dot(g, vec3(0.299, 0.587, 0.114));
      vec3 c = pow(g, vec3(2.2));
      float a = s.a * st.x;
      if (st.y < 0.5) col = mix(col, c, a);
      else if (st.y < 1.5) col = mix(col, col * c, a);
      else col = mix(col, uMT[i].rgb, (1.0 - lum) * a);
      float fw = fwidth(s.a);
      float edge = (1.0 - smoothstep(fw * 0.6, fw * 1.6 + 1e-4, abs(s.a - 0.5))) * step(0.02, fw);
      return mix(col, vec3(0.75, 0.16, 0.10), edge * uFrames * uMT[i].w);
    }
    void main() {
      vec2 buv = vec2((vEN.x - uExt.x) / uExt.z, 1.0 - (vEN.y - uExt.y) / uExt.w);
      vec3 col = texture2D(uBase, buv).rgb;
      if (uSatOn > 0.5) col = satellite(col);
      ${slotCalls}
      gl_FragColor = vec4(col, 1.0);
      #include <colorspace_fragment>
    }`,
});
mat.extensions = { derivatives: true };
const geo = new THREE.PlaneGeometry(E1 - E0, N1 - N0, GW - 1, GH - 1);
{ const p = geo.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, H[i] / 10); }
geo.computeVertexNormals(); geo.deleteAttribute("uv");
geo.rotateX(-Math.PI / 2);
const terrain = new THREE.Mesh(geo, mat); world.add(terrain);
world.scale.y = exag;

// skirts so the slab reads as a model, not a sheet
{
  const pos = [], idx = []; const W = E1 - E0, D = N1 - N0, floor = -120;
  const edge = (pts) => { const b = pos.length / 3; pts.forEach(([x, z, h]) => { pos.push(x, h, z, x, floor, z); });
    for (let i = 0; i < pts.length - 1; i++) { const a = b + i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } };
  const row = (j) => Array.from({ length: GW }, (_, i) => [-W / 2 + i * W / (GW - 1), -D / 2 + j * D / (GH - 1), H[j * GW + i] / 10]);
  const col = (i) => Array.from({ length: GH }, (_, j) => [-W / 2 + i * W / (GW - 1), -D / 2 + j * D / (GH - 1), H[j * GW + i] / 10]);
  [row(0), row(GH - 1).reverse(), col(0).reverse(), col(GW - 1)].forEach(edge);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  world.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x6b6253, side: THREE.DoubleSide })));
}

// today's roads
const roads = new THREE.Group(); roads.visible = false; world.add(roads);
{
  const cols = { 1: 0xb03a2e, 2: 0xd35400, 3: 0x8e7f6a }, buckets = {};
  for (const r of S.roads) {
    const b = (buckets[r.c] ||= []); const p = r.p;
    for (let i = 0; i + 5 < p.length; i += 3) b.push(p[i] + E0 - Ec, p[i + 2] + 6, -(p[i + 1] + N0 - Nc), p[i + 3] + E0 - Ec, p[i + 5] + 6, -(p[i + 4] + N0 - Nc));
  }
  for (const [c, arr] of Object.entries(buckets)) {
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(arr, 3));
    roads.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: cols[c], transparent: true, opacity: c == 3 ? 0.6 : 0.9 })));
  }
}

// ---------- the maps: every module's maps in one list, with the viewer's settings
const INKS = [["Brown ink", "#3b2a1c"], ["Red", "#b0281c"], ["Blue", "#1f4fa0"], ["Green", "#1d6b3a"], ["Purple", "#6c2a8a"], ["Light", "#fff3c4"]];
const STYLES = [["normal", "Colour", 0], ["multiply", "See-through", 1], ["ink", "Ink only", 2]];
const MAPS = [];
for (const m of MODULES) for (const mp of m.maps) MAPS.push(Object.assign(mp, { module: m }));
const mapById = Object.fromEntries(MAPS.map((m) => [m.id, m]));
const saved = store.get("maps", null), savedOrder = store.get("order", null);
MAPS.forEach((m, i) => {
  const s = (saved && saved[m.id]) || {};
  m.st = { on: s.on ?? m.on, opacity: s.opacity ?? (m.kind === "bw" ? 0.85 : 0.8), style: s.style ?? m.style, ink: s.ink ?? (i % 2 ? "#b0281c" : "#3b2a1c"),
           black: s.black ?? 0, white: s.white ?? 1 };
  m.order = savedOrder ? Math.max(0, savedOrder.indexOf(m.id)) : i;
});
// sensible first look: the granite district map and the town's sheds
if (!saved) MAPS.forEach((m) => { m.st.on = m.id === "granite2" || m.id === "granite4"; });
const saveMaps = () => { store.set("maps", Object.fromEntries(MAPS.map((m) => [m.id, m.st]))); store.set("order", [...MAPS].sort((a, b) => a.order - b.order).map((m) => m.id)); };
const activeMaps = () => MAPS.filter((m) => m.st.on).sort((a, b) => a.order - b.order);   // bottom first
const texCache = {};
function texFor(m) {
  if (!texCache[m.id]) texCache[m.id] = loadTex("data/" + m.file).then((t) => { m.tex = t; return t; }).catch((e) => { m.err = e.message; throw e; });
  return texCache[m.id];
}
const swipe = { on: false, x: 0.5 };
function applySlots() {
  const act = activeMaps();
  for (let i = 0; i < MAXS; i++) {
    const m = act[i], o = uni.uMO.value[i];
    if (!m || !m.tex) { o.w = 0; uni["uT" + i].value = blank; continue; }
    const p = m.poly; o.set(p.o[0], p.o[1], p.o[2], 1);
    pack3(p.u, uni.uMU.value, i * 3); pack3(p.v, uni.uMV.value, i * 3);
    uni.uMS.value[i].set(m.st.opacity, STYLES.find((s) => s[0] === m.st.style)[2], m.st.black, m.st.white);
    const c = new THREE.Color(m.st.ink); uni.uMT.value[i].set(c.r, c.g, c.b, 1);
    uni["uT" + i].value = m.tex;
  }
  // swipe clips the top map that is drawn
  const drawn = act.slice(0, MAXS).filter((m) => m.tex);
  uni.uSwipe.value.set(swipe.on && drawn.length ? 1 : 0, swipe.x * viewW * renderer.getPixelRatio(), act.indexOf(drawn[drawn.length - 1]), 0);
  $("mapCount").textContent = act.length || "";
  redraw();
}
function setMapOn(m, on) {
  if (on && activeMaps().length >= MAXS) { m.st.on = false; renderMapsPane(); flash(`Up to ${MAXS} maps can be on at once. Turn one off first.`); return; }
  m.st.on = on;
  if (on) { m.order = Math.max(...MAPS.map((x) => x.order)) + 1;   // newest on top
    if (!m.tex) texFor(m).then(() => { applySlots(); renderMapsPane(); }, () => renderMapsPane()); }
  saveMaps(); applySlots(); renderMapsPane(); syncMiniMaps();
}

// ---------- places (pins)
const pinsEl = $("pins"), pinFor = [];
const groupOf = (f) => f.module.groups[f.group] || {};
const FEATS = [];
for (const m of MODULES) for (const f of m.features) { f.module = m; f.color = (m.groups[f.group] || {}).color || m.color; FEATS.push(f); }
const featById = Object.fromEntries(FEATS.map((f) => [f.module.id + "/" + f.id, f]));
const modShown = store.get("shown", {});
MODULES.forEach((m) => { m.shown = modShown[m.id] ?? true; });
for (const f of FEATS) {
  const b = el("button", "pin" + (f.kind === "shed" || f.kind === "store" ? " sq" : "")); b.style.setProperty("--c", f.color);
  b.setAttribute("aria-label", `${groupOf(f).name || f.module.title} ${f.label}: ${f.name}`);
  b.append(el("span", "dot", f.label), el("span", "lbl", f.name));
  b.addEventListener("click", (ev) => { ev.stopPropagation(); select(f, true); });
  pinsEl.append(b); pinFor.push({ el: b, s: f, kind: "site", mod: f.module });
}
for (const m of MODULES) for (const l of m.landmarks) {
  const b = el("button", "mark" + (l.kind === "road" ? " road" : "") + (l.kind === "settlement" ? " settle" : ""), l.name); b.title = l.note || l.name;
  b.addEventListener("click", (ev) => { ev.stopPropagation(); selectLandmark(l, m); });
  pinsEl.append(b); pinFor.push({ el: b, s: l, kind: "mark", mod: m });
}
const groupCentre = {};
const settlementsMod = modById.settlements;
for (const [k, st] of Object.entries(settlementsMod.groups)) {   // settlement names at the centre of their sites
  const ss = settlementsMod.features.filter((s) => s.group === k);
  let E, N;
  if (ss.length) { E = ss.reduce((a, s) => a + s.E, 0) / ss.length; N = ss.reduce((a, s) => a + s.N, 0) / ss.length; }
  else { const l = settlementsMod.landmarks.find((l) => l.name === st.name); if (!l) continue; E = l.E; N = l.N; }
  groupCentre["settlements/" + k] = { E, N };
  if (!ss.length) continue;
  const b = el("button", "mark settle", st.name);
  b.addEventListener("click", (ev) => { ev.stopPropagation(); openGroup(settlementsMod, k, true); });
  pinsEl.append(b); pinFor.push({ el: b, s: { E, N, z: elevAt(E, N) + 250 }, kind: "settle", key: k, mod: settlementsMod });
}

let showAll = false, selected = null, filter = null, tl = null;   // tl: {from, to, undated} while the timeline is open
const inYears = (f) => !tl ? true : f.years ? f.years.some(([a, b]) => a <= tl.to && b >= tl.from) : tl.undated;
const eventHere = new Set();
const v3 = new THREE.Vector3();
function placePins() {
  const w = viewW, h = viewH, dist = camera.position.distanceTo(controls.target);
  for (const p of pinFor) {
    const s = p.s;
    let vis = p.mod.shown;
    if (vis && p.kind === "site") vis = inYears(s) || eventHere.has(s);
    if (vis && p.kind === "mark") vis = !tl && dist < 30000;
    if (vis && p.kind === "settle") vis = dist > 2500 && (!tl || eventHere.has("settlements/" + p.key));
    if (vis && p.kind === "site") vis = dist < (s.kind === "shed" || s.kind === "store" ? 9000 : 70000);
    if (vis) {
      v3.set(s.E - Ec, (s.z ?? elevAt(s.E, s.N)) * exag + 12, -(s.N - Nc));
      p.d = v3.distanceTo(camera.position); v3.project(camera);
      vis = v3.z < 1 && Math.abs(v3.x) < 1.1 && Math.abs(v3.y) < 1.1;
    }
    if (vis !== p.vis) { p.el.hidden = !vis; p.vis = vis; }
    if (!vis) continue;
    p.sx = (v3.x + 1) / 2 * w; p.sy = (1 - v3.y) / 2 * h;
    const tf = `translate(${p.sx.toFixed(1)}px,${p.sy.toFixed(1)}px)`;
    if (tf !== p.tf) { p.el.style.transform = tf; p.tf = tf; }
    const zi = 10000 - Math.round(p.d / 50);
    if (zi !== p.zi) { p.el.style.zIndex = zi; p.zi = zi; }
    if (p.kind === "site") {
      const named = showAll || p.d < 3500, dim = (!!filter && !filter.has(s)) || (!!tl && !s.years && !eventHere.has(s)), ev = eventHere.has(s);
      if (named !== p.named) { p.el.classList.toggle("named", named); p.named = named; }
      if (dim !== p.dim) { p.el.classList.toggle("dim", dim); p.dim = dim; }
      if (ev !== p.ev) { p.el.classList.toggle("event", ev); p.ev = ev; }
    }
    if (p.kind === "settle") { const ev = eventHere.has("settlements/" + p.key); if (ev !== p.ev) { p.el.classList.toggle("event", ev); p.ev = ev; } }
  }
}

// ---------- camera moves
function frameBox(minE, minN, maxE, maxN, tilt = 0.9, az = 0.12) {
  const cE = (minE + maxE) / 2, cN = (minN + maxN) / 2;
  const span = Math.max(maxE - minE, (maxN - minN) * 0.9, 700);
  const dist = span * 1.25 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / 2;
  const tgt = new THREE.Vector3(cE - Ec, elevAt(cE, cN) * exag, -(cN - Nc));
  const off = new THREE.Vector3(Math.sin(az) * Math.sin(tilt), Math.cos(tilt), Math.cos(az) * Math.sin(tilt)).multiplyScalar(dist);
  fly(tgt, tgt.clone().add(off));
}
let anim = null;
function fly(tgt, pos) {
  if (reduced) { controls.target.copy(tgt); camera.position.copy(pos); controls.update(); redraw(); return; }
  const t0 = performance.now(), a = controls.target.clone(), b = camera.position.clone();
  anim = (now) => { let k = Math.min(1, (now - t0) / 900); k = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    controls.target.lerpVectors(a, tgt, k); camera.position.lerpVectors(b, pos, k); if (k >= 1) anim = null; };
}
const home = () => frameBox(664000, 4996000, 682000, 5012000, 0.9, 0.1);
const overview = () => frameBox(E0 + 3000, N0 + 3000, E1 - 3000, N1 - 3000, 0.8, 0.1);
const frameFeats = (fs, pad = 400) => { if (!fs.length) return; const E = fs.map((s) => s.E), N = fs.map((s) => s.N);
  frameBox(Math.min(...E) - pad, Math.min(...N) - pad, Math.max(...E) + pad, Math.max(...N) + pad, 0.85, 0.15); };

// ---------- Datasets tab
const paneData = $("paneData"), paneMaps = $("paneMaps");
const fmtYears = (ys) => ys.map(([a, b]) => a === b ? `${a}` : `${a}–${b}`).join(", ");
function renderData() {
  paneData.replaceChildren();
  for (const m of MODULES) {
    const sec = el("section", "module"); sec.id = "mod-" + m.id; sec.style.setProperty("--c", m.color);
    const head = el("div", "mod-head"); head.append(el("span", "mod-bar"));
    const tb = el("button", "mod-title"); tb.setAttribute("aria-expanded", "false");
    tb.append(el("span", "mod-name", m.title), el("span", "mod-era", `${m.era} · ${m.features.length ? m.features.length + " places · " : ""}${m.maps.length} map${m.maps.length > 1 ? "s" : ""}`));
    head.append(tb);
    if (m.features.length) {
      const lab = el("label", "mod-pins"); const cb = el("input"); cb.type = "checkbox"; cb.checked = m.shown;
      cb.addEventListener("change", () => { m.shown = cb.checked; store.set("shown", Object.fromEntries(MODULES.map((x) => [x.id, x.shown]))); placePins(); if (tl) renderEvents(); });
      lab.append(cb, document.createTextNode("Places")); head.append(lab);
    } else head.append(el("span"));
    sec.append(head);
    const body = el("div", "mod-body"); body.hidden = true;
    body.append(el("p", "mod-blurb", m.blurb));
    if (m.photo) body.append(photoFig(m.photo));
    body.append(el("div", "sub-title", "Maps"));
    const mm = el("div", "mini-maps");
    for (const mp of m.maps) {
      const l = el("label"); const cb = el("input"); cb.type = "checkbox"; cb.checked = mp.st.on; cb.dataset.map = mp.id;
      cb.addEventListener("change", () => setMapOn(mp, cb.checked));
      l.append(cb, el("span", null, mp.title), el("small", null, String(mp.year < 1900 ? mp.yearLabel : mp.year))); mm.append(l);
    }
    body.append(mm);
    if (m.order.length) {
      body.append(el("div", "sub-title", m.groupLabel));
      for (const k of m.order) body.append(groupBlock(m, k));
    }
    const src = el("div", "src"); body.append(el("div", "sub-title", "Source"), src);
    const s = m.source;
    const p0 = el("p"); p0.append(el("i", null, s.title), document.createTextNode(` · ${s.authors} · ${s.published}`));
    if (s.url) { p0.append(document.createTextNode(" · ")); const a = el("a", null, "read it"); a.href = s.url; a.target = "_blank"; a.rel = "noopener"; p0.append(a); }
    src.append(p0); (s.notes || []).forEach((t) => src.append(el("p", null, t)));
    sec.append(body);
    tb.addEventListener("click", () => { body.hidden = !body.hidden; tb.setAttribute("aria-expanded", String(!body.hidden)); });
    paneData.append(sec);
  }
  const about = el("div"); about.append(el("div", "sec-title", "About this map"));
  const ab = el("div", "about");
  [ "Every old map here is pinned to today's ground. Ones with a printed grid or printed latitudes and longitudes are fitted from those; sketch maps are fitted to road corners and shorelines that still exist, and can be a hundred metres or more out. Each map's Maps entry says how it was placed.",
    "Positions of places are read from the dots and numbers on those maps, so they share each map's accuracy.",
    ...S.data_credits, "Satellite layer: Esri World Imagery (Esri, Maxar, Earthstar Geographics and the GIS user community), loaded live while you use it. It shows the land today." ]
    .forEach((t) => ab.append(el("p", null, t)));
  about.append(ab); paneData.append(about);
}
function photoFig(ph) {
  const fig = el("figure", "photo"); const img = el("img"); img.src = "data/" + ph.file; img.alt = ph.caption; img.loading = "lazy";
  fig.append(img, el("figcaption", null, `${ph.caption} ${ph.credit}.`)); return fig;
}
function groupBlock(m, k) {
  const st = m.groups[k], ss = m.features.filter((s) => s.group === k);
  const d = el("div", "group"); d.id = `grp-${m.id}-${k}`; d.style.setProperty("--c", st.color);
  const b = el("button"); b.setAttribute("aria-expanded", "false");
  const meta = m.id === "settlements" ? (st.map ? `Map ${st.map}` : "no map") + (ss.length ? " · " + ss.length : "") : String(ss.length);
  b.append(el("span", "swatch"), el("span", "g-name", st.name), el("span", "g-meta", meta));
  const det = el("div", "g-detail"); det.hidden = true;
  (st.summary || []).forEach((t) => det.append(el("p", null, t)));
  if (st.unplaced) det.append(el("p", "unplaced", st.unplaced));
  if (ss.length) {
    const ul = el("ul", "site-list");
    for (const s of ss) {
      const li = el("li"), bb = el("button"); bb.dataset.id = m.id + "/" + s.id; bb.style.setProperty("--c", s.color);
      const nm = el("span", "nm", s.name);
      nm.append(el("small", null, (m.kinds[s.kind] || s.kind) + (s.years ? " · " + fmtYears(s.years) : "")));
      bb.append(el("span", "num", s.label), nm);
      bb.addEventListener("click", () => select(s, true)); li.append(bb); ul.append(li);
    }
    det.append(ul);
  }
  b.addEventListener("click", () => openGroup(m, k, det.hidden));
  d.append(b, det); return d;
}
function openModule(m) {
  const sec = $("mod-" + m.id); const body = sec.querySelector(".mod-body");
  body.hidden = false; sec.querySelector(".mod-title").setAttribute("aria-expanded", "true");
}
function openGroup(m, k, open, move = true) {
  showTab("data"); openModule(m);
  for (const g of paneData.querySelectorAll(`#mod-${m.id} .group`)) {
    const me = g.id === `grp-${m.id}-${k}`, det = g.querySelector(".g-detail");
    det.hidden = !(me && open); g.querySelector("button").setAttribute("aria-expanded", String(me && open));
  }
  if (!open || !move) return;
  if (!m.shown) { m.shown = true; renderData(); openGroup(m, k, true, false); }
  const ss = m.features.filter((s) => s.group === k);
  if (ss.length) frameFeats(ss);
  else { const c = groupCentre[m.id + "/" + k]; if (c) frameBox(c.E - 2500, c.N - 2500, c.E + 2500, c.N + 2500, 0.85, 0.15); }
  $(`grp-${m.id}-${k}`)?.scrollIntoView({ block: "nearest", behavior: reduced ? "auto" : "smooth" });
}
function syncMiniMaps() { paneData.querySelectorAll(".mini-maps input").forEach((cb) => { cb.checked = mapById[cb.dataset.map].st.on; }); }

// ---------- Maps tab: every map, with the tools for laying two or more over each other
function renderMapsPane() {
  const keepScroll = paneMaps.scrollTop;
  paneMaps.replaceChildren();
  const tools = el("div", "maps-tools");
  const r1 = el("div", "row"); const sw = el("button", "btn", "Swipe to compare"); sw.setAttribute("aria-pressed", String(swipe.on));
  sw.addEventListener("click", () => setSwipe(!swipe.on));
  const off = el("button", "btn", "All off"); off.addEventListener("click", () => { MAPS.forEach((m) => { m.st.on = false; }); saveMaps(); applySlots(); renderMapsPane(); syncMiniMaps(); });
  r1.append(sw, off); tools.append(r1);
  tools.append(el("p", "hint", activeMaps().length > 1
    ? "Maps lower in the On list are drawn first. Swipe hides the top map right of the handle, so you can slide between it and the maps under it."
    : "Turn on two maps to lay them over each other. \"See-through\" lets the paper vanish and keeps the ink; \"Ink only\" redraws a map in one colour so two can be told apart."));
  paneMaps.append(tools);
  const act = activeMaps().reverse();   // top first
  if (act.length) { paneMaps.append(el("div", "sec-title", "On, top to bottom")); act.forEach((m, i) => paneMaps.append(mapRow(m, i, act))); }
  for (const mod of MODULES) {
    const rest = mod.maps.filter((m) => !m.st.on); if (!rest.length) continue;
    const h = el("div", "mod-label"); h.style.setProperty("--c", mod.color); h.append(el("i"), document.createTextNode(mod.title)); paneMaps.append(h);
    rest.forEach((m) => paneMaps.append(mapRow(m)));
  }
  paneMaps.scrollTop = keepScroll;
}
function mapRow(m, idx, act) {
  const row = el("div", "maprow" + (m.st.on ? " on" : ""));
  const head = el("div", "maprow-head"); const lab = el("label"); const cb = el("input"); cb.type = "checkbox"; cb.checked = m.st.on;
  cb.addEventListener("change", () => setMapOn(m, cb.checked));
  const t = el("span", "maprow-title", m.title); t.append(el("small", null, `${m.module.title} · ${m.yearLabel}`));
  lab.append(cb, t); head.append(lab);
  head.append(m.st.on && !m.tex ? el("span", "loading", m.err ? "couldn't load" : "loading…") : el("span"));
  row.append(head);
  if (!m.st.on) return row;
  const ctl = el("div", "mapctl");
  const slider = (label, val, min, max, step, fn) => { const c = el("div", "ctl"); const i = el("input"); i.type = "range"; i.min = min; i.max = max; i.step = step; i.value = val;
    i.setAttribute("aria-label", `${label}: ${m.title}`); i.addEventListener("input", () => { fn(+i.value); saveMaps(); applySlots(); }); c.append(el("span", null, label), i); return c; };
  ctl.append(slider("Strength", m.st.opacity, 0, 1, 0.05, (v) => { m.st.opacity = v; }));
  const sc = el("div", "ctl"); sc.append(el("span", null, "Style")); const seg = el("span", "seg"); seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Style");
  for (const [id, name] of STYLES) { const b = el("button", null, name); b.setAttribute("aria-pressed", String(m.st.style === id));
    b.addEventListener("click", () => { m.st.style = id; saveMaps(); applySlots(); renderMapsPane(); }); seg.append(b); }
  sc.append(seg); ctl.append(sc);
  if (m.st.style === "ink") {
    const ic = el("div", "ctl"); ic.append(el("span", null, "Ink")); const inks = el("span", "inks");
    for (const [name, hex] of INKS) { const b = el("button"); b.style.setProperty("--c", hex); b.title = name; b.setAttribute("aria-label", name + " ink"); b.setAttribute("aria-pressed", String(m.st.ink === hex));
      b.addEventListener("click", () => { m.st.ink = hex; saveMaps(); applySlots(); renderMapsPane(); }); inks.append(b); }
    ic.append(inks); ctl.append(ic);
  }
  ctl.append(slider("Paper", 1 - m.st.white, 0, 0.6, 0.02, (v) => { m.st.white = 1 - v; }));
  ctl.append(slider("Darken", m.st.black, 0, 0.6, 0.02, (v) => { m.st.black = v; }));
  const btns = el("div", "rowbtns");
  const go = el("button", "btn", "Fly to"); go.addEventListener("click", () => { const [[a, b], [c, d]] = m.foot; frameBox(a, b, c, d, 0.6, 0.05); });
  btns.append(go);
  if (act && idx > 0) { const up = el("button", "btn", "Up"); up.setAttribute("aria-label", "Move up: " + m.title); up.addEventListener("click", () => swapOrder(m, act[idx - 1])); btns.append(up); }
  if (act && idx < act.length - 1) { const dn = el("button", "btn", "Down"); dn.setAttribute("aria-label", "Move down: " + m.title); dn.addEventListener("click", () => swapOrder(m, act[idx + 1])); btns.append(dn); }
  const rs = el("button", "btn", "Reset"); rs.addEventListener("click", () => { Object.assign(m.st, { opacity: m.kind === "bw" ? 0.85 : 0.8, style: m.style, black: 0, white: 1 }); saveMaps(); applySlots(); renderMapsPane(); });
  btns.append(rs); ctl.append(btns);
  ctl.append(el("p", "acc", `Placed ${m.accuracy}.` + (m.warped ? ` It is ${m.warped}.` : "") + (m.credit ? ` ${m.credit}.` : "")));
  row.append(ctl);
  return row;
}
function swapOrder(a, b) { [a.order, b.order] = [b.order, a.order]; saveMaps(); applySlots(); renderMapsPane(); }
function showTab(which) {
  const data = which === "data";
  $("tabData").setAttribute("aria-selected", String(data)); $("tabMaps").setAttribute("aria-selected", String(!data));
  paneData.hidden = !data; paneMaps.hidden = data;
}
$("tabData").addEventListener("click", () => showTab("data"));
$("tabMaps").addEventListener("click", () => { renderMapsPane(); showTab("maps"); });

// ---------- swipe
const swipeEl = $("swipe");
function setSwipe(on) {
  swipe.on = on; swipeEl.hidden = !on; swipeEl.style.left = swipe.x * 100 + "%";
  if (on && activeMaps().length < 2) flash("Swipe works best with two maps on.");
  applySlots(); if (!paneMaps.hidden) renderMapsPane();
}
{
  const grip = $("swipeGrip"); let drag = false;
  grip.addEventListener("pointerdown", (e) => { drag = true; grip.setPointerCapture(e.pointerId); e.preventDefault(); });
  grip.addEventListener("pointermove", (e) => { if (!drag) return; const r = view.getBoundingClientRect();
    swipe.x = Math.min(0.98, Math.max(0.02, (e.clientX - r.left) / r.width)); swipeEl.style.left = swipe.x * 100 + "%"; applySlots(); });
  grip.addEventListener("pointerup", () => { drag = false; });
  grip.addEventListener("keydown", (e) => { const d = e.key === "ArrowLeft" ? -0.02 : e.key === "ArrowRight" ? 0.02 : 0; if (!d) return;
    swipe.x = Math.min(0.98, Math.max(0.02, swipe.x + d)); swipeEl.style.left = swipe.x * 100 + "%"; applySlots(); e.preventDefault(); });
}

// ---------- card
const card = $("card");
const imgCache = {};
function mapImage(m) { if (!imgCache[m.id]) { const im = new Image(); im.src = "data/" + m.file; imgCache[m.id] = im; } return imgCache[m.id]; }
function cardShell(color) {
  card.style.setProperty("--c", color); card.replaceChildren();
  const inn = el("div", "card-in"); const top = el("div", "card-top"); const left = el("div");
  const close = el("button", "close", "×"); close.setAttribute("aria-label", "Close"); close.addEventListener("click", closeCard);
  top.append(left, close); inn.append(top); card.append(inn); card.hidden = false;
  return { inn, left };
}
function select(s, flyTo, event) {
  selected = s;
  pinFor.forEach((p) => p.el.classList.toggle("sel", p.s === s));
  document.querySelectorAll(".site-list button").forEach((b) => b.setAttribute("aria-current", String(b.dataset.id === s.module.id + "/" + s.id)));
  const m = s.module, st = groupOf(s), mp = mapById[s.map];
  const { inn, left } = cardShell(s.color);
  const chip = el("div", "chip"); const sw = el("span", "swatch"); sw.style.setProperty("--c", s.color); chip.append(sw, el("span", null, st.name || m.title));
  left.append(chip, el("h2", null, s.name));
  inn.append(el("div", "kind", `${m.kinds[s.kind] || s.kind} · No. ${s.label}` + (mp ? ` on ${mp.title.split(":")[0]}` : "")));
  if (event) { inn.append(el("div", "when", `${event.year}: ${event.title}`), el("p", null, event.note)); }
  if (s.years) inn.append(el("div", "when", (s.kind === "quarry" ? "Worked " : s.kind === "shed" ? "In use " : "Dated ") + fmtYears(s.years)));
  if (s.note) inn.append(el("p", null, s.note));
  if (s.photo && m.photo) inn.append(photoFig(m.photo));
  if (s.approx) inn.append(el("p", "approx", "Where: " + s.approx));
  if (mp) {
    const fig = el("figure", "crop" + (mp.kind === "bw" ? " bw" : "")); const cv = el("canvas"); cv.width = 360; cv.height = 200;
    const mpp = (mp.foot[1][0] - mp.foot[0][0]) / mp.w, cw = Math.min(Math.max(900 / mpp, 120), 700), chh = cw * 200 / 360;
    fig.append(cv, el("figcaption", null, `${mp.title} (${mp.yearLabel}), around No. ${s.label}`)); inn.append(fig);
    const g = cv.getContext("2d"), im = mapImage(mp);
    const draw = () => { g.imageSmoothingEnabled = mp.kind !== "bw"; g.fillStyle = "#fff"; g.fillRect(0, 0, 360, 200);
      g.drawImage(im, s.px[0] - cw / 2, s.px[1] - chh / 2, cw, chh, 0, 0, 360, 200);
      g.strokeStyle = s.color; g.lineWidth = 3; g.beginPath(); g.arc(180, 100, 16, 0, Math.PI * 2); g.stroke(); };
    im.complete && im.naturalWidth ? draw() : im.addEventListener("load", draw, { once: true });
  }
  const co = el("div", "coords"); co.append(document.createTextNode(`${s.lat.toFixed(5)}° N, ${Math.abs(s.lon).toFixed(5)}° W · ${Math.round(s.z)} m above sea · `));
  const a = el("a", null, "today on OpenStreetMap"); a.href = `https://www.openstreetmap.org/?mlat=${s.lat}&mlon=${s.lon}#map=17/${s.lat}/${s.lon}`; a.target = "_blank"; a.rel = "noopener";
  co.append(a); inn.append(co);
  if (!tl) openGroup(m, s.group, true, false);
  document.querySelector(`.site-list button[data-id="${CSS.escape(m.id + "/" + s.id)}"]`)?.scrollIntoView({ block: "nearest" });
  if (flyTo) {
    const tgt = new THREE.Vector3(s.E - Ec, s.z * exag, -(s.N - Nc));
    const dir = camera.position.clone().sub(controls.target); const want = Math.min(Math.max(dir.length(), 1500), 3200);
    dir.setLength(want); if (dir.y < want * 0.45) { dir.y = want * 0.6; dir.setLength(want); }
    fly(tgt, tgt.clone().add(dir));
  }
  placePins(); redraw();
}
function selectLandmark(l, m) {
  selected = null; pinFor.forEach((p) => p.el.classList.remove("sel"));
  const { inn, left } = cardShell("var(--spruce)");
  left.append(el("div", "chip", { road: "Road", nature: "Place", landmark: "Landmark", place: "Place", settlement: "Settlement" }[l.kind] || "Place"), el("h2", null, l.name));
  if (l.note) inn.append(el("p", null, l.note));
  if (l.kind === "settlement") { const k = Object.keys(m.groups).find((k) => m.groups[k].name === l.name); if (k) openGroup(m, k, true, false); }
  frameBox(l.E - 1500, l.N - 1500, l.E + 1500, l.N + 1500, 0.85, 0.15);
}
function showEvent(ev, m) {
  if (ev.at) { const f = featById[m.id + "/" + ev.at]; if (f) { select(f, true, ev); return; } }
  const { inn, left } = cardShell(m.color);
  const where = ev.group ? m.groups[ev.group]?.name : null;
  left.append(el("div", "chip", where ? `${m.title} · ${where}` : m.title), el("h2", null, ev.title));
  inn.append(el("div", "when", String(ev.year)), el("p", null, ev.note));
  const c = ev.group && groupCentre[m.id + "/" + ev.group];
  if (c) frameBox(c.E - 3000, c.N - 3000, c.E + 3000, c.N + 3000, 0.85, 0.15);
}
function closeCard() { card.hidden = true; selected = null; pinFor.forEach((p) => p.el.classList.remove("sel"));
  document.querySelectorAll(".site-list button").forEach((b) => b.setAttribute("aria-current", "false")); redraw(); }

// ---------- search across every dataset
$("q").addEventListener("input", (e) => {
  const q = e.target.value.trim().toLowerCase();
  if (!q) { filter = null; paneData.querySelectorAll(".site-list li").forEach((li) => (li.hidden = false)); placePins(); return; }
  const hit = FEATS.filter((s) => (s.name + " " + (s.note || "") + " " + (groupOf(s).name || "") + " " + (s.module.kinds[s.kind] || "")).toLowerCase().includes(q));
  filter = new Set(hit);
  showTab("data");
  for (const m of MODULES) {
    let modAny = false;
    for (const g of paneData.querySelectorAll(`#mod-${m.id} .group`)) {
      let any = false;
      g.querySelectorAll(".site-list li").forEach((li) => { const f = featById[li.querySelector("button").dataset.id]; const on = filter.has(f); li.hidden = !on; any ||= on; });
      g.querySelector(".g-detail").hidden = !any; g.querySelector("button").setAttribute("aria-expanded", String(any)); modAny ||= any;
    }
    if (modAny) openModule(m);
  }
  placePins();
});

// ---------- timeline: a window of years slides along; places worked or dated in it show, with its events
const TL_MIN = 1760, TL_MAX = 2020;
const EVENTS = []; for (const m of MODULES) for (const e of m.events) EVENTS.push(Object.assign(e, { module: m }));
EVENTS.sort((a, b) => a.year - b.year);
const tlEl = $("timeline"), tlStart = $("tlStart");
const pct = (y) => ((y - TL_MIN) / (TL_MAX - TL_MIN)) * 100;
function buildTicks() {
  const t = $("tlTicks"); t.replaceChildren();
  for (const e of EVENTS) { if (!e.module.shown && e.module.features.length) continue; const i = el("i"); i.style.left = pct(e.year) + "%"; i.style.setProperty("--c", e.module.color); i.title = `${e.year}: ${e.title}`; t.append(i); }
  const sc = $("tlScale"); sc.replaceChildren();
  for (let y = 1775; y <= TL_MAX; y += 25) { const s = el("span", null, String(y)); s.style.left = pct(y) + "%"; sc.append(s); }
}
function setTimeline(on) {
  $("tlToggle").setAttribute("aria-pressed", String(on)); tlEl.hidden = !on; view.classList.toggle("with-tl", on);
  if (on) { tl = { from: +tlStart.value, to: +tlStart.value + +$("tlWin").value - 1, undated: $("tlUndated").checked }; buildTicks(); updateTimeline(); }
  else { tl = null; stopPlay(); eventHere.clear(); placePins(); }
  requestAnimationFrame(() => view.style.setProperty("--tl-h", tlEl.offsetHeight + "px"));
  store.set("tl", { on, start: +tlStart.value, win: +$("tlWin").value });
}
function updateTimeline() {
  if (!tl) return;
  const win = +$("tlWin").value; tlStart.max = TL_MAX - win + 1;
  tl.from = +tlStart.value; tl.to = tl.from + win - 1; tl.undated = $("tlUndated").checked;
  $("tlFrom").textContent = tl.from; $("tlTo").textContent = tl.to;
  const w = $("tlWindow"); w.style.left = pct(tl.from) + "%"; w.style.width = Math.max(0.6, pct(tl.to + 1) - pct(tl.from)) + "%";
  renderEvents(); placePins();
  store.set("tl", { on: true, start: tl.from, win });
}
function renderEvents() {
  const box = $("tlEvents"); box.replaceChildren(); eventHere.clear();
  const evs = EVENTS.filter((e) => e.year >= tl.from && e.year <= tl.to && (e.module.shown || !e.module.features.length));
  for (const e of evs) {
    if (e.at) { const f = featById[e.module.id + "/" + e.at]; if (f) eventHere.add(f); }
    if (e.group) eventHere.add(e.module.id + "/" + e.group);
    const b = el("button", "ev"); b.style.setProperty("--c", e.module.color);
    b.append(el("small", null, `${e.year} · ${e.module.title}`), el("b", null, e.title));
    b.title = e.note; b.addEventListener("click", () => showEvent(e, e.module)); box.append(b);
  }
  const n = FEATS.filter((f) => f.module.shown && f.years && inYears(f)).length;
  if (!evs.length) box.append(el("span", "empty", n ? `No events in these years. ${n} dated place${n > 1 ? "s" : ""} on the map.` : "Nothing dated in these years. Slide on, or widen the window."));
  else if (n) box.append(el("span", "empty", `${n} dated place${n > 1 ? "s" : ""} on the map.`));
}
let playTimer = null;
function stopPlay() { clearInterval(playTimer); playTimer = null; $("tlPlay").textContent = "▶"; $("tlPlay").setAttribute("aria-label", "Play"); }
$("tlPlay").addEventListener("click", () => {
  if (playTimer) { stopPlay(); return; }
  $("tlPlay").textContent = "❚❚"; $("tlPlay").setAttribute("aria-label", "Pause");
  if (+tlStart.value >= +tlStart.max) tlStart.value = TL_MIN;
  playTimer = setInterval(() => { const v = +tlStart.value + 1; if (v > +tlStart.max) { stopPlay(); return; } tlStart.value = v; updateTimeline(); }, 450);
});
tlStart.addEventListener("input", updateTimeline);
$("tlWin").addEventListener("change", updateTimeline);
$("tlUndated").addEventListener("change", updateTimeline);
$("tlToggle").addEventListener("click", () => setTimeline(!tl));
$("tlClose").addEventListener("click", () => setTimeline(false));

// ---------- ground controls
$("lyRoads").addEventListener("change", (e) => { roads.visible = e.target.checked; });
$("lyNames").addEventListener("change", (e) => { showAll = e.target.checked; placePins(); });
$("lyFrames").addEventListener("change", (e) => { uni.uFrames.value = e.target.checked ? 1 : 0; });
$("exag").addEventListener("input", (e) => {
  const nx = +e.target.value, k = nx / exag; exag = nx; $("exagV").textContent = nx;
  world.scale.y = exag; uni.uExag.value = exag; const dy = controls.target.y * (k - 1); controls.target.y += dy; camera.position.y += dy;
});

// ---------- satellite (Esri World Imagery, loaded live; tiles are Web Mercator)
// Each tile is copied straight into a GPU texture (texSubImage2D), so a new tile costs 256x256 pixels,
// not a re-upload of the whole mosaic. Mipmaps are rebuilt once per batch.
const SAT_URL = (z, x, y) => `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${y}/${x}`;
const HI = 12;   // sharp patch: HI x HI tiles at z16 (about 5 km)
const sat = { started: false, lo: null, hi: null, mask: null, hiGen: 0, queue: [], lastFlush: 0, ok: 0, bad: 0, pending: 0 };
const M0 = S.sat.m0, TERMS = MOD.terms;
const poly = (E, N) => { const dx = (E - Ec) / S.sat.unit_m, dy = (N - Nc) / S.sat.unit_m, t = TERMS.map(([i, j]) => dx ** i * dy ** j);
  return [t.reduce((a, v, i) => a + v * S.sat.cx[i], 0), t.reduce((a, v, i) => a + v * S.sat.cy[i], 0)]; };   // z16 px from centre
function gpuTex(w, h, mip) {
  const t = new THREE.DataTexture(new Uint8Array(w * h * 4), w, h, THREE.RGBAFormat);
  // plain RGBA8 (sRGB decoded in the shader): copying into an sRGB-format texture took ~12 ms per tile on Windows/ANGLE
  t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.unpackAlignment = 4;
  t.generateMipmaps = mip; t.magFilter = mip ? THREE.LinearFilter : THREE.NearestFilter;
  t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter;
  if (mip) t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  t.needsUpdate = true; return t;
}
function satStatus() {
  const s = $("satStatus");
  if (!uni.uSatOn.value) { s.textContent = ""; return; }
  s.textContent = sat.bad && !sat.ok ? "couldn't load" : sat.pending ? "loading…" : "";
}
function loadTiles(tex, z, x0, y0, cols, rows, gen) {
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    sat.pending++;
    fetch(SAT_URL(z, x0 + i, y0 + j), { mode: "cors" })
      .then((r) => { if (!r.ok) throw new Error(r.status); return r.blob(); })
      .then((b) => createImageBitmap(b, { premultiplyAlpha: "none", colorSpaceConversion: "none" }))
      .then((img) => { sat.ok++; if (gen === undefined || gen === sat.hiGen) sat.queue.push({ tex, img, i, j, gen }); else img.close(); })
      .catch(() => { sat.bad++; })
      .finally(() => { sat.pending--; satStatus(); });
  }
  satStatus();
}
const v2 = new THREE.Vector2();
function flushTiles() {
  const live = sat.queue.filter((t) => t.gen === undefined || t.gen === sat.hiGen);
  sat.queue.filter((t) => !live.includes(t)).forEach((t) => t.img.close());
  const q = live.slice(0, 24); sat.queue = live.slice(24);
  if (!q.length) return false;
  const last = new Map(); q.forEach((t, k) => last.set(t.tex, k));
  let maskChanged = false;
  q.forEach((t, k) => {
    t.tex.generateMipmaps = last.get(t.tex) === k;
    renderer.copyTextureToTexture(v2.set(t.i * 256, t.j * 256), { image: t.img }, t.tex);
    t.tex.generateMipmaps = true; t.img.close();
    if (t.tex === sat.hi) { sat.mask.image.data[(t.j * HI + t.i) * 4] = 255; maskChanged = true; }
  });
  if (maskChanged) sat.mask.needsUpdate = true;
  return true;
}
function startSatellite() {
  sat.started = true;
  const pts = [[E0, N0], [E1, N0], [E0, N1], [E1, N1], [Ec, N0], [Ec, N1], [E0, Nc], [E1, Nc]].map(([E, N]) => poly(E, N));
  const z = 12, f = 2 ** (16 - z) * 256;   // z16 px per z12 tile (the area is too big for z13 in one texture)
  const x0 = Math.floor((M0[0] + Math.min(...pts.map((p) => p[0]))) / f), x1 = Math.floor((M0[0] + Math.max(...pts.map((p) => p[0]))) / f);
  const y0 = Math.floor((M0[1] + Math.min(...pts.map((p) => p[1]))) / f), y1 = Math.floor((M0[1] + Math.max(...pts.map((p) => p[1]))) / f);
  const cols = x1 - x0 + 1, rows = y1 - y0 + 1;
  sat.lo = gpuTex(cols * 256, rows * 256, true); uni.uSatLo.value = sat.lo;
  uni.uLoRect.value.set(x0 * f - M0[0], y0 * f - M0[1], cols * f, rows * f);
  loadTiles(sat.lo, z, x0, y0, cols, rows);
  sat.hi = gpuTex(HI * 256, HI * 256, true); uni.uSatHi.value = sat.hi;
  sat.mask = gpuTex(HI, HI, false); uni.uHiMask.value = sat.mask;
}
function updateHiRes() {
  if (!uni.uSatOn.value || !sat.hi) return;
  if (camera.position.distanceTo(controls.target) > 14000) return;
  const [px, py] = poly(controls.target.x + Ec, -controls.target.z + Nc);
  const tx = Math.floor((M0[0] + px) / 256), ty = Math.floor((M0[1] + py) / 256);
  if (sat.hiCenter && Math.abs(tx - sat.hiCenter[0]) < 3 && Math.abs(ty - sat.hiCenter[1]) < 3) return;
  sat.hiCenter = [tx, ty]; sat.hiGen++;
  const x0 = tx - HI / 2, y0 = ty - HI / 2;
  sat.mask.image.data.fill(0); sat.mask.needsUpdate = true;
  uni.uHiRect.value.set(x0 * 256 - M0[0], y0 * 256 - M0[1], HI * 256, HI * 256); uni.uHiOn.value = 1;
  loadTiles(sat.hi, 16, x0, y0, HI, HI, sat.hiGen);
}
$("lySat").addEventListener("change", (e) => {
  const v = e.target.checked; uni.uSatOn.value = v ? 1 : 0; $("satAttrib").hidden = !v;
  if (v && !sat.started) startSatellite();
  updateHiRes(); satStatus();
});
$("vHome").addEventListener("click", home);
$("vOver").addEventListener("click", overview);
$("vTop").addEventListener("click", () => {
  const t = controls.target.clone(), d = Math.max(camera.position.distanceTo(t), 3000);
  fly(t, t.clone().add(new THREE.Vector3(0, d, d * 0.002)));
});
if (!matchMedia("(max-width: 760px)").matches) $("layers").open = true;

// ---------- pointer, wheel and keys
// Pins don't take the mouse (CSS pointer-events: none), so a drag or a scroll that starts on one still
// moves the camera. A click that didn't move picks the pin under it; hovering shows its name.
canvas.tabIndex = 0;
function pinAt(cx, cy) {
  let best = null, bd = Infinity;
  for (const p of pinFor) {
    if (!p.vis) continue;
    const r = p.el.getBoundingClientRect();
    if (cx < r.left - 4 || cx > r.right + 4 || cy < r.top - 4 || cy > r.bottom + 4) continue;
    const dot = p.kind === "site" ? p.el.firstChild.getBoundingClientRect() : r;   // nearest dot wins in a cluster
    const d = Math.hypot(cx - (dot.left + dot.right) / 2, cy - (dot.top + dot.bottom) / 2) - (p.zi || 0) * 1e-6;
    if (d < bd) { best = p; bd = d; }
  }
  return best;
}
let downAt = null, hoverPin = null;
canvas.addEventListener("pointerdown", (e) => { downAt = { x: e.clientX, y: e.clientY }; zoom.left = 0; canvas.focus({ preventScroll: true }); });
canvas.addEventListener("pointerup", (e) => {
  if (downAt && e.button === 0 && Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) < 6) { const p = pinAt(e.clientX, e.clientY); if (p) p.el.click(); }
  downAt = null;
});
let hoverQ = null;
canvas.addEventListener("pointermove", (e) => {
  if (e.buttons || e.pointerType === "touch") return;
  if (hoverQ) return; hoverQ = requestAnimationFrame(() => { hoverQ = null;
    const p = pinAt(e.clientX, e.clientY);
    if (p !== hoverPin) { hoverPin?.el.classList.remove("hover"); p?.el.classList.add("hover"); hoverPin = p; canvas.style.cursor = p ? "pointer" : ""; }
  });
});
canvas.addEventListener("pointerleave", () => { hoverPin?.el.classList.remove("hover"); hoverPin = null; canvas.style.cursor = ""; });

// the ground point under a screen position: march along the ray over the height field, then bisect
const ray = new THREE.Raycaster();
function groundAt(cx, cy) {
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((cx - r.left) / r.width * 2 - 1, -((cy - r.top) / r.height) * 2 + 1), camera);
  const o = ray.ray.origin, d = ray.ray.direction, p = new THREE.Vector3();
  const above = (t) => { p.copy(o).addScaledVector(d, t); return p.y - elevAt(p.x + Ec, -p.z + Nc) * exag; };
  const step = Math.max(20, camera.position.distanceTo(controls.target) / 150);
  let t0 = 0;
  for (let t = step, i = 0; i < 1500; t += step, i++) {
    if (above(t) < 0) { let a = t0, b = t; for (let k = 0; k < 24; k++) { const m = (a + b) / 2; above(m) < 0 ? (b = m) : (a = m); } above(b); return p.clone(); }
    t0 = t;
  }
  return null;
}
// smooth zoom: each wheel notch adds to a pending zoom that is eased in over a few frames, scaling the
// camera and its target about the ground point under the cursor (so that point stays put)
const zoom = { left: 0, point: new THREE.Vector3() };
function zoomBy(logF, point) { zoom.point.copy(point); zoom.left += logF; anim = null; }
view.addEventListener("wheel", (e) => {
  if (e.target !== canvas && !e.target.closest(".pins")) return;   // panels scroll as usual
  e.preventDefault(); e.stopImmediatePropagation();
  const dy = e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1);
  const hit = groundAt(e.clientX, e.clientY) || controls.target;
  zoomBy(Math.max(-1, Math.min(1, dy * (e.ctrlKey ? 0.01 : 0.0016))), hit);
}, { capture: true, passive: false });
canvas.addEventListener("dblclick", (e) => { const hit = groundAt(e.clientX, e.clientY); if (hit) zoomBy(Math.log(0.4), hit); });
function stepZoom(dt) {
  if (Math.abs(zoom.left) < 1e-4) { zoom.left = 0; return false; }
  let s = reduced ? zoom.left : zoom.left * Math.min(1, dt * 14);
  const d = camera.position.distanceTo(controls.target);
  const nd = Math.min(controls.maxDistance, Math.max(controls.minDistance, d * Math.exp(s)));
  s = Math.log(nd / d); zoom.left = s === 0 ? 0 : zoom.left - s;
  const f = Math.exp(s);
  camera.position.sub(zoom.point).multiplyScalar(f).add(zoom.point);
  controls.target.sub(zoom.point).multiplyScalar(f).add(zoom.point);
  const floor = elevAt(camera.position.x + Ec, -camera.position.z + Nc) * exag + 15;   // never into a hill
  if (camera.position.y < floor) camera.position.y = floor;
  return true;
}
// keys: W A S D or arrows to move, Q E to turn, R F or + - to zoom; Shift goes faster
const keys = new Set();
const KEYMAP = { KeyW: "f", ArrowUp: "f", KeyS: "b", ArrowDown: "b", KeyA: "l", ArrowLeft: "l", KeyD: "r", ArrowRight: "r",
  KeyQ: "tl", KeyE: "tr", KeyR: "in", Equal: "in", NumpadAdd: "in", PageUp: "in", KeyF: "out", Minus: "out", NumpadSubtract: "out", PageDown: "out" };
const keyBlocked = (t) => t.closest?.(".panel, .timeline, .layers, .card, input, select, textarea, [contenteditable]");
addEventListener("keydown", (e) => {
  const k = KEYMAP[e.code];
  if (!k || e.ctrlKey || e.metaKey || e.altKey || keyBlocked(e.target)) return;
  keys.add(k); keys.shift = e.shiftKey; e.preventDefault(); anim = null; redraw();
});
addEventListener("keyup", (e) => { const k = KEYMAP[e.code]; if (k) keys.delete(k); keys.shift = e.shiftKey; });
addEventListener("blur", () => keys.clear());
const kv = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
function stepKeys(dt) {
  if (!keys.size) return false;
  const off = camera.position.clone().sub(controls.target), d = off.length(), fast = keys.shift ? 3 : 1;
  const fwd = kv.set(-off.x, 0, -off.z).normalize(), right = new THREE.Vector3().crossVectors(fwd, up);
  const mv = new THREE.Vector3(), sp = d * 0.8 * fast * dt;
  if (keys.has("f")) mv.addScaledVector(fwd, sp); if (keys.has("b")) mv.addScaledVector(fwd, -sp);
  if (keys.has("r")) mv.addScaledVector(right, sp); if (keys.has("l")) mv.addScaledVector(right, -sp);
  if (mv.lengthSq()) {
    const t = controls.target.clone().add(mv);
    t.x = Math.max(E0 - Ec, Math.min(E1 - Ec, t.x)); t.z = Math.max(-(N1 - Nc), Math.min(-(N0 - Nc), t.z));
    t.y += (elevAt(t.x + Ec, -t.z + Nc) * exag - t.y) * Math.min(1, dt * 4);   // follow the ground
    camera.position.add(t.clone().sub(controls.target)); controls.target.copy(t);
  }
  const turn = (keys.has("tl") ? 1 : 0) - (keys.has("tr") ? 1 : 0);
  if (turn) { off.applyAxisAngle(up, turn * 1.3 * fast * dt); camera.position.copy(controls.target).add(off); }
  const z = (keys.has("out") ? 1 : 0) - (keys.has("in") ? 1 : 0);
  if (z) zoomBy(z * 1.2 * fast * dt, controls.target);
  return true;
}
// near plane follows the camera's height, so close-ups don't clip and far views keep depth precision
function fitNear() {
  const h = camera.position.y - elevAt(camera.position.x + Ec, -camera.position.z + Nc) * exag;
  const n = Math.max(2, Math.min(60, h / 8));
  if (Math.abs(n - camera.near) / camera.near > 0.15) { camera.near = n; camera.updateProjectionMatrix(); }
}

// ---------- a short message over the map
let flashT = 0;
function flash(msg) {
  let f = document.querySelector(".toast.flash"); if (!f) { f = el("div", "toast flash err"); view.append(f); }
  f.textContent = msg; f.hidden = false; clearTimeout(flashT); flashT = setTimeout(() => { f.hidden = true; }, 3200);
}

// ---------- run: draw only when something changed (camera, a setting, new imagery)
let needsDraw = true;
function redraw() { needsDraw = true; }
for (const id of ["layers", "paneMaps"]) for (const ev of ["input", "change", "click"]) $(id).addEventListener(ev, redraw);
let viewW = 1, viewH = 1;
function resize() { const r = view.getBoundingClientRect(); viewW = r.width; viewH = r.height;
  renderer.setSize(r.width, r.height, false); camera.aspect = r.width / r.height; camera.updateProjectionMatrix();
  if (tl) view.style.setProperty("--tl-h", tlEl.offsetHeight + "px"); applySlots(); }
new ResizeObserver(resize).observe(view); resize();
renderData(); renderMapsPane();
openModule(MODULES[0]);
await Promise.all(activeMaps().map((m) => texFor(m).catch(() => null)));
applySlots(); renderMapsPane();
camera.position.set(0, 60000, 60000); controls.target.set(0, 0, 0); controls.update();
home(); if (anim) anim(performance.now() + 1e5);
const tlSaved = store.get("tl", null);
if (tlSaved) { tlStart.value = tlSaved.start; $("tlWin").value = String(tlSaved.win); if (tlSaved.on) setTimeline(true); }
$("toast").remove();
let lastT = performance.now();
renderer.setAnimationLoop((now) => {
  const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
  if (anim) { anim(now); needsDraw = true; }
  if (stepKeys(dt)) needsDraw = true;
  if (stepZoom(dt)) needsDraw = true;
  if (controls.update()) needsDraw = true;
  if (needsDraw) fitNear();
  if (uni.uSatOn.value) {
    updateHiRes();
    if (sat.queue.length && now - sat.lastFlush > 120 && flushTiles()) { sat.lastFlush = now; needsDraw = true; }
  }
  if (!needsDraw) return;
  needsDraw = false;
  renderer.render(scene, camera);
  placePins();
});
window.__map = { S, MOD, MAPS, FEATS, select, groundAt, zoom, camera, controls, renderer, scene, uni, placePins, sat, setMapOn, setTimeline, setSwipe, applySlots };
