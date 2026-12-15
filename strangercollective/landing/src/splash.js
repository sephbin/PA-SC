// Stranger Collective splash: a cube of lattice edges grows out from the origin; "SC" is carved through it
// as a tunnel along the view diagonal, so from the isometric start view it reads as a negative in the network.
import * as THREE from './three.module.js';

// The heavy SC outline strokes of the original 2D logo, in its SVG coordinates (viewBox centre 960,360).
const SC_SEGMENTS = [[959.8,335.5,960.0,384.5],[960.0,286.5,960.0,335.5],[1002.4,360.0,1002.4,409.0],[960.0,237.5,960.0,286.5],[1002.4,360.0,1002.4,311.0],[960.0,384.5,960.0,433.5],[960.0,384.5,917.6,360.0],[1002.4,311.0,1002.4,262.0],[1044.8,482.5,1087.3,458.0],[1002.4,458.0,1044.8,482.5],[1002.4,409.0,1002.4,458.0],[960.0,335.5,960.0,384.5],[917.6,409.0,875.1,384.5],[917.6,409.0,917.6,458.0],[917.6,458.0,875.1,482.5],[875.1,482.5,832.7,458.0],[1087.3,507.0,1129.7,482.5],[960.0,286.5,960.0,335.5],[1002.4,360.0,1002.4,409.0],[960.0,286.5,917.6,262.0],[960.0,482.5,1002.4,507.0],[917.6,360.0,875.1,335.5],[960.0,433.5,960.0,482.5],[960.0,482.5,917.6,507.0],[790.3,482.5,790.3,433.5],[832.7,507.0,790.3,482.5],[960.0,237.5,1002.4,213.0],[1087.3,458.0,1129.7,433.5],[917.6,213.0,960.0,237.5],[960.0,237.5,960.0,286.5],[1002.4,311.0,1002.4,360.0],[1044.8,531.5,1087.3,507.0],[1002.4,507.0,1044.8,531.5],[960.0,384.5,960.0,433.5],[960.0,384.5,917.6,360.0],[875.1,384.5,832.7,360.0],[917.6,507.0,875.1,531.5],[875.1,531.5,832.7,507.0],[790.3,433.5,832.7,458.0],[1087.3,262.0,1044.8,237.5],[1044.8,237.5,1002.4,262.0],[1002.4,262.0,1002.4,311.0],[1044.8,482.5,1087.3,458.0],[960.0,335.5,960.0,384.5],[875.1,237.5,917.6,262.0],[1002.4,458.0,1044.8,482.5],[1002.4,409.0,1002.4,458.0],[832.7,262.0,875.1,237.5],[917.6,458.0,917.6,409.0],[917.6,409.0,875.1,384.5],[875.1,335.5,832.7,311.0],[832.7,311.0,832.7,262.0],[875.1,482.5,917.6,458.0],[832.7,458.0,875.1,482.5],[1129.7,286.5,1087.3,262.0],[1044.8,188.5,1087.3,213.0],[1002.4,213.0,1044.8,188.5],[1129.7,482.5,1129.7,433.5],[1087.3,507.0,1129.7,482.5],[960.0,286.5,960.0,335.5],[1002.4,360.0,1002.4,409.0],[917.6,262.0,960.0,286.5],[917.6,213.0,875.1,188.5],[875.1,188.5,832.7,213.0],[917.6,360.0,875.1,335.5],[960.0,482.5,1002.4,507.0],[960.0,433.5,960.0,482.5],[960.0,482.5,917.6,507.0],[790.3,335.5,832.7,360.0],[790.3,286.5,790.3,335.5],[832.7,507.0,790.3,482.5],[790.3,482.5,790.3,433.5],[1129.7,237.5,1129.7,286.5],[1087.3,213.0,1129.7,237.5],[960.0,237.5,1002.4,213.0],[1129.7,433.5,1087.3,458.0],[1002.4,311.0,1002.4,360.0],[960.0,286.5,960.0,237.5],[960.0,237.5,917.6,213.0],[1044.8,531.5,1087.3,507.0],[1002.4,507.0,1044.8,531.5],[960.0,384.5,917.6,360.0],[960.0,384.5,960.0,433.5],[832.7,213.0,790.3,237.5],[832.7,360.0,875.1,384.5],[790.3,237.5,790.3,286.5],[917.6,507.0,875.1,531.5],[875.1,531.5,832.7,507.0],[960.0,360.0,960.0,384.5],[1087.3,262.0,1044.8,237.5],[1044.8,237.5,1002.4,262.0],[1002.4,262.0,1002.4,311.0],[1087.3,458.0,1044.8,482.5],[1002.4,458.0,1002.4,409.0],[1044.8,482.5,1002.4,458.0],[917.6,262.0,875.1,237.5],[875.1,237.5,832.7,262.0],[832.7,311.0,875.1,335.5],[875.1,384.5,917.6,409.0],[832.7,262.0,832.7,311.0],[917.6,409.0,917.6,458.0],[917.6,458.0,875.1,482.5],[875.1,482.5,832.7,458.0],[960.0,360.0,960.0,335.5],[1044.8,188.5,1087.3,213.0],[1129.7,286.5,1087.3,262.0],[1002.4,213.0,1044.8,188.5],[1129.7,482.5,1129.7,433.5],[1087.3,507.0,1129.7,482.5],[1002.4,409.0,1002.4,360.0],[960.0,286.5,917.6,262.0],[960.0,335.5,960.0,286.5],[917.6,213.0,875.1,188.5],[875.1,188.5,832.7,213.0],[960.0,482.5,1002.4,507.0],[960.0,433.5,960.0,482.5],[875.1,335.5,917.6,360.0],[960.0,482.5,917.6,507.0],[832.7,360.0,790.3,335.5],[790.3,335.5,790.3,286.5],[790.3,482.5,790.3,433.5],[832.7,507.0,790.3,482.5],[1129.7,237.5,1129.7,286.5],[1087.3,213.0,1129.7,237.5],[960.0,237.5,1002.4,213.0],[1129.7,433.5,1087.3,458.0],[960.0,286.5,960.0,237.5],[1002.4,360.0,1002.4,311.0],[960.0,237.5,917.6,213.0],[1044.8,531.5,1087.3,507.0],[1002.4,507.0,1044.8,531.5],[917.6,360.0,960.0,384.5],[960.0,384.5,960.0,433.5],[832.7,213.0,790.3,237.5],[875.1,384.5,832.7,360.0],[917.6,507.0,875.1,531.5],[875.1,531.5,832.7,507.0],[790.3,433.5,832.7,458.0],[1044.8,237.5,1087.3,262.0],[1002.4,262.0,1044.8,237.5],[1002.4,311.0,1002.4,262.0],[1087.3,458.0,1044.8,482.5],[917.6,262.0,875.1,237.5],[1044.8,482.5,1002.4,458.0],[1002.4,458.0,1002.4,409.0],[875.1,237.5,832.7,262.0],[832.7,311.0,875.1,335.5],[917.6,409.0,875.1,384.5],[917.6,458.0,917.6,409.0],[832.7,262.0,832.7,311.0],[875.1,482.5,917.6,458.0],[832.7,458.0,875.1,482.5],[1087.3,213.0,1044.8,188.5],[1087.3,262.0,1129.7,286.5],[1044.8,188.5,1002.4,213.0],[960.0,286.5,917.6,262.0],[1002.4,409.0,1002.4,360.0],[960.0,286.5,960.0,335.5],[917.6,213.0,875.1,188.5],[875.1,188.5,832.7,213.0],[875.1,335.5,917.6,360.0],[960.0,482.5,1002.4,507.0],[960.0,433.5,960.0,482.5],[960.0,482.5,917.6,507.0],[790.3,335.5,832.7,360.0],[790.3,286.5,790.3,335.5],[1129.7,237.5,1087.3,213.0],[1129.7,286.5,1129.7,237.5],[1002.4,213.0,960.0,237.5],[960.0,237.5,917.6,213.0],[960.0,237.5,960.0,286.5],[1002.4,360.0,1002.4,311.0],[960.0,384.5,960.0,433.5],[917.6,360.0,960.0,384.5],[832.7,213.0,790.3,237.5],[832.7,360.0,875.1,384.5],[790.3,237.5,790.3,286.5],[1044.8,237.5,1087.3,262.0],[1002.4,262.0,1044.8,237.5],[1002.4,311.0,1002.4,262.0],[960.0,384.5,960.0,335.5],[1002.4,409.0,1002.4,458.0],[917.6,262.0,875.1,237.5],[875.1,237.5,832.7,262.0],[832.7,311.0,875.1,335.5],[875.1,384.5,917.6,409.0],[917.6,409.0,917.6,458.0],[832.7,262.0,832.7,311.0],[1002.4,360.0,1002.4,409.0],[960.0,286.5,917.6,262.0],[960.0,335.5,960.0,286.5],[875.1,335.5,917.6,360.0],[960.0,433.5,960.0,482.5],[1002.4,311.0,1002.4,360.0],[960.0,384.5,960.0,433.5],[917.6,360.0,960.0,384.5],[960.0,384.5,960.0,335.5]];
const LOGO = { cx: 960, cy: 360, R: 318.4, stroke: 8.21 };   // hexagon centre / circumradius of the original drawing
// The stroke shared by the S and C. Left carved, the two letters fuse into one hole, so a column of network is kept here.
const DIVIDER = { x: 960, y0: 237.5, y1: 482.5, half: 13 };

const params = new URLSearchParams(location.search);
const N = Math.max(6, Math.min(26, parseInt(params.get('n') || '22', 10)));   // lattice cells per cube side
const SEED = parseInt(params.get('seed') || '7', 10);
const THEME = params.get('theme') === 'light' ? 'light' : 'dark';
const SPEED = parseFloat(params.get('speed') || '1');
const FREEZE = params.get('t');                       // ?t=4.5 renders a still frame (for screenshots)
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

const BUILD = 4.6;        // seconds for the growth wave to reach the furthest edge
const GROW = 0.42;        // seconds for one edge to draw on
const BUILD_END = BUILD + 0.5;   // roughly when the network has finished growing

// ---------- helpers ----------
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// View basis of the isometric camera that looks down the cube diagonal (1,1,1) with +Y up.
const RIGHT = new THREE.Vector3(1, 0, -1).normalize();
const UPV = new THREE.Vector3(-1, 2, -1).normalize();

// ---------- the SC mask: a raster of the filled letters, in logo coordinates ----------
function buildMask() {
  const S = 1024, span = 680, k = S / span, x0 = LOGO.cx - span / 2, y0 = LOGO.cy - span / 2;
  const cv = document.createElement('canvas'); cv.width = cv.height = S;
  const g = cv.getContext('2d', { willReadFrequently: true });
  g.fillStyle = '#000'; g.fillRect(0, 0, S, S);
  g.strokeStyle = '#fff'; g.lineCap = 'round'; g.lineWidth = LOGO.stroke * k + 3;
  g.beginPath();
  for (const [ax, ay, bx, by] of SC_SEGMENTS) { g.moveTo((ax - x0) * k, (ay - y0) * k); g.lineTo((bx - x0) * k, (by - y0) * k); }
  g.stroke();
  const img = g.getImageData(0, 0, S, S), px = img.data;
  // flood fill the outside; whatever is not reachable (strokes + enclosed letter bodies) is "solid"
  const outside = new Uint8Array(S * S), stack = [0];
  outside[0] = 1;
  while (stack.length) {
    const i = stack.pop(), x = i % S, y = (i / S) | 0;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx, ny = y + dy;
      if (nx < 0 || ny < 0 || nx >= S || ny >= S) continue;
      const j = ny * S + nx;
      if (!outside[j] && px[j * 4] < 128) { outside[j] = 1; stack.push(j); }
    }
  }
  const solid = new Uint8Array(S * S);
  for (let i = 0; i < S * S; i++) solid[i] = outside[i] ? 0 : 1;
  const dx0 = Math.max(0, Math.floor((DIVIDER.x - DIVIDER.half - x0) * k)), dx1 = Math.min(S - 1, Math.ceil((DIVIDER.x + DIVIDER.half - x0) * k));
  const dy0 = Math.max(0, Math.floor((DIVIDER.y0 - y0) * k)), dy1 = Math.min(S - 1, Math.ceil((DIVIDER.y1 - y0) * k));
  for (let y = dy0; y <= dy1; y++) for (let x = dx0; x <= dx1; x++) solid[y * S + x] = 0;   // keep the lattice between S and C
  if (params.get('debug') === 'mask') {
    const out = g.createImageData(S, S);
    for (let i = 0; i < S * S; i++) { const v = solid[i] ? 255 : 0; out.data[i * 4] = out.data[i * 4 + 1] = out.data[i * 4 + 2] = v; out.data[i * 4 + 3] = 255; }
    g.putImageData(out, 0, 0);
  }
  return { solid, S, k, x0, y0, canvas: cv };
}

// ---------- the network ----------
function buildNetwork(mask) {
  const rnd = mulberry32(SEED);
  const H = N / 2, M = N + 1;
  const sLogo = (Math.sqrt(2 / 3) * N) / LOGO.R;                 // cube units per logo unit
  const inside = (x, y, z) => {                                  // is this point inside the SC tunnel?
    const u = x * RIGHT.x + y * RIGHT.y + z * RIGHT.z, v = x * UPV.x + y * UPV.y + z * UPV.z;
    const lx = LOGO.cx + 1.7 + u / sLogo, ly = LOGO.cy + 2.3 - v / sLogo;   // nudged off the lattice lines
    const ix = Math.floor((lx - mask.x0) * mask.k), iy = Math.floor((ly - mask.y0) * mask.k);
    return ix >= 0 && iy >= 0 && ix < mask.S && iy < mask.S && mask.solid[iy * mask.S + ix] === 1;
  };
  const nearCut = (x, y, z) => {
    const c = inside(x, y, z);
    for (const [a, b] of [[1.3, 0], [-1.3, 0], [0, 1.3], [0, -1.3]]) {
      if (inside(x + RIGHT.x * a + UPV.x * b, y + RIGHT.y * a + UPV.y * b, z + RIGHT.z * a + UPV.z * b) !== c) return true;
    }
    return false;
  };
  const nid = (x, y, z) => ((x + H) * M + (y + H)) * M + (z + H);
  const total = M * M * M;
  const adj = Array.from({ length: total }, () => []);
  const rmax = Math.sqrt(3) * H;
  const edges = [];
  for (let x = -H; x <= H; x++) for (let y = -H; y <= H; y++) for (let z = -H; z <= H; z++) {
    for (const [dx, dy, dz] of [[1, 0, 0], [0, 1, 0], [0, 0, 1]]) {
      const x2 = x + dx, y2 = y + dy, z2 = z + dz;
      if (x2 > H || y2 > H || z2 > H) continue;
      const r = Math.hypot(x + dx / 2, y + dy / 2, z + dz / 2) / rmax;
      let p = 0.78 - 0.30 * r * r;
      const mx = x + dx / 2, my = y + dy / 2, mz = z + dz / 2;
      if (nearCut(mx, my, mz)) p = 0.98;                          // keep the edge of the carved letters crisp
      if (rnd() < p) {
        const e = { a: [x, y, z], b: [x2, y2, z2], ia: nid(x, y, z), ib: nid(x2, y2, z2), jit: rnd() };
        edges.push(e); adj[e.ia].push(e.ib); adj[e.ib].push(e.ia);
      }
    }
  }
  // keep only the network connected to the origin; hop distance gives the growth time
  const dist = new Int32Array(total).fill(-1), queue = [nid(0, 0, 0)];
  dist[queue[0]] = 0;
  for (let qi = 0; qi < queue.length; qi++) for (const j of adj[queue[qi]]) if (dist[j] < 0) { dist[j] = dist[queue[qi]] + 1; queue.push(j); }

  let maxHops = 1; for (let i = 0; i < total; i++) if (dist[i] > maxHops) maxHops = dist[i];
  const STEP = (BUILD - GROW) / maxHops;
  const L = { pos: [], near: [], t0: [], dur: [], far: [] };     // line vertices (two per piece)
  const P = { pos: [], t0: [], kind: [] };                       // node / cut-point sprites
  const pushPiece = (pa, pb, t0, dur) => {                       // pa = near end, pb = far end
    for (const [pt, far] of [[pa, 0], [pb, 1]]) {
      L.pos.push(...pt); L.near.push(...pa); L.t0.push(t0); L.dur.push(dur); L.far.push(far);
    }
  };
  const STEPS = 28;
  let lastT = 0;
  for (const e of edges) {
    const da = dist[e.ia], db = dist[e.ib];
    if (da < 0 || db < 0) continue;
    const aNear = da <= db, tEdge = Math.min(da, db) * STEP + e.jit * 0.07;
    lastT = Math.max(lastT, tEdge + GROW);
    const A = e.a, B = e.b;
    const at = (t) => [A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t];
    const ins = (t) => { const q = at(t); return inside(q[0], q[1], q[2]); };
    // outside intervals of the edge, refined by bisection
    const runs = []; let start = ins(0) ? null : 0, prev = ins(0);
    for (let i = 1; i <= STEPS; i++) {
      const t = i / STEPS, cur = ins(t);
      if (cur !== prev) {
        let lo = (i - 1) / STEPS, hi = t;
        for (let b = 0; b < 7; b++) { const m = (lo + hi) / 2; (ins(m) === prev) ? (lo = m) : (hi = m); }
        const edge = (lo + hi) / 2;
        if (!cur) start = edge; else if (start !== null) { runs.push([start, edge]); start = null; }
      }
      prev = cur;
    }
    if (start !== null) runs.push([start, 1]);
    for (const [r0, r1] of runs) {
      if (r1 - r0 < 0.03) continue;
      const p0 = at(r0), p1 = at(r1);
      // growth runs from the end nearer the origin to the other end
      const fromA = aNear;
      const pn = fromA ? p0 : p1, pf = fromA ? p1 : p0;
      const tn = fromA ? r0 : 1 - r1, len = r1 - r0;
      const t0 = tEdge + tn * GROW;
      pushPiece(pn, pf, t0, Math.max(0.05, len * GROW));
      const cutNear = fromA ? r0 > 0 : r1 < 1, cutFar = fromA ? r1 < 1 : r0 > 0;
      if (!cutNear) { P.pos.push(...pn); P.t0.push(t0); P.kind.push(0); } else { P.pos.push(...pn); P.t0.push(t0); P.kind.push(1); }
      if (cutFar) { P.pos.push(...pf); P.t0.push(t0 + len * GROW); P.kind.push(1); }
    }
  }
  return { L, P, endTime: lastT, hops: Math.max(...dist) };
}

// ---------- rendering ----------
const canvas = document.getElementById('c');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
} catch (e) {
  document.documentElement.classList.add('nogl');
  renderer = null;
}

if (renderer) {
  const dark = THEME === 'dark';
  const BG = dark ? 0x07070b : 0xf6f4f0;
  renderer.setClearColor(BG, 1);
  const DPR = Math.min(window.devicePixelRatio || 1, 2);
  renderer.setPixelRatio(DPR);
  document.documentElement.dataset.theme = THEME;

  const tBuild = performance.now();
  const mask = buildMask();
  if (params.get('debug') === 'mask') { mask.canvas.style.cssText = 'position:fixed;inset:0;z-index:9;width:100vmin;background:#000'; document.body.append(mask.canvas); }
  const net = buildNetwork(mask);
  console.log('[splash] build ms', Math.round(performance.now() - tBuild), 'N', N, 'segments', net.L.t0.length / 2, 'points', net.P.t0.length, 'hops', net.hops, 'end', net.endTime.toFixed(2));

  const scene = new THREE.Scene();
  const holder = new THREE.Group(), group = new THREE.Group();
  holder.add(group); scene.add(holder);

  const D = N * 3;
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, D * 3);
  camera.position.set(1, 1, 1).normalize().multiplyScalar(D);
  camera.up.set(0, 1, 0); camera.lookAt(0, 0, 0);

  const uniforms = {
    uTime: { value: 0 },
    uInk: { value: new THREE.Color(dark ? 0xff2a2a : 0xd10f0f) },
    uHot: { value: new THREE.Color(dark ? 0xffe9dc : 0x3a0000) },
    uNear: { value: D - N }, uFar: { value: D + N },
    uPx: { value: DPR },
    uDark: { value: dark ? 1 : 0 },
  };

  const lineGeo = new THREE.BufferGeometry();
  lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(net.L.pos, 3));
  lineGeo.setAttribute('aNear', new THREE.Float32BufferAttribute(net.L.near, 3));
  lineGeo.setAttribute('aT0', new THREE.Float32BufferAttribute(net.L.t0, 1));
  lineGeo.setAttribute('aDur', new THREE.Float32BufferAttribute(net.L.dur, 1));
  lineGeo.setAttribute('aFar', new THREE.Float32BufferAttribute(net.L.far, 1));
  const common = `
    uniform float uTime, uNear, uFar, uPx, uDark;
    varying float vHot, vA;`;
  const lineMat = new THREE.ShaderMaterial({
    uniforms, transparent: true, depthTest: false, depthWrite: false,
    blending: dark ? THREE.AdditiveBlending : THREE.NormalBlending,
    vertexShader: common + `
      attribute vec3 aNear; attribute float aT0, aDur, aFar;
      void main() {
        float k = clamp((uTime - aT0) / aDur, 0.0, 1.0);
        float e = 1.0 - pow(1.0 - k, 2.0);
        vec3 p = mix(aNear, position, aFar * e);
        float since = max(uTime - aT0, 0.0);
        vHot = (uTime >= aT0 ? 1.0 : 0.0) * exp(-since * 1.5) * (0.35 + 0.65 * aFar);
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        float depth = smoothstep(uFar, uNear, -mv.z);
        vA = (uTime >= aT0 ? 1.0 : 0.0) * mix(0.28, 1.0, depth);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: common + `
      uniform vec3 uInk, uHot;
      void main() {
        vec3 c = mix(uInk, uHot, clamp(vHot, 0.0, 1.0));
        gl_FragColor = vec4(c, vA * (uDark > 0.5 ? 0.55 : 0.85));
      }`,
  });
  group.add(new THREE.LineSegments(lineGeo, lineMat));

  const ptGeo = new THREE.BufferGeometry();
  ptGeo.setAttribute('position', new THREE.Float32BufferAttribute(net.P.pos, 3));
  ptGeo.setAttribute('aT0', new THREE.Float32BufferAttribute(net.P.t0, 1));
  ptGeo.setAttribute('aKind', new THREE.Float32BufferAttribute(net.P.kind, 1));
  const ptMat = new THREE.ShaderMaterial({
    uniforms, transparent: true, depthTest: false, depthWrite: false,
    blending: dark ? THREE.AdditiveBlending : THREE.NormalBlending,
    vertexShader: common + `
      attribute float aT0, aKind; varying float vKind;
      void main() {
        float since = max(uTime - aT0, 0.0);
        float on = uTime >= aT0 ? 1.0 : 0.0;
        vHot = on * exp(-since * 1.2);
        vKind = aKind;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float depth = smoothstep(uFar, uNear, -mv.z);
        vA = on * mix(0.3, 1.0, depth);
        gl_PointSize = on * uPx * (aKind > 0.5 ? 3.1 : 2.2) * (1.0 + 1.6 * exp(-since * 4.0));
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: common + `
      uniform vec3 uInk, uHot; varying float vKind;
      void main() {
        vec2 d = gl_PointCoord - 0.5; float r = length(d);
        if (r > 0.5) discard;
        vec3 base = vKind > 0.5 ? mix(uInk, uHot, 0.45) : uInk;
        vec3 c = mix(base, uHot, clamp(vHot, 0.0, 1.0));
        gl_FragColor = vec4(c, vA * smoothstep(0.5, 0.2, r));
      }`,
  });
  group.add(new THREE.Points(ptGeo, ptMat));

  // ---- layout ----
  const hexH = 2 * Math.sqrt(2 / 3) * N, hexW = hexH * Math.sqrt(3) / 2;
  function resize() {
    const w = innerWidth, h = innerHeight, aspect = w / h;
    renderer.setSize(w, h, false);
    const portrait = aspect < 0.9;
    const fill = portrait ? 0.62 : 0.70;                        // share of the viewport the hexagon may fill
    let vh = Math.max(hexH / (fill * (portrait ? 0.78 : 1)), hexW / (0.86 * aspect));
    camera.top = vh / 2; camera.bottom = -vh / 2; camera.left = -vh * aspect / 2; camera.right = vh * aspect / 2;
    camera.updateProjectionMatrix();
    holder.position.copy(UPV).multiplyScalar(vh * (portrait ? 0.07 : 0.045));   // sit a touch above centre
  }
  addEventListener('resize', resize); resize();

  // ---- motion ----
  const qYaw = new THREE.Quaternion(), qPitch = new THREE.Quaternion();
  const AX_Y = new THREE.Vector3(0, 1, 0);
  const tgt = { x: 0, y: 0 }, cur = { x: 0, y: 0 };
  addEventListener('pointermove', (e) => { tgt.x = (e.clientX / innerWidth - 0.5) * 2; tgt.y = (e.clientY / innerHeight - 0.5) * 2; });
  addEventListener('pointerleave', () => { tgt.x = tgt.y = 0; });

  let t0 = performance.now(), last = t0;
  const restart = () => { t0 = performance.now(); document.documentElement.classList.remove('shown'); };
  addEventListener('keydown', (e) => { if (e.key === 'r') restart(); });
  canvas.addEventListener('click', restart);

  function frame(now) {
    const frozen = FREEZE !== null;
    let t = frozen ? parseFloat(FREEZE) : ((now - t0) / 1000) * SPEED;
    if (reduceMotion && !frozen) t = 1e3;
    uniforms.uTime.value = t;
    const dt = Math.min((now - last) / 1000, 0.1); last = now;

    // pointer parallax (damped) plus a slow, periodic swing that shows the tunnel from the side
    cur.x += (tgt.x - cur.x) * Math.min(1, dt * 3); cur.y += (tgt.y - cur.y) * Math.min(1, dt * 3);
    let swing = 0, pitch = 0;
    if (!reduceMotion) {
      const p = Math.max(0, t - BUILD_END - 1.5), T = 18, ph = p % T, cyc = Math.floor(p / T);
      const s = ph < 4 ? 0 : 0.5 - 0.5 * Math.cos((2 * Math.PI * (ph - 4)) / (T - 4));
      swing = (cyc % 2 ? -1 : 1) * 0.72 * s; pitch = 0.2 * s;
    }
    qYaw.setFromAxisAngle(AX_Y, swing + cur.x * 0.32);
    qPitch.setFromAxisAngle(RIGHT, pitch + cur.y * 0.22);
    group.quaternion.copy(qPitch).multiply(qYaw);

    renderer.render(scene, camera);
    if (t > net.endTime - 1.6 && !document.documentElement.classList.contains('shown')) document.documentElement.classList.add('shown');
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
