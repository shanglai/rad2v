"""P1's tables for B4 (per-function trials) and B5 (variants), read from captured evidence.

    python -m tests.p1_analyze EVIDENCE VM_INPUTS OUT.json

Reads only what `tests/vm/vm_runs.py` captured: `run.json`, `stdout.txt`, `stderr.txt`. Gives the same
output for the same evidence.
"""

import json
import os
import re
import statistics
import sys

NAMED = re.compile(r"^error: `([^`]+)` (has goals that|can't be proved|has no proof)", re.M)
ANY_NAMED = re.compile(r"^error: .*?`([^`]+)`", re.M)


def read(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as file:
        return file.read()


def runs(folder):
    if not os.path.isdir(folder):
        return []
    found = []
    for name in sorted(os.listdir(folder)):
        at = os.path.join(folder, name)
        if os.path.isfile(os.path.join(at, "run.json")):
            with open(os.path.join(at, "run.json"), encoding="utf-8") as file:
                found.append((name, at, json.load(file)))
    return found


def functions(evidence, inputs):
    with open(os.path.join(inputs, "functions.json"), encoding="utf-8") as file:
        chosen = json.load(file)
    rows, seconds = [], []
    for name, at, run in runs(os.path.join(evidence, "corpus", "functions")):
        text = read(at, "stdout.txt") + read(at, "stderr.txt")
        row = {"folder": name, "item": run.get("item"), "only": run.get("only"), "crate": run.get("crate_label"),
               "exit": run.get("exit"), "timed_out": run.get("timed_out"), "seconds": run.get("seconds"),
               "last_line": (text.strip().splitlines() or [""])[-1][:200]}
        rows.append(row)
        if run.get("item") and run.get("exit") is not None:
            seconds.append(run["seconds"])
    sample = [it for it in rows if it["item"]]
    controls = [it for it in rows if not it["item"]]
    collided = {it["item"] for it in chosen["sample"] if it["collides_with"]}
    total = sum(seconds)
    return {
        "sampled": len(chosen["sample"]),
        "run": len(sample),
        "exit 0": sum(it["exit"] == 0 for it in sample),
        "exit not 0": sum(it["exit"] not in (0, None) for it in sample),
        "timed out": sum(bool(it["timed_out"]) for it in sample),
        "colliding prefixes sampled": sorted(collided),
        "colliding prefix runs": [it for it in sample if it["item"] in collided],
        "seconds": {"total": round(total, 1), "median": round(statistics.median(seconds), 2) if seconds else None,
                    "max": max(seconds) if seconds else None, "min": min(seconds) if seconds else None},
        "extrapolated to 2179 functions, one at a time, hours": round(total / max(len(seconds), 1) * 2179 / 3600, 2),
        "controls": controls,
        "rows": rows,
    }


def variant_rows(evidence, chosen, folder):
    rows = []
    for name, at, run in runs(os.path.join(evidence, folder)):
        index = int(name)
        it = chosen[index]
        text = read(at, "stderr.txt") + read(at, "stdout.txt")
        exit_status = run.get("exit")
        outcome = "skipped" if run.get("skipped") else "timed out" if run.get("timed_out") else \
            "passes" if exit_status == 0 else "fails"
        reasons = it.get("reasons") or []
        named = sorted({n for n, _ in NAMED.findall(text)})
        mentioned = sorted(set(ANY_NAMED.findall(text)))
        rows.append({
            "index": index, "group": it["group"], "expected": it["expected"], "program": it["program"],
            "title": it["title"], "category": it["category"], "outcome": outcome, "exit": exit_status,
            "seconds": run.get("seconds"),
            "as expected": (outcome == "fails") == (it["expected"] == "fails") if outcome in ("passes", "fails") else None,
            "reasons found": [r for r in reasons if r in text], "reasons": reasons,
            "names a function": bool(named), "named": named[:5], "an error names an item": bool(mentioned),
            "mentioned": mentioned[:5], "folder": folder,
            "first error": next((line[:240] for line in text.splitlines() if line.startswith("error")), ""),
        })
    return rows


def tabulate(rows, chosen):
    table = {}
    for group in ("flagged", "must-fail", "control"):
        part = [it for it in rows if it["group"] == group]
        decided = [it for it in part if it["outcome"] in ("passes", "fails")]
        table[group] = {
            "chosen": sum(1 for it in chosen.values() if it["group"] == group),
            "run": len(part),
            "fail": sum(it["outcome"] == "fails" for it in part),
            "pass": sum(it["outcome"] == "passes" for it in part),
            "timed out or skipped": sum(it["outcome"] in ("timed out", "skipped") for it in part),
            "as expected": sum(bool(it["as expected"]) for it in decided),
            "failing and naming a function (has goals / can't be proved)": sum(
                it["outcome"] == "fails" and it["names a function"] for it in part),
            "failing with an error that names an item in backticks": sum(
                it["outcome"] == "fails" and it["an error names an item"] for it in part),
            "failing with every expected reason in the output": sum(
                it["outcome"] == "fails" and bool(it["reasons"]) and len(it["reasons found"]) == len(it["reasons"]) for it in part),
            "failing with expected reasons": sum(it["outcome"] == "fails" and bool(it["reasons"]) for it in part),
        }
    return table


def variants(evidence, inputs):
    with open(os.path.join(inputs, "variants.json"), encoding="utf-8") as file:
        chosen = {it["index"]: it for it in json.load(file)}
    first = variant_rows(evidence, chosen, "variants")
    # Variants that their script checks with other options, run again with those options.
    again = {it["index"]: it for it in variant_rows(evidence, chosen, "variants-options")}
    corrected = [again.get(it["index"], it) for it in first]
    return {"table as first run": tabulate(first, chosen), "table with the scripts' options": tabulate(corrected, chosen),
            "rerun": sorted(again), "rows": first, "rerun rows": list(again.values())}


def main():
    evidence, inputs, out = sys.argv[1:4]
    result = {"functions": functions(evidence, inputs), "variants": variants(evidence, inputs)}
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=1, sort_keys=True, ensure_ascii=False)
    print(json.dumps({"functions": {k: v for k, v in result["functions"].items() if k not in ("rows", "controls", "colliding prefix runs")},
                      "variants": {k: v for k, v in result["variants"].items() if k.startswith("table") or k == "rerun"}}, indent=1))


if __name__ == "__main__":
    main()
