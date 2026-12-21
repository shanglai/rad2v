"""C4: rad2v's facts for the standalone `cat` against its own facts for the in-repo `cat`.

    python -m tests.p1_compare IN_REPO.json STANDALONE.json [--crate tests/programs/cat]

Paths, crate ids and the library's prefix are normalized; every other difference is listed.
"""

import json
import sys

KEYS = {
    "items": ("path", "name", "kind", "line", "start", "end", "visibility", "marks", "panics", "ends", "io",
              "parameters", "result", "generics", "has_body", "module"),
    "clauses": ("position", "kind", "name", "text", "line", "start", "end"),
    "functions": ("has_contract", "contract_source", "functional", "spec_names", "answers", "answer_holes",
                  "answer_styles", "covered_by", "claim", "behavior", "deductions", "panics", "ends", "io"),
    "spec_references": ("name", "via", "status", "definition_name", "definition_line", "line"),
    "proof_answers": ("name", "line", "holes", "style", "kind", "target", "match"),
    "review_prompts": ("rule", "category", "subject", "line", "detail", "shown"),
    "process_steps": ("position", "depth", "claim", "behavior", "note"),
}


def normal(value, crate, package):
    if isinstance(value, str):
        value = value.replace("@rattle/rattle/", "")
        if value.startswith(crate + "|"):
            value = "CRATE|" + value[len(crate) + 1:]
        if package and value.startswith(package + "/"):
            value = value[len(package) + 1:]
        return value
    if isinstance(value, list):
        return [normal(it, crate, package) for it in value]
    return value


def rows(facts, table, crate, package):
    found = []
    for row in facts[table]:
        owner = row.get("crate")
        if table == "clauses":
            owner = row["item"].split("|")[0]
        if table == "process_steps":
            owner = row["process"].split("|")[0]
        if owner != crate:
            continue
        key = normal(row.get("item") or row.get("id") or row.get("owner") or row.get("subject") or row.get("process"), crate, package)
        if table == "spec_references":
            key = (normal(row["owner"], crate, package), row["name"])
        if table == "process_steps":
            key = (normal(row["process"], crate, package), row["position"])
        values = {name: normal(row.get(name), crate, package) for name in KEYS[table]}
        if "file" in row:
            values["file"] = normal(row["file"], crate, package)
        if "definition_file" in row:
            values["definition_file"] = normal(row["definition_file"], crate, package)
        if table == "process_steps":
            values["item"] = normal(row["item"], crate, package)
        found.append((json.dumps(key, ensure_ascii=False), values))
    return dict(found)


def compare(in_repo, standalone, crate="tests/programs/cat", package="tests/programs/cat"):
    report = {}
    for table in KEYS:
        a = rows(in_repo, table, crate, package)
        b = rows(standalone, table, ".", "")
        differences = []
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                differences.append({"key": key, "only in": "in-repo" if key in a else "standalone"})
                continue
            for name in sorted(set(a[key]) | set(b[key])):
                if a[key].get(name) != b[key].get(name):
                    differences.append({"key": key, "field": name, "in-repo": a[key].get(name), "standalone": b[key].get(name)})
        report[table] = {"in-repo rows": len(a), "standalone rows": len(b), "differences": differences}
    return report


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as file:
        in_repo = json.load(file)
    with open(sys.argv[2], encoding="utf-8") as file:
        standalone = json.load(file)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(compare(in_repo, standalone), ensure_ascii=False, indent=1))
