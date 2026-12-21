"""The process skeleton of an entry point: each step, its clauses, its two axes and its proof status.

    python -m rad2v.explain --facts out/facts.json [--status out/status.json] [--entry main]

No prose: every line is a fact with an id. `F…` ids are steps, `C…` are clauses and `P…` are proof
statuses. A wording by a language model cites those ids, and `rad2v.llm.check_citations` checks it.
"""

import argparse
import json
import sys


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def skeleton(facts, status=None, entry="main", crate=None):
    """[(id, text)] for the process of `entry` (an item's path) in `crate` (the first, if None)."""
    items = {it["id"]: it for it in facts["items"]}
    rows = {it["item"]: it for it in facts["functions"]}
    clauses = {}
    for it in facts["clauses"]:
        clauses.setdefault(it["item"], []).append(it)
    statuses = {it["item"]: it for it in (status or {}).get("proof_status", [])}
    processes = sorted(
        (it for it in facts["processes"] if items[it["item"]]["path"] == entry
         and (crate is None or it["crate"] == crate)),
        key=lambda it: it["id"],
    )
    if not processes:
        raise SystemExit(f"no process for {entry}")
    process = processes[0]
    steps = sorted((it for it in facts["process_steps"] if it["process"] == process["id"]), key=lambda it: it["position"])
    lines, clause_count, status_count = [], 0, 0
    for number, step in enumerate(steps, 1):
        item, row = items[step["item"]], rows[step["item"]]
        origin = item.get("origin", "project")
        where = f"{item['file']}:{item['line']}"
        lines.append((f"F{number}", f"step {number}, depth {step['depth']}: `{item['path']}` in {item['crate']} "
                      f"({origin}, {where}); claim {row['claim']}; behavior {row['behavior']}; "
                      f"io {row['io']}; deductions {', '.join(row['deductions']) or 'none'}"
                      + (f"; {step['note']}" if step["note"] else "")))
        if step["note"] == "repeat":
            continue
        for clause in sorted(clauses.get(row["contract_item"] or "", []), key=lambda it: it["position"]):
            clause_count += 1
            name = f" {clause['name']}" if clause["name"] else ""
            lines.append((f"C{clause_count}", f"of F{number}: {clause['kind']}{name} {{ {' '.join(clause['text'].split())} }} "
                          f"[{clause['id']}]"))
        if status is not None and origin == "project":
            found = statuses.get(step["item"])
            status_count += 1
            if found:
                source = f"{found['file']}:{found['line']}" if found["line"] else found["file"]
                lines.append((f"P{status_count}", f"of F{number}: proof status {found['status']}"
                              + (f" ({found['reason']})" if found["reason"] else "")
                              + (f"; evidence {source}, sha256 {found['sha256'][:12]}, exit {found['exit']}, "
                                 f"command `{found['command']}`" if found["file"] else "")
                              + (f"; {found['detail']}" if found["detail"] else "")))
            else:
                lines.append((f"P{status_count}", f"of F{number}: proof status not-run (no row)"))
        elif status is not None:
            status_count += 1
            lines.append((f"P{status_count}", f"of F{number}: no proof status: it is in Rattle's library, and "
                          "rad2v ingests the project's crates only"))
    return process, lines


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v.explain", description=__doc__.split("\n")[0])
    options.add_argument("--facts", required=True)
    options.add_argument("--status")
    options.add_argument("--entry", default="main")
    options.add_argument("--crate")
    given = options.parse_args(arguments)
    status = load(given.status) if given.status else None
    process, lines = skeleton(load(given.facts), status, given.entry, given.crate)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Process of {process['id']} ({process['entry_kind']}): {process['steps']} steps, "
          f"{process['external_calls']} calls outside what was read, {process['ambiguous_calls']} ambiguous")
    for ident, text in lines:
        print(f"[{ident}] {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
