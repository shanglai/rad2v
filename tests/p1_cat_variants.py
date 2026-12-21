"""H9: each variant of the standalone `cat`, read by rad2v as that edited copy's own verdict build.

    python -m tests.p1_cat_variants FIXTURE EVIDENCE_FOLDER VARIANTS.json OUT.json

For each variant: copy FIXTURE to a temporary folder, apply its edits, `rad2v extract` the copy, and
`rad2v ingest` the variant's captured build with its kind read as `verdict-build` (in memory; the
evidence files aren't changed). Every function of a variant that must fail has to come out as
something other than `verdict`.
"""

import json
import os
import shutil
import sys
import tempfile

from rad2v import extract, ingest


def main():
    fixture, evidence, variants_path, out = sys.argv[1:5]
    with open(variants_path, encoding="utf-8") as file:
        variants = json.load(file)
    rattle = None
    with open(os.path.join(fixture, "user.bazelrc"), encoding="utf-8") as file:
        for line in file:
            if "--override_module=rattle=" in line:
                rattle = os.path.normpath(os.path.join(fixture, line.split("=", 2)[2].strip()))
    rows = []
    for it in variants:
        folder = os.path.join(evidence, f"{it['index']:03d}")
        with tempfile.TemporaryDirectory() as scratch:
            copy = os.path.join(scratch, "cat")
            shutil.copytree(fixture, copy, ignore=shutil.ignore_patterns("bazel-*", "user.bazelrc"))
            for path, text in it["edits"].items():
                with open(os.path.join(copy, path), "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            facts = extract.extract([copy], rattle=rattle)
            found = ingest.Evidence(folder)
            for run in found.runs:
                run["about"] = {**run["about"], "kind": "verdict-build"}
            tables = ingest.Ingest(found, facts).run()
        statuses = {row["item"]: row["status"] for row in tables["proof_status"]}
        crate = tables["crate_status"][0] if tables["crate_status"] else {}
        must_fail = it["expected"] == "fails"
        rows.append({
            "index": it["index"], "title": it["title"], "expected": it["expected"],
            "build exit": found.runs[0]["about"].get("exit") if found.runs else None,
            "crate outcome": crate.get("outcome"), "detail": crate.get("detail"),
            "statuses": statuses,
            "reported as proved": sorted(item for item, status in statuses.items() if status == "verdict"),
            "as required": (not any(s == "verdict" for s in statuses.values())) if must_fail
            else all(s == "verdict" for s in statuses.values()),
        })
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        json.dump(rows, file, indent=1, ensure_ascii=False, sort_keys=True)
    for row in rows:
        print(row["index"], row["expected"], row["build exit"], row["crate outcome"], row["as required"],
              sorted(set(row["statuses"].values())), (row["detail"] or "")[:110])


if __name__ == "__main__":
    main()
