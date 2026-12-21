"""B6: the compiler's goal names against rad2v's names, and D06 (missing answer) against the compiler.

    python -m tests.p1_reconcile EVIDENCE VM_INPUTS FACTS.json STATUS.json OUT.json

1. Every ``error: `NAME` has goals that ...`` in the variant builds, with its `--> FILE:LINE`, is
   resolved the way `rad2v ingest` resolves it (the crate whose folder holds FILE, then NAME or the
   longest path that begins it) against the facts of the unedited corpus, and again against the
   facts of the edited program (the variant's edits as an in-memory overlay; nothing is run).
2. D06's prompts in the corpus are checked against the verdict build of their crate.
3. D06's prompts on the variants' edited code (recorded when the variants were chosen) are checked
   against the compiler's unanswered-goal errors for the same variant, both ways.
"""

import json
import os
import re
import sys

from rad2v import extract
from rad2v.workspace import Workspace

ERROR = re.compile(r"^error: `([^`]+)` has goals that (proofs/ doesn't answer|its tactic doesn't prove)\n\s*--> ([^:\n]+):(\d+)", re.M)


def read(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as file:
        return file.read()


def variant_texts(evidence):
    """Each variant's output; a run again with its script's options replaces the first."""
    found = {}
    for folder in ("variants", "variants-options"):
        base = os.path.join(evidence, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            found[int(name)] = (f"{folder}/{name}", read(os.path.join(base, name, "stderr.txt")))
    return found


def main():
    evidence, inputs, facts_path, status_path, out, rattle = sys.argv[1:7]
    with open(facts_path, encoding="utf-8") as file:
        facts = json.load(file)
    with open(status_path, encoding="utf-8") as file:
        status = json.load(file)
    with open(os.path.join(inputs, "variants.json"), encoding="utf-8") as file:
        chosen = {it["index"]: it for it in json.load(file)}
    crates = [it for it in facts["crates"] if it.get("origin", "project") == "project" and it["kind"] != "loose"]
    items = {(it["crate"], it["path"]): it for it in facts["items"] if it.get("origin", "project") == "project"}
    functions = {it["item"] for it in facts["functions"] if it.get("origin", "project") == "project"}

    def crate_of(file):
        best = None
        for crate in crates:
            package = crate["package"]
            if file.startswith(package + "/src/") and (best is None or len(package) > len(best["package"])):
                best = crate
        return best

    def program_folder(program):
        for base in ("tests/programs", "library", "tests/library"):
            if os.path.isfile(os.path.join(rattle, base, program, "BUILD.bazel")):
                return f"{base}/{program}"
        return None

    workspace = Workspace(rattle)
    edited_facts = {}
    # Read every program once, so that each edited copy below starts from parsed files.
    folders = sorted({program_folder(it["program"]) for it in chosen.values()} - {None})
    extract.Extraction(workspace, [workspace.full(it) for it in folders], jobs=0).run()

    def facts_of(index):
        """The edited program's own facts, library included."""
        if index not in edited_facts:
            folder = program_folder(chosen[index]["program"])
            found = extract.Extraction(workspace.edited(chosen[index]["edits"]), [workspace.full(folder)], jobs=0).run()
            edited_facts[index] = (
                [it for it in found["crates"] if it["kind"] != "loose"],
                {(it["crate"], it["path"]): it for it in found["items"]},
                {it["item"] for it in found["functions"]})
        return edited_facts[index]

    def resolve(name, file, crates_here, items_here, functions_here):
        best = None
        for crate in crates_here:
            package = crate["package"]
            if file.startswith(package + "/src/") and (best is None or len(package) > len(best["package"])):
                best = crate
        if best is None:
            return "no crate holds the file", None
        parts = name.split("-")
        for size in range(len(parts), 0, -1):
            hit = items_here.get((best["id"], "-".join(parts[:size])))
            if hit and hit["id"] in functions_here:
                return ("exact" if hit["path"] == name else "enclosing function (closure, or a trait method's part)"), hit
        return "unresolved", None

    # 1. Names.
    names = []
    for index, (folder, text) in sorted(variant_texts(evidence).items()):
        edited = set(chosen[index]["edits"])
        for found in ERROR.finditer(text):
            name, kind, file, line = found.group(1), found.group(2), found.group(3), int(found.group(4))
            crate = crate_of(file)
            resolution, item = "no crate holds the file", None
            if crate:
                parts = name.split("-")
                for size in range(len(parts), 0, -1):
                    hit = items.get((crate["id"], "-".join(parts[:size])))
                    if hit and hit["id"] in functions:
                        item = hit
                        break
                if item is None:
                    resolution = "unresolved"
                elif item["path"] == name:
                    resolution = "exact"
                else:
                    resolution = "enclosing function (closure, or a trait method's part)"
            edited_resolution, edited_item = resolve(name, file, *facts_of(index))
            same_file = bool(item) and item["file"] == file
            names.append({
                "variant": index, "run": folder, "name": name,
                "kind": "unanswered-goal" if "answer" in kind else "tactic-failed",
                "file": file, "line": line, "edited file": file in edited, "resolution": resolution,
                "item": item["id"] if item else None, "item line": item["line"] if item else None,
                "file agrees": same_file,
                # An edit moves lines, so the line agrees only where the file wasn't edited.
                "line agrees": bool(item) and same_file and item["line"] == line if file not in edited else None,
                "edited-facts resolution": edited_resolution, "edited-facts item": edited_item["id"] if edited_item else None,
                "edited-facts item line": edited_item["line"] if edited_item else None,
                "edited-facts line agrees": bool(edited_item) and edited_item["file"] == file and edited_item["line"] == line,
            })
    tally, edited_tally = {}, {}
    for it in names:
        tally[it["resolution"]] = tally.get(it["resolution"], 0) + 1
        edited_tally[it["edited-facts resolution"]] = edited_tally.get(it["edited-facts resolution"], 0) + 1
    resolved = [it for it in names if it["item"]]
    wrong_file = [it for it in resolved if not it["file agrees"]]
    checked_lines = [it for it in resolved if it["line agrees"] is not None]

    # 2. D06 in the corpus.
    crate_status = {it["crate"]: it for it in status["crate_status"]}
    corpus_d06 = []
    for prompt in facts["review_prompts"]:
        if prompt["rule"] != "D06":
            continue
        row = crate_status.get(prompt["crate"], {})
        corpus_d06.append({"crate": prompt["crate"], "subject": prompt["subject"], "file": prompt["file"],
                           "line": prompt["line"], "detail": prompt["detail"], "crate outcome": row.get("outcome"),
                           "compiler reports an unanswered goal": False if row.get("outcome") == "success" else None})

    # 3. D06 on the variants, both ways.
    def same(subject, name):
        return name == subject or name.startswith(subject + "-") or subject.startswith(name + "-")

    texts = variant_texts(evidence)
    pairs = []
    for index, it in sorted(chosen.items()):
        static = [p["subject"] for p in it["static_prompts"] if p["rule"] == "D06"]
        compiler = sorted({n["name"] for n in names if n["variant"] == index and n["kind"] == "unanswered-goal"})
        if not static and not compiler:
            continue
        pairs.append({
            "variant": index, "title": it["title"], "D06 subjects": static, "compiler unanswered": compiler,
            "D06 confirmed": [s for s in static if any(same(s, n) for n in compiler)],
            "D06 without a compiler error": [s for s in static if not any(same(s, n) for n in compiler)],
            "compiler error without D06": [n for n in compiler if not any(same(s, n) for s in static)],
            "first error": next((l for l in texts.get(index, ("", ""))[1].splitlines() if l.startswith("error")), "")[:200],
        })
    d06_total = sum(len(p["D06 subjects"]) for p in pairs)
    d06_false = sum(len(p["D06 without a compiler error"]) for p in pairs)
    compiler_total = sum(len(p["compiler unanswered"]) for p in pairs)
    compiler_missed = sum(len(p["compiler error without D06"]) for p in pairs)

    result = {
        "names": {"errors": len(names), "by resolution": tally, "resolved": len(resolved),
                  "resolved to a function in another file": len(wrong_file),
                  "lines checked (file not edited)": len(checked_lines),
                  "lines that agree": sum(bool(it["line agrees"]) for it in checked_lines),
                  "against the edited program's facts": {
                      "by resolution": edited_tally,
                      "resolved with the same file and line": sum(it["edited-facts line agrees"] for it in names)},
                  "rows": names},
        "corpus D06": {"prompts": len(corpus_d06),
                       "in a crate whose verdict build succeeded": sum(it["crate outcome"] == "success" for it in corpus_d06),
                       "rows": corpus_d06},
        "variant D06": {
            "D06 prompts on variants": d06_total, "confirmed by an unanswered-goal error": d06_total - d06_false,
            "D06 with no unanswered-goal error (false prompt rate numerator)": d06_false,
            "unanswered-goal errors": compiler_total,
            "unanswered-goal errors with no D06 (miss rate numerator)": compiler_missed,
            "rows": pairs},
    }
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=1, sort_keys=True, ensure_ascii=False)
    summary = {key: {k: v for k, v in value.items() if k != "rows"} for key, value in result.items()}
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
