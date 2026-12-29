"""The browser gates of phases P4 and P5 on written pages, in a local headless Chrome.

    python -m tests.iso_gates shots [FOLDER]      # all 18 pictures, iso-<project>-<level>-<theme>.png (default out/img)
    python -m tests.iso_gates shots --keep        # the six kept in git, into docs/img
    python -m tests.iso_gates site                # P7: the site's pictures, <project>-<view>-<theme>.png, into docs/img/site
    python -m tests.iso_gates rooms [PROJECT ...] # P5 R1: skeleton marks drawn = derived from the file, text height
    python -m tests.iso_gates fit [PROJECT ...]   # P5 R2: the building against its pane, 4 rotations, exploded or not
    python -m tests.iso_gates labels [PROJECT ..] # P5 R3: overlaps, leaders, cut notes, the name and the ring
    python -m tests.iso_gates column [PROJECT ..] # P5 R4: clipped controls and nodes at four window widths
    python -m tests.iso_gates linking [PROJECT .] # P4 Q3: link counts between the map and the other panes
    python -m tests.iso_gates views [PROJECT ...] # P6 N4: rooms cut at middle, strip counts, floor names, machine names
    python -m tests.iso_gates views PAGE.html ... # the same, on any written page; --turns=[0] for one rotation
    python -m tests.iso_gates phone [PROJECT|PAGE.html ...] # P8d: at 390 px: sideways scroll, panes, text sizes, touch; and at 1440.
                                                  # --keep writes its two pictures of each into docs/img
    python -m tests.iso_gates size                # page sizes, network requests, CSP
    python -m tests.iso_gates perf PAGE [...]     # load, and scripted pan, zoom and select timings; run it alone
    python -m tests.iso_gates perf --middle PAGE  # P8a: the same, staying at middle zoom; --unlimited lets frames run as
                                                  # fast as the work allows, so the display's refresh rate doesn't count;
                                                  # --width=1440 sets the window's (default 1600)

It opens only the self-contained `index.html` pages (`RAD2V_STORIES` names another folder of
them); nothing is fetched. The projects are independent, so they may run at the same time, except
for `perf`. Prints one JSON object.
"""

import json
import os
import re
import statistics
import sys
import time

from . import browser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORIES = os.environ.get("RAD2V_STORIES") or os.path.join(ROOT, "examples", "stories")
PROJECTS = ("cat", "vec", "zlib-compress")
P3_SIZES = {"cat": 142834, "vec": 328512, "zlib-compress": 185398}
P4_SIZES = {"cat": 200383, "vec": 382605, "zlib-compress": 242942}
FILES = {"cat": "cat/cat.rad2v", "vec": "vec/vec.rad2v", "zlib-compress": "zlib-compress/compress.rad2v"}
LEVELS = ("far", "middle", "near")
KEPT = ("cat-far-dark", "cat-middle-dark", "cat-near-dark", "cat-middle-light", "vec-middle-dark", "zlib-compress-middle-dark")
CONTAINERS = {"then", "else", "arm", "block"}

# The main entry's first room is the subject of the pictures: select it, then go to the level's
# default view.
GO = """(async (want) => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())));
  const room = D.insights.tree.processes.map(p => p.entry).find(e => ISO.L.rooms[e]) || Object.keys(ISO.L.rooms)[0];
  rad2vIso.activate(room); rad2vIso.go(want); rad2vIso.settle();
  await frame(); await new Promise(r => setTimeout(r, 400));
  return rad2vIso.level().name;
})"""


def page(project):
    return os.path.join(STORIES, project, "index.html")


def shots(b, out, keep=False):
    os.makedirs(out, exist_ok=True)
    made = []
    for project in PROJECTS:
        for theme in ("dark", "light"):
            levels = [it for it in LEVELS if not keep or f"{project}-{it}-{theme}" in KEPT]
            if not levels:
                continue
            b.open(page(project), "#light" if theme == "light" else "")
            for level in levels:
                got = b.js(f"{GO}('{level}')")
                target = os.path.join(out, f"iso-{project}-{level}-{theme}.png")
                b.screenshot(target)
                made.append({"file": os.path.basename(target), "level": got, "bytes": os.path.getsize(target), "errors": len(b.errors())})
    return {"folder": out, "shots": made, "all_levels_reached": all(it["level"] in it["file"] for it in made)}


SITE = {"cat": ("map", "story", "proof"), "exprc": ("map", "crate", "story", "proof"), "zlib": ("map", "crate", "story", "proof"), "cat-broken": ("proof",), "status-rule": ("map", "story", "proof")}
OPENED = {"exprc": "examples/exprc", "zlib": "examples/zlib/inflate"}  # The crate that a "crate" picture opens.
SITE_LIMIT = 600_000


def site(b):
    """The map (a workspace's as blocks, at far zoom; one crate's at middle), a workspace with one crate opened at
    middle zoom, the Story tab and the Proof tab (both beside the map at far zoom), 1600x1000. A picture
    over the limit is written again with a palette of 256 colors, which needs Pillow."""
    out = os.path.join(ROOT, "docs", "img", "site")
    os.makedirs(out, exist_ok=True)
    made = []
    for project, views in SITE.items():
        for theme in ("dark", "light"):
            for view in views:
                b.open(page(project), "#light" if theme == "light" else "")
                # The first program's `main`, where the viewer itself starts.
                start = GO.replace("processes.map(", "processes.filter(p => p.kind === 'main').map(")
                if view == "crate":
                    start = GO.replace("processes.map(", f"processes.filter(p => p.crate === '{OPENED[project]}').map(")
                b.js(f"{start}('{'middle' if view == 'crate' or view == 'map' and project not in OPENED else 'far'}')")
                if view == "crate" and b.js("rad2vIso.open()") != OPENED[project]:
                    raise SystemExit(f"{project}: the picture's crate is not the open one")
                if view in ("story", "proof"):
                    b.js(f"document.querySelector('[data-tab={'proof' if view == 'proof' else 'topdown'}]').click()")
                if view in ("story", "proof"):  # From its first line, not from the selection's.
                    b.js("for (let e = document.getElementById('doc'); e; e = e.parentElement) e.scrollTop = 0")
                time.sleep(0.4)
                target = os.path.join(out, f"{project}-{view}-{theme}.png")
                b.screenshot(target)
                palette = os.path.getsize(target) >= SITE_LIMIT
                if palette:
                    from PIL import Image
                    Image.open(target).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(target, optimize=True)
                made.append({"file": os.path.basename(target), "bytes": os.path.getsize(target), "palette": palette, "errors": len(b.errors())})
    return {"shots": made, "all_under_limit": all(it["bytes"] < SITE_LIMIT for it in made)}


FLAT = """(async () => {
  document.getElementById('twod').click();
  for (let i = 0; i < 4; i++) await new Promise(r => requestAnimationFrame(r));
  await new Promise(r => setTimeout(r, 300));
  const out = [];
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('#iso, #legend, script, style') || e.closest('defs, marker')) continue;
    const r = e.getBoundingClientRect(); if (!r.width && !r.height) continue;
    out.push([e.tagName, r.left, r.top, r.width, r.height].join(' ').replace(/\\d+\\.\\d+/g, n => (+n).toFixed(1)));
  }
  return out;
})()"""


def flat(b, folder, names):
    """P5's R6: the "2D only" layout, in pixels. `folder` holds pages that an earlier viewer made of the same viz files
    as `<name>-old.html` and today's as `<name>-new.html`; the box of every visible element outside the map must agree
    to 0.1 px."""
    found = {}
    for name in names:
        boxes = []
        for which in ("old", "new"):
            b.open(os.path.join(folder, f"{name}-{which}.html"))
            boxes.append(b.js(FLAT))
        differ = [(x, y) for x, y in zip(*boxes) if x != y]
        found[name] = {"elements": [len(it) for it in boxes], "different": len(differ) + abs(len(boxes[0]) - len(boxes[1])), "first": differ[:3]}
    return found


# Every text that shows: its size on the screen (an SVG's own scale counted), the smallest first.
TEXTS = """(() => { const found = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) { const e = n.parentElement; if (!n.data.trim() || /^(SCRIPT|STYLE|TITLE)$/i.test(e.tagName)) continue;
    const s = getComputedStyle(e); if (s.visibility !== 'visible' || !e.getClientRects().length) continue;
    const m = e instanceof SVGElement ? e.getScreenCTM() : null; found.push([Math.round(parseFloat(s.fontSize) * (m ? Math.hypot(m.a, m.b) : 1) * 100) / 100, n.data.trim().slice(0, 40)]); }
  for (const e of document.querySelectorAll('#doc td')) if (e.getClientRects().length) found.push([parseFloat(getComputedStyle(e, '::before').fontSize), e.dataset.col]);
  found.sort((a, b) => a[0] - b[0]); return { texts: found.length, smallest: found[0] || null }; })()"""
# How far the page and its text pane can be scrolled sideways, tried and measured, and how far any control sticks out.
SIDEWAYS = """(() => { const d = $('doc'), root = document.scrollingElement; d.classList.remove('long'); window.scrollTo(999, 0); const x = window.scrollX; window.scrollTo(0, 0);
  const out = [...document.querySelectorAll('header *, #panes button, #tabs button, #isobar *, .pane h2 *')].filter(e => e.tagName !== 'OPTION' && e.getClientRects().length).map(e => e.getBoundingClientRect().right - innerWidth);
  return Math.max(x, root.scrollWidth - innerWidth, document.body.scrollWidth - innerWidth, $('left').scrollWidth - $('left').clientWidth, d.scrollWidth - d.clientWidth, Math.ceil(Math.max(0, ...out) - 0.01)); })()"""


def touch(b, kind, points):
    b.call("Input.dispatchTouchEvent", type=kind, touchPoints=[{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)])


def tap(b, selector):
    x, y = b.js(f"(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }})()")
    touch(b, "touchStart", [(x, y)])
    touch(b, "touchEnd", [])
    time.sleep(0.1)


def phone(b, pages, pictures=None):
    """P8d's Y3. At 390 x 844 with touch: the sideways scroll in every tab, each pane reached by a tap and what is at its
    middle, the smallest text in every state, and what a drag and a pinch do to the map; at 1440 x 900, the three panes."""
    found = {}
    for name in pages:
        path = name if name.endswith(".html") else page(name)
        b.call("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=2, mobile=True)
        b.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=2)
        b.open(path)
        loaded = b.js("!!D")
        sideways, texts, panes = [b.js(SIDEWAYS)], {}, {}
        for pane in ("iso", "right", "left"):
            tap(b, f"#panes [data-pane={pane}]")
            panes[pane] = b.js(f"(() => {{ const r = $('main').getBoundingClientRect(), e = document.elementFromPoint(195, r.y + r.height / 2); return !!e && $('{pane}').contains(e) && r.width === 390 && r.height > 400; }})()")
            texts[pane] = b.js(TEXTS)["smallest"]
            sideways.append(b.js(SIDEWAYS))
        row = {"panes": panes}
        if loaded:
            for tab in b.js("TABS.map(t => t[0])"):
                tap(b, f"#tabs [data-tab={tab}]")
                sideways.append(b.js(SIDEWAYS))
                texts["tab " + tab] = b.js(TEXTS)["smallest"]
            tap(b, "#tabs [data-tab=topdown]")
            b.js("showFact(D.signals.facts[0].id)")
            texts["fact"] = b.js(TEXTS)["smallest"]
            row["fact_inside"] = b.js("(() => { const r = $('fact').getBoundingClientRect(); return r.left >= 0 && r.right <= 390 && r.bottom <= 844; })()")
            b.js("$('fact').classList.remove('open')")
            tap(b, "#panes [data-pane=iso]")
            for level in LEVELS:
                b.js(f"{GO}('{level}')")
                texts["map " + level] = b.js(TEXTS)["smallest"]
                sideways.append(b.js(SIDEWAYS))
                if pictures and level == "middle":
                    b.screenshot(os.path.join(pictures, f"phone-{name}-map.png"))
            tap(b, "#iso-legend")
            texts["legend"] = b.js(TEXTS)["smallest"]
            tap(b, "#legend-close")
            b.js("rad2vIso.fit()")
            view = "[ISO.tx * scaleUp(), ISO.ty * scaleUp(), ISO.k / ISO.kFit]"
            before = b.js(view)
            touch(b, "touchStart", [(150, 500)])
            for step in range(1, 7):
                touch(b, "touchMove", [(150 + 10 * step, 500 + 5 * step)])
            touch(b, "touchEnd", [])
            panned = b.js(view)
            touch(b, "touchStart", [(170, 500), (220, 500)])
            for step in range(1, 7):
                touch(b, "touchMove", [(170 - 8 * step, 500), (220 + 8 * step, 500)])
            touch(b, "touchEnd", [])
            zoomed = b.js(view)
            row["pan"] = [round(panned[0] - before[0], 1), round(panned[1] - before[1], 1)]
            row["pinch"] = round(zoomed[2] / panned[2], 2)
            tap(b, "#panes [data-pane=left]")
        if pictures:
            b.screenshot(os.path.join(pictures, f"phone-{name}-text.png"))
        row.update({"sideways": max(sideways), "smallest": min(it[0] for it in texts.values() if it), "texts": texts, "errors": b.errors()})
        b.call("Emulation.setTouchEmulationEnabled", enabled=False)
        b.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
        b.open(path)
        row["at_1440"] = b.js("({ sideways: document.scrollingElement.scrollWidth - innerWidth, buttons: getComputedStyle($('panes')).display, panes: ['left', 'iso', 'right'].map(id => Math.round($(id).getBoundingClientRect().width)) })")
        found[name] = row
    return found


def load_file(project):
    with open(os.path.join(ROOT, "examples", "stories", FILES[project]), encoding="utf-8") as handle:
        return json.load(handle)


def skeletons(data):
    """Each function's marks, derived from the file alone (docs/ISO-MAP.md)."""
    io = {f["subject"] for f in data["signals"]["facts"] if f["kind"] == "contract" and f.get("clause_kind", "").endswith(" io")}
    found = {}
    for f in data["signals"]["functions"]:
        ctl = data["signals"]["control"].get(f["id"])
        steps = [s for s in ctl["steps"] if s["kind"] not in CONTAINERS] if ctl else []
        if not steps:
            found[f["id"]] = None
            continue
        ids = {s["id"] for s in steps}
        ends = [e["kind"] in ("try", "panic") for e in ctl.get("ends", []) if e["step"] in ids]
        found[f["id"]] = {
            "steps": len(steps), "loops": sum(s["kind"] == "loop" for s in steps),
            "branches": sum(s["kind"] in ("if", "match") or (s["kind"] == "let" and bool(s.get("children"))) for s in steps),
            "ends": ends.count(False), "exits": ends.count(True), "calls": sum(len(s.get("calls") or []) for s in steps),
            "io": int(f["item"] in io or f["io"] == "unconfined"),
        }
    return found


ROOMS = """(async () => {
  const marks = (kind) => Object.fromEntries([...document.querySelectorAll('#isoworld [data-iso-kind="' + kind + '"]')].map(e => { const r = e.getBoundingClientRect(); return [e.dataset.fn, {...e.dataset, w: r.width, h: r.height}]; }));
  const out = {far: {}, middle: {}, near: {}};
  rad2vIso.fit(); out.far.silhouettes = marks('silhouette'); out.far.miniatures = Object.keys(marks('miniature')).length;
  rad2vIso.go('middle'); out.middle.miniatures = marks('miniature');
  for (const fn of [...ISO.L.order, ...ISO.L.unreached]) {
    rad2vIso.activate(fn); rad2vIso.go('near'); rad2vIso.settle();
    const texts = [...document.querySelectorAll('#isolabels .steptext')];
    out.near[fn] = {level: rad2vIso.level().name, steps: document.querySelectorAll('#isoinside [data-iso-kind="step"]').length, texts: texts.length,
      full: texts.filter(t => !t.querySelector('title') || !t.firstChild.data.endsWith('…')).length,
      height: texts.length ? Math.min(...texts.map(t => t.getBoundingClientRect().height)) : null, font: texts.length ? Math.min(...texts.map(t => parseFloat(getComputedStyle(t).fontSize))) : null };
  }
  return JSON.stringify(out);
})()"""


def rooms(b, projects):
    found = {}
    for project in projects:
        want = skeletons(load_file(project))
        b.open(page(project))
        got = json.loads(b.js(ROOMS))
        far, middle, near = got["far"]["silhouettes"], got["middle"]["miniatures"], got["near"]
        wrong = [f"{fn}.{k}" for fn, w in want.items() if w for k, v in w.items()
                 if k != "calls" and int(far[fn][k]) != v or k == "calls" and int(middle[fn]["calls"]) != v]
        has = {fn for fn, w in want.items() if w}
        found[project] = {
            "functions": len(want), "silhouettes_far": len(far), "silhouettes_with_size": sum(it["w"] > 0 for it in far.values()),
            "miniatures_far": got["far"]["miniatures"], "skeletons_in_file": len(has), "miniatures_middle": len(middle),
            "wrong_marks": wrong, "near_level": all(it["level"] == "near" for it in near.values()),
            "near_steps": sum(it["steps"] for it in near.values()), "steps_in_file": sum(w["steps"] for w in want.values() if w),
            "near_step_texts": sum(it["texts"] for it in near.values()), "near_texts_whole": sum(it["full"] for it in near.values()),
            "smallest_text_px": min(it["height"] for it in near.values() if it["height"]), "smallest_font_px": min(it["font"] for it in near.values() if it["font"]),
            "errors": len(b.errors()),
        }
        it = found[project]
        it["pass"] = (len(far) == len(want) == it["silhouettes_with_size"] and set(middle) == has and not wrong and it["miniatures_far"] == 0
                      and it["near_steps"] == it["steps_in_file"] and it["near_level"] and not it["errors"])
    return found


FIT = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => r())), out = [];
  for (const spread of [false, true]) {
    if (ISO.explode !== spread) document.getElementById('iso-explode').click();
    for (let rot = 0; rot < 4; rot++) {
      while (ISO.rot !== rot) document.getElementById('iso-right').click();
      document.getElementById('iso-fit').click(); await frame();
      const pane = document.getElementById('isosvg').getBoundingClientRect(); let box = [1e9, 1e9, -1e9, -1e9];
      for (const e of document.querySelectorAll('#isoworld [data-iso-kind]')) { const r = e.getBoundingClientRect(); if (!r.width && !r.height) continue; box = [Math.min(box[0], r.left), Math.min(box[1], r.top), Math.max(box[2], r.right), Math.max(box[3], r.bottom)]; }
      const w = box[2] - box[0], h = box[3] - box[1], short = pane.width < pane.height ? w / pane.width : h / pane.height;
      out.push({exploded: spread, rotation: rot * 90, width_share: +(w / pane.width).toFixed(3), height_share: +(h / pane.height).toFixed(3), short_side_share: +short.toFixed(3),
        outside_px: +Math.max(0, pane.left - box[0], pane.top - box[1], box[2] - pane.right, box[3] - pane.bottom).toFixed(1)});
    }
  }
  return JSON.stringify(out);
})()"""


def fit(b, projects):
    found = {}
    for project in projects:
        b.open(page(project))
        rows = json.loads(b.js(FIT))
        found[project] = {"views": rows, "pass": all(it["short_side_share"] >= 0.7 and it["outside_px"] == 0 for it in rows), "errors": len(b.errors())}
    return found


LABELS = """(async (every) => {
  const out = [], entry = D.insights.tree.processes.map(p => p.entry).find(e => ISO.L.rooms[e]);
  const box = (e) => { const r = e.getBoundingClientRect(), o = document.getElementById('isosvg').getBoundingClientRect(); return [r.left - o.left, r.top - o.top, r.right - o.left, r.bottom - o.top]; };
  for (let rot = 0; rot < 4; rot++) {
    while (ISO.rot !== rot) document.getElementById('iso-right').click();
    for (const fn of every ? Object.keys(ISO.L.rooms) : [entry]) {
      rad2vIso.activate(fn); rad2vIso.go('middle'); rad2vIso.settle();
      const texts = [...document.querySelectorAll('#isolabels text')], rects = [...texts, ...document.querySelectorAll('#isoret .glyphs rect, #isonotes .note rect')].map(e => ({ e, q: box(e) }));
      let overlaps = 0; for (let i = 0; i < rects.length; i++) for (let j = 0; j < i; j++) { const a = rects[i].q, c = rects[j].q; if (a[0] < c[2] && a[2] > c[0] && a[1] < c[3] && a[3] > c[1]) overlaps++; }
      const t = ISO.trunk, lines = ISO.notes.length ? [ISO.lead, [t.x, t.y0, t.x, t.y1], ...ISO.notes.map(n => [n.x - 10, n.y + n.h / 2, n.x, n.y + n.h / 2])].filter(Boolean) : [];
      let covered = 0; for (const x of texts) for (const l of lines) if (hitsLine(box(x), l)) covered++;
      const name = texts.find(x => x.classList.contains('name')), r = ISO.ring; let inside = null;
      if (name) { const q = box(name), dx = Math.max(q[0] - r.x, 0, r.x - q[2]) / r.rx, dy = Math.max(q[1] - r.y, 0, r.y - q[3]) / r.ry; inside = dx * dx + dy * dy < 1; }
      out.push({ rot: rot * 90, fn, level: rad2vIso.level().name, labels: texts.length, hidden: ISO.hidden, boxes: rects.length, overlaps, covered, leader: !!ISO.lead,
        notes: ISO.notes.length, features: (FEATS[fn] || []).length, cut: ISO.notes.filter(n => n.g.dataset.cut === '1').length, cut_without_title: ISO.notes.filter(n => n.g.dataset.cut === '1' && !n.g.querySelector('title')).length,
        cut_labels_without_title: texts.filter(x => x.firstChild.data.endsWith('…') && !x.querySelector('title')).length, name_shown: !!name, name_in_ring: inside });
    }
  }
  return JSON.stringify(out);
})"""


def labels(b, projects):
    found = {}
    for project in projects:
        b.open(page(project))
        views, every = json.loads(b.js(LABELS + "(false)")), json.loads(b.js(LABELS + "(true)"))
        good = lambda it: (it["level"] == "middle" and not (it["overlaps"] or it["covered"] or it["cut_without_title"] or it["cut_labels_without_title"])
                           and it["name_shown"] and it["name_in_ring"] is False and it["notes"] == it["features"])
        found[project] = {"default_views": views, "every_room_views": len(every), "every_room_bad": [it for it in every if not good(it)],
                          "pass": all(map(good, views)), "errors": len(b.errors())}
    return found


COLUMN = """(() => {
  const inside = (e, p) => { const a = e.getBoundingClientRect(), c = p.getBoundingClientRect(); return a.left >= c.left - .5 && a.right <= c.right + .5 && a.top >= c.top - .5 && a.bottom <= c.bottom + .5; };
  const view = document.documentElement, right = document.getElementById('right'), out = {controls: 0, controls_out: [], nodes: 0, nodes_out: 0, map_cut: 0, smallest_node_text: 99, scale: []};
  for (const [sel, pane] of [['#right button, #right .pane h2 > span', right], ['.tools > button:not([hidden]), .tools > label', document.querySelector('header')], ['#isobar button, #isobar select, #isolvl', document.getElementById('iso')], ['#tabs button', document.getElementById('left')]])
    for (const e of document.querySelectorAll(sel)) { if (e.closest('#fact')) continue; out.controls++; if (!inside(e, pane) || e.getBoundingClientRect().right > innerWidth) out.controls_out.push(e.id || e.textContent); }
  for (const fn of Object.keys(FUNS)) { selectNode(fn, false);
    const box = document.getElementById('diagram'); for (const n of box.querySelectorAll('.node')) { out.nodes++; if (!inside(n, box)) out.nodes_out++; }
    const svg = box.querySelector('svg'); out.scale.push(svg.getBoundingClientRect().width / svg.viewBox.baseVal.width);
    const m = document.getElementById('map'), w = m.querySelector('svg'); if (w && w.getBoundingClientRect().width > m.clientWidth + .5) out.map_cut++; }
  out.scale = +Math.min(...out.scale).toFixed(2); out.right = right.getBoundingClientRect().width; out.page_wider = view.scrollWidth > innerWidth; delete out.smallest_node_text;
  return JSON.stringify(out);
})()"""


def column(b, projects, out=None):
    found = {}
    for project in projects:
        for width in (1280, 1440, 1600, 1920):
            b.call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=False)
            b.open(page(project))
            if out:
                b.js(f"{GO}('middle')")
                b.screenshot(os.path.join(out, f"column-{project}-{width}.png"))
            row = json.loads(b.js(COLUMN))
            row["errors"] = len(b.errors())
            row["pass"] = not (row["controls_out"] or row["nodes_out"] or row["page_wider"] or row["errors"])
            found[f"{project}-{width}"] = row
    b.call("Emulation.setDeviceMetricsOverride", width=1600, height=1000, deviceScaleFactor=1, mobile=False)
    return found


LINKS = """(() => {
  const out = {rooms: 0, rooms_to_story: 0, rooms_to_diagram: 0, rooms_to_process_map: 0,
               units: 0, units_to_map: 0, nodes: 0, nodes_to_map: 0, walk_steps: 0, walk_marker_moves: 0,
               pillars_to_fact: 0, ghosts_to_fact: 0, steps_inside: 0};
  // Since P5, ghosts and pipes are in the document from middle zoom, and steps at near zoom.
  rad2vIso.go('middle');
  for (const fn of Object.keys(FUNS)) {
    if (!ISO.els[fn]) continue;
    out.rooms++; rad2vIso.activate(fn);
    if (document.querySelectorAll('#doc .u.rel').length) out.rooms_to_story++;
    const cur = document.querySelector('#diagram .node.current'); if (cur && cur.dataset.node === fn) out.rooms_to_diagram++;
    if ((document.getElementById('map-title').textContent || '').includes(FUNS[fn].name)) out.rooms_to_process_map++;
    rad2vIso.go('near'); out.steps_inside += document.querySelectorAll('#isoinside [data-iso-kind="step"]').length; rad2vIso.go('middle');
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


def linking(b, projects):
    found = {}
    for project in projects:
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
            "bytes": os.path.getsize(path), "p3_bytes": P3_SIZES[project], "p4_bytes": P4_SIZES[project],
            "against_p4": os.path.getsize(path) - P4_SIZES[project],
            "csp": re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1),
            "external_refs": len(re.findall(r'(?:src|href)="(?:https?:)?//', html)),
            "requests_besides_page": b.requests()[1:], "errors": len(b.errors()),
        }
    return found


PERF = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())));
  const time = async (f) => { const t = performance.now(); f(); await frame(); return performance.now() - t; };
  const out = {pan: [], zoom: [], select: [], settle: [], idle: []}, middle = LEVEL === 'middle', levels = new Set();
  if (middle) rad2vIso.go('middle'); else rad2vIso.fit(); await frame();
  // Two frames with nothing to do: the least that this script can read on this display.
  for (let i = 0; i < 20; i++) out.idle.push(await time(() => {}));
  for (let i = 0; i < 30; i++) out.pan.push(await time(() => { ISO.tx += (i % 2 ? -40 : 40); ISO.ty += 15; isoCamera(); }));
  // At far zoom the script zooms in through the levels and back; at middle it stays there, a little in and out in turn.
  for (let i = 0; i < 30; i++) { out.zoom.push(await time(() => rad2vIso.zoomAt(middle ? (i % 2 ? 1 / 1.08 : 1.08) : i < 15 ? 1.15 : 1 / 1.15, ISO.W / 2, ISO.H / 2))); levels.add(rad2vIso.level().name); }
  // Labels are placed again when a pan or a zoom rests: the cost of that, on its own.
  for (let i = 0; i < 10; i++) out.settle.push(await time(() => rad2vIso.settle()));
  const all = Object.keys(FUNS).filter(f => ISO.kinds[f]), step = Math.max(1, Math.floor(all.length / 30));
  const fns = all.filter((f, i) => i % step === 0).slice(0, 30);
  for (const f of fns) out.select.push(await time(() => rad2vIso.activate(f)));
  const paint = performance.getEntriesByType('paint').map(e => [e.name, e.startTime]);
  return JSON.stringify({...out, paint, levels: [...levels], elements: document.querySelectorAll('#isosvg *').length,
                         ready: (performance.getEntriesByName('rad2v-ready')[0] || {}).startTime,
                         load: performance.getEntriesByType('navigation')[0].loadEventEnd});
})()"""


def summary(values):
    ordered = sorted(values)
    return {"n": len(values), "median_ms": round(statistics.median(values), 1),
            "p95_ms": round(ordered[max(0, int(len(ordered) * 0.95) - 1)], 1), "max_ms": round(max(values), 1)}


def perf(b, pages, level="far"):
    found = {}
    for path in pages:
        runs = []
        for _ in range(3):
            start = time.time()
            b.open(path)
            opened = time.time() - start
            got = json.loads(b.js(PERF.replace("LEVEL", json.dumps(level))))
            got["open_s"] = round(opened, 2)
            runs.append(got)
        last = runs[-1]
        found[os.path.basename(os.path.dirname(path)) or path] = {
            "bytes": os.path.getsize(path), "svg_elements": last["elements"],
            "first_contentful_paint_ms": [round(dict(r["paint"]).get("first-contentful-paint", -1)) for r in runs],
            "load_event_ms": [round(r["load"]) for r in runs],
            # Since P5 the page unpacks its file after the load event: this is when the map is drawn.
            "map_drawn_ms": [round(r["ready"]) for r in runs if r.get("ready")], "open_s": [r["open_s"] for r in runs],
            "pan": summary([v for r in runs for v in r["pan"]]), "zoom": summary([v for r in runs for v in r["zoom"]]),
            "select": summary([v for r in runs for v in r["select"]]), "labels_settle": summary([v for r in runs for v in r["settle"]]),
            "idle": summary([v for r in runs for v in r["idle"]]), "level": level, "zoom_levels": last["levels"], "errors": len(b.errors()),
        }
    return found


# P6 N4. Every room in turn at the middle level's default view, in the four rotations; then, over all three
# levels, the strip against the marks in the document (their path subpaths), and floor names against rooms and pillars.
VIEWS = """(async () => {
  const out = {rooms: 0, views: 0, cut: [], outside: 0, whole: 0, strips: [], names: [], shown: 0, hidden: 0, levels: {}, machines: []};
  const subpaths = (g, sel) => [...(g ? g.querySelectorAll(sel) : [])].reduce((n, p) => n + (p.getAttribute('d').match(/M/g) || []).length, 0);
  const fns = [...ISO.L.order, ...ISO.L.unreached]; out.rooms = fns.length;
  const box = (fn) => { const f = rad2vIso.foot(fn), [x, y] = rad2vIso.screen(f.c), rx = f.rx * ISO.k, ry = f.ry * ISO.k; return [x - rx, y - ry, x + rx, y + ry]; };
  const floorNames = (where) => { const solid = fns.flatMap(fn => [[fn, box(fn)], ['pillar:' + fn, box('pillar:' + fn)]]), names = [...document.querySelectorAll('#isolabels .flabel')], svg = document.getElementById('isosvg').getBoundingClientRect();
    out.shown += names.length; out.hidden += 5 - names.length;
    for (const n of names) { const r = n.getBoundingClientRect(), q = [r.left - svg.left, r.top - svg.top + 2, r.right - svg.left, r.bottom - svg.top - 2];
      for (const [k, b] of solid) if (q[0] < b[2] && q[2] > b[0] && q[1] < b[3] && q[3] > b[1]) out.names.push(where + ' ' + n.textContent + ' over ' + k); } };
  for (const m of ISO.L.machines) out.machines.push(m.name);
  for (let turn = 0; turn < 4; turn++) {
    if (!TURNS.includes(turn)) { document.getElementById('iso-right').click(); continue; }
    for (const fn of fns) {
      rad2vIso.activate(fn); rad2vIso.go('middle'); rad2vIso.settle(); out.views++;
      const lvl = rad2vIso.level().name; out.levels[lvl] = (out.levels[lvl] || 0) + 1; let all = true;
      for (const k of rad2vIso.path(fn)) { const b = box(k), inside = b[0] >= -0.5 && b[1] >= -0.5 && b[2] <= ISO.W + 0.5 && b[3] <= ISO.H + 0.5, away = b[2] <= 0 || b[0] >= ISO.W || b[3] <= 0 || b[1] >= ISO.H;
        if (away) { out.outside++; all = false; } else if (!inside) { out.cut.push(turn + ' ' + fn + ' cuts ' + k); all = false; } }
      if (all) out.whole++;
      floorNames('middle ' + turn + ' ' + fn);
      if (turn === 0) {
        const g = ISO.sil[fn], m = ISO.mini[fn], strip = [...document.querySelectorAll('#isoret .glyphs text')].map(t => t.textContent)[1];
        const n = {STEP: subpaths(g, '.plain') + subpaths(g, '.open') + subpaths(g, '.opaque'), END: subpaths(g, '.out'), CALL: subpaths(m, '.dots'), 'ERROR EXIT': subpaths(g, '.errx')};
        const say = g.querySelector('.nobody') ? 'NO BODY READ' : Object.entries(n).filter(([k, v]) => v || k !== 'ERROR EXIT').map(([k, v]) => v + ' ' + k + (v === 1 ? '' : 'S')).join(' · ');
        if (say !== strip) out.strips.push(fn + ': drawn ' + say + ', strip ' + strip);
        rad2vIso.go('near'); rad2vIso.settle(); floorNames('near ' + fn);
      }
    }
    rad2vIso.fit(); rad2vIso.settle(); floorNames('far ' + turn);
    document.getElementById('iso-right').click();
  }
  return JSON.stringify(out);
})()"""


def views(b, projects, turns="[0,1,2,3]"):
    """`turns`: which rotations, so that a large page's four can run side by side."""
    found = {}
    for project in projects:
        path = os.path.abspath(project) if project.endswith(".html") else page(project)
        b.open(path)
        got = json.loads(b.js(VIEWS.replace("TURNS", turns)))
        items = {it["item"] for it in b.js("D.signals.functions")} | {it["subject"] for it in b.js("D.signals.facts.filter(f => f.kind === 'status' && f.subject)")}
        ids = {it.split("|", 1)[-1] for it in items if "|" in it and "-" in it.split("|", 1)[-1]}
        got["machine_names_that_are_ids"] = [it for it in got["machines"] if it in ids or re.search(r"(^|-)impl-", it)]
        got["machines"] = len(got["machines"])
        got["ok"] = not (got["cut"] or got["strips"] or got["names"] or got["machine_names_that_are_ids"])
        for key in ("cut", "strips", "names"):
            got[key + "_count"], got[key] = len(got[key]), got[key][:6]
        found[os.path.basename(project)] = got
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    gate, rest = sys.argv[1], sys.argv[2:]
    names = [it for it in rest if it in PROJECTS] or list(PROJECTS)
    folder = next((it for it in rest if it not in PROJECTS and not it.startswith("--")), None)
    keep = "--keep" in rest
    width = next((int(it[8:]) for it in rest if it.startswith("--width=")), 1600)
    b = browser.Browser(width, width * 5 // 8, ["--disable-frame-rate-limit", "--disable-gpu-vsync"] if "--unlimited" in rest else [])
    try:
        result = {"site": lambda: site(b), "shots": lambda: shots(b, os.path.join(ROOT, "docs", "img") if keep else folder or os.path.join(ROOT, "out", "img"), keep),
                  "rooms": lambda: rooms(b, names), "fit": lambda: fit(b, names), "labels": lambda: labels(b, names),
                  "flat": lambda: flat(b, folder, names), "column": lambda: column(b, names, folder), "linking": lambda: linking(b, names), "size": lambda: size(b), "views": lambda: views(b, [it for it in rest if it in PROJECTS or it.endswith(".html")] or names, *[it[8:] for it in rest if it.startswith("--turns=")]),
                  "phone": lambda: phone(b, [it for it in rest if not it.startswith("--")] or ["cat", "exprc", "zlib"], os.path.join(ROOT, "docs", "img") if keep else None),
                  "perf": lambda: perf(b, [os.path.abspath(p) for p in rest if not p.startswith("--")] or [page("vec")], "middle" if "--middle" in rest else "far")}[gate]()
    finally:
        b.close()
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
