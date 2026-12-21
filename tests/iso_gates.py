"""Gates Q2, Q3, Q5 and Q6 of phase P4 on written pages, in a local headless Chrome.

    python -m tests.iso_gates shots            # Q2: docs/img/iso-<project>-<level>-<theme>.png (18 files)
    python -m tests.iso_gates linking          # Q3: link counts between the map and the other panes
    python -m tests.iso_gates size             # Q5: page sizes, network requests, CSP
    python -m tests.iso_gates perf PAGE [...]  # Q6: first paint and scripted pan, zoom and select timings

It opens only the self-contained `index.html` pages; nothing is fetched. Prints one JSON object.
"""

import json
import os
import re
import statistics
import sys
import time

from . import browser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORIES = os.path.join(ROOT, "examples", "stories")
PROJECTS = ("cat", "vec", "zlib-compress")
P3_SIZES = {"cat": 142834, "vec": 328512, "zlib-compress": 185398}
LEVELS = ("far", "middle", "near")

# The main entry's first room is the subject of the middle and near pictures: select it, then zoom
# toward it until the level the picture names.
ZOOM_TO = """(async (want) => {
  const frame = () => new Promise(r => requestAnimationFrame(() => r()));
  rad2vIso.fit(); await frame();
  if (want === 'far') return rad2vIso.level().name;
  const room = D.insights.tree.processes.map(p => p.entry).find(e => ISO.L.rooms[e]) || Object.keys(ISO.L.rooms)[0];
  rad2vIso.activate(room); await frame();
  for (let i = 0; i < 80 && rad2vIso.level().name !== want; i++) {
    const a = toScreen(anchorOf(room)); rad2vIso.zoomAt(1.12, a[0], a[1]);
    const b = toScreen(anchorOf(room)); ISO.tx += ISO.W * 0.55 - b[0]; ISO.ty += ISO.H * 0.5 - b[1]; isoCamera();
  }
  await frame(); await frame();
  return rad2vIso.level().name;
})"""


def page(project):
    return os.path.join(STORIES, project, "index.html")


def shots(b):
    out, made = os.path.join(ROOT, "docs", "img"), []
    for project in PROJECTS:
        for theme in ("dark", "light"):
            b.open(page(project), "#light" if theme == "light" else "")
            for level in LEVELS:
                got = b.js(f"{ZOOM_TO}('{level}')")
                target = os.path.join(out, f"iso-{project}-{level}-{theme}.png")
                b.screenshot(target)
                made.append({"file": os.path.relpath(target, ROOT).replace("\\", "/"), "level": got,
                             "bytes": os.path.getsize(target), "errors": len(b.errors())})
    return {"shots": made, "all_levels_reached": all(it["level"] in it["file"] for it in made)}


LINKS = """(() => {
  const out = {rooms: 0, rooms_to_story: 0, rooms_to_diagram: 0, rooms_to_process_map: 0,
               units: 0, units_to_map: 0, nodes: 0, nodes_to_map: 0, walk_steps: 0, walk_marker_moves: 0,
               pillars_to_fact: 0, ghosts_to_fact: 0, steps_inside: 0};
  for (const fn of Object.keys(FUNS)) {
    if (!ISO.els[fn]) continue;
    out.rooms++; rad2vIso.activate(fn);
    if (document.querySelectorAll('#doc .u.rel').length) out.rooms_to_story++;
    const cur = document.querySelector('#diagram .node.current'); if (cur && cur.dataset.node === fn) out.rooms_to_diagram++;
    if ((document.getElementById('map-title').textContent || '').includes(FUNS[fn].name)) out.rooms_to_process_map++;
    out.steps_inside += document.querySelectorAll('#isoinside [data-iso-kind="step"]').length;
  }
  for (const u of Object.keys(UNITS)) {
    out.units++; selectUnit(u, true);
    if (document.querySelector('#isoworld .sel, #isoworld .hl')) out.units_to_map++;
  }
  for (const el of document.querySelectorAll('#diagram .node[data-node]')) {
    out.nodes++; selectNode(el.dataset.node, true);
    if (document.querySelector('#isoworld .sel')) out.nodes_to_map++; else (out.nodes_not_in_map = out.nodes_not_in_map || []).push(el.dataset.node);
  }
  for (const k of Object.keys(ISO.els)) {
    if (k.startsWith('pillar:')) { document.getElementById('fact').classList.remove('open'); rad2vIso.activate(k); if (document.getElementById('fact').classList.contains('open')) out.pillars_to_fact++; }
    if (k.startsWith('ghost:')) { document.getElementById('fact').classList.remove('open'); rad2vIso.activate(k); if (document.getElementById('fact').classList.contains('open')) out.ghosts_to_fact++; }
  }
  out.pillars = Object.keys(ISO.els).filter(k => k.startsWith('pillar:')).length;
  out.ghosts = Object.keys(ISO.els).filter(k => k.startsWith('ghost:')).length;
  out.processes = 0;
  for (const p of D.insights.tree.processes) {
    out.processes++; state.process = p.id; buildWalk();
    let last = null;
    for (let i = 0; i < state.walk.length; i++) {
      walkTo(1); out.walk_steps++; const now = JSON.stringify(ISO.markerAt);
      if (now !== last) out.walk_marker_moves++; last = now;
    }
  }
  return JSON.stringify(out);
})()"""


def linking(b):
    found = {}
    for project in PROJECTS:
        b.open(page(project))
        found[project] = json.loads(b.js(LINKS))
        found[project]["errors"] = len(b.errors())
    return found


def size(b):
    found = {}
    for project in PROJECTS:
        path = page(project)
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        b.open(path)
        found[project] = {
            "bytes": os.path.getsize(path), "p3_bytes": P3_SIZES[project],
            "growth": os.path.getsize(path) - P3_SIZES[project],
            "csp": re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1),
            "external_refs": len(re.findall(r'(?:src|href)="(?:https?:)?//', html)),
            "requests_besides_page": b.requests()[1:], "errors": len(b.errors()),
        }
    return found


PERF = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())));
  const time = async (f) => { const t = performance.now(); f(); await frame(); return performance.now() - t; };
  const out = {pan: [], zoom: [], select: []};
  rad2vIso.fit(); await frame();
  for (let i = 0; i < 30; i++) out.pan.push(await time(() => { ISO.tx += (i % 2 ? -40 : 40); ISO.ty += 15; isoCamera(); }));
  for (let i = 0; i < 30; i++) out.zoom.push(await time(() => rad2vIso.zoomAt(i < 15 ? 1.15 : 1 / 1.15, ISO.W / 2, ISO.H / 2)));
  const fns = Object.keys(FUNS).filter(f => ISO.els[f]).slice(0, 30);
  for (const f of fns) out.select.push(await time(() => rad2vIso.activate(f)));
  const paint = performance.getEntriesByType('paint').map(e => [e.name, e.startTime]);
  return JSON.stringify({...out, paint, elements: document.querySelectorAll('#isosvg *').length,
                         load: performance.getEntriesByType('navigation')[0].loadEventEnd});
})()"""


def summary(values):
    ordered = sorted(values)
    return {"n": len(values), "median_ms": round(statistics.median(values), 1),
            "p95_ms": round(ordered[max(0, int(len(ordered) * 0.95) - 1)], 1), "max_ms": round(max(values), 1)}


def perf(b, pages):
    found = {}
    for path in pages:
        runs = []
        for _ in range(3):
            start = time.time()
            b.open(path)
            opened = time.time() - start
            got = json.loads(b.js(PERF))
            got["open_s"] = round(opened, 2)
            runs.append(got)
        last = runs[-1]
        found[os.path.basename(os.path.dirname(path)) or path] = {
            "bytes": os.path.getsize(path), "svg_elements": last["elements"],
            "first_contentful_paint_ms": [round(dict(r["paint"]).get("first-contentful-paint", -1)) for r in runs],
            "load_event_ms": [round(r["load"]) for r in runs], "open_s": [r["open_s"] for r in runs],
            "pan": summary([v for r in runs for v in r["pan"]]), "zoom": summary([v for r in runs for v in r["zoom"]]),
            "select": summary([v for r in runs for v in r["select"]]), "errors": len(b.errors()),
        }
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    gate, rest = sys.argv[1], sys.argv[2:]
    b = browser.Browser(1600, 1000)
    try:
        result = {"shots": lambda: shots(b), "linking": lambda: linking(b), "size": lambda: size(b),
                  "perf": lambda: perf(b, [os.path.abspath(p) for p in rest] or [page("vec")])}[gate]()
    finally:
        b.close()
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
