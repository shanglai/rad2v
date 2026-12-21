"""`rattle`: an ad2v extractor plug-in that reads rad2v's viz file (the ad2v bridge spike, P4 Part B).

Optional: install with `pip install rad2v[ad2v]` and run

    ad2v extract --repo FOLDER --out FILE.ad2v --extractor rattle

where FOLDER holds a `<project>.rad2v` file (rad2v itself stays free of dependencies; only this module
imports `ad2v.api`). ad2v's plug-in contract lets an extractor read only the files it is given, run
no subprocess and write nothing, so the plug-in does not build the viz file: it reads one that
`rad2v build` wrote into the folder. It emits, from the file alone:

- each function as a `function` node, under a `module` node per source file (crate and path), in
  the container ad2v's layout assigns to that path;
- each process's resolved calls as `calls` edges;
- each loop of a function's control skeleton as a `loop` node, each `if` / `match` as a `fan_out`
  node (the grammar's ring and diamond), both children of their function;
- each process as a `cli_command` port on its entry function, with the function's calls in source
  order as workflow events, so ad2v traces a static workflow per process and can replay it.

What ad2v's model has no place for (statuses, contracts, features, the story) is kept in the nodes'
`attrs` under `rad2v_*` keys; `docs/AD2V-BRIDGE.md` maps each fact and says what is lost.
"""

from __future__ import annotations

import json

from ad2v.api import API_VERSION, CodeFacts, Event, ExtractContext, ExtractOutput, Node, content_hash

__version__ = "0.1.0"
BRANCHES = ("if", "match")


class RattleExtractor:
    api_version = API_VERSION
    name = "rattle"
    version = __version__
    languages = ("rattle",)
    file_patterns = ("*.rad2v",)
    rules_files = ()
    node_kinds = frozenset({"module", "function", "loop", "fan_out", "cli_command"})
    edge_kinds = frozenset({"calls", "exposes"})

    def extract(self, ctx: ExtractContext) -> ExtractOutput:
        facts = CodeFacts()
        stats = {"files": 0, "functions": 0, "calls": 0, "loops": 0, "branches": 0, "processes": 0}
        for file in ctx.files:  # sorted by path
            facts.files_read[file.path] = file.content_hash
            try:
                data = json.loads(file.text)
            except ValueError:
                ctx.warn(f"{file.path}: not JSON")
                continue
            if not str(data.get("format", "")).startswith("rad2v/"):
                ctx.warn(f"{file.path}: not a rad2v viz file")
                continue
            stats["files"] += 1
            read_viz(ctx, data, facts, stats)
        return ExtractOutput(facts=facts, stats=stats)


def read_viz(ctx, data, facts, stats):
    graph, layout = ctx.graph, ctx.layout
    files = data["files"]
    title = data["project"]["title"]
    functions = {f["id"]: f for f in data["signals"]["functions"]}
    by_item = {f["item"]: f["id"] for f in data["signals"]["functions"]}
    fact_of = {f["id"]: f for f in data["signals"]["facts"]}
    features = {}
    for t in data["insights"]["features"]:
        features.setdefault(t["part"], []).append(t)
    modules, nodes = {}, {}
    for fn in sorted(functions, key=lambda k: (functions[k]["crate"], files[functions[k]["at"][0]]["path"], functions[k]["at"][1], k)):
        f = functions[fn]
        path = files[f["at"][0]]["path"]
        key = (f["crate"], path)
        if key not in modules:
            module = graph.add_node(Node(
                "code", "module", path.rsplit("/", 1)[-1], f"rattle:{title}:{f['crate']}:{path}",
                parent_id=layout.parent_for_module(path), path=path,
                content_hash=content_hash(files[f["at"][0]].get("sha256") or path),
                attrs={"language": "rattle", "crate": f["crate"], "module": f.get("module", "")},
            ))
            modules[key] = module
        feats = features.get(fn, [])
        node = graph.add_node(Node(
            "code", "function", f["name"], f"rattle:{title}:{f['crate']}:{f['item']}",
            parent_id=modules[key].id, path=path, span_start_line=f["at"][1], span_end_line=f["at"][1],
            content_hash=content_hash(json.dumps([f, [t["text"] for t in feats]], sort_keys=True)),
            attrs={"language": "rattle", "rad2v_id": fn, "rad2v_item": f["item"], "rad2v_status": f.get("status") or "not-run",
                   "rad2v_behavior": f["behavior"], "rad2v_panics": f["panics"], "rad2v_io": f["io"],
                   "rad2v_features": [f"{t['group']}: {t['text']}" for t in feats]},
        ))
        nodes[fn] = node
        stats["functions"] += 1
    # Behaviors: loops and branches of each skeleton.
    behavior = {}
    for fn, ctl in sorted(data["signals"].get("control", {}).items()):
        if fn not in nodes:
            continue
        for step in ctl["steps"]:
            if step["kind"] == "loop" or step["kind"] in BRANCHES:
                kind = "loop" if step["kind"] == "loop" else "fan_out"
                label = step.get("head") or step.get("text", "")[:60]
                b = graph.add_node(Node(
                    "code", kind, label[:80], f"{nodes[fn].qualified_name}#{step['id']}",
                    parent_id=nodes[fn].id, path=nodes[fn].path, span_start_line=step.get("line"), span_end_line=step.get("line"),
                    content_hash=content_hash(step.get("text", "")), attrs={"rad2v_step": f"{fn}:{step['id']}", "rad2v_kind": step["kind"]},
                ))
                behavior[(fn, step["id"])] = b.id
                stats["loops" if kind == "loop" else "branches"] += 1
    # Calls: edges for the resolved ones, and workflow events in source order.
    for fn, ctl in sorted(data["signals"].get("control", {}).items()):
        if fn not in nodes:
            continue
        steps = {s["id"]: s for s in ctl["steps"]}
        events = []
        for call in sorted(ctl["calls"], key=lambda c: (c.get("span") or [0])[0]):
            fid = ctl["facts"].get(call["id"])
            fact = fact_of.get(fid) if fid else None
            target = by_item.get((fact or {}).get("target"))
            if not target or target not in nodes:
                continue
            enclosing, at = [], steps.get(call.get("step"))
            while at:
                if (fn, at["id"]) in behavior:
                    enclosing.insert(0, behavior[(fn, at["id"])])
                at = steps.get(at.get("parent"))
            events.append(Event("call", (nodes[target].id,), tuple(enclosing), call.get("line") or 0))
            graph.add_edge(nodes[fn].id, nodes[target].id, "calls")
            stats["calls"] += 1
        if events:
            facts.events[nodes[fn].id] = events
    # Processes: one CLI-like entry port per entry point, so ad2v writes a static workflow for it.
    for process in data["insights"]["tree"]["processes"]:
        entry = process["entry"]
        if entry not in nodes:
            continue
        container = layout.container_for(nodes[entry].path)
        port = graph.add_node(Node(
            "code", "cli_command", f"{process['kind']} {functions[entry]['name']}",
            f"cli:{container.name}:rattle:{title}:{functions[entry]['item']}", parent_id=container.id, path=nodes[entry].path,
            span_start_line=nodes[entry].span_start_line, span_end_line=nodes[entry].span_end_line,
            content_hash=content_hash(json.dumps(process, sort_keys=True)),
            attrs={"framework": "rattle", "handler": nodes[entry].qualified_name, "rad2v_process": process["id"]},
        ))
        graph.add_edge(container.id, port.id, "exposes")
        facts.entry_ports.append((port.id, nodes[entry].id))
        stats["processes"] += 1
