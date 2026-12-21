"""The isometric map of the viewer: a layered, see-through model of the program, drawn as a blueprint.

It is part of the one self-contained page that `viewer.page` writes: plain SVG, a hand-written
isometric projection (orthographic, 30-degree axes), no library. It draws only what the viz file
holds, with a fixed mapping (`docs/ISO-MAP.md`):

- the ground slab is the system; floors above it, top to bottom: promises (the entry points' promise
  features), processes (one prism per entry point), parts (one room per function, grouped into zones
  by crate and module);
- under the slab, the foundation: the library and dependency functions the project calls (machines in
  the basement) and one pillar per function for its proof status;
- shafts are processes (from the prism down to the entry room), pipes are resolved calls between
  parts, ghosts (dashed cubes) are ambiguous calls and opaque steps, floating cubes are parts no
  process reaches; leader notes are the selected part's features;
- inside the selected room, at near zoom, its control skeleton: steps in order, a ring for a loop with
  its circuit and exit, a junction for a branch, an outlet for an end.

Shape is kind, line style is status, position is level and call order, color only separates the four
fact kinds (derived, contract, status, comment) and the selection. The layout is computed from the
file alone, in a fixed order with no randomness: the same file gives the same picture.
"""

STYLE = r"""
:root { --iso-bg:#ffffff; --iso-line:#34506b; --iso-faint:rgba(52,80,107,.22); --iso-face:rgba(52,80,107,.06); --iso-text:#1f2f40;
  --iso-grid:rgba(52,80,107,.10); --iso-sel:#c2410c; --iso-selface:rgba(194,65,12,.16); --k-derived:#34506b; --k-contract:#6b3fa0;
  --k-status:#1f7a4a; --k-comment:#9a5b00; --iso-glow:none; }
:root.dark { --iso-bg:#0a1730; --iso-line:#7fd8ff; --iso-faint:rgba(127,216,255,.25); --iso-face:rgba(127,216,255,.06); --iso-text:#e6f4ff;
  --iso-grid:rgba(127,216,255,.07); --iso-sel:#ffffff; --iso-selface:rgba(160,230,255,.30); --k-derived:#7fd8ff; --k-contract:#c9a6ff;
  --k-status:#7ef0b0; --k-comment:#ffc46b; --iso-glow:url(#glow); }
main.iso { grid-template-columns:minmax(300px, 27%) 1fr minmax(280px, 29%); }
main.iso.nocol { grid-template-columns:minmax(300px, 27%) 1fr 0; }
main.iso.nocol #right { display:none; }
main.two-d #iso { display:none; }
#iso { position:relative; min-height:0; min-width:0; background:var(--iso-bg); border-right:1px solid var(--line); display:flex; flex-direction:column; }
#isobar { display:flex; flex-wrap:wrap; gap:.25rem; align-items:center; padding:.25rem .5rem; font-size:.78rem; border-bottom:1px solid var(--iso-faint); color:var(--iso-text); }
#isobar button, #isobar select { font:inherit; font-size:.76rem; color:var(--iso-text); background:transparent; border:1px solid var(--iso-faint); border-radius:5px; padding:.08rem .45rem; }
#isobar select option { color:#111; }
#isobar .lvl { margin-left:auto; font:11px ui-monospace, Consolas, monospace; letter-spacing:.08em; text-transform:uppercase; opacity:.85; }
#isosvg { flex:1; min-height:0; width:100%; display:block; cursor:grab; touch-action:none; user-select:none; }
#isosvg.dragging { cursor:grabbing; }
#isosvg:focus-visible { outline:3px solid var(--focus); outline-offset:-3px; }
#isosvg text { fill:var(--iso-text); font-family:ui-monospace, Consolas, monospace; }
#isosvg .wire { fill:none; stroke:var(--iso-line); stroke-width:1.1; vector-effect:non-scaling-stroke; stroke-linejoin:round; }
#isosvg .back { fill:none; stroke:var(--iso-faint); stroke-width:.8; vector-effect:non-scaling-stroke; stroke-dasharray:2 3; }
#isosvg .face { fill:var(--iso-face); stroke:none; }
#isosvg .grid { stroke:var(--iso-grid); stroke-width:1; vector-effect:non-scaling-stroke; fill:none; }
#isosvg .plate .face { fill:var(--iso-face); }
#isosvg .plate .wire { stroke:var(--iso-faint); }
#isosvg .zone .wire { stroke:var(--iso-faint); stroke-dasharray:6 4; }
#isosvg .zone.crate .wire { stroke:var(--iso-line); stroke-opacity:.55; stroke-dasharray:none; }
#isosvg .zl, #isosvg .rl { font-size:calc(10px / var(--k)); letter-spacing:.06em; }
#isosvg .zl { text-transform:uppercase; opacity:.75; pointer-events:none; }
#isosvg .rl { text-anchor:middle; pointer-events:none; }
#isosvg .cl { font-size:calc(9.5px / var(--k)); opacity:.9; pointer-events:none; }
#isosvg .lit .wire { stroke-width:1.9; filter:var(--iso-glow); }
#isosvg .lit .face { fill:var(--iso-selface); }
#isosvg .sel .wire, #isosvg .hl .wire { stroke:var(--iso-sel); stroke-width:2.6; filter:var(--iso-glow); }
#isosvg .sel .face, #isosvg .hl .face { fill:var(--iso-selface); }
#isosvg .dim { opacity:.3; }
#isosvg [data-k] { cursor:pointer; }
#isosvg [data-k]:focus { outline:none; }
#isosvg [data-k]:focus .wire { stroke:var(--focus); stroke-width:3; }
#isosvg .st-notrun .wire { stroke-dasharray:1.5 3; }
#isosvg .st-assumed .wire { stroke-dasharray:7 4; }
#isosvg .st-failed .wire { stroke-dasharray:10 3 2 3; }
#isosvg .pillar.st-verdict .face { fill:var(--k-status); fill-opacity:.35; }
#isosvg .pillar.st-verdict .wire { stroke:var(--k-status); }
#isosvg .pillar.st-notrun .face { fill:none; }
#isosvg .pillar .wire { stroke:var(--k-status); }
#isosvg .promise .wire { stroke:var(--k-contract); }
#isosvg .promise .face { fill:var(--k-contract); fill-opacity:.14; }
#isosvg .ghost .wire { stroke-dasharray:3 3; stroke-opacity:.8; }
#isosvg .ghost .face { fill:none; }
#isosvg .pipe { fill:none; stroke:var(--iso-line); stroke-width:1.3; vector-effect:non-scaling-stroke; stroke-opacity:.75; }
#isosvg .libpipe { fill:none; stroke:var(--iso-line); stroke-width:1; vector-effect:non-scaling-stroke; stroke-dasharray:5 3; stroke-opacity:.6; }
#isosvg .shaft { fill:none; stroke:var(--iso-line); stroke-width:1; vector-effect:non-scaling-stroke; stroke-opacity:.45; }
#isosvg .lit.shaft, #isosvg .lit.pipe, #isosvg .lit.libpipe { stroke:var(--iso-sel); stroke-opacity:1; stroke-width:2.4; filter:var(--iso-glow); }
#isosvg .mid { opacity:var(--om); }
#isosvg .near { opacity:var(--on); }
#isosvg .soft { opacity:calc(.32 + .68 * var(--om)); }
#isosvg.lod-far .mid, #isosvg.lod-far .near, #isosvg.lod-mid .near { visibility:hidden; pointer-events:none; }
#isosvg .step .wire { stroke-width:1.2; }
#isosvg .step.end .wire { stroke:var(--end); }
#isosvg .step text { font-size:calc(10px / var(--k)); pointer-events:none; }
#isosvg .belt { fill:none; stroke:var(--iso-line); stroke-opacity:.5; stroke-width:1; vector-effect:non-scaling-stroke; }
#isosvg .circuit { fill:none; stroke:var(--iso-line); stroke-width:1.2; vector-effect:non-scaling-stroke; stroke-dasharray:4 2; }
#isosvg .errx { stroke:var(--err); stroke-width:1.2; vector-effect:non-scaling-stroke; fill:none; }
#isosvg .marker { transition:transform .35s ease; pointer-events:none; }
#isosvg .marker path { fill:var(--iso-sel); stroke:var(--iso-bg); stroke-width:1; filter:var(--iso-glow); }
#isosvg .ov text { font-size:10.5px; }
#isosvg .flabel { font-size:10px; letter-spacing:.12em; font-variant:small-caps; text-transform:uppercase; }
#isosvg .flabel-line { stroke:var(--iso-faint); stroke-width:1; fill:none; }
#isosvg .note rect { fill:var(--iso-bg); fill-opacity:.88; stroke:var(--iso-faint); }
#isosvg .note text { font-size:10.5px; }
#isosvg .note .lead { fill:none; stroke-width:1; stroke-opacity:.8; }
#isosvg .note.k-contract text, #isosvg .note.k-contract .lead { fill:var(--k-contract); stroke:var(--k-contract); }
#isosvg .note.k-status text, #isosvg .note.k-status .lead { fill:var(--k-status); stroke:var(--k-status); }
#isosvg .note.k-comment text, #isosvg .note.k-comment .lead { fill:var(--k-comment); stroke:var(--k-comment); }
#isosvg .note.k-derived .lead { stroke:var(--k-derived); }
#isosvg .note text { stroke:none; }
#isosvg .note.rel rect { stroke:var(--iso-sel); stroke-width:2; }
#isosvg .reticle { fill:none; stroke:var(--iso-sel); stroke-width:1; stroke-opacity:.75; pointer-events:none; }
#isosvg .glyphs rect { fill:var(--iso-bg); fill-opacity:.8; stroke:var(--iso-faint); }
#isosvg .glyphs text { font-size:9.5px; letter-spacing:.1em; }
#isosvg .axis { stroke:var(--iso-line); stroke-width:1; fill:none; }
#legend { position:absolute; right:.6rem; top:2.2rem; max-width:min(560px, 92%); max-height:80%; overflow:auto; background:var(--panel); color:var(--ink);
  border:1px solid var(--line); border-radius:8px; padding:.5rem .8rem; font-size:.8rem; display:none; z-index:6; box-shadow:0 4px 18px rgba(0,0,0,.25); }
#legend.open { display:block; }
#legend td:first-child { white-space:nowrap; }
.sw { display:inline-block; width:2.2em; height:.9em; vertical-align:middle; border:2px solid var(--iso-line); background:var(--iso-bg); }
"""

SCRIPT = r"""
// ===== The isometric map =====
const ISO = { rot: 0, explode: false, only: 'all', k: 1, tx: 0, ty: 0, kFit: 1, L: null, els: {}, list: [], focus: null, W: 800, H: 600, ready: false };
const C30 = Math.cos(Math.PI / 6), S30 = 0.5;
const RW = 56, RH = 22, RG = 24, MPAD = 14, CGAP = 70, PH = 64, SLAB = 8;
const CONTAINERS = new Set(['then', 'else', 'arm', 'block']);
const FLOOR_NAMES = { promises: 'Level 4 · promises', processes: 'Level 3 · processes', parts: 'Level 2 · parts', slab: 'Level 1 · the system', foundation: 'Foundation · library and proof' };
function gap() { const base = ISO.L ? Math.max(120, Math.round((ISO.L.x1 - ISO.L.x0 + ISO.L.y1 - ISO.L.y0) * 0.11)) : 120; return ISO.explode ? Math.round(base * 1.9) : base; }
function floorZ(f) { const G = gap(); return f === 'promises' ? 3 * G : f === 'processes' ? 2 * G : f === 'parts' ? G : 0; }
function statusOf(fn) { const s = (FUNS[fn] || {}).status || 'not-run'; return s === 'verdict' ? 'verdict' : s === 'assumed' ? 'assumed' : (s === 'not-run' || s === 'trial-passed') ? 'notrun' : 'failed'; }
function itemFn() { const m = {}; for (const f of D.signals.functions) m[f.item] = f.id; return m; }
function moduleOf(fn) { const f = FUNS[fn]; if (f.module !== undefined) return f.module || '(crate root)'; return f.at ? D.files[f.at[0]].path : ''; }
function factKind(id) { const f = FACTS[id]; return f ? ({ contract: 'contract', status: 'status', comment: 'comment' }[f.kind] || 'derived') : 'derived'; }

// --- Layout: ground coordinates, from the file alone, in a fixed order ---
function isoLayout() {
  const tree = D.insights.tree, unreached = new Set((tree.unreached || []).filter(f => FUNS[f]));
  const order = [], seen = new Set();
  for (const p of tree.processes) for (const f of p.parts) if (FUNS[f] && !seen.has(f) && !unreached.has(f)) { seen.add(f); order.push(f); }
  for (const f of D.signals.functions) if (!seen.has(f.id) && !unreached.has(f.id)) { seen.add(f.id); order.push(f.id); }
  const crateNames = D.project.crates.slice();
  for (const f of order) if (!crateNames.includes(FUNS[f].crate)) crateNames.push(FUNS[f].crate);
  const crates = [];
  for (const name of crateNames) {
    const fns = order.filter(f => FUNS[f].crate === name); if (!fns.length) continue;
    const mods = [], byMod = {};
    for (const f of fns) { const m = moduleOf(f); if (!byMod[m]) { byMod[m] = { name: m, rooms: [] }; mods.push(byMod[m]); } byMod[m].rooms.push(f); }
    for (const m of mods) { const n = m.rooms.length; m.cols = Math.ceil(Math.sqrt(n)); m.rows = Math.ceil(n / m.cols);
      m.w = m.cols * RW + (m.cols - 1) * RG + 2 * MPAD; m.d = m.rows * RW + (m.rows - 1) * RG + 2 * MPAD + 12; }
    const area = mods.reduce((a, m) => a + m.w * m.d, 0);
    const target = Math.max(Math.max(...mods.map(m => m.w)), Math.sqrt(area) * 1.25);
    let x = 0, y = 0, rowH = 0, w = 0;
    for (const m of mods) { if (x > 0 && x + m.w > target) { x = 0; y += rowH + RG; rowH = 0; } m.x = x; m.y = y; x += m.w + RG; rowH = Math.max(rowH, m.d); w = Math.max(w, x - RG); }
    crates.push({ name, mods, w: w + 32, d: y + rowH + 32 + 14 });
  }
  const rooms = {}; let cx = 0, depth = 0;
  for (const c of crates) {
    c.x = cx; c.y = 0;
    for (const m of c.mods) {
      m.x += c.x + 16; m.y += c.y + 16 + 14;
      m.rooms.forEach((f, i) => { const col = i % m.cols, row = Math.floor(i / m.cols);
        rooms[f] = { x: m.x + MPAD + col * (RW + RG), y: m.y + 12 + MPAD + row * (RW + RG) }; });
    }
    cx += c.w + CGAP; depth = Math.max(depth, c.d);
  }
  const x0 = -36, y0 = -36, x1 = Math.max(cx - CGAP, 120) + 36, y1 = depth + 36;
  const cubes = {};
  [...unreached].forEach((f, i) => { cubes[f] = { x: x1 + 40 + (i % 3) * 44, y: y0 + 20 + Math.floor(i / 3) * 44, dz: (i % 2) * 18 }; });
  // What the project stands on: library and dependency functions, once each, in order of first call.
  const machines = [], byName = {}, libpipes = [], seenPipe = new Set();
  for (const p of tree.processes) for (const leaf of p.leaves || []) {
    if (!byName[leaf.name]) { byName[leaf.name] = { name: leaf.name, origin: leaf.origin, from: leaf.from, process: p.id }; machines.push(byName[leaf.name]); }
    const key = leaf.from + '>' + leaf.name; if (!seenPipe.has(key) && (rooms[leaf.from] || cubes[leaf.from])) { seenPipe.add(key); libpipes.push({ from: leaf.from, name: leaf.name, key }); }
  }
  const perRow = Math.max(1, Math.floor((x1 - x0 - 40) / 46));
  machines.forEach((m, i) => { m.x = x0 + 30 + (i % perRow) * 46; m.y = y1 - 30 - Math.floor(i / perRow) * 46; });
  const pipes = [], seenEdge = new Set();
  for (const p of tree.processes) for (const e of p.edges || []) {
    const key = e.from + '>' + e.to; if (seenEdge.has(key) || !(rooms[e.from] || cubes[e.from]) || !(rooms[e.to] || cubes[e.to])) continue;
    seenEdge.add(key); pipes.push({ from: e.from, to: e.to, fact: e.fact, key });
  }
  const promises = [];
  for (const p of tree.processes) {
    const list = D.insights.features.filter(t => t.part === p.entry && t.group === 'promises');
    list.forEach((t, i) => promises.push({ id: t.id, part: p.entry, i }));
  }
  const ghosts = [], perFn = {}, map = itemFn();
  for (const g of D.insights.findings || []) {
    if (g.kind !== 'ambiguous' && g.kind !== 'opaque') continue;
    const f = FACTS[(g.ids || [])[0]]; if (!f) continue;
    const fn = f.subject && map[f.subject] ? map[f.subject] : (f.steps && f.steps.length ? f.steps[0].split(':')[0] : null);
    if (!fn || !(rooms[fn] || cubes[fn])) continue;
    const i = perFn[fn] = (perFn[fn] || 0) + 1;
    ghosts.push({ fact: f.id, fn, i: i - 1, kind: g.kind });
  }
  return { crates, rooms, cubes, machines, libpipes, pipes, promises, ghosts, x0, y0, x1, y1, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, order, unreached: [...unreached] };
}

// --- Projection: true isometric, rotation in quarter turns about the floor's center ---
function rot(x, y) { const L = ISO.L; let a = x - L.cx, b = y - L.cy; for (let i = 0; i < ISO.rot; i++) { const t = a; a = -b; b = t; } return [a, b]; }
function P(x, y, z) { const [a, b] = rot(x, y); return [(a - b) * C30, (a + b) * S30 - z]; }
function depthOf(x, y) { const [a, b] = rot(x, y); return a + b; }
function pts(list) { return list.map(p => p[0].toFixed(2) + ',' + p[1].toFixed(2)).join(' '); }
function pathOf(list, close) { return 'M' + list.map(p => p[0].toFixed(2) + ',' + p[1].toFixed(2)).join('L') + (close ? 'Z' : ''); }
// A box: translucent faces toward the viewer, and its 12 edges (the hidden ones faint).
function boxShape(g, x, y, z, w, d, h) {
  const foot = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]];
  const bot = foot.map(p => P(p[0], p[1], z)), top = foot.map(p => P(p[0], p[1], z + h));
  const dep = foot.map(p => depthOf(p[0], p[1]));
  const far = dep.indexOf(Math.min(...dep));
  const faces = [];
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; if (i !== far && j !== far) faces.push([bot[i], bot[j], top[j], top[i]]); }
  if (h > 0) g.append(sv('path', { class: 'face', d: faces.map(f => pathOf(f, true)).join('') + pathOf(top, true) }));
  else g.append(sv('path', { class: 'face', d: pathOf(top, true) }));
  let back = '', front = pathOf(top, true);
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4; const seg = pathOf([bot[i], bot[j]]);
    if (i === far || j === far) back += seg; else front += seg;
    if (h > 0) { if (i === far) back += pathOf([bot[i], top[i]]); else front += pathOf([bot[i], top[i]]); }
  }
  if (back && h > 0) g.append(sv('path', { class: 'back', d: back }));
  g.append(sv('path', { class: 'wire', d: front }));
  return { top, bot };
}
function prismShape(g, cx, cy, z, r, h) {
  const ring = []; for (let i = 0; i < 6; i++) { const t = Math.PI / 6 + i * Math.PI / 3; ring.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]); }
  const bot = ring.map(p => P(p[0], p[1], z)), top = ring.map(p => P(p[0], p[1], z + h));
  let side = '', wire = pathOf(top, true);
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; const mx = (ring[i][0] + ring[j][0]) / 2, my = (ring[i][1] + ring[j][1]) / 2;
    const n = depthOf(mx, my) - depthOf(cx, cy);
    if (n > 0) { side += pathOf([bot[i], bot[j], top[j], top[i]], true); wire += pathOf([bot[i], bot[j]]) + pathOf([bot[i], top[i]]) + pathOf([bot[j], top[j]]); } }
  g.append(sv('path', { class: 'face', d: side + pathOf(top, true) }));
  g.append(sv('path', { class: 'wire', d: wire }));
}
function drumShape(g, cx, cy, z, r, h) {
  const [bx, by] = P(cx, cy, z), [tx, ty] = P(cx, cy, z + h); const rx = r * Math.SQRT2 * C30, ry = r * Math.SQRT2 * S30;
  g.append(sv('path', { class: 'face', d: `M${bx - rx},${by} L${tx - rx},${ty} A${rx},${ry} 0 0 1 ${tx + rx},${ty} L${bx + rx},${by} A${rx},${ry} 0 0 1 ${bx - rx},${by} Z` }));
  g.append(sv('path', { class: 'back', d: `M${bx - rx},${by} A${rx},${ry} 0 0 1 ${bx + rx},${by}` }));
  g.append(sv('path', { class: 'wire', d: `M${bx - rx},${by} A${rx},${ry} 0 0 0 ${bx + rx},${by} M${bx - rx},${by} L${tx - rx},${ty} M${bx + rx},${by} L${tx + rx},${ty}` }));
  g.append(sv('ellipse', { class: 'wire', cx: tx, cy: ty, rx, ry }));
}
function ringShape(g, cx, cy, z, r) { const [x, y] = P(cx, cy, z); g.append(sv('ellipse', { class: 'face', cx: x, cy: y, rx: r * Math.SQRT2 * C30, ry: r * Math.SQRT2 * S30 }));
  g.append(sv('ellipse', { class: 'wire', cx: x, cy: y, rx: r * Math.SQRT2 * C30, ry: r * Math.SQRT2 * S30 })); }
function diamondShape(g, cx, cy, z, s, h) {
  const foot = [[cx, cy - s], [cx + s, cy], [cx, cy + s], [cx - s, cy]];
  const top = foot.map(p => P(p[0], p[1], z + h));
  const [px, py] = P(cx, cy, z);
  g.append(sv('path', { class: 'face', d: pathOf(top, true) }));
  g.append(sv('path', { class: 'wire', d: pathOf(top, true) + `M${px},${py}L${P(cx, cy, z + h).join(',')}` }));
}
function outletShape(g, cx, cy, z, s) {
  const [x, y] = P(cx, cy, z + s);
  g.append(sv('path', { class: 'face', d: `M${x - s},${y - s * 0.6} L${x + s},${y - s * 0.6} L${x},${y + s * 0.8} Z` }));
  g.append(sv('path', { class: 'wire', d: `M${x - s},${y - s * 0.6} L${x + s},${y - s * 0.6} L${x},${y + s * 0.8} Z M${x},${y + s * 0.8} L${P(cx, cy, z).join(',')}` }));
}

function isoEl(layer, key, kind, attrs) {
  const g = sv('g', Object.assign({ 'data-k': key, 'data-iso-kind': kind, tabindex: '-1', role: 'button' }, attrs || {}));
  layer.append(g); ISO.els[key] = g; return g;
}
function label(g, x, y, z, text, cls) { const [px, py] = P(x, y, z); (ISO.labels || g).append(sv('text', { x: px, y: py, class: cls || 'rl', 'data-for': g.getAttribute('data-k') || '' }, text)); }

// --- Build: the static picture for the current file, rotation and spread ---
function isoBuild() {
  const svg = $('isosvg'); if (!svg || !D) return;
  ISO.L = isoLayout(); const L = ISO.L, G = gap();
  ISO.els = {};
  const world = $('isoworld'); world.replaceChildren();
  ISO.labels = sv('g', { class: 'mid', 'data-layer': 'labels' });
  const layer = (name, lod) => { const g = sv('g', { class: 'layer ' + (lod || ''), 'data-layer': name }); world.append(g); return g; };
  const floorEls = {};
  const fl = (name) => { const g = sv('g', { 'data-floor': name }); world.append(g); floorEls[name] = g; return g; };
  // Foundation: pillars (proof status) and the basement machines (what the project stands on).
  const fnd = fl('foundation');
  const basementZ = -0.5 * G;
  const plateF = isoEl(fnd, 'floor:foundation', 'floor', { class: 'plate zone', 'aria-label': FLOOR_NAMES.foundation });
  boxShape(plateF, L.x0, L.y0, basementZ - 20, L.x1 - L.x0, L.y1 - L.y0, 0);
  const pillarLayer = sv('g'); fnd.append(pillarLayer);
  const statusFact = {}; for (const f of D.signals.facts) if (f.kind === 'status' && f.subject) statusFact[f.subject] = f.id;
  const allFns = [...L.order, ...L.unreached];
  const pillarAt = (fn, i) => L.rooms[fn] ? [L.rooms[fn].x + RW / 2 - 5, L.rooms[fn].y + RW / 2 - 5] : [L.x1 - 26, L.y0 + 14 + i * 22];
  const pil = allFns.map((fn, i) => ({ fn, at: pillarAt(fn, L.unreached.indexOf(fn)) }));
  pil.sort((a, b) => depthOf(a.at[0], a.at[1]) - depthOf(b.at[0], b.at[1]));
  for (const p of pil) {
    const st = statusOf(p.fn);
    const g = isoEl(pillarLayer, 'pillar:' + p.fn, 'pillar', { class: 'pillar st-' + st, 'aria-label': 'proof of ' + FUNS[p.fn].name + ': ' + (FUNS[p.fn].status || 'not-run'), 'data-fact': statusFact[FUNS[p.fn].item] || '' });
    if (st === 'failed') { boxShape(g, p.at[0], p.at[1], -SLAB - PH * 0.45, 10, 10, PH * 0.45); boxShape(g, p.at[0] + 2, p.at[1] + 2, -SLAB - PH, 10, 10, PH * 0.42); }
    else boxShape(g, p.at[0], p.at[1], -SLAB - PH, 10, 10, PH);
    g.append(sv('title', {}, FUNS[p.fn].name + ' · ' + (FUNS[p.fn].status || 'not-run')));
  }
  const mach = sv('g', { class: 'soft' }); fnd.append(mach);
  const lp = sv('g', { class: 'mid' }); fnd.append(lp);
  for (const m of L.machines.slice().sort((a, b) => depthOf(a.x, a.y) - depthOf(b.x, b.y))) {
    const g = isoEl(mach, 'machine:' + m.name, 'machine', { class: 'machine ' + m.origin, 'aria-label': m.origin + ' function ' + m.name });
    if (m.origin === 'library') drumShape(g, m.x, m.y, basementZ - 20, 13, 20); else boxShape(g, m.x - 12, m.y - 12, basementZ - 20, 24, 24, 20);
    label(g, m.x, m.y, basementZ - 34, m.name, 'cl');
    g.append(sv('title', {}, m.origin + ' · ' + m.name));
  }
  for (const p of L.libpipes) {
    const r = L.rooms[p.from] || L.cubes[p.from]; const m = L.machines.find(x => x.name === p.name);
    const sx = r.x + RW / 2 + 8, sy = r.y + RW / 2 + 8, sz = L.rooms[p.from] ? G : G + 40;
    const line = [P(sx, sy, sz), P(sx, sy, basementZ + 10), P(m.x, sy, basementZ + 10), P(m.x, m.y, basementZ + 10), P(m.x, m.y, basementZ)];
    const e = sv('path', { class: 'libpipe', d: pathOf(line), 'data-iso-kind': 'libpipe', 'data-pipe': p.key }); lp.append(e); ISO.els['libpipe:' + p.key] = e;
  }
  // The slab: the system.
  const slab = fl('slab');
  const sg = isoEl(slab, 'SYS', 'slab', { class: 'plate', 'aria-label': 'the system ' + D.project.title });
  boxShape(sg, L.x0, L.y0, -SLAB, L.x1 - L.x0, L.y1 - L.y0, SLAB);
  const grid = sv('g'); slab.append(grid);
  let gd = '';
  for (let x = Math.ceil(L.x0 / 40) * 40; x <= L.x1; x += 40) gd += pathOf([P(x, L.y0, 0), P(x, L.y1, 0)]);
  for (let y = Math.ceil(L.y0 / 40) * 40; y <= L.y1; y += 40) gd += pathOf([P(L.x0, y, 0), P(L.x1, y, 0)]);
  grid.append(sv('path', { class: 'grid', d: gd }));
  // Parts: the floor plate, crate and module zones, rooms.
  const parts = fl('parts');
  const pp = isoEl(parts, 'floor:parts', 'floor', { class: 'plate', 'aria-label': FLOOR_NAMES.parts });
  boxShape(pp, L.x0, L.y0, G, L.x1 - L.x0, L.y1 - L.y0, 0);
  const zones = sv('g'); parts.append(zones);
  const mods = sv('g', { class: 'mid' }); parts.append(mods);
  for (const c of L.crates) {
    const g = isoEl(zones, 'crate:' + c.name, 'crate', { class: 'zone crate', 'aria-label': 'crate ' + c.name });
    boxShape(g, c.x, c.y, G, c.w, c.d, 0); { const [px, py] = P(c.x + 8, c.y + 10, G); g.append(sv('text', { x: px, y: py, class: 'zl' }, 'crate ' + c.name)); }
    for (const m of c.mods) {
      const mg = isoEl(mods, 'module:' + c.name + ':' + m.name, 'module', { class: 'zone', 'aria-label': 'module ' + m.name });
      boxShape(mg, m.x, m.y, G, m.w, m.d, 0); label(mg, m.x + 6, m.y + 8, G, m.name, 'zl');
    }
  }
  const roomLayer = sv('g', { class: 'soft' }); parts.append(roomLayer);
  const roomKeys = Object.keys(L.rooms).sort((a, b) => depthOf(L.rooms[a].x + RW / 2, L.rooms[a].y + RW / 2) - depthOf(L.rooms[b].x + RW / 2, L.rooms[b].y + RW / 2));
  for (const fn of roomKeys) {
    const r = L.rooms[fn];
    const g = isoEl(roomLayer, fn, 'room', { class: 'room st-' + statusOf(fn), 'aria-label': 'function ' + FUNS[fn].name + ', status ' + (FUNS[fn].status || 'not-run') });
    boxShape(g, r.x, r.y, G, RW, RW, RH);
    label(g, r.x + RW / 2, r.y + RW / 2, G + RH + 6, short(FUNS[fn].name, 26));
    g.append(sv('title', {}, FUNS[fn].name + ' · ' + (FUNS[fn].status || 'not-run') + ' · ' + FUNS[fn].behavior));
  }
  const cubeLayer = sv('g', { class: 'soft' }); parts.append(cubeLayer);
  for (const fn of L.unreached) {
    const c = L.cubes[fn];
    const g = isoEl(cubeLayer, fn, 'cube', { class: 'cube st-' + statusOf(fn), 'aria-label': 'function ' + FUNS[fn].name + ', reached by no process' });
    boxShape(g, c.x, c.y, G + 40 + c.dz, 24, 24, 24);
    label(g, c.x + 12, c.y + 12, G + 72 + c.dz, short(FUNS[fn].name, 22));
    g.append(sv('title', {}, FUNS[fn].name + ' · reached by no process'));
  }
  const ghostLayer = sv('g', { class: 'mid' }); parts.append(ghostLayer);
  for (const gh of L.ghosts) {
    const base = L.rooms[gh.fn] ? { x: L.rooms[gh.fn].x, y: L.rooms[gh.fn].y, z: G + RH + 6 } : { x: L.cubes[gh.fn].x, y: L.cubes[gh.fn].y, z: G + 70 + L.cubes[gh.fn].dz };
    const layerN = Math.floor(gh.i / 16), slot = gh.i % 16;
    const g = isoEl(ghostLayer, 'ghost:' + gh.fact, 'ghost', { class: 'ghost', 'aria-label': (gh.kind === 'ambiguous' ? 'ambiguous call in ' : 'opaque step in ') + FUNS[gh.fn].name, 'data-fact': gh.fact });
    boxShape(g, base.x + 4 + (slot % 4) * 13, base.y + 4 + Math.floor(slot / 4) * 13, base.z + layerN * 14, 9, 9, 9);
    g.append(sv('title', {}, FACTS[gh.fact].text.slice(0, 220)));
  }
  const pipeLayer = sv('g', { class: 'mid' }); parts.append(pipeLayer);
  const at = (fn) => L.rooms[fn] ? [L.rooms[fn].x + RW / 2, L.rooms[fn].y + RW / 2, G + RH * 0.5] : [L.cubes[fn].x + 12, L.cubes[fn].y + 12, G + 52 + L.cubes[fn].dz];
  for (const p of L.pipes) {
    const a = at(p.from), b = at(p.to);
    let d;
    if (p.from === p.to) { const [x, y] = P(a[0], a[1], a[2] + RH * 0.5 + 2); d = `M${x - 10},${y} a10,6 0 1 0 20,0 a10,6 0 1 0 -20,0`; }
    else d = pathOf([P(a[0], a[1], a[2]), P(b[0], a[1], a[2]), P(b[0], b[1], b[2])]);
    const e = sv('path', { class: 'pipe', d, 'data-iso-kind': 'pipe', 'data-pipe': p.key, 'marker-end': 'url(#isoarr)' });
    e.append(sv('title', {}, FUNS[p.from].name + ' calls ' + FUNS[p.to].name));
    pipeLayer.append(e); ISO.els['pipe:' + p.key] = e;
  }
  // Processes: a prism above each entry room, and the shaft down to it.
  const procs = fl('processes');
  const pr = isoEl(procs, 'floor:processes', 'floor', { class: 'plate', 'aria-label': FLOOR_NAMES.processes });
  boxShape(pr, L.x0, L.y0, 2 * G, L.x1 - L.x0, L.y1 - L.y0, 0);
  const shaftLayer = sv('g', { 'data-floor': 'shaft' }); world.append(shaftLayer); floorEls.shaft = shaftLayer;
  const prismLayer = sv('g', { class: 'soft' }); procs.append(prismLayer);
  for (const p of D.insights.tree.processes) {
    const r = L.rooms[p.entry]; if (!r) continue;
    const cx = r.x + RW / 2, cy = r.y + RW / 2;
    const e = sv('path', { class: 'shaft', d: pathOf([P(cx, cy, 3 * G), P(cx, cy, G + RH)]), 'data-iso-kind': 'shaft', 'data-proc': p.id });
    shaftLayer.append(e); ISO.els['shaft:' + p.id] = e;
    const g = isoEl(prismLayer, 'process:' + p.id, 'process', { class: 'process st-' + statusOf(p.entry), 'aria-label': 'process ' + FUNS[p.entry].name });
    prismShape(g, cx, cy, 2 * G, 17, 12);
    label(g, cx, cy, 2 * G + 22, 'process ' + short(FUNS[p.entry].name, 22));
    g.append(sv('title', {}, 'process ' + FUNS[p.entry].name + ' (' + p.kind + ')'));
  }
  // Promises: what the entry points guarantee, as tiles above them.
  const prom = fl('promises');
  const pm = isoEl(prom, 'floor:promises', 'floor', { class: 'plate', 'aria-label': FLOOR_NAMES.promises });
  boxShape(pm, L.x0, L.y0, 3 * G, L.x1 - L.x0, L.y1 - L.y0, 0);
  const tileLayer = sv('g', { class: 'soft' }); prom.append(tileLayer);
  for (const t of L.promises) {
    const r = L.rooms[t.part]; if (!r) continue;
    const g = isoEl(tileLayer, 'promise:' + t.id, 'promise', { class: 'promise', 'aria-label': 'promise of ' + FUNS[t.part].name + ': ' + FEATURES[t.id].text });
    boxShape(g, r.x + 6, r.y + 4 + (t.i % 5) * 10, 3 * G + Math.floor(t.i / 5) * 6, RW - 12, 7, 3);
    g.append(sv('title', {}, FEATURES[t.id].text));
  }
  ISO.floorEls = floorEls;
  // The selected room's contents (near) and the marker go on top.
  world.append(ISO.labels);
  const inside = sv('g', { class: 'near', id: 'isoinside' }); world.append(inside);
  const marker = sv('g', { class: 'marker', id: 'isomarker' }); marker.append(sv('path', { d: 'M0,-9 L6,0 L0,9 L-6,0 Z' })); world.append(marker);
  isoStoryOrder();
  ISO.ready = true;
  applyFloors();
}

// Keyboard order follows the story: the system, its promises, then each process and its parts in call order.
function isoStoryOrder() {
  const L = ISO.L, list = ['SYS'], add = (k) => { if (ISO.els[k] && !list.includes(k)) list.push(k); };
  for (const t of L.promises) add('promise:' + t.id);
  const partStuff = (fn) => { add(fn); for (const gh of L.ghosts) if (gh.fn === fn) add('ghost:' + gh.fact); add('pillar:' + fn);
    for (const m of L.machines) if (m.from === fn) add('machine:' + m.name); };
  for (const p of D.insights.tree.processes) { add('process:' + p.id); for (const fn of p.parts) partStuff(fn); }
  for (const fn of [...L.order, ...L.unreached]) partStuff(fn);
  for (const k of Object.keys(ISO.els)) if (ISO.els[k].getAttribute('tabindex') !== null) add(k);
  ISO.list = list;
}

function applyFloors() {
  for (const [name, g] of Object.entries(ISO.floorEls || {})) g.style.display = (ISO.only === 'all' || ISO.only === name) ? '' : 'none';
}

// --- Camera: pan and zoom by one transform; levels of detail by CSS variables ---
function isoBounds() {
  const L = ISO.L, G = gap(); const ps = [];
  for (const x of [L.x0, L.x1]) for (const y of [L.y0, L.y1]) for (const z of [-SLAB - PH, 3 * G + 20]) ps.push(P(x, y, z));
  for (const f of L.unreached) { const c = L.cubes[f]; ps.push(P(c.x + 24, c.y, G + 70)); ps.push(P(c.x, c.y + 24, G + 40)); }
  const xs = ps.map(p => p[0]), ys = ps.map(p => p[1]);
  return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
}
function isoSize() { const svg = $('isosvg'); const r = svg.getBoundingClientRect(); ISO.W = Math.max(50, r.width); ISO.H = Math.max(50, r.height); svg.setAttribute('viewBox', `0 0 ${ISO.W} ${ISO.H}`); }
function isoFit() {
  if (!ISO.ready) return; isoSize();
  const b = isoBounds(), left = 150, right = 30;
  const k = Math.min((ISO.W - left - right) / b.w, (ISO.H - 50) / b.h);
  ISO.kFit = k; ISO.k = k; ISO.tx = left + (ISO.W - left - right - b.w * k) / 2 - b.x * k; ISO.ty = 25 + (ISO.H - 50 - b.h * k) / 2 - b.y * k;
  isoCamera();
}
function clamp01(v) { return Math.max(0, Math.min(1, v)); }
function isoLevel() { const rel = ISO.k / ISO.kFit, room = RW * ISO.k;
  const on = clamp01((room - 190) / 70), om = Math.max(on, clamp01((rel - 1.15) / 0.45));
  return { om, on, name: on >= 0.5 ? 'near' : om >= 0.5 ? 'middle' : 'far' }; }
function isoCamera() {
  const world = $('isoworld'); if (!world) return;
  world.setAttribute('transform', `matrix(${ISO.k},0,0,${ISO.k},${ISO.tx},${ISO.ty})`);
  const lv = isoLevel(), svg = $('isosvg');
  svg.style.setProperty('--om', lv.om.toFixed(3)); svg.style.setProperty('--on', lv.on.toFixed(3)); svg.style.setProperty('--k', ISO.k.toFixed(4));
  svg.classList.toggle('lod-far', lv.om < 0.02); svg.classList.toggle('lod-mid', lv.om >= 0.02 && lv.on < 0.02);
  placeMarker();
  $('isolvl').textContent = lv.name + ' · ×' + (ISO.k / ISO.kFit).toFixed(1);
  isoOverlay();
}
function zoomAt(f, sx, sy) {
  const k = Math.max(ISO.kFit * 0.4, Math.min(Math.max(ISO.kFit * 40, 14), ISO.k * f));
  ISO.tx = sx - (sx - ISO.tx) * (k / ISO.k); ISO.ty = sy - (sy - ISO.ty) * (k / ISO.k); ISO.k = k; isoCamera();
}
function placeMarker() { const t = ISO.markerAt, m = $('isomarker'); if (!t || !m) return;
  m.setAttribute('transform', `translate(${t[0].toFixed(2)},${t[1].toFixed(2)}) scale(${(1 / ISO.k).toFixed(4)}) translate(0,-12)`); }
function toScreen(p) { return [p[0] * ISO.k + ISO.tx, p[1] * ISO.k + ISO.ty]; }

// Where an element is, in world coordinates of the picture (its anchor point).
function anchorOf(key) {
  const L = ISO.L, G = gap(); if (!L) return null;
  if (key === 'SYS') return P(L.cx, L.cy, 0);
  if (key.startsWith('process:')) { const p = D.insights.tree.processes.find(x => 'process:' + x.id === key); const r = p && L.rooms[p.entry]; return r ? P(r.x + RW / 2, r.y + RW / 2, 2 * G + 12) : null; }
  if (key.startsWith('crate:')) { const c = L.crates.find(x => 'crate:' + x.name === key); return c ? P(c.x + c.w / 2, c.y + c.d / 2, G) : null; }
  if (L.rooms[key]) return P(L.rooms[key].x + RW / 2, L.rooms[key].y + RW / 2, G + RH);
  if (L.cubes[key]) return P(L.cubes[key].x + 12, L.cubes[key].y + 12, G + 64 + L.cubes[key].dz);
  if (key.startsWith('pillar:')) { const fn = key.slice(7); const r = L.rooms[fn]; return r ? P(r.x + RW / 2, r.y + RW / 2, -SLAB - PH / 2) : P(L.x1 - 20, L.y0 + 20, -SLAB - PH / 2); }
  if (key.startsWith('machine:')) { const m = L.machines.find(x => 'machine:' + x.name === key); return m ? P(m.x, m.y, -0.5 * G) : null; }
  if (key.startsWith('promise:')) { const t = L.promises.find(x => 'promise:' + x.id === key); const r = t && L.rooms[t.part]; return r ? P(r.x + RW / 2, r.y + 8 + (t.i % 5) * 10, 3 * G + 3) : null; }
  if (key.startsWith('ghost:')) { const gh = L.ghosts.find(x => 'ghost:' + x.fact === key); return gh ? anchorOf(gh.fn) : null; }
  if (ISO.steps && ISO.steps[key]) return ISO.steps[key].p;
  return null;
}
function ensureVisible(key) {
  const a = anchorOf(key); if (!a) return;
  const [x, y] = toScreen(a), m = 50;
  if (x < m + 120 || x > ISO.W - m || y < m || y > ISO.H - m) { ISO.tx += ISO.W / 2 + 60 - x; ISO.ty += ISO.H / 2 - y; isoCamera(); }
}

// --- Selection: what is lit, what is dim, the selected room's insides, the marker ---
function isoSelect() {
  if (!ISO.ready || !D) return;
  const L = ISO.L, G = gap(), hl = highlighted();
  const proc = D.insights.tree.processes.find(p => p.id === state.process);
  const onPath = new Set();
  if (proc) {
    onPath.add('process:' + proc.id); onPath.add('shaft:' + proc.id);
    for (const f of proc.parts) { onPath.add(f); onPath.add('pillar:' + f); }
    for (const e of proc.edges || []) onPath.add('pipe:' + e.from + '>' + e.to);
    for (const l of proc.leaves || []) { onPath.add('machine:' + l.name); onPath.add('libpipe:' + l.from + '>' + l.name); }
    for (const t of L.promises) if (t.part === proc.entry) onPath.add('promise:' + t.id);
    for (const gh of L.ghosts) if (proc.parts.includes(gh.fn)) onPath.add('ghost:' + gh.fact);
  }
  const sel = isoKeyOf(state.nodeSel) || state.part;
  const hot = new Set([...hl.nodes].filter(n => ISO.els[n]));
  if (state.unit) { const u = UNITS[state.unit]; if (u.label && ISO.els['promise:' + u.label]) hot.add('promise:' + u.label); }
  for (const [key, e] of Object.entries(ISO.els)) {
    if (key.startsWith('floor:') || key === 'SYS' || key.startsWith('crate:') || key.startsWith('module:')) { e.classList.toggle('sel', key === sel); continue; }
    e.classList.toggle('lit', onPath.has(key));
    e.classList.toggle('dim', !!proc && !onPath.has(key) && key !== sel && !hot.has(key));
    e.classList.toggle('sel', key === sel);
    e.classList.toggle('hl', hot.has(key) && key !== sel);
  }
  isoInside(hl);
  // The marker: the step or element the story is at.
  let target = null;
  for (const s of hl.steps) if (ISO.steps && ISO.steps[s]) { target = ISO.steps[s].p; break; }
  if (!target) { const key = state.unit ? ((UNITS[state.unit].nodes || []).filter(n => anchorOf(n)).slice(-1)[0] || sel) : sel; target = anchorOf(key || 'SYS'); }
  ISO.markerAt = target; placeMarker();
  isoOverlay();
}
// A diagram leaf (a library call, an ambiguous call) is a machine or a ghost in the map.
function isoKeyOf(node) {
  if (!node || !node.startsWith('leaf:')) return node;
  const name = node.slice(5);
  if (ISO.els['machine:' + name]) return 'machine:' + name;
  const ctl = CTL[state.part];
  if (ctl) for (const c of ctl.calls) { const fid = c.callee === name && ctl.facts[c.id]; if (fid && ISO.els['ghost:' + fid]) return 'ghost:' + fid; }
  return null;
}
// The selected function's control skeleton, laid in order on its room's floor.
function isoInside(hl) {
  const box = $('isoinside'); box.replaceChildren(); ISO.steps = {};
  const fn = state.fn, L = ISO.L, G = gap();
  if (!fn || !CTL[fn] || !L.rooms[fn]) return;
  const r = L.rooms[fn], steps = CTL[fn].steps.filter(s => !CONTAINERS.has(s.kind));
  if (!steps.length) return;
  const cols = Math.ceil(Math.sqrt(steps.length)), cell = (RW - 8) / cols, z = G + 1;
  const pos = {};
  steps.forEach((s, i) => { const row = Math.floor(i / cols), c0 = i % cols, col = row % 2 ? cols - 1 - c0 : c0;
    pos[s.id] = [r.x + 4 + (col + 0.5) * cell, r.y + 4 + (row + 0.5) * cell]; });
  box.append(sv('path', { class: 'belt', d: pathOf(steps.map(s => P(pos[s.id][0], pos[s.id][1], z))) }));
  const size = Math.min(cell * 0.32, 7);
  const under = (s) => { const out = []; const walk = (id) => { const st = CTL[fn].steps.find(x => x.id === id); if (!st) return; if (pos[st.id] && st.id !== s.id) out.push(pos[st.id]); for (const c of st.children || []) walk(c); }; walk(s.id); return out; };
  for (const s of steps) {
    const key = fn + ':' + s.id, [x, y] = pos[s.id];
    const isEnd = s.kind === 'return' || s.kind === 'end';
    const g = sv('g', { class: 'step' + (isEnd ? ' end' : '') + (s.kind === 'opaque' ? ' st-assumed' : '') + (hl.steps.has(key) ? ' hl' : ''), 'data-k': key, 'data-iso-kind': 'step', tabindex: '-1', role: 'button', 'aria-label': 'step, line ' + s.line + ': ' + s.text });
    if (s.kind === 'loop') {
      const inner = under(s);
      if (inner.length) { const xs = inner.map(p => p[0]), ys = inner.map(p => p[1]); const pad = cell * 0.42;
        const c = [[Math.min(...xs) - pad, Math.min(...ys) - pad], [Math.max(...xs) + pad, Math.min(...ys) - pad], [Math.max(...xs) + pad, Math.max(...ys) + pad], [Math.min(...xs) - pad, Math.max(...ys) + pad]];
        g.append(sv('path', { class: 'circuit', d: pathOf(c.map(p => P(p[0], p[1], z)), true) })); }
      ringShape(g, x, y, z + 2, size * 1.2);
      const loop = (CTL[fn].loops || []).find(l => l.step === s.id);
      const [px, py] = P(x, y, z + 2); g.append(sv('path', { class: 'circuit', d: `M${px + size * 1.4},${py} l${size * 1.6},${size * 0.9}` }));
      g.append(sv('text', { x: px, y: py - size * 1.3, 'text-anchor': 'middle' }, short((s.head || 'loop') + (loop ? ' · exits ' + loop.exits.length : ''), 34)));
    } else if (s.kind === 'if' || s.kind === 'match' || (s.kind === 'let' && (s.children || []).length)) {
      diamondShape(g, x, y, z, size, size * 0.9);
      const [px, py] = P(x, y, z + size * 1.3);
      g.append(sv('text', { x: px, y: py - 2, 'text-anchor': 'middle' }, short(s.kind === 'if' ? 'if ' + s.cond : s.kind === 'match' ? 'match ' + s.scrutinee : 'let ' + (s.pattern || '') + ' else', 34)));
    } else if (isEnd) {
      outletShape(g, x, y, z, size);
    } else {
      boxShape(g, x - size, y - size, z, size * 2, size * 2, size * 0.9);
    }
    for (const e of (CTL[fn].ends || []).filter(e => e.step === s.id && (e.kind === 'try' || e.kind === 'panic'))) {
      const [px, py] = P(x + size, y, z + size * 0.5); g.append(sv('path', { class: 'errx', d: `M${px},${py} l${size * 1.3},${-size * 0.6}` }));
    }
    if ((s.calls || []).length) { const [px, py] = P(x - size, y - size, z + size); g.append(sv('circle', { cx: px, cy: py, r: Math.max(1, size * 0.25), class: 'wire' })); }
    g.append(sv('title', {}, hoverText(fn, s)));
    box.append(g); ISO.els[key] = g; ISO.steps[key] = { p: P(x, y, z + size), step: s };
  }
  isoStoryOrder();
  // Steps come right after their room in the keyboard order.
  const at = ISO.list.indexOf(fn); const keys = steps.map(s => fn + ':' + s.id).filter(k => ISO.els[k]);
  ISO.list = ISO.list.filter(k => !keys.includes(k)); ISO.list.splice(at + 1, 0, ...keys);
}

// --- Overlay in screen space: floor labels at the margin, leader notes, the reticle, axis marks ---
function isoOverlay() {
  const ov = $('isoov'); if (!ov || !ISO.ready) return; ov.replaceChildren();
  const L = ISO.L, G = gap();
  for (const [name, z] of [['promises', 3 * G], ['processes', 2 * G], ['parts', G], ['slab', 0], ['foundation', -0.5 * G - 20]]) {
    if (ISO.only !== 'all' && ISO.only !== name) continue;
    const corners = [[L.x0, L.y0], [L.x1, L.y0], [L.x1, L.y1], [L.x0, L.y1]].map(c => toScreen(P(c[0], c[1], z)));
    const left = corners.reduce((a, b) => a[0] < b[0] ? a : b);
    const y = left[1]; if (y < 12 || y > ISO.H - 4) continue;
    const g = sv('g', { class: 'ov' });
    g.append(sv('path', { class: 'flabel-line', d: `M8,${y + 4} L${Math.max(12, left[0])},${y + 4}` }));
    g.append(sv('text', { x: 8, y, class: 'flabel' }, FLOOR_NAMES[name]));
    ov.append(g);
  }
  // Axis marks.
  const o = [26, ISO.H - 22], ax = P(L.cx + 30, L.cy, 0), ay = P(L.cx, L.cy + 30, 0), oc = P(L.cx, L.cy, 0);
  const vx = [ax[0] - oc[0], ax[1] - oc[1]], vy = [ay[0] - oc[0], ay[1] - oc[1]];
  ov.append(sv('path', { class: 'axis', d: `M${o[0]},${o[1]} l${vx[0] * 0.7},${vx[1] * 0.7} M${o[0]},${o[1]} l${vy[0] * 0.7},${vy[1] * 0.7} M${o[0]},${o[1]} l0,-18` }));
  ov.append(sv('text', { x: o[0] + vx[0] * 0.8, y: o[1] + vx[1] * 0.8 + 4 }, 'x'));
  ov.append(sv('text', { x: o[0] + vy[0] * 0.8 - 6, y: o[1] + vy[1] * 0.8 + 4 }, 'y'));
  ov.append(sv('text', { x: o[0] - 3, y: o[1] - 21 }, 'z'));
  const lv = isoLevel();
  const sel = state.nodeSel || state.part;
  const a = sel && anchorOf(sel);
  if (!a) return;
  const [sx, sy] = toScreen(a);
  // The reticle: rings and ticks around the selection, with glyph strips for its status and counts.
  const ret = sv('g', { class: 'reticle' });
  for (const rr of [30, 44]) ret.append(sv('ellipse', { cx: sx, cy: sy, rx: rr, ry: rr * 0.58 }));
  let ticks = ''; for (let i = 0; i < 36; i++) { const t = i * Math.PI / 18, r1 = 44, r2 = i % 9 === 0 ? 54 : 48;
    ticks += `M${(sx + r1 * Math.cos(t)).toFixed(1)},${(sy + r1 * 0.58 * Math.sin(t)).toFixed(1)}L${(sx + r2 * Math.cos(t)).toFixed(1)},${(sy + r2 * 0.58 * Math.sin(t)).toFixed(1)}`; }
  ret.append(sv('path', { d: ticks }));
  ov.append(ret);
  if (FUNS[sel]) {
    const f = FUNS[sel], feats = D.insights.features.filter(t => t.part === sel), ctl = CTL[sel];
    const strips = [[(f.status || 'not-run').toUpperCase() + ' · ' + f.behavior.toUpperCase(), -1], [(ctl ? ctl.steps.length : 0) + ' STEPS · ' + (ctl ? ctl.calls.length : 0) + ' CALLS · ' + feats.length + ' FEATURES', 1]];
    for (const [text, side] of strips) {
      const w = text.length * 6.2 + 12, x = side < 0 ? sx - 60 - w : sx + 60, y = sy - 8;
      const g = sv('g', { class: 'glyphs' }); g.append(sv('rect', { x, y: y - 10, width: w, height: 15, rx: 2 })); g.append(sv('text', { x: x + 6, y: y + 1 }, text)); ov.append(g);
    }
    // Leader notes: the selected part's features, at the right margin, each a link to its sentence.
    if (lv.om >= 0.3) {
      const notes = feats, x0 = ISO.W - 330, step = Math.max(15, Math.min(22, (ISO.H - 40) / Math.max(1, notes.length)));
      const relUnits = new Set(); for (const n of $('doc').querySelectorAll('.u.sel, .u.rel')) relUnits.add(UNITS[n.dataset.u] && UNITS[n.dataset.u].label);
      notes.forEach((t, i) => {
        const y = 22 + i * step; if (y > ISO.H - 10) return;
        const kind = factKind((t.basis || [])[0]);
        const g = sv('g', { class: 'note k-' + kind + (relUnits.has(t.id) ? ' rel' : ''), 'data-iso-kind': 'note', 'data-k': 'note:' + t.id, tabindex: '-1', role: 'button', 'aria-label': t.group + ': ' + t.text });
        g.append(sv('path', { class: 'lead', d: `M${x0},${y - 3} L${x0 - 16},${y - 3} L${sx},${sy}` }));
        g.append(sv('rect', { x: x0, y: y - 12, width: 322, height: 15, rx: 3 }));
        g.append(sv('text', { x: x0 + 5, y }, short(t.group + ' · ' + t.text.replace(/`/g, ''), 52)));
        g.append(sv('title', {}, t.text + '  [' + (t.basis || []).join(', ') + ']'));
        g.addEventListener('click', (ev) => { ev.stopPropagation(); activate('note:' + t.id); });
        ov.append(g); ISO.els['note:' + t.id] = g;
      });
    }
  }
}

// --- What a click or Enter on an element does: select it everywhere ---
function unitLabelled(id) { for (const [k, u] of Object.entries(UNITS)) if (u.label === id) return k; return null; }
function activate(key) {
  const e = ISO.els[key];
  ISO.focus = key;
  if (key === 'SYS' || key.startsWith('process:') || FUNS[key]) { selectNode(key, true); }
  else if (key.startsWith('pillar:')) { const fn = key.slice(7); selectNode(fn, true); const f = e && e.getAttribute('data-fact'); if (f) showFact(f); }
  else if (key.startsWith('ghost:')) { const gh = ISO.L.ghosts.find(x => 'ghost:' + x.fact === key); selectNode(gh.fn, true); showFact(gh.fact); }
  else if (key.startsWith('machine:')) { const m = ISO.L.machines.find(x => 'machine:' + x.name === key); selectNode(m.from, true); }
  else if (key.startsWith('promise:') || key.startsWith('note:')) { const id = key.split(':')[1]; const u = unitLabelled(id);
    if (u) { selectUnit(u, true); scrollToUnit([u]); } else showFact((FEATURES[id].basis || [])[0]); }
  else if (ISO.steps && ISO.steps[key]) { selectStep(key); }
  else if (key.startsWith('crate:')) { selectNode(key, true); }
}

function isoSetup() {
  const svg = $('isosvg');
  const defs = sv('defs');
  defs.append(sv('filter', { id: 'glow', x: '-50%', y: '-50%', width: '200%', height: '200%' },
    sv('feGaussianBlur', { stdDeviation: '1.6', result: 'b' }), sv('feMerge', {}, sv('feMergeNode', { in: 'b' }), sv('feMergeNode', { in: 'SourceGraphic' }))));
  defs.append(sv('marker', { id: 'isoarr', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 5, markerHeight: 5, orient: 'auto' }, sv('path', { d: 'M0,0 L8,4 L0,8 z', fill: 'var(--iso-line)' })));
  svg.append(defs, sv('g', { id: 'isoworld' }), sv('g', { id: 'isoov' }));
  let drag = null; const pointers = new Map(); let pinch = null;
  svg.addEventListener('pointerdown', (ev) => { svg.setPointerCapture(ev.pointerId); pointers.set(ev.pointerId, [ev.clientX, ev.clientY]);
    if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
    drag = { x: ev.clientX, y: ev.clientY, tx: ISO.tx, ty: ISO.ty, moved: false, target: ev.target }; });
  svg.addEventListener('pointermove', (ev) => {
    if (!pointers.has(ev.pointerId)) return; pointers.set(ev.pointerId, [ev.clientX, ev.clientY]);
    if (pointers.size === 2 && pinch) { const [a, b] = [...pointers.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); const r = svg.getBoundingClientRect();
      zoomAt(d / pinch, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top); pinch = d; if (drag) drag.moved = true; return; }
    if (!drag) return; const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = true; svg.classList.add('dragging'); }
    if (drag.moved) { ISO.tx = drag.tx + dx; ISO.ty = drag.ty + dy; isoCamera(); } });
  const up = (ev) => { pointers.delete(ev.pointerId); if (pointers.size < 2) pinch = null;
    if (drag && !drag.moved && pointers.size === 0) { const g = drag.target.closest && drag.target.closest('[data-k]'); if (g && !g.classList.contains('note')) activate(g.getAttribute('data-k')); }
    if (pointers.size === 0) { drag = null; svg.classList.remove('dragging'); } };
  svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  svg.addEventListener('wheel', (ev) => { ev.preventDefault(); const r = svg.getBoundingClientRect(); zoomAt(Math.exp(-ev.deltaY * 0.0015), ev.clientX - r.left, ev.clientY - r.top); }, { passive: false });
  svg.addEventListener('keydown', (ev) => {
    const k = ev.key;
    if (k === '+' || k === '=') { zoomAt(1.25, ISO.W / 2, ISO.H / 2); ev.preventDefault(); }
    else if (k === '-' || k === '_') { zoomAt(0.8, ISO.W / 2, ISO.H / 2); ev.preventDefault(); }
    else if (k === '0') { isoFit(); ev.preventDefault(); }
    else if (k.startsWith('Arrow')) { const d = 40; ISO.tx += k === 'ArrowLeft' ? d : k === 'ArrowRight' ? -d : 0; ISO.ty += k === 'ArrowUp' ? d : k === 'ArrowDown' ? -d : 0; isoCamera(); ev.preventDefault(); ev.stopPropagation(); }
    else if (k === 'Tab') {
      const list = ISO.list; let i = ISO.focus ? list.indexOf(ISO.focus) : -1;
      const inside = ev.target !== svg;
      const next = ev.shiftKey ? (inside ? i - 1 : -1) : (inside ? i + 1 : Math.max(0, i));
      if (next >= 0 && next < list.length) { focusEl(list[next]); ev.preventDefault(); }
      else if (inside) { svg.focus(); if (!ev.shiftKey) { ev.preventDefault(); const after = $('right').querySelector('button, [tabindex="0"]'); (after || $('theme')).focus(); } else ev.preventDefault(); }
    }
    else if ((k === 'Enter' || k === ' ') && ev.target !== svg) { activate(ev.target.closest('[data-k]').getAttribute('data-k')); ev.preventDefault(); }
  });
  new ResizeObserver(() => { if (ISO.ready) { const k = ISO.k / ISO.kFit; isoFit(); if (Math.abs(k - 1) > 0.01) zoomAt(k, ISO.W / 2, ISO.H / 2); } }).observe(svg);
  $('iso-fit').addEventListener('click', isoFit);
  $('iso-focus').addEventListener('click', () => { const key = isoKeyOf(state.nodeSel) || state.part; const a = key && anchorOf(key); if (!a) return;
    const k = Math.max(ISO.k, (230 / RW)); ISO.k = k; const [x, y] = [a[0] * k, a[1] * k]; ISO.tx = ISO.W / 2 + 40 - x; ISO.ty = ISO.H / 2 - y; isoCamera(); });
  $('iso-left').addEventListener('click', () => { ISO.rot = (ISO.rot + 3) % 4; isoRebuild(); });
  $('iso-right').addEventListener('click', () => { ISO.rot = (ISO.rot + 1) % 4; isoRebuild(); });
  $('iso-explode').addEventListener('click', () => { ISO.explode = !ISO.explode; $('iso-explode').setAttribute('aria-pressed', ISO.explode); isoRebuild(true); });
  $('iso-floor').addEventListener('change', (ev) => { ISO.only = ev.target.value; applyFloors(); isoOverlay(); });
  $('iso-legend').addEventListener('click', () => $('legend').classList.toggle('open'));
}
function focusEl(key) { const prev = ISO.focus && ISO.els[ISO.focus]; if (prev) prev.setAttribute('tabindex', '-1');
  ISO.focus = key; const e = ISO.els[key]; if (!e) return; e.setAttribute('tabindex', '0'); e.focus({ preventScroll: true }); ensureVisible(key); }
function isoRebuild(fit) { const rel = ISO.k / ISO.kFit; isoBuild(); isoSelect(); isoFit(); if (!fit && rel > 1.01) zoomAt(rel, ISO.W / 2, ISO.H / 2); }
function isoLoad() { if (!$('isosvg')) return; isoBuild(); isoFit(); isoSelect(); }
// For checks: every drawn element's anchor in picture coordinates, in a fixed order.
function isoDump() { const out = []; for (const k of Object.keys(ISO.els).sort()) { const a = anchorOf(k); const e = ISO.els[k];
  out.push([k, e.getAttribute('data-iso-kind'), a ? [Math.round(a[0] * 100) / 100, Math.round(a[1] * 100) / 100] : null]); } return out; }
window.rad2vIso = { dump: isoDump, state: () => ISO, level: isoLevel, fit: isoFit, zoomAt, activate };
"""

LEGEND = """
<div id="legend" role="dialog" aria-label="Legend of the isometric map"><button type="button" id="legend-close" style="float:right">Close</button>
<strong>How to read the isometric map</strong>
<table><thead><tr><th>In the picture</th><th>In the program</th></tr></thead><tbody>
<tr><td>Ground slab and its grid</td><td>The project (the system)</td></tr>
<tr><td>Level 4, top floor</td><td>Promises: what the entry points guarantee (one tile per promise feature)</td></tr>
<tr><td>Level 3, hexagonal prisms</td><td>Processes: one per entry point</td></tr>
<tr><td>Level 2, rooms in zones</td><td>Parts: one room per function, zones by crate and module, rooms in call order</td></tr>
<tr><td>Inside a room (zoom in)</td><td>Its control skeleton: steps in order on a belt; ring = loop, its dashed circuit and exit tick; diamond = branch; triangle = end (outlet); red tick = a <code>?</code> or panic exit; dot = a call</td></tr>
<tr><td>Foundation: drums / boxes</td><td>Library functions / dependency functions the project calls</td></tr>
<tr><td>Foundation: pillars</td><td>Proof status of each function: solid lit = <code>verdict</code>, hollow dotted = <code>not-run</code>, dashed = <code>assumed</code>, broken = <code>build-failed</code> or another failure</td></tr>
<tr><td>Vertical shaft</td><td>A process: from its prism down to its entry function. Lit = the selected process; the marker is where the story is</td></tr>
<tr><td>Pipes between rooms</td><td>Calls that rad2v resolved; dashed pipes down = calls to the foundation</td></tr>
<tr><td>Small dashed cubes on a roof</td><td>Ambiguous calls and opaque steps: not known statically</td></tr>
<tr><td>Floating cubes beside the stack</td><td>Parts no process reaches</td></tr>
<tr><td>Notes at the right margin</td><td>The selected part's features, each a link to its sentence</td></tr>
<tr><td>Rings and glyph strips</td><td>The selection, its status and counts</td></tr>
</tbody></table>
<p><strong>Channels.</strong> Shape is kind. Line style is status: <span class="sw"></span> solid = verdict,
<span class="sw" style="border-style:dotted"></span> dotted = not run, <span class="sw" style="border-style:dashed"></span> dashed = assumed or not known statically.
Position is level and call order. Color separates only the four fact kinds:
<span style="color:var(--k-derived)">derived (structure, calls)</span>, <span style="color:var(--k-contract)">contract</span>,
<span style="color:var(--k-status)">status</span>, <span style="color:var(--k-comment)">author's comment</span>; and the selection.</p>
<p><strong>Keys.</strong> In the map: drag or arrow keys to pan, wheel, pinch or <code>+</code>/<code>-</code> to zoom, <code>0</code> to fit,
Tab to go through the elements in story order, Enter to select. Anywhere: <code>j</code>/<code>k</code> walk the story.</p>
</div>
"""

TOOLBAR = (
    "<div id=\"isobar\" role=\"toolbar\" aria-label=\"Isometric map\">"
    "<button type=\"button\" id=\"iso-fit\" title=\"Fit (0)\">Fit</button>"
    "<button type=\"button\" id=\"iso-focus\" title=\"Zoom to the selection\">Focus selection</button>"
    "<button type=\"button\" id=\"iso-left\" title=\"Rotate a quarter turn left\">⟲</button>"
    "<button type=\"button\" id=\"iso-right\" title=\"Rotate a quarter turn right\">⟳</button>"
    "<button type=\"button\" id=\"iso-explode\" aria-pressed=\"false\" title=\"Spread the floors apart\">Explode</button>"
    "<select id=\"iso-floor\" aria-label=\"Floors shown\"><option value=\"all\">All floors</option><option value=\"promises\">Promises</option>"
    "<option value=\"processes\">Processes</option><option value=\"parts\">Parts</option><option value=\"slab\">The system</option>"
    "<option value=\"foundation\">Foundation</option></select>"
    "<button type=\"button\" id=\"iso-legend\">Legend</button>"
    "<span class=\"lvl\" id=\"isolvl\"></span></div>"
)


def section():
    """The isometric pane's markup."""
    return (
        "<section id=\"iso\" aria-label=\"Isometric map of the program\">" + TOOLBAR +
        "<svg id=\"isosvg\" tabindex=\"0\" role=\"application\" aria-roledescription=\"isometric map\" "
        "aria-label=\"Isometric map. Its text alternative is the story on the left; Tab goes through the elements in story order.\" "
        "aria-describedby=\"doc\"></svg>" + LEGEND + "</section>"
    )
