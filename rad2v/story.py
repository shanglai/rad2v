"""The story of a project: what it is, what it promises, how it works, what is proved.

    python -m rad2v story PROJECT --evidence FOLDER --out FOLDER [--llm anthropic,google]

Writes, into OUT:
- `STORY.md`: the deterministic story, from templates only. Every sentence ends with the ids of
  the facts it words, and every id is in `story.json` and in the fact index at the end.
- `story.json`: every fact (id, kind, template, original text, reading, source or evidence), and
  the story's sections, which the viewer shows.
- `index.html`: a read-only viewer of `story.json`, one self-contained file (`rad2v.viewer`).
- `STORY.llm.<provider>.md` (with `--llm`): the same story with model-worded readings of
  definitions and clause bodies, and an overview per entry point, each checked (`rad2v.wording`).

PROJECT is a folder with one or more crates. The crates that its crates depend on in the same
workspace are read too, as dependencies: the story's steps go into them, but the story is about
PROJECT's crates. No model is used unless `--llm` is given, and no model decides a status.
"""

import argparse
import json
import os
import re
import sys

from . import __version__, ingest, meaning, metrics
from . import templates as tpl
from .extract import Extraction, discover, label_package
from .workspace import Workspace, find_rattle, find_workspace

ENTRY_KINDS = ("main", "pub fn")
PREFIXES = {
    "comment": "A", "clause": "C", "mark": "M", "definition": "D", "status": "S", "function": "F",
    "derived": "R", "crate": "K", "rule": "G",
}
EVIDENCE_LINE = re.compile(r"\[([A-Z]\d+(?:, [A-Z]\d+)*)\]$")


def short(text, limit=160):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def dependency_folders(workspace, project):
    """The packages of the crates that PROJECT's crates depend on, in the same workspace and not
    in Rattle's library, followed to the end. Sorted."""
    project = workspace.relative(project)
    seen, waiting, found = set(), [project], []
    while waiting:
        folder = waiting.pop(0)
        crates, _ = discover(workspace, [folder], top_only=folder != project)
        for crate in crates:
            for label in crate["deps"]:
                if label.startswith("@") and not label.startswith("@//"):
                    continue
                package, _ = label_package(label, crate["package"], workspace)
                if package.startswith("@") or package.startswith("library/") or package == "library":
                    continue
                inside_project = project in (".", "") or package == project or package.startswith(project + "/")
                if package in seen or inside_project:
                    continue
                seen.add(package)
                if workspace.is_file(f"{package}/BUILD.bazel"):
                    found.append(package)
                    waiting.append(package)
    return sorted(found)


class Story:
    def __init__(self, extraction, facts, status, project):
        self.extraction, self.workspace, self.data = extraction, extraction.workspace, facts
        self.status = status or {}
        self.project = self.workspace.relative(project)
        prefix = "" if self.project in (".", "") else self.project + "/"
        self.crates = {it["id"]: it for it in facts["crates"]}
        self.scope = sorted(it["id"] for it in facts["crates"] if it["origin"] == "project"
                            and (not prefix or (it["package"] + "/").startswith(prefix)))
        self.items = {it["id"]: it for it in facts["items"]}
        self.rows = {it["item"]: it for it in facts["functions"]}
        self.clauses = {}
        for it in facts["clauses"]:
            self.clauses.setdefault(it["item"], []).append(it)
        self.calls = {}
        for it in sorted(facts["calls"], key=lambda it: (it["caller"], it["position"])):
            self.calls.setdefault(it["caller"], []).append(it)
        self.proof = {it["item"]: it for it in self.status.get("proof_status", [])}
        self.crate_status = {it["crate"]: it for it in self.status.get("crate_status", [])}
        self.named = [it for it in self.status.get("named_errors", []) if it["crate"] in self.scope]
        self.runs = {it["id"]: it for it in self.status.get("runs", [])}
        self.counters, self.facts, self.keys = {}, [], {}
        self.sections = []
        self.functions = sorted((it for it in facts["functions"] if it["crate"] in self.scope),
                                key=lambda it: (it["crate"], self.items[it["item"]]["file"], self.items[it["item"]]["line"], it["item"]))
        self.processes = sorted((it for it in facts["processes"] if it["crate"] in self.scope and it["entry_kind"] in ENTRY_KINDS),
                                key=lambda it: (it["crate"], it["entry_kind"] != "main", self.items[it["item"]]["path"]))
        self.steps, self.all_steps = {}, {}
        for it in sorted(facts["process_steps"], key=lambda it: (it["process"], it["position"])):
            self.all_steps.setdefault(it["process"], []).append(it)
        for process, steps in self.all_steps.items():
            # Like a library step, a dependency's step shows its contract, not its inside.
            kept, below = [], None
            for step in steps:
                if below is not None and step["depth"] > below:
                    continue
                below = None
                kept.append(step)
                crate = self.items[step["item"]]["crate"]
                if self.crates[crate]["origin"] == "project" and crate not in self.scope and step["note"] != "repeat":
                    below = step["depth"]
            self.steps[process] = kept
        self.read_meaning()

    # Facts

    def fact(self, group, key, kind, template, reading, **extra):
        """The id of the fact with this key, made on first use. Ids are numbered by first use."""
        if key in self.keys:
            return self.keys[key]
        prefix = PREFIXES[group]
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        ident = f"{prefix}{self.counters[prefix]}"
        self.keys[key] = ident
        row = {"id": ident, "key": key, "kind": kind, "template": template, "reading": reading}
        row.update(extra)
        self.facts.append(row)
        return ident

    def read_meaning(self):
        items = [it for it in self.data["items"] if it["crate"] in self.scope]
        files = sorted({it["path"] for it in self.data["files"] if it["crate"] in self.scope and it["path"].endswith((".rt", ".rs"))})
        self.comments = []
        for path in files:
            self.comments += meaning.rt_comments(self.workspace, path, items)
        self.clause_definitions, objects = meaning.clause_definitions(self.extraction, set(self.scope) | self.step_crates())
        self.definitions = {}
        roots = []
        for it in self.clause_definitions.values():
            roots += [key for key in it if key not in roots]
        merged = meaning.Definitions(self.workspace, None)
        for crate in sorted(objects):
            for key, row in sorted(objects[crate].found.items()):
                merged.found.setdefault(key, row)
        # Unfolding adds definitions through each crate's own names.
        order = []
        for crate in sorted(objects):
            own = [key for key in roots if key in objects[crate].found]
            for key, depth, cut in objects[crate].unfold(own):
                merged.found.setdefault(key, objects[crate].found[key])
                if all(key != it[0] for it in order):
                    order.append((key, depth, cut))
        self.definition_order = order
        self.definitions = merged.found
        antt_files = sorted({it["file"] for it in self.definitions.values() if not it["logic"]}
                            | {it["file"] for it in self.data["spec_definitions"] if it["crate"] in self.scope})
        for path in antt_files:
            self.comments += meaning.antt_comments(self.workspace, path)
        names = sorted({self.crates[it]["name"] for it in self.scope})
        self.readme = meaning.readme(self.workspace, self.workspace.full(self.project), names)

    def step_crates(self):
        found = set()
        for process in self.processes:
            for step in self.steps.get(process["id"], []):
                found.add(self.items[step["item"]]["crate"])
        return {it for it in found if self.crates[it]["origin"] == "project"}

    # Helpers that make facts

    def name(self, item):
        return self.items[item]["path"]

    def where(self, item):
        it = self.items[item]
        return f"{it['file']}:{it['line']}"

    def origin(self, item):
        crate = self.items[item]["crate"]
        if self.crates[crate]["origin"] == "library":
            return "library"
        return "project" if crate in self.scope else "dependency"

    def function_fact(self, item):
        it = self.items[item]
        reading = tpl.render("function.where", name=it["path"], kind=it["kind"], crate=it["crate"], file=it["file"], line=it["line"])
        return self.fact("function", f"function:{item}", tpl.DERIVED, "function.where", reading,
                         subject=item, source={"file": it["file"], "line": it["line"]}, rule="extract.items",
                         origin=self.origin(item))

    def comment_fact(self, comment):
        if comment["form"] == "//!":
            template, fields = "comment.module", {}
        elif comment["form"] == "///":
            template, fields = "comment.item", {"name": self.name(comment["target"]) if comment["scope"] == "item" else comment["file"]}
        elif comment["scope"] == "definition":
            template, fields = "comment.definition", {"name": comment["target"].split("#", 1)[1]}
        elif comment["form"] == "README":
            template, fields = "comment.readme", {}
        else:
            template, fields = "comment.file", {"file": comment["file"]}
        reading = tpl.render(template, text=comment["text"], **fields)
        return self.fact("comment", f"comment:{comment['file']}:{comment['line']}", tpl.COMMENT, template, reading,
                         subject=comment["target"], original=comment["text"],
                         source={"file": comment["file"], "line": comment["line"], "end_line": comment["end_line"]},
                         form=comment["form"])

    def comments_of(self, target):
        return [it for it in self.comments if it["target"] == target or target in it.get("covers", ())]

    def clause_fact(self, clause):
        ident, reading = tpl.clause_sentence(clause["kind"], clause["text"], clause["name"] or "")
        item = self.items[clause["item"]]
        return self.fact("clause", f"clause:{clause['id']}", tpl.CONTRACT, ident, reading, subject=clause["item"],
                         original=" ".join(clause["text"].split()), clause_kind=clause["kind"],
                         source={"file": item["file"], "line": clause["line"]},
                         definitions=[self.definition_fact(key) for key in self.clause_definitions.get(clause["id"], [])])

    def definition_fact(self, key):
        row = self.definitions[key]
        depth = next((d for k, d, _ in self.definition_order if k == key), None)
        if row["logic"]:
            reading = tpl.render("definition.logic", name=row["name"], file=row["file"], line=row["line"])
            template = "definition.logic"
        else:
            reading = tpl.render("definition", name=row["name"], file=row["file"], line=row["line"], depth=depth)
            template = "definition"
        return self.fact("definition", f"definition:{key}", tpl.CONTRACT, template, reading, subject=key,
                         original=row["text"], source={"file": row["file"], "line": row["line"]}, depth=depth,
                         logic=row["logic"], cut=next((c for k, _, c in self.definition_order if k == key), ""))

    def mark_fact(self, item, mark):
        reading = tpl.render(f"mark.{mark}", name=self.name(item))
        return self.fact("mark", f"mark:{item}:{mark}", tpl.CONTRACT, f"mark.{mark}", reading, subject=item,
                         original=f"#[{mark}]", source={"file": self.items[item]["file"], "line": self.items[item]["line"]})

    def crate_mark_fact(self, crate, mark):
        root = self.crates[crate]["root"]
        reading = tpl.render(f"crate_mark.{mark}", crate=crate)
        return self.fact("mark", f"crate_mark:{crate}:{mark}", tpl.CONTRACT, f"crate_mark.{mark}", reading, subject=crate,
                         original=f"#![{mark}]", source={"file": root, "line": None})

    def axis_facts(self, item):
        row, name = self.rows[item], self.name(item)
        found = []
        claim = f"claim.{row['claim']}"
        fields = {"name": name}
        if row["claim"] == "none":
            crate = self.crates[row["crate"]]
            fields["reason"] = ("its crate's rule has `proved = False`" if not crate["proved"] else
                                "its module is in the rule's `unproved` list" if "unproved-module" in row["deductions"] else
                                "it is in a file of no crate")
        found.append(self.fact("derived", f"claim:{item}", tpl.DERIVED, claim, tpl.render(claim, **fields), subject=item,
                               rule=claim, value=row["claim"], rule_text=metrics.CLAIMS[row["claim"]]))
        behavior = f"behavior.{row['behavior']}"
        found.append(self.fact("derived", f"behavior:{item}", tpl.DERIVED, behavior, tpl.render(behavior, name=name),
                               subject=item, rule=behavior, value=row["behavior"], rule_text=metrics.BEHAVIORS[row["behavior"]],
                               panics=row["panics"], ends=row["ends"]))
        io = f"io.{row['io']}"
        found.append(self.fact("derived", f"io:{item}", tpl.DERIVED, io, tpl.render(io, name=name), subject=item, rule=io,
                               value=row["io"]))
        return found

    def deduction_facts(self, item):
        found = []
        for deduction in self.rows[item]["deductions"]:
            meaning_text = metrics.DEDUCTIONS[deduction].rstrip(".")
            meaning_text = meaning_text[0].lower() + meaning_text[1:]
            reading = tpl.render("deduction", name=self.name(item), deduction=deduction, meaning=meaning_text)
            found.append(self.fact("derived", f"deduction:{item}:{deduction}", tpl.DERIVED, "deduction", reading,
                                   subject=item, rule=f"deduction.{deduction}", value=deduction))
        return found

    def call_facts(self, item):
        found = []
        for call in self.calls.get(item, []):
            key = f"call:{item}:{call['position']}"
            caller = self.name(item)
            resolution = call["resolution"]
            options = call.get("options") or []
            if call["target"]:
                how = {"resolved": "resolved", "by name": "by-name", "by type": "by-type"}.get(resolution, resolution.replace(" ", "-"))
                reading = tpl.render("call.resolved", caller=caller, target=self.name(call["target"]), how=how)
                template = "call.resolved"
            elif resolution == "ambiguous":
                listed = ", ".join(f"`{self.name(it)}` ({self.items[it]['crate']})" for it in options[:8]) or "not listed"
                if len(options) > 8:
                    listed += f", and {len(options) - 8} more (all in `story.json`)"
                template = "call.ambiguous.one" if call["candidates"] == 1 else "call.ambiguous"
                reading = tpl.render(template, caller=caller, name=call["name"], count=call["candidates"], candidates=listed)
            elif resolution == "external":
                reading = tpl.render("call.external", caller=caller, name=call["name"])
                template = "call.external"
            else:
                reading = tpl.render("call.other", caller=caller, name=call["name"], how=resolution.replace(" ", "-").replace(":", ""))
                template = "call.other"
            found.append((call, self.fact("derived", key, tpl.DERIVED, template, reading, subject=item, rule=f"call.{resolution}",
                                          target=call["target"], options=options, name=call["name"], value=resolution,
                                          source={"file": self.items[item]["file"], "line": call["line"]})))
        return found

    def status_fact(self, item):
        """The function's status, as a fact with its evidence line; None for none."""
        origin = self.origin(item)
        name = self.name(item)
        if origin == "library":
            return self.fact("status", f"status:{item}", tpl.STATUS, "status.library", tpl.render("status.library", name=name),
                             subject=item, value="library",
                             evidence=tpl.render("evidence.none", reason="rad2v does not ingest the proof status of Rattle's library"))
        row = self.proof.get(item)
        if row is None:
            reading = tpl.render("status.not-run", name=name, reason="no evidence folder was given" if not self.status else "the evidence has no row for it")
            return self.fact("status", f"status:{item}", tpl.STATUS, "status.not-run", reading, subject=item, value="not-run",
                             evidence=tpl.render("evidence.none", reason="no evidence folder was given" if not self.status else "the evidence has no row for it"))
        value = row["status"]
        fields = {"name": name, "crate": row["crate"]}
        if value == "not-run":
            fields["reason"] = row["reason"]
        reading = tpl.render(f"status.{value}", **fields)
        if origin == "dependency":
            reading = tpl.render("status.dependency", name=name, crate=row["crate"]) + " " + reading
        evidence = None
        if row["file"]:
            at = f", line {row['line']}" if row["line"] else ""
            evidence = tpl.render("evidence", file=row["file"], at=at, sha=row["sha256"][:12], command=short(row["command"] or "", 400),
                                  exit=row["exit"])
            if row["place"]:
                evidence += " " + tpl.render("evidence.place", place=row["place"], name=name, file=self.items[item]["file"],
                                             line=self.items[item]["line"])
        else:
            evidence = tpl.render("evidence.none", reason=(row.get("reason") or "the ingest found no evidence file for it").rstrip("."))
        return self.fact("status", f"status:{item}", tpl.STATUS, f"status.{value}", reading, subject=item, value=value,
                         evidence=evidence, evidence_row={k: row[k] for k in ("run", "file", "sha256", "line", "detail", "place", "exit", "command")},
                         grain="crate" if value in ("verdict", "build-failed") else "function", origin=origin)

    def crate_status_fact(self, crate):
        row = self.crate_status.get(crate)
        if row is None:
            reading = tpl.render("crate_status.not-run", crate=crate, detail="no evidence folder was given")
            return self.fact("status", f"crate_status:{crate}", tpl.STATUS, "crate_status.not-run", reading, subject=crate, value="not-run",
                             evidence=tpl.render("evidence.none", reason="no evidence folder was given"))
        outcome = row["outcome"]
        template = {"success": "crate_status.success", "incompatible": "crate_status.incompatible",
                    "not-run": "crate_status.not-run", "unknown": "crate_status.unknown"}.get(outcome, "crate_status.failed")
        if outcome == "success" and not row["proved"]:
            template = "crate_status.not-run"
        reading = tpl.render(template, crate=crate, detail=short(row["detail"] or outcome, 300))
        evidence = None
        if row["file"]:
            run = self.runs.get(row["run"], {})
            command = " ".join(run.get("command") or [])
            at = f", line {row['line']}" if row["line"] else ""
            evidence = tpl.render("evidence", file=row["file"], at=at, sha=row["sha256"][:12], command=short(command, 400),
                                  exit=run.get("exit"))
        else:
            evidence = tpl.render("evidence.none", reason=(row["detail"] or "the ingest found no evidence file for it").rstrip("."))
        return self.fact("status", f"crate_status:{crate}", tpl.STATUS, template, reading, subject=crate, value=outcome,
                         evidence=evidence, evidence_row={k: row[k] for k in ("run", "file", "sha256", "line", "detail", "place")})

    def rule_fact(self, key, text, source):
        return self.fact("rule", f"rule:{key}", tpl.DERIVED, "rule", text, subject=key, rule=key, source={"file": source, "line": None})

    # Writing

    def say(self, text, ids, kind="sentence"):
        ids = [it for it in ids if it]
        self.current["lines"].append({"type": kind, "text": text, "ids": list(dict.fromkeys(ids))})

    def block(self, text, ids, language="antt"):
        self.current["lines"].append({"type": "code", "text": text, "ids": ids, "language": language})

    def heading(self, text, level=3, anchor=None):
        self.current["lines"].append({"type": "heading", "text": text, "level": level, "anchor": anchor})

    def section(self, title):
        self.current = {"title": title, "lines": []}
        self.sections.append(self.current)

    def run(self):
        self.section("1. What this is")
        self.what_this_is()
        self.section("2. What it promises")
        self.what_it_promises()
        self.section("3. How it works")
        self.how_it_works()
        self.section("4. What is proved, assumed, or unknown")
        self.what_is_proved()
        self.section("5. Where to look")
        self.where_to_look()
        self.section("6. How to read this")
        self.how_to_read()
        return self

    def what_this_is(self):
        if self.readme and self.readme["paragraphs"]:
            for it in self.readme["paragraphs"]:
                self.say(self.facts_reading(self.comment_fact(it)), [self.keys[f"comment:{it['file']}:{it['line']}"]])
            if self.readme["left_out"]:
                self.say(f"{self.readme['left_out']} more paragraph(s) of `{self.readme['file']}` name a crate of the project and are left out here.",
                         [self.rule_fact("readme.limit", f"rad2v quotes at most {meaning.README_PARAGRAPHS} README paragraphs.", "rad2v/meaning.py")])
        else:
            ident = self.fact("derived", "no-readme", tpl.DERIVED, "comment.no_readme", tpl.render("comment.no_readme"), rule="meaning.readme")
            self.say(tpl.render("comment.no_readme"), [ident])
        own = {it["path"] for it in self.data["files"] if it["crate"] in self.scope}
        own |= {it["file"] for it in self.data["spec_definitions"] if it["crate"] in self.scope}
        for it in sorted(self.comments, key=lambda it: (it["file"], it["line"])):
            if it["scope"] in ("module", "file") and it["file"] in own:
                ident = self.comment_fact(it)
                self.say(self.facts_reading(ident) + f" (`{it['file']}:{it['line']}`)", [ident])
        entries = [f"`{self.name(it['item'])}` ({it['crate']})" for it in self.processes]
        functions = len(self.functions)
        size = tpl.render("size.project", crates=len(self.scope), functions=functions, entries=len(self.processes),
                          entry_list=", ".join(entries) or "none")
        size_id = self.fact("derived", "size", tpl.DERIVED, "size.project", size, rule="extract.items",
                            value={"crates": len(self.scope), "functions": functions, "entries": len(self.processes)})
        self.say(size, [size_id])
        for crate in self.scope:
            row = self.crates[crate]
            count = sum(1 for it in self.functions if it["crate"] == crate)
            reading = tpl.render("crate.kind", crate=crate, kind=row["kind"], root=row["root"] or "none", functions=count)
            self.say(reading, [self.fact("crate", f"crate:{crate}", tpl.DERIVED, "crate.kind", reading, subject=crate,
                                         rule="extract.crates", source={"file": row["root"], "line": None})])
        tests = [it for it in self.data["processes"] if it["crate"] in self.scope and it["entry_kind"] == "test"]
        if tests:
            text = f"The project has {len(tests)} test(s); the story follows its entry points, not its tests."
            self.say(text, [self.rule_fact("story.tests", "The story's processes start at `main` and at a library's public functions.", "rad2v/story.py")])

    def facts_reading(self, ident):
        return next(it["reading"] for it in self.facts if it["id"] == ident)

    def contract_lines(self, item, with_definitions=True):
        """Marks, the source of the contract, each clause, and the definitions each one names."""
        it, row = self.items[item], self.rows[item]
        crate = self.crates[it["crate"]]
        for mark in crate.get("marks", []):
            if mark in ("never_panics", "total"):
                ident = self.crate_mark_fact(it["crate"], mark)
                self.say(self.facts_reading(ident), [ident])
        for mark in it["marks"]:
            ident = self.mark_fact(item, mark)
            self.say(self.facts_reading(ident), [ident])
        holder = row["contract_item"]
        if row["contract_source"] in ("trait", "trait without clauses") and holder:
            template = "contract.from_trait" if row["contract_source"] == "trait" else "contract.trait_without_clauses"
            reading = tpl.render(template, name=self.name(item), holder=self.name(holder), crate=self.items[holder]["crate"])
            ident = self.fact("mark", f"contract_source:{item}", tpl.CONTRACT, template, reading, subject=item,
                              source={"file": self.items[holder]["file"], "line": self.items[holder]["line"]})
            self.say(reading, [ident])
        clauses = sorted(self.clauses.get(holder or "", []), key=lambda it: it["position"])
        if not clauses and not it["marks"]:
            reading = tpl.render("contract.nothing", name=self.name(item))
            self.say(reading, [self.fact("mark", f"nothing:{item}", tpl.CONTRACT, "contract.nothing", reading, subject=item,
                                         source={"file": it["file"], "line": it["line"]})])
        for clause in clauses:
            ident = self.clause_fact(clause)
            self.say(self.facts_reading(ident), [ident])
            definitions = self.clause_definitions.get(clause["id"], [])
            if definitions and with_definitions:
                named = ", ".join(f"`{self.definitions[key]['name']}` [{self.definition_fact(key)}]" for key in definitions)
                self.say(f"The names it uses are defined below: {named}.", [ident] + [self.definition_fact(key) for key in definitions])
        return clauses

    def what_it_promises(self):
        if not self.processes:
            self.say("The project has no entry point: no binary `main` and no public function of a library.",
                     [self.rule_fact("story.entries", "Entry points are a binary's `main` and a library's public functions.", "rad2v/metrics.py")])
        for process in self.processes:
            item = process["item"]
            self.heading(f"`{self.name(item)}` (crate `{process['crate']}`, `{self.where(item)}`)", anchor=f"entry-{item}")
            template = "entry.main" if process["entry_kind"] == "main" else "entry.pub"
            entry = self.fact("derived", f"entry:{item}", tpl.DERIVED, template, tpl.render(template, name=self.name(item)),
                              subject=item, rule="metrics.build_processes")
            self.say(tpl.render(template, name=self.name(item)) + " " + self.facts_reading(self.function_fact(item)),
                     [entry, self.function_fact(item)])
            for comment in self.comments_of(item):
                ident = self.comment_fact(comment)
                self.say(self.facts_reading(ident), [ident])
            self.contract_lines(item)
            for ident in self.axis_facts(item) + self.deduction_facts(item):
                self.say(self.facts_reading(ident), [ident])
        # Functions of the project that no entry point is, nor reaches by a call rad2v resolved
        # (a trait's method called through the trait, a `drop`): their contracts are shown here.
        reached = {process["item"] for process in self.processes}
        reached |= {step["item"] for process in self.processes for step in self.steps.get(process["id"], [])}
        others = [it["item"] for it in self.functions if it["item"] not in reached and self.origin(it["item"]) == "project"]
        if others:
            self.heading("Functions no entry point reaches", anchor="unreached")
            self.say("These functions are no entry point, and no process step reaches them by a call that rad2v resolved; "
                     "each is shown with its contract.",
                     [self.rule_fact("story.unreached", "A project function that is no entry point and no step of a process is "
                                     "listed under its own heading in section 2.", "rad2v/story.py")])
            for item in others:
                self.heading(f"`{self.name(item)}` (crate `{self.items[item]['crate']}`, `{self.where(item)}`)", level=4,
                             anchor=f"function-{item}")
                self.say(self.facts_reading(self.function_fact(item)), [self.function_fact(item)])
                for comment in self.comments_of(item):
                    ident = self.comment_fact(comment)
                    self.say(self.facts_reading(ident), [ident])
                self.contract_lines(item)
                for ident in self.axis_facts(item) + self.deduction_facts(item):
                    self.say(self.facts_reading(ident), [ident])
        self.definitions_part()

    def definitions_part(self):
        used = [key for key, _, _ in self.definition_order]
        if not used:
            return
        self.heading("Definitions the contracts use", anchor="definitions")
        rule = self.rule_fact("meaning.unfold", f"rad2v unfolds a definition through the names it uses, to depth {meaning.MAX_DEPTH}; "
                              "names from AnTT's logic libraries are listed, not unfolded.", "rad2v/meaning.py")
        self.say(f"Each definition is shown once, in the order rad2v reached it from the clauses, to depth {meaning.MAX_DEPTH}; "
                 "the block under each is the original text.", [rule])
        logic = []
        for key, depth, cut in self.definition_order:
            row = self.definitions[key]
            ident = self.definition_fact(key)
            if row["logic"]:
                logic.append((row, ident))
                continue
            self.heading(f"`{row['name']}`", level=4, anchor=f"def-{ident}")
            self.say(self.facts_reading(ident), [ident])
            self.block(row["text"] or "(text not found)", [ident])
            for comment in self.comments_of(key):
                cid = self.comment_fact(comment)
                self.say(self.facts_reading(cid), [cid])
            uses = [use for use in row["uses"] if use["key"] in self.definitions and any(k == use["key"] for k, _, _ in self.definition_order)]
            if uses:
                listed = ", ".join(f"`{use['name']}` [{self.definition_fact(use['key'])}]" for use in uses)
                self.say(f"It uses {listed}.", [ident] + [self.definition_fact(use["key"]) for use in uses])
            if cut:
                why = "depth 3 reached" if cut == "depth" else "a name it uses leads back to a definition on its own path"
                left = sorted({use["name"] for use in row["uses"] if use not in uses})
                if left:
                    why += "; not unfolded: " + ", ".join(f"`{it}`" for it in left)
                reading = tpl.render("definition.cut", name=row["name"], why=why)
                self.say(reading, [ident, rule])
        if logic:
            listed = ", ".join(f"`{row['name']}` (`{row['file']}:{row['line']}`) [{ident}]" for row, ident in logic)
            self.say(f"These names come from AnTT's logic libraries and are not unfolded: {listed}.", [ident for _, ident in logic] + [rule])

    def how_it_works(self):
        for process in self.processes:
            item = process["item"]
            self.heading(f"Process of `{self.name(item)}` (crate `{process['crate']}`)", anchor=f"process-{item}")
            shown, total = len(self.steps.get(process["id"], [])), len(self.all_steps.get(process["id"], []))
            cut = "; it is cut at rad2v's limit of steps or depth" if process["is_cut"] else ""
            if shown < total:
                cut += f"; {total - shown} of its {total} steps are inside dependencies, whose contracts are shown instead"
            reading = tpl.render("process.summary", name=self.name(item), steps=shown, external=process["external_calls"],
                                 ambiguous=process["ambiguous_calls"], cut=cut)
            self.say(reading, [self.fact("derived", f"process:{item}", tpl.DERIVED, "process.summary", reading, subject=item,
                                         rule="metrics.build_process")])
            for number, step in enumerate(self.steps.get(process["id"], []), 1):
                self.step_lines(process, step, number)

    def step_lines(self, process, step, number):
        item = step["item"]
        name, origin = self.name(item), self.origin(item)
        key = f"step:{process['id']}:{step['position']}"
        if step["note"] == "repeat":
            reading = tpl.render("step.repeat", position=number, depth=step["depth"], name=name)
            self.say(reading, [self.fact("derived", key, tpl.DERIVED, "step.repeat", reading, subject=item, rule="metrics.build_process",
                                         process=process["id"], position=step["position"], depth=step["depth"], step_kind="repeat")])
            return
        where = origin + ("" if origin != "project" else "")
        reading = tpl.render("step", position=number, depth=step["depth"], name=name, crate=self.items[item]["crate"], where=where)
        step_kind = "entry" if step["position"] == 0 else origin if origin != "project" else (
            "closure" if self.items[item]["kind"] in ("closure", "async block") else "function")
        ident = self.fact("derived", key, tpl.DERIVED, "step", reading, subject=item, rule="metrics.build_process",
                          process=process["id"], position=step["position"], depth=step["depth"], step_kind=step_kind)
        self.heading(f"Step {number}: `{name}` ({origin}, `{self.where(item)}`)", level=4, anchor=f"step-{process['id']}-{step['position']}")
        self.say(reading + " " + self.facts_reading(self.function_fact(item)), [ident, self.function_fact(item)])
        for comment in self.comments_of(item):
            cid = self.comment_fact(comment)
            self.say(self.facts_reading(cid), [cid])
        holder = self.rows[item]["contract_item"]
        clauses = sorted(self.clauses.get(holder or "", []), key=lambda it: it["position"])
        needs = [it for it in clauses if it["kind"] in ("requires", "requires io", "requires*")]
        gives = [it for it in clauses if it["kind"] in ("ensures", "ensures io", "always io", "ensures*", "canceled")]
        other = [it for it in clauses if it not in needs and it not in gives]
        for label, group in (("What it needs", needs), ("What it guarantees", gives), ("Other clauses", other)):
            for clause in group:
                cid = self.clause_fact(clause)
                self.say(f"{label}: " + self.facts_reading(cid), [cid] + self.facts_of(cid, "definitions"))
        if not clauses:
            self.contract_lines(item, with_definitions=False)
        axes = self.axis_facts(item)
        self.say("What it may do: " + " ".join(self.facts_reading(it) for it in axes[1:]), axes[1:])
        for ident in self.deduction_facts(item):
            self.say(self.facts_reading(ident), [ident])
        if origin == "project":
            calls = self.call_facts(item)
            for call, cid in calls:
                if call["resolution"] in ("macro", "constructor"):
                    continue
                self.say(self.facts_reading(cid), [cid])
            minor = [(call, cid) for call, cid in calls if call["resolution"] in ("macro", "constructor")]
            if minor:
                listed = ", ".join(f"`{call['name']}`" for call, _ in minor)
                self.say(f"`{name}` also uses these macros and constructors: {listed}.", [cid for _, cid in minor])
        sid = self.status_fact(item)
        self.say(self.facts_reading(sid), [sid])

    def facts_of(self, ident, field):
        return next(it.get(field) or [] for it in self.facts if it["id"] == ident)

    def what_is_proved(self):
        rule = self.rule_fact("status.grain", "`verdict` is a crate-level fact: a crate's verdict build proves the crate. A failure "
                              "belongs to a function only when the compiler names it; otherwise to the crate.", "rad2v/ingest.py")
        self.say("A proof is per crate: rad2v shows a function as proved when its crate's verdict build succeeded and covers it.", [rule])
        for crate in self.scope:
            self.heading(f"Crate `{crate}`", anchor=f"crate-{crate}")
            ident = self.crate_status_fact(crate)
            self.say(self.facts_reading(ident), [ident])
            evidence = self.facts_of_value(ident, "evidence")
            if evidence:
                self.say(evidence, [ident])
            functions = [it for it in self.functions if it["crate"] == crate]
            by_status = {}
            for row in functions:
                sid = self.status_fact(row["item"])
                by_status.setdefault(self.facts_of_value(sid, "value"), []).append(row["item"])
            counts = ", ".join(f"{len(items)} `{value}`" for value, items in sorted(by_status.items()))
            self.say(f"Its {len(functions)} function(s): {counts}.", [ident] + [self.status_fact(it["item"]) for it in functions])
            crate_value = self.facts_of_value(ident, "value")
            for row in functions:
                item = row["item"]
                fid, sid = self.function_fact(item), self.status_fact(item)
                text = f"`{self.name(item)}` (`{self.where(item)}`): {self.facts_reading(sid)}"
                evidence = self.facts_of_value(sid, "evidence")
                if evidence:
                    text += " " + evidence
                self.say(text, [fid, sid], kind="item")
            exceptions = [row["item"] for row in functions
                          if self.facts_of_value(self.status_fact(row["item"]), "value") != ("verdict" if crate_value == "success" else "not-run")]
            if exceptions:
                listed = ", ".join(f"`{self.name(it)}` [{self.status_fact(it)}]" for it in exceptions)
                self.say(f"Exceptions to the crate's status: {listed}.", [self.status_fact(it) for it in exceptions])
        if self.named:
            self.heading("Functions the compiler named", anchor="named")
            for row in sorted(self.named, key=lambda it: (it["crate"], it["run"], it["line"])):
                reading = tpl.render("named_error", name=row["name"], status=row["status"], resolution=row["resolution"])
                ident = self.fact("status", f"named:{row['run']}:{row['line']}", tpl.STATUS, "named_error", reading, subject=row["item"] or row["crate"],
                                  value=row["status"], evidence=tpl.render("evidence", file=row["file"], at=f", line {row['line']}",
                                                                          sha=(row["sha256"] or "")[:12], command=short(" ".join(self.runs.get(row["run"], {}).get("command") or []), 400),
                                                                          exit=self.runs.get(row["run"], {}).get("exit")),
                                  place=row["place"])
                self.say(reading, [ident])
        outside = sorted({step["item"] for process in self.processes for step in self.steps.get(process["id"], [])
                          if self.origin(step["item"]) != "project"})
        library = [it for it in outside if self.origin(it) == "library"]
        dependencies = [it for it in outside if self.origin(it) == "dependency"]
        if library:
            self.heading("Rattle's library", anchor="library")
            listed = ", ".join(f"`{self.name(it)}` [{self.status_fact(it)}]" for it in library)
            self.say(f"library: status not ingested. The processes reach these library functions: {listed}.", [self.status_fact(it) for it in library])
        if dependencies:
            self.heading("Dependencies", anchor="dependencies")
            for crate in sorted({self.items[it]["crate"] for it in dependencies}):
                ident = self.crate_status_fact(crate)
                reached = [it for it in dependencies if self.items[it]["crate"] == crate]
                listed = ", ".join(f"`{self.name(it)}` [{self.status_fact(it)}]" for it in reached)
                self.say(self.facts_reading(ident) + f" The processes reach {listed}.", [ident] + [self.status_fact(it) for it in reached])

    def facts_of_value(self, ident, field):
        return next(it.get(field) for it in self.facts if it["id"] == ident)

    def where_to_look(self):
        prompts = sorted((it for it in self.data["review_prompts"] if it["crate"] in self.scope),
                         key=lambda it: (it["rule"], it["crate"], it["file"], it["line"]))
        shown = [it for it in prompts if it["shown"]]
        for it in shown:
            reading = tpl.render(f"prompt.{it['rule']}", subject=it["subject"], detail=it["detail"])
            self.say(reading + f" (`{it['file']}:{it['line']}`)", [self.fact("derived", f"prompt:{it['rule']}:{it['crate']}:{it['subject']}:{it['line']}",
                                                                           tpl.DERIVED, f"prompt.{it['rule']}", reading, subject=it["subject"],
                                                                           rule=it["rule"], source={"file": it["file"], "line": it["line"]})])
        if not shown:
            self.say(tpl.render("prompt.none"), [self.fact("derived", "prompt:none", tpl.DERIVED, "prompt.none", tpl.render("prompt.none"), rule="metrics.find_discrepancies")])
        hidden = {}
        for it in prompts:
            if not it["shown"]:
                hidden.setdefault(it["rule"], []).append(it)
        why = {"D04": "they are mostly lemmas that proofs use (P0).",
               "D06": "in P1 the compiler confirmed 2 of 8 on edited code and all 4 in the corpus vanished; the compiler's own unanswered-goal errors are ingested instead."}
        for rule, found in sorted(hidden.items()):
            reading = tpl.render("prompt.hidden", count=len(found), rule=rule, why=why.get(rule, ""))
            ident = self.fact("derived", f"hidden:{rule}", tpl.DERIVED, "prompt.hidden", reading, rule=rule,
                              subjects=[f"{it['subject']} ({it['file']}:{it['line']})" for it in found])
            self.say(reading, [ident])
        ambiguous = [(cid, call) for process in self.processes for step in self.steps.get(process["id"], [])
                     for call, cid in (self.call_facts(step["item"]) if self.origin(step["item"]) == "project" and step["note"] != "repeat" else [])
                     if call["resolution"] == "ambiguous"]
        if ambiguous:
            listed = ", ".join(f"`{call['name']}` [{cid}]" for cid, call in ambiguous)
            self.say(f"These calls on the processes are ambiguous, so a step may be missing after them: {listed}.", [cid for cid, _ in ambiguous])

    def how_to_read(self):
        for kind in (tpl.COMMENT, tpl.CONTRACT, tpl.STATUS, tpl.DERIVED):
            ident = self.rule_fact(f"kind.{kind}", tpl.KINDS[kind], "rad2v/templates.py")
            self.say(f"`{kind}` facts: {tpl.KINDS[kind]} Sentences about them start with \"{tpl.LEADS[kind]}\".", [ident])
        ident = self.rule_fact("ids", "Each sentence ends with the ids of the facts it words: A comment, C clause, M mark or "
                               "contract source, D definition, S status, F function, K crate, R derived, G rad2v's own rule.", "rad2v/story.py")
        self.say("Ids: A author comment, C clause, M mark or contract source, D definition, S status, F function, K crate, "
                 "R derived by a rad2v rule, G a rule of rad2v itself; `story.json` has every one.", [ident])
        values = {}
        for it in self.facts:
            if it.get("rule", "").startswith(("claim.", "behavior.")):
                values.setdefault(it["rule"], it)
        for rule in sorted(values):
            axis, value = rule.split(".", 1)
            text = (metrics.CLAIMS if axis == "claim" else metrics.BEHAVIORS)[value]
            ident = self.rule_fact(rule, text, "rad2v/metrics.py")
            self.say(f"The {axis} axis value `{value}`: {text}", [ident])
        statuses = sorted({it["value"] for it in self.facts if it["kind"] == tpl.STATUS and it["template"].startswith("status.")})
        for value in statuses:
            text = ingest.STATUSES.get(value, "Rattle's library: rad2v reads its contracts, not its proof status." if value == "library" else value)
            ident = self.rule_fact(f"status.{value}", text, "rad2v/ingest.py")
            self.say(f"The status `{value}`: {text}", [ident])
        deductions = sorted({it["value"] for it in self.facts if it.get("template") == "deduction"})
        for value in deductions:
            ident = self.rule_fact(f"deduction.{value}", metrics.DEDUCTIONS[value], "rad2v/metrics.py")
            self.say(f"The deduction `{value}`: {metrics.DEDUCTIONS[value]}", [ident])
        resolutions = sorted({it["value"] for it in self.facts if it.get("template", "").startswith("call.")})
        meaning_of = {
            "resolved": "found by its path, or by the type of `self`.",
            "by type": "found by the declared type of its receiver: a typed parameter or an annotated `let`.",
            "by name": "a method name that only one function the crate can see has, and Rattle's library has not.",
            "ambiguous": "several functions could be meant; the candidates are listed and none is chosen.",
            "external": "nothing rad2v read has that name.",
            "macro": "a macro's use; rad2v does not expand macros.",
            "constructor": "a struct or enum constructor, not a function.",
        }
        for value in resolutions:
            ident = self.rule_fact(f"call.{value}", meaning_of.get(value, value), "rad2v/metrics.py")
            self.say(f"A call that is `{value}`: {meaning_of.get(value, value)}", [ident])
        limits = [
            ("limit.crate", "A proof is per crate: a function shows `verdict` because its crate's verdict build succeeded; rad2v has no per-function verdict."),
            ("limit.calls", "Calls are approximate: rad2v infers no types, so a call it cannot resolve soundly stays ambiguous or external, and a process may miss steps after it."),
            ("limit.comments", "Comments are the authors' words: nothing checks that they agree with the code or the contract."),
            ("limit.meaning", "rad2v words a clause's kind, not its body: the body is shown as the original AnTT text with its definitions."),
            ("limit.knowledge", "rad2v cannot tell whether a contract says what its authors meant, whether the evidence came from the source shown, or anything about code that no build covers."),
        ]
        for key, text in limits:
            self.say(text, [self.rule_fact(key, text, "docs/HOW-RAD2V-WORKS.md")])

    # Output

    def markdown(self):
        crates = ", ".join(f"`{it}`" for it in self.scope)
        out = [f"# The story of `{self.title()}`", "",
               f"Written by rad2v {__version__} from facts alone: templates word each fact, and no language model was used. "
               f"Crates: {crates}. Every sentence ends with the ids of the facts it words; the [fact index](#fact-index) "
               "and `story.json` list them, and `index.html` shows the same facts. Quoted comments, README lines "
               "and definitions are the project authors' own text, under the license their files state.", ""]
        for section in self.sections:
            out += [f"## {section['title']}", ""]
            fenced = False
            for line in section["lines"]:
                if line["type"] != "item" and out and out[-1].startswith("- "):
                    out.append("")
                if line["type"] == "heading":
                    out += ["#" * line["level"] + " " + line["text"], ""]
                elif line["type"] == "code":
                    out += [f"```{line['language']}", line["text"], "```", ""]
                elif line["type"] == "item":
                    out.append(f"- {line['text']} [{', '.join(line['ids'])}]")
                else:
                    out += [f"{line['text']} [{', '.join(line['ids'])}]", ""]
            if out[-1] != "":
                out.append("")
        out += ["## Fact index", "", "| Id | Kind | Template | Source or evidence |", "|---|---|---|---|"]
        for it in self.facts:
            source = it.get("source") or {}
            where = f"`{source['file']}:{source['line']}`" if source.get("file") and source.get("line") else (
                f"`{source['file']}`" if source.get("file") else "")
            if it["kind"] == tpl.STATUS and it.get("evidence_row") and it["evidence_row"].get("file"):
                row = it["evidence_row"]
                where = f"`{row['file']}`" + (f" line {row['line']}" if row.get("line") else "") + f", sha256 `{(row.get('sha256') or '')[:12]}`"
            out.append(f"| {it['id']} | {it['kind']} | `{it['template']}` | {where} |")
        return "\n".join(out).rstrip() + "\n"

    def title(self):
        return os.path.basename(self.workspace.full(self.project).rstrip("/\\")) or self.project

    def to_json(self):
        functions = []
        for row in self.functions:
            item = row["item"]
            functions.append({
                "item": item, "name": self.name(item), "crate": row["crate"], "file": self.items[item]["file"],
                "line": self.items[item]["line"], "kind": self.items[item]["kind"],
                "facts": sorted({it["id"] for it in self.facts if it.get("subject") == item}, key=fact_order),
            })
        processes = []
        for process in self.processes:
            steps = []
            for step in self.steps.get(process["id"], []):
                key = f"step:{process['id']}:{step['position']}"
                steps.append({"position": step["position"], "depth": step["depth"], "item": step["item"],
                              "name": self.name(step["item"]), "fact": self.keys.get(key), "kind": self.facts_of_value(self.keys[key], "step_kind")
                              if key in self.keys else "", "status": self.facts_of_value(self.keys[f"status:{step['item']}"], "value")
                              if f"status:{step['item']}" in self.keys else "", "origin": self.origin(step["item"]),
                              "facts": sorted({it["id"] for it in self.facts if it.get("subject") == step["item"]}, key=fact_order)})
            processes.append({"item": process["item"], "name": self.name(process["item"]), "crate": process["crate"],
                              "entry_kind": process["entry_kind"], "steps": steps})
        used = sorted({it["template"] for it in self.facts if it["template"] in tpl.T})
        return {
            "rad2v": __version__, "project": self.project, "title": self.title(), "crates": self.scope,
            "crate_facts": {crate: sorted({it["id"] for it in self.facts if it.get("subject") == crate}, key=fact_order) for crate in self.scope},
            "facts": self.facts, "sections": self.sections, "functions": functions, "processes": processes,
            "templates": {it: tpl.T[it]["text"] for it in used},
            "kinds": tpl.KINDS,
        }


def fact_order(ident):
    return ("ACMDSFKRG".index(ident[0]), int(ident[1:]))


def build(project, evidence=None, rattle=None, jobs=4):
    """The Story of PROJECT, with the proof status from EVIDENCE if given."""
    root = find_workspace(project)
    workspace = Workspace(root, rattle or find_rattle(root))
    shallow = [workspace.full(it) for it in dependency_folders(workspace, project)]
    extraction = Extraction(workspace, [project], jobs=jobs, shallow=shallow)
    facts = extraction.run()
    status = ingest.ingest(evidence, facts) if evidence else None
    return Story(extraction, facts, status, project).run()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def write(story, out, llm=None, budget=0.0, cache=None):
    os.makedirs(out, exist_ok=True)
    written = []
    data = story.to_json()
    for name, text in (("STORY.md", story.markdown()), ("story.json", canonical(data))):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
        written.append(name)
    from . import viewer
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as file:
        file.write(viewer.page(data))
    written.append("index.html")
    if llm:
        from . import wording
        for provider in llm:
            name, text, report = wording.model_story(story, data, provider, cache, budget)
            with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
            with open(os.path.join(out, name.replace(".md", ".json")), "w", encoding="utf-8", newline="\n") as file:
                file.write(canonical(report))
            written += [name, name.replace(".md", ".json")]
    return written


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v story", description=__doc__.split("\n")[0])
    options.add_argument("project", metavar="PROJECT")
    options.add_argument("--evidence", help="a folder of captured toolchain runs, as `rad2v ingest` reads")
    options.add_argument("--out", required=True)
    options.add_argument("--rattle", help="Rattle's `rattle/` folder, if rad2v can't find it")
    options.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    options.add_argument("--llm", default="", help="providers for the model-worded story: anthropic, google")
    options.add_argument("--budget", type=float, default=0.25, help="USD per provider for --llm")
    options.add_argument("--cache", default="out/llm_cache")
    given = options.parse_args(arguments)
    story = build(given.project, given.evidence, given.rattle, given.jobs)
    llm = [it for it in given.llm.split(",") if it]
    for name in write(story, given.out, llm, given.budget, given.cache):
        print(os.path.join(given.out, name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
