"""The facts of a project, the base that `rad2v.pack` builds the viz file on.

`Story` reads what the extraction and the ingest found for one project folder and makes each fact
once, with its id, template and reading: functions, contract clauses, definitions, the authors'
comments, marks, calls and proof status. It renders nothing: the documents are made in
`rad2v.pack` and rendered from the viz file (`rad2v.markdown`, `rad2v.viewer`). The P2 renderer
that lived here (sections, `story.json`) was removed in P4.

PROJECT is a folder with one or more crates. The crates that its crates depend on in the same
workspace are read too, as dependencies, but the facts are about PROJECT's crates.
"""

import os
import re

from . import meaning, metrics
from . import templates as tpl
from .extract import discover, label_package

ENTRY_KINDS = ("main", "pub fn")
PREFIXES = {
    "comment": "A", "clause": "C", "mark": "M", "definition": "D", "status": "S", "function": "F",
    "derived": "R", "crate": "K", "rule": "G", "toolchain": "Q",
}


def base_type(subject):
    """`Vec<T>` -> `Vec`, `&'a mut Buffer` -> `Buffer`: the type an impl block is for."""
    text = re.sub(r"^(?:&\s*(?:'\w+\s+)?(?:mut\s+)?|dyn\s+)+", "", subject.strip())
    found = re.match(r"[A-Za-z_][\w:]*", text)
    return found.group() if found else ""


def source_names(items):
    """Each function item's source name: module path, then the impl's type or the trait, then its name; two functions of
    one crate with the same name so far get their trait, or else their file and line."""
    names, alternatives = {}, {}
    for ident, it in items.items():
        if it["kind"] != "fn" or it.get("owner"):
            continue
        module = [part for part in (it.get("module") or "").split("::") if part]
        kind, subject = it.get("container_kind"), base_type(it.get("subject") or "")
        if kind == "impl" and not subject and it.get("subject"):  # A slice's or an array's own methods.
            subject = " ".join(it["subject"].split())
            subject = subject if it.get("trait") else f"<{subject}>"
        if kind == "impl" and subject:
            own = module + [subject, it["name"]]
            trait = base_type(it.get("trait") or "")
            alternatives[ident] = "::".join(module + [f"<{subject} as {trait}>", it["name"]]) if trait else None
        elif kind == "trait" and it.get("container"):
            own = module + [it["container"], it["name"]]
        elif kind in ("", None):
            own = module + [it["name"]]
        else:
            continue
        names[ident] = "::".join(own)
    for _ in range(2):
        seen = {}
        for ident, name in names.items():
            seen.setdefault((items[ident]["crate"], name), []).append(ident)
        clashes = [ids for ids in seen.values() if len(ids) > 1]
        if not clashes:
            break
        for ids in clashes:
            for ident in ids:
                better, it = alternatives.pop(ident, None), items[ident]
                # Rattle's library has some functions twice, one for each dialect: the line tells them apart.
                where = f" ({it['file'].rsplit('/', 1)[-1]}:{it['line']})" if it.get("file") and it.get("line") else None
                names[ident] = better or (names[ident] + where if where and where not in names[ident] else it["path"])
    return names


def short(text, limit=160):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def common_folder(workspace, projects):
    """The folder that holds every one of `projects`, relative to the workspace's root."""
    paths = [workspace.relative(it) for it in projects]
    if len(paths) == 1:
        return paths[0]
    parts = [[] if it in (".", "") else it.split("/") for it in paths]
    shared = []
    for names in zip(*parts):
        if len(set(names)) > 1:
            break
        shared.append(names[0])
    return "/".join(shared) or "."


def dependency_folders(workspace, projects):
    """The packages of the crates that the PROJECTS' crates depend on, in the same workspace and not
    in Rattle's library, followed to the end. Sorted."""
    projects = [workspace.relative(it) for it in ([projects] if isinstance(projects, str) else projects)]
    seen, waiting, found = set(), list(projects), []
    while waiting:
        folder = waiting.pop(0)
        crates, _ = discover(workspace, [folder], top_only=folder not in projects)
        for crate in crates:
            for label in crate["deps"]:
                if label.startswith("@") and not label.startswith("@//"):
                    continue
                package, _ = label_package(label, crate["package"], workspace)
                if package.startswith("@") or package.startswith("library/") or package == "library":
                    continue
                inside_project = any(it in (".", "") or package == it or package.startswith(it + "/") for it in projects)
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
        projects = [project] if isinstance(project, str) else list(project)
        self.project = common_folder(self.workspace, projects)
        self.project_paths = [self.workspace.relative(it) for it in projects]
        prefixes = ["" if it in (".", "") else it + "/" for it in self.project_paths]
        self.crates = {it["id"]: it for it in facts["crates"]}
        self.scope = sorted(it["id"] for it in facts["crates"] if it["origin"] == "project"
                            and any((it["package"] + "/").startswith(prefix) for prefix in prefixes))
        # A file that no build rule has is no crate: beside real crates it is named, not told.
        self.loose = [it for it in self.scope if it.startswith("loose:")]
        if len(self.loose) < len(self.scope):
            self.scope = [it for it in self.scope if it not in self.loose]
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
        self.library_status = {it["crate"]: it for it in self.status.get("library_status", [])}
        self.runs = {it["id"]: it for it in self.status.get("runs", [])}
        self.redacted = set(self.status.get("redacted", []))
        self.counters, self.facts, self.keys, self.fact_by_id = {}, [], {}, {}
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
        self.fact_by_id[ident] = row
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
        """The function's name as its source spells it (`Vec::push`, `desk::armillary::build`); the
        item id (`vec|impl-Vec-T-push`) stays in the facts. Two items of one crate with the same
        source name keep their id's path, so a name never stands for two functions."""
        if not hasattr(self, "_names"):
            self._names = source_names(self.items)
        return self._names.get(item) or self.items[item]["path"]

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
        elif comment["scope"] == "member":
            template, fields = "comment.member", {"name": f"{self.items[comment['type']]['name']}.{comment['member']}"}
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
                         original=" ".join(clause["text"].split()), clause_kind=clause["kind"], clause_name=clause["name"] or None,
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

    def call_facts(self, item):
        found = []
        for call in self.calls.get(item, []):
            key = f"call:{item}:{call['position']}"
            caller = self.name(item)
            resolution = call["resolution"]
            options = call.get("options") or []
            if call["target"]:
                how = resolution.replace(" ", "-")
                template = "call.by-macro" if resolution == "by macro" else "call.resolved"
                reading = tpl.render(template, caller=caller, target=self.name(call["target"]),
                                     **({"macro": call["name"]} if resolution == "by macro" else {"how": how}))
            elif resolution == "ambiguous":
                listed = ", ".join(f"`{self.name(it)}` ({self.items[it]['crate']})" for it in options[:8]) or "not listed"
                if len(options) > 8:
                    listed += f", and {len(options) - 8} more (all in the fact's `options`)"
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

    def copy_words(self, path):
        """What a story says beside the hash of an evidence file that account details were taken out of."""
        return " (redacted copy)" if path in self.redacted else ""

    def status_fact(self, item):
        """The function's status, as a fact with its evidence line; None for none."""
        origin = self.origin(item)
        name = self.name(item)
        if origin == "library":
            crate = self.items[item]["crate"]
            row = self.library_status.get(crate) or {"outcome": "no-build"}
            unproved = "unproved-module" in (self.rows.get(item) or {}).get("deductions", [])
            value = "library-unproved" if unproved else tpl.LIBRARY[row["outcome"]]
            template = f"status.{value}"
            basis = [self.library_fact(crate)] + ([self.library_unproved_fact(crate)] if unproved else [])
            return self.fact("status", f"status:{item}", tpl.STATUS, template, tpl.render(template, name=name, crate=self.crates[crate]["name"]),
                             subject=item, value=value, evidence=self.value_of(basis[0], "evidence"), basis=basis)
        row = self.proof.get(item)
        if row is None:
            reading = tpl.render("status.not-run", name=name, reason="no evidence folder was given" if not self.status else "the evidence has no row for it")
            return self.fact("status", f"status:{item}", tpl.STATUS, "status.not-run", reading, subject=item, value="not-run",
                             evidence=tpl.render("evidence.none", reason="no evidence folder was given" if not self.status else "the evidence has no row for it"))
        value = row["status"]
        fields = {"name": name, "crate": row["crate"]}
        if value == "not-run":
            fields["reason"] = row["reason"]
        template = f"status.{value}"
        named = self.named_in(row["crate"]) if value == "build-failed" else []
        if named:
            template += ".named" if item in named else ".other"
            fields.update(code=row.get("code"), names=", ".join(f"`{self.name(it)}`" for it in named[:3]) + (f" and {len(named) - 3} more" if len(named) > 3 else ""))
        reading = tpl.render(template, **fields)
        if origin == "dependency":
            reading = tpl.render("status.dependency", name=name, crate=row["crate"]) + " " + reading
        evidence = None
        if row["file"]:
            at = f", line {row['line']}" if row["line"] else ""
            evidence = tpl.render("evidence", file=row["file"], at=at, sha=row["sha256"][:12], copy=self.copy_words(row["file"]), command=short(row["command"] or "", 400),
                                  exit=row["exit"])
            if row["place"] and (value != "build-failed" or item in named):
                evidence += " " + tpl.render("evidence.place", place=row["place"], name=name, file=self.items[item]["file"],
                                             line=self.items[item]["line"])
        else:
            evidence = tpl.render("evidence.none", reason=(row.get("reason") or "the ingest found no evidence file for it").rstrip("."))
        return self.fact("status", f"status:{item}", tpl.STATUS, template, reading, subject=item, value=value, code=row.get("code"),
                         evidence=evidence, evidence_row={k: row[k] for k in ("run", "file", "sha256", "line", "detail", "place", "exit", "command")},
                         grain="crate" if value in ("verdict", "build-failed") and item not in named else "function", origin=origin)

    def library_fact(self, crate):
        """The status of a crate of Rattle's library, from the evidence of the project's own build."""
        row, name = self.library_status.get(crate) or {"outcome": "no-build"}, self.crates[crate]["name"]
        value = tpl.LIBRARY[row["outcome"]]
        left_out = self.crates[crate]["unproved"] if value == "library-verdict" else []
        template = f"crate_status.{value}" + (".part" if left_out else "")
        evidence = tpl.render("evidence.none", reason="no evidence folder was given")
        if row.get("file"):
            run = self.runs.get(row["run"], {})
            at = f", line {row['line']}" if row["line"] else ""
            evidence = tpl.render("evidence", file=row["file"], at=at, sha=row["sha256"][:12], copy=self.copy_words(row["file"]), command=short(" ".join(run.get("command") or []), 400), exit=run.get("exit"))
        reading = tpl.render(template, name=name, theorem=row.get("theorem"), count=len(left_out), modules=", ".join(f"`{it}`" for it in left_out))
        return self.fact("status", f"library:{crate}", tpl.STATUS, template, reading,
                         subject=crate, value=value, evidence=evidence, evidence_row={k: row.get(k) for k in ("run", "file", "sha256", "line")} if row.get("file") else None)

    def library_unproved_fact(self, crate):
        """What the library crate's own build file leaves out of its theorem, quoted with its line; None if nothing."""
        row = self.crates[crate]
        if not row["unproved"]:
            return None
        path = f"{row['package']}/BUILD.bazel"
        lines = self.workspace.read(path).split("\n")
        first = next((n for n, line in enumerate(lines, 1) if line.strip().startswith("unproved = [")), None)
        last = next((n for n in range(first or 1, len(lines) + 1) if "]" in lines[n - 1]), first)
        original = "\n".join(lines[first - 1:last]) if first else None
        return self.fact("mark", f"library_unproved:{crate}", tpl.CONTRACT, "library.unproved",
                         tpl.render("library.unproved", name=row["name"], count=len(row["unproved"]), modules=", ".join(f"`{it}`" for it in row["unproved"])),
                         subject=crate, original=original, source={"file": path, "line": first})

    def named_in(self, crate):
        """The crate's functions that an error of its build names, in the order of the errors."""
        run = (self.crate_status.get(crate) or {}).get("run")
        return list(dict.fromkeys(it["item"] for it in self.named if it["crate"] == crate and it["item"] and it["run"] == run))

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
            evidence = tpl.render("evidence", file=row["file"], at=at, sha=row["sha256"][:12], copy=self.copy_words(row["file"]), command=short(command, 400),
                                  exit=run.get("exit"))
        else:
            evidence = tpl.render("evidence.none", reason=(row["detail"] or "the ingest found no evidence file for it").rstrip("."))
        return self.fact("status", f"crate_status:{crate}", tpl.STATUS, template, reading, subject=crate, value=outcome, code=row.get("code"),
                         evidence=evidence, evidence_row={k: row[k] for k in ("run", "file", "sha256", "line", "detail", "place")})

    def rule_fact(self, key, text, source):
        return self.fact("rule", f"rule:{key}", tpl.DERIVED, "rule", text, subject=key, rule=key, source={"file": source, "line": None})

    # Writing

    def value_of(self, ident, field):
        return self.facts_of_value(ident, field)

    def facts_reading(self, ident):
        return self.fact_by_id[ident]["reading"]

    def facts_of(self, ident, field):
        return self.fact_by_id[ident].get(field) or []

    def facts_of_value(self, ident, field):
        return self.fact_by_id[ident].get(field)


    # Output

    def title(self):
        return os.path.basename(self.workspace.full(self.project).rstrip("/\\")) or self.project


def fact_order(ident):
    return ("ACMDSFKRGQ".index(ident[0]), int(ident[1:]))


