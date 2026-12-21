"""Writes the plain data files that P1's VM runs need, from the laptop's facts and P0's replay.

    python -m tests.p1_prepare RATTLE FACTS.json G4.json OUT_FOLDER

- `crates.json`: one Bazel label per corpus crate, the target whose build is its verdict.
- `functions.json`: B4's sample of 100 functions (seed 987654), each with its `--only` prefix, and the
  corpus's prefix collisions.
- `variants.json`: B5's variants: the 16 must-fail ones that raised a static review prompt in P0,
  then 60 must-fail and 20 controls drawn with seed 987654, stratified by P0's edit categories. Each
  carries its edits as whole file texts, and Rattle's expected first-error text.
"""

import collections
import json
import os
import random
import sys

from .gates import g4_variants

SEED = 987654


def label(crate):
    return f"//{crate['package']}:{crate['name']}"


def crates(facts):
    found = []
    for it in sorted(facts["crates"], key=lambda it: it["id"]):
        if it["origin"] != "project" or it["kind"] == "loose":
            continue
        found.append({"crate": it["id"], "label": label(it), "proved": it["proved"], "kind": it["kind"],
                      "axioms": it["axioms"], "unproved": it["unproved"] + it["unproved_tests"]})
    return found


def collisions(facts):
    """Within each crate, the function paths that are a prefix of another function's path: `--only`
    matches by `starts_with`, so such a name also selects the others.
    """
    by_crate = collections.defaultdict(set)
    for it in facts["items"]:
        if it["origin"] == "project" and it["kind"] in ("fn", "async fn", "asm fn") and not it["crate"].startswith("loose:"):
            by_crate[it["crate"]].add(it["path"])
    found = {}
    for crate, paths in by_crate.items():
        ordered = sorted(paths)
        for index, path in enumerate(ordered):
            others = []
            for later in ordered[index + 1:]:
                if not later.startswith(path):
                    break
                others.append(later)
            if others:
                found[f"{crate}|{path}"] = others
    return found, sum(len(it) for it in by_crate.values())


def functions(facts, colliding):
    rows = {it["item"]: it for it in facts["functions"]}
    labels = {it["id"]: label(it) for it in facts["crates"]}
    pool = sorted(
        it["id"] for it in facts["items"]
        if it["origin"] == "project" and it["kind"] in ("fn", "async fn", "asm fn") and it["has_body"]
        and not it["crate"].startswith("loose:") and rows[it["id"]]["claim"] != "none"
        and not it["in_macro"]
    )
    items = {it["id"]: it for it in facts["items"]}
    chosen = random.Random(SEED).sample(pool, 100)
    return [{
        "item": it, "crate": items[it]["crate"], "label": labels[items[it]["crate"]],
        "only": items[it]["path"], "collides_with": colliding.get(it.split("#")[0], []),
        "claim": rows[it]["claim"], "behavior": rows[it]["behavior"],
        "answers": rows[it]["answers"], "covered_by": rows[it]["covered_by"],
    } for it in chosen]


def variants(root, g4):
    found = g4_variants(root)
    rows = g4["rows"]
    if len(found) != len(rows) or any((a.script, a.title) != (b["script"], b["title"]) for a, b in zip(found, rows)):
        raise SystemExit("P0's g4 rows don't match the replay")
    replayed = [(index, it, rows[index]) for index, it in enumerate(found) if it.problem is None]
    flagged = [entry for entry in replayed if entry[1].expected == "fails" and entry[2].get("flags")]
    chance = random.Random(SEED)

    def stratified(pool, count):
        groups = collections.defaultdict(list)
        for entry in pool:
            groups[" + ".join(entry[2]["touched"])].append(entry)
        # Each category gets a share by its size, at least one, largest remainders first.
        total, chosen = len(pool), []
        quotas = {name: max(1, count * len(it) // total) for name, it in groups.items()}
        while sum(quotas.values()) > count:
            largest = max(quotas, key=lambda name: (quotas[name], name))
            quotas[largest] -= 1
        rest = sorted(groups, key=lambda name: (-(count * len(groups[name]) % total), name))
        while sum(quotas.values()) < count:
            for name in rest:
                if sum(quotas.values()) < count and quotas[name] < len(groups[name]):
                    quotas[name] += 1
        for name in sorted(groups):
            chosen += chance.sample(groups[name], min(quotas[name], len(groups[name])))
        return chosen

    taken = {entry[0] for entry in flagged}
    must_fail = stratified([e for e in replayed if e[1].expected == "fails" and e[0] not in taken], 60)
    controls = stratified([e for e in replayed if e[1].expected == "proves"], 20)
    out = []
    for group, entries in (("flagged", flagged), ("must-fail", must_fail), ("control", controls)):
        for index, it, row in sorted(entries, key=lambda e: e[0]):
            out.append({
                "index": index, "group": group, "script": it.script, "program": it.program,
                "title": it.title, "expected": it.expected, "reasons": it.reasons,
                "category": " + ".join(row["touched"]), "static_prompts": row.get("flags", []),
                "static_status_changed": row.get("changed", 0), "edits": it.edits,
            })
    return out


def cat_variants(root):
    """`cat`'s own variants (not `cat/vectored`'s), with paths inside the standalone module."""
    base = "tests/programs/cat/"
    found = []
    for index, it in enumerate(g4_variants(root)):
        if it.program.split("/")[-1] == "cat" and it.program.rstrip("/").endswith("cat") and "vectored" not in it.program:
            found.append({
                "index": index, "title": it.title, "expected": it.expected, "reasons": it.reasons,
                "problem": it.problem,
                "edits": {path[len(base):]: text for path, text in it.edits.items() if path.startswith(base)},
                "outside": sorted(path for path in it.edits if not path.startswith(base)),
            })
    return found


def main():
    root, facts_path, g4_path, out = sys.argv[1:5]
    with open(facts_path, encoding="utf-8") as file:
        facts = json.load(file)
    with open(g4_path, encoding="utf-8") as file:
        g4 = json.load(file)
    os.makedirs(out, exist_ok=True)
    colliding, total = collisions(facts)
    written = {
        "crates.json": crates(facts),
        "functions.json": {"sample": functions(facts, colliding), "colliding_names": len(colliding),
                           "named_functions": total, "collisions": colliding},
        "variants.json": variants(os.path.abspath(root), g4),
        "cat_variants.json": cat_variants(os.path.abspath(root)),
    }
    for name, value in written.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as file:
            json.dump(value, file, ensure_ascii=False, indent=1, sort_keys=True)
    print(json.dumps({
        "crates": len(written["crates.json"]),
        "functions": len(written["functions.json"]["sample"]),
        "sample crates": len({it["crate"] for it in written["functions.json"]["sample"]}),
        "colliding names": len(colliding), "named functions": total,
        "sample colliding": sum(bool(it["collides_with"]) for it in written["functions.json"]["sample"]),
        "variants": collections.Counter(it["group"] for it in written["variants.json"]),
        "cat variants": [(it["index"], it["expected"], it["title"], it["problem"], it["outside"]) for it in written["cat_variants.json"]],
        "variant categories": collections.Counter(it["group"] + ": " + it["category"] for it in written["variants.json"]),
    }, indent=1, default=str))


if __name__ == "__main__":
    main()
