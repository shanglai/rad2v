"""Builds a facts database from Rattle crates, with no compiler and no network.

    python -m rad2v.extract FOLDER... --out out/corpus

A FOLDER is a crate, or holds crates below it. This writes OUT.sqlite and OUT.json.
"""

import argparse
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from . import __version__, antt, bazel, metrics, store
from .contracts import IO_KINDS, effective_mark, squeeze
from .lexer import antt_names
from .macros import Expander
from .parser import MARKS, FileParser, Scope, inner_dialect
from .workspace import Names, Workspace, find_rattle, find_workspace, inside, use_tree

CRATE_RULES = ("rattle_library", "rattle_binary", "program_test")
FUNCTIONS = ("fn", "async fn", "asm fn", "closure", "async block")


# Crates


def discover(workspace, folders, top_only=False):
    """Every crate that a `BUILD.bazel` below `folders` declares, and the packages' other rules.
    With `top_only`, only the `BUILD.bazel` in each folder itself.
    """
    crates, rules, seen = [], [], set()
    for folder in folders:
        builds = workspace.files(folder, ("BUILD.bazel",))
        if top_only:
            builds = [it for it in builds if it == f"{folder}/BUILD.bazel"]
        for build in builds:
            # Folders may overlap; each BUILD file is read once.
            if build in seen:
                continue
            seen.add(build)
            package = os.path.dirname(build)
            groups = {}
            for rule in bazel.read_rules(workspace.read(build), workspace.full(package)):
                name = rule["attributes"].get("name")
                rules.append({
                    "package": package, "file": build, "line": rule["line"], "kind": rule["kind"],
                    "name": name if isinstance(name, str) else None,
                    "attributes": rule["attributes"],
                })
                if rule["kind"] in CRATE_RULES and isinstance(name, str):
                    groups.setdefault(name.split(".")[0], []).append(rule)
            for name, group in sorted(groups.items()):
                crates.append(describe_crate(workspace, package, name, group, len(groups) > 1))
    return crates, rules


def describe_crate(workspace, package, name, rules, is_shared):
    def merged(key):
        found = []
        for rule in rules:
            value = rule["attributes"].get(key)
            found += value if isinstance(value, list) else [value] if value else []
        return sorted({it if isinstance(it, str) else str(it) for it in found})

    kind = "library" if rules[0]["kind"] == "rattle_library" else "binary"
    stem, root = "lib" if kind == "library" else "main", None
    given = rules[0]["attributes"].get("root")
    if isinstance(given, str):
        root = inside(package, given.lstrip(':'))
    else:
        for ending in ("rt", "rs"):
            if workspace.is_file(inside(package, f"src/{stem}.{ending}")):
                root = inside(package, f"src/{stem}.{ending}")
                break
    proved = [rule["attributes"].get("proved", True) for rule in rules]
    # `bazel/rules.bzl`'s `_defaults` adds `//library/core` unless `uses_core = False`.
    uses_core = all(rule["attributes"].get("uses_core", True) is not False for rule in rules)
    return {
        "origin": "project", "uses_core": uses_core,
        "id": f"{package or '.'}:{name}" if is_shared else package or ".",
        "name": name, "package": package, "kind": kind, "root": root,
        "rule_kinds": sorted({rule["kind"] for rule in rules}),
        "rule_names": [rule["attributes"]["name"] for rule in rules],
        "deps": merged("deps"), "test_deps": merged("test_deps"),
        "proved": all(it is not False for it in proved),
        "unproved": merged("unproved"), "unproved_tests": merged("unproved_tests"),
        "axioms": merged("axioms"),
        "o3": any(rule["attributes"].get("o3") is True for rule in rules),
        "optimize_too": any(rule["attributes"].get("optimize_too") is True for rule in rules),
        "foreign_deps": merged("cc_deps") + merged("rust_deps"),
    }


class Written:
    """The places of a macro's written text, as `Source` gives a file's: each where its text was first written."""

    def __init__(self, text):
        self.whole, self.text = text, text.text

    def line(self, position):
        (_, source), offset = self.whole.place(position)
        return source.line(offset)

    def byte(self, position):
        (_, source), offset = self.whole.place(position)
        return source.byte(offset)


# The values of a `select`'s cases, not their keys: `{':lean_zip': '//variants/lean_zip:codec'}`.
SELECTED = re.compile(r"': '([^']+)'")


def label_package(label, package, workspace=None):
    """The package of `//a/b:c`, and the target's name. A label in Rattle's module, `@rattle//a`,
    is a package of Rattle's `rattle/` folder.
    """
    repository = re.match(r"^@@?([\w.+-]*)", label)
    label = label[repository.end():] if repository else label
    if label.startswith("//"):
        path, _, target = label[2:].partition(":")
        target = target or path.rsplit("/", 1)[-1]
        if repository and repository.group(1).rstrip("+") == "rattle" and workspace:
            return workspace.rattle(path), target
        return path, target
    return package, label.lstrip(":")


# Files


def read_files(workspace, crate):
    """Parses the crate's modules from its root, and then the files that no `mod` reaches."""
    done, files, waiting = set(), [], []
    if crate["root"]:
        folder = os.path.dirname(crate["root"])
        waiting.append((crate["root"], [], folder, "rattle", True, False))
    while waiting:
        path, module, folder, dialect, reachable, is_test = waiting.pop(0)
        if path in done:
            continue
        done.add(path)
        scope = Scope(module, list(module), dialect=dialect, cfg_test=is_test)
        parser = FileParser(workspace.read(path), scope)
        if path.endswith(".rs"):
            scope.dialect = "rust"
        scope.dialect = inner_dialect(parser, 0) or scope.dialect
        parser.run()
        files.append({
            "path": path, "module": module, "dialect": scope.dialect, "reachable": reachable,
            "cfg_test": is_test, "parser": parser,
        })
        for child in parser.modules:
            if child["inline"] or child["macro"]:
                continue
            below = child["path"][len(module):]
            inner = "/".join([folder] + below)
            choices = [f"{inner}.rt", f"{inner}.rs", f"{inner}/mod.rs"]
            at = inner
            if child["file"]:
                choices = [os.path.normpath(f"{os.path.dirname(path)}/{child['file']}")]
                choices = [it.replace(os.sep, "/") for it in choices]
                at = os.path.dirname(choices[0])
            found = next((it for it in choices if workspace.is_file(it)), None)
            if found:
                waiting.append((found, child["path"], at, scope.dialect, True, child["cfg_test"]))
            else:
                parser.diagnostics.append({
                    "message": f"no file for module `{'::'.join(child['path'])}`",
                    "start": child["start"],
                })
        if not waiting:
            source = inside(crate["package"], "src")
            for left in workspace.files(source, (".rt", ".rs")):
                if left not in done:
                    inner = left[len(source) + 1:-3].split("/")
                    waiting.append((left, inner, left[:-3], "rattle", False, False))
                    break
    return files


# Proofs


_REFERENCE = re.compile(r"(?:^|\.)([^.]+)-(needs|goal|given)\Z")


def read_proofs(workspace, crate):
    """What `proofs/` declares, and which function's goals each declaration answers."""
    answers, files, tactics = [], [], []
    proofs = inside(crate["package"], "proofs")
    for path in workspace.files(proofs, (".antt",)):
        parsed = workspace.parsed(path)
        inner = path[len(proofs) + 1:-len(".antt")]
        is_given = inner == "Invariants" or inner.startswith("Invariants/")
        files.append({
            "crate": crate["id"], "path": path, "module": inner, "given": is_given,
            "holes": len(parsed["holes"]), "declarations": len(parsed["declarations"]),
        })
        for it in parsed["declarations"]:
            line = workspace.line(path, it["start"])
            if it["kind"] == "ruleset" and it["name"].endswith("default_tactic"):
                if inner == "Lib":
                    tactics.append({"name": it["name"], "file": path, "line": line})
                continue
            about = describe_answer(it, is_given)
            if about and it["public"]:
                answers.append({
                    "crate": crate["id"], "name": it["name"], "file": path, "line": line,
                    "holes": it["holes"], "style": it["style"], "fields": it["fields"], **about,
                })
        if inner == "Lib":
            for it in parsed["imports"]:
                for _, local in it["names"]:
                    if it["public"] and local.endswith("default_tactic"):
                        line = workspace.line(path, it["start"])
                        tactics.append({"name": local, "file": path, "line": line})
    return answers, files, tactics


def describe_answer(declared, is_given):
    """The kind of answer, and the name that it answers: a function's, or a goal's that begins with it."""
    name = declared["name"]
    for ending, kind in (("-size-settled", "size-settled"), ("-size", "size")):
        if is_given and name.endswith(ending):
            return {"kind": kind, "target": name[:-len(ending)]}
    if not is_given and name.endswith("-by_hand"):
        return {"kind": "by_hand", "target": name[:-len("-by_hand")]}
    signature = " ".join(declared["signature"].split())
    cited = []
    for reference, _ in antt_names(signature):
        found = _REFERENCE.search(reference)
        if found:
            cited.append(found.groups())
    if is_given:
        wanted = {"given"}
    else:
        wanted = {"needs", "goal"}
    for target, kind in cited:
        if kind in wanted and target == name:
            return {"kind": {"needs": "whole", "goal": "goal", "given": "given"}[kind], "target": name}
    return None


# Assembly


def _parse_antt(path_and_text):
    path, text = path_and_text
    return path, antt.parse(text)


def preparse(workspace, crates, jobs):
    """Parses the crates' AnTT files in several processes. The result doesn't depend on how many."""
    paths = set()
    for crate in crates:
        for folder in ("specs", "proofs", "lemmas"):
            for path in workspace.files(inside(crate["package"], f"{folder}"), (".antt",)):
                paths.add(workspace.target(path))
    work = [(path, workspace.read(path)) for path in sorted(paths)]
    if jobs > 1 and len(work) > 50:
        with ProcessPoolExecutor(jobs) as pool:
            return dict(pool.map(_parse_antt, work, chunksize=8))
    return dict(map(_parse_antt, work))


class Extraction:
    def __init__(self, workspace, folders, revision="", jobs=1, library=True, shallow=()):
        """`shallow` folders are read as dependencies: only the crates of their own BUILD file."""
        self.workspace = workspace
        self.folders = [workspace.relative(it) for it in folders]
        self.facts = {name: [] for name in store.TABLES}
        self.crates, rules = discover(workspace, self.folders)
        if shallow:
            known = {it["package"] for it in self.crates}
            more, more_rules = discover(workspace, [workspace.relative(it) for it in shallow if workspace.relative(it) not in known], top_only=True)
            self.crates += [it for it in more if it["package"] not in known]
            rules += [it for it in more_rules if it["package"] not in known]
        own = {it["package"] for it in self.crates}
        self.library_folders = []
        if library:
            # Rattle's library is read as a dependency: its contracts, marks and trait methods.
            self.library_folders = [it for it in workspace.library_folders() if it not in own]
            found, _ = discover(workspace, self.library_folders, top_only=True)
            for crate in found:
                crate["origin"] = "library"
            self.crates += found
        if jobs:
            workspace._parsed.update(preparse(workspace, self.crates, jobs))
        self.by_package = {}
        for crate in self.crates:
            self.by_package[crate["package"], crate["name"]] = crate
        for rule in rules:
            self.facts["rules"].append(rule)
        self.names, self.uses, self._not_default = {}, {}, None
        # For `rad2v.receivers`: each item as parsed, and each crate's structs, enums, constants and `type` names.
        self.parsed_items, self.structs, self.enums, self.constants, self.aliases = {}, {}, {}, {}, {}
        self.unread_macros = []
        self.facts["meta"] = [
            {"key": "folders", "value": " ".join(self.folders)},
            {"key": "library", "value": " ".join(self.library_folders)},
            {"key": "revision", "value": revision},
            {"key": "tool", "value": f"rad2v {__version__}"},
        ]

    def run(self):
        for crate in self.crates:
            self.link_deps(crate)
        for crate in self.crates:
            self.read_crate(crate)
        self.read_loose_files()
        for crate in self.crates:
            self.read_spec_definitions(crate)
        self.mark_used_specs()
        metrics.compute(self)
        self.keep_library_small()
        return self.facts

    def keep_library_small(self):
        """Keeps of the library what a project's facts need: its crates, files, items, clauses,
        functions and proof answers, each with `origin = library`. Its calls, ghosts and the rest
        are dropped, and no total counts them.
        """
        library = {it["id"] for it in self.crates if it["origin"] == "library"}
        items = {it["id"] for it in self.facts["items"] if it["crate"] in library}
        for table in ("crates", "files", "items", "clauses", "functions", "proof_answers"):
            for row in self.facts[table]:
                crate = row["id"] if table == "crates" else row.get("crate")
                if table == "clauses":
                    crate = None
                    row["origin"] = "library" if row["item"] in items else "project"
                else:
                    row["origin"] = "library" if crate in library else "project"
        dropped = 0
        for table, key in (("calls", "caller"), ("ghosts", "crate"), ("spec_references", "crate"),
                           ("spec_definitions", "crate"), ("proof_files", "crate"),
                           ("default_tactics", "crate"), ("diagnostics", "crate")):
            rows = self.facts[table]
            kept = [it for it in rows if (it[key] not in items if key == "caller" else it[key] not in library)]
            dropped += len(rows) - len(kept)
            self.facts[table] = kept
        self.facts["meta"].append({"key": "library rows dropped", "value": str(dropped)})

    def link_deps(self, crate):
        crate["dep_crates"] = []
        labels = crate["deps"] + crate["test_deps"]
        if crate.get("uses_core") and crate["kind"] != "loose":
            labels = labels + ["@rattle//library/core"]
        for label in labels:
            if crate["origin"] == "library" and label.startswith("//"):
                # The library's own labels are in Rattle's module.
                label = "@rattle" + label
            for package, target in self.real_targets(*label_package(label, crate["package"], self.workspace)):
                found = self.by_package.get((package, target.split(".")[0]))
                if found and found["id"] != crate["id"]:
                    crate["dep_crates"].append(found["id"])
        crate["dep_crates"] = sorted(set(crate["dep_crates"]))

    def real_targets(self, package, target):
        """The target, or each one that an `alias` may stand for: all of a `select`'s."""
        for rule in self.facts["rules"]:
            if (rule["kind"], rule["package"], rule["name"]) == ("alias", package, target):
                actual = rule["attributes"].get("actual")
                if isinstance(actual, dict):
                    actual = SELECTED.findall(actual["unresolved"])
                else:
                    actual = [actual] if actual else []
                return [found for it in actual for found in self.real_targets(*label_package(it, package, self.workspace))]
        return [(package, target)]

    def not_default(self):
        """The crates that only an alias's `select` names, and not as its default: {crate id: (alias, default's id, all its choices)}.

        A build picks one of them. rad2v follows `//conditions:default`, which is what a build with no flag gets, so a
        call through the alias leads to one crate and not to the first by name.
        """
        if self._not_default is None:
            self._not_default = {}
            for rule in self.facts["rules"]:
                actual = rule["attributes"].get("actual") if rule["kind"] == "alias" else None
                if not isinstance(actual, dict):
                    continue
                default = re.search(r"'//conditions:default': '([^']+)'", actual["unresolved"])
                labels = SELECTED.findall(actual["unresolved"])
                if not default or len(labels) < 2:
                    continue
                found = {}
                for label in labels:
                    package, target = label_package(label, rule["package"], self.workspace)
                    crate = self.by_package.get((package, target.split(".")[0]))
                    if crate:
                        found[label] = crate["id"]
                chosen = found.get(default.group(1))
                if chosen:
                    alias = f"//{rule['package']}:{rule['name']}"
                    self._not_default.update({it: (alias, chosen, tuple(found[label] for label in labels if label in found), rule["file"], rule["line"]) for it in found.values() if it != chosen})
        return self._not_default

    def alias_choices(self, crates):
        """[(alias, the crate it stands for by default, every crate it could stand for, file, line)] among `crates`."""
        return sorted({it for crate, it in self.not_default().items() if crate in crates and it[1] in crates})

    def crates_below(self, crate):
        """The corpus crates that this one can name, its own first."""
        by_id = {it["id"]: it for it in self.crates}
        found, waiting = [], [crate["id"]]
        while waiting:
            name = waiting.pop(0)
            if name not in found:
                found.append(name)
                waiting += by_id[name]["dep_crates"]
        return [by_id[it] for it in found]

    def names_for(self, crate):
        if crate["id"] not in self.names:
            folders = {}
            for it in self.crates_below(crate):
                folders.setdefault(it["name"], it["package"])
            self.names[crate["id"]] = Names(self.workspace, folders)
        return self.names[crate["id"]]

    def read_crate(self, crate):
        files = read_files(self.workspace, crate)
        root = files[0] if files else None
        marks, settings = set(), []
        for it in root["parser"].inner_attributes if root else []:
            if not it["module"]:
                settings.append(squeeze(it["text"]))
        for text in settings:
            if text in ("total", "never_panics"):
                marks.add(text)
        main = None
        for it in root["parser"].items if root else []:
            if it["kind"] in FUNCTIONS and it["path"] == ["main"]:
                main = it
        # As `docs/REFERENCE.md` says of an unconfined crate.
        unconfined = bool(root) and root["dialect"] == "rust" and not (main and main["clauses"])
        crate["marks"], crate["settings"] = sorted(marks), settings
        crate["dialect"] = root["dialect"] if root else ""
        crate["unconfined"] = unconfined
        crate["limited_modules"] = self.read_limits(crate)

        seen = {}
        for file in files:
            self.read_file(crate, file, marks, unconfined, seen)
            for it in file["parser"].aliases:
                self.aliases.setdefault(crate["id"], {}).setdefault(it["name"], []).append(it["text"])
        if crate["origin"] == "library":
            self.read_written_by_macros(crate, files, marks, unconfined, seen)
        answers, proof_files, tactics = read_proofs(self.workspace, crate)
        crate["default_tactics"] = [it["name"] for it in tactics]
        self.facts["proof_answers"] += answers
        self.facts["proof_files"] += proof_files
        self.facts["default_tactics"] += [{"crate": crate["id"], **it} for it in tactics]
        crate["has_foreign"] = any(
            it["crate"] == crate["id"] and it["foreign"] for it in self.facts["items"]
        ) or bool(crate["foreign_deps"])
        self.facts["crates"].append(crate)

    def read_written_by_macros(self, crate, files, marks, unconfined, seen):
        """The functions that a library crate writes by macro, each at the place of its `fn` in the macro (P8a)."""
        expander = Expander(files, lambda text, scope: FileParser(text, scope).run())
        for file in files:
            imports = None
            for parser, text in expander.expansions(file):
                if imports is None:
                    imports = self.read_imports(crate, file)
                source = Written(text)
                ids = {}
                for it in sorted(parser.items, key=lambda it: (it["start"], -it["end"])):
                    name = "-".join(it["path"])
                    count = seen[name] = seen.get(name, 0) + 1
                    own = ids[tuple(it["path"])] = f"{crate['id']}|{name}" + (f"#{count}" if count > 1 else "")
                    (path, _), _ = text.place(it["start"])
                    self.add_item(crate, {**file, "path": path, "parser": parser, "source": source}, it, own, name, marks, unconfined, imports, ids)
        self.unread_macros += [(crate["id"],) + it for it in expander.unread]

    def read_limits(self, crate):
        """The modules that `specs/Allows.antt` limits."""
        path = inside(crate["package"], f"specs/Allows.antt")
        if not self.workspace.is_file(path):
            return []
        return sorted(set(re.findall(r'\(\s*"([^"]*)"\s*,', self.workspace.read(path))))

    def read_file(self, crate, file, marks, unconfined, seen):
        parser, path = file["parser"], file["path"]
        source, identity = parser.source, crate["id"]
        self.facts["files"].append({
            "crate": identity, "path": path, "module": "::".join(file["module"]),
            "dialect": file["dialect"], "reachable": file["reachable"],
            "bytes": len(source.text.encode("utf-8")), "sha256": self.workspace.digest(path),
            "link_target": self.link_target(path),
        })
        for it in parser.diagnostics:
            self.facts["diagnostics"].append({
                "crate": identity, "file": path, "line": source.line(it["start"]),
                "message": it["message"],
            })
        imports = self.read_imports(crate, file)
        for module, names in uses_of(parser).items():
            self.uses.setdefault((identity, module), {}).update(names)
        ids = {}
        for it in sorted(parser.items, key=lambda it: (it["start"], -it["end"])):
            name = "-".join(it["path"])
            count = seen[name] = seen.get(name, 0) + 1
            own = f"{identity}|{name}" + (f"#{count}" if count > 1 else "")
            ids[tuple(it["path"])] = own
            self.add_item(crate, file, it, own, name, marks, unconfined, imports, ids)
        for number, it in enumerate(parser.ghosts):
            row = {
                "crate": identity, "file": path, "module": "::".join(it["module"]),
                "form": it["form"], "owner": it["owner"], "name": it["name"], "part": it["part"],
                "text": it["text"], "line": source.line(it["start"]),
                "start": source.byte(it["start"]), "end": source.byte(it["end"]),
                "id": f"{path}:ghost:{number}",
            }
            self.facts["ghosts"].append(row)
            self.add_references(crate, row["id"], "ghost", it["text"], path, row["line"], imports, it["module"])

    def link_target(self, path):
        target = self.workspace.target(path)
        return target if target != path else None

    def read_imports(self, crate, file):
        """What `ghost { .. };` brings into clauses, as (module, local name, module path, name)."""
        found = []
        for it in file["parser"].imports:
            parsed = antt.parse_import(antt.blank_comments(it["text"]))
            if parsed:
                for outer, local in parsed["names"]:
                    found.append((it["module"], local, parsed["form"], parsed["module"], outer))
        return found

    def add_item(self, crate, file, it, own, name, marks, unconfined, imports, ids):
        source, path = file.get("source") or file["parser"].source, file["path"]
        container = it["container"] or {}
        words = [re.match(r"[\w:]*", text).group() for text in it["attributes"]]
        own_marks = [word for word in words if word in MARKS]
        clauses = it["clauses"]
        is_function = it["kind"] in FUNCTIONS
        has_io = any(clause["kind"] in IO_KINDS + ("spec",) for clause in clauses)
        effective = effective_mark(
            own_marks, clauses, marks, "unconfined" in own_marks or (unconfined and not has_io),
        ) if is_function else {"panics": "", "ends": "", "io": "", "source": ""}
        module = "::".join(it["module"])
        foreign = container.get("kind") == "extern" and container.get("abi") != "Rattle"
        row = {
            "id": own, "crate": crate["id"], "file": path, "module": module,
            "name": it["name"], "path": name, "kind": it["kind"],
            "line": source.line(it["start"]), "start": source.byte(it["start"]),
            "end": source.byte(it["end"]), "header_end": source.byte(it["header_end"]),
            "visibility": it["visibility"], "modifiers": it["modifiers"],
            "attributes": it["attributes"], "dialect": it["dialect"],
            "container_kind": container.get("kind", ""), "container": container.get("name", ""),
            "trait": container.get("trait", ""), "subject": container.get("subject", ""),
            "owner": ids.get(tuple(it["owner"])) if it["owner"] else None,
            "in_macro": it["in_macro"], "generics": squeeze(it["generics"]),
            "parameters": squeeze(it["parameters"]), "result": squeeze(it["result"]),
            "where_text": squeeze(it["where"]), "has_body": it["has_body"],
            "foreign": foreign and is_function, "abi": container.get("abi") or it["abi"],
            "marks": own_marks, "panics": effective["panics"], "ends": effective["ends"],
            "io": effective["io"], "mark_source": effective["source"],
            "is_test": "test" in words, "should_panic": "should_panic" in words,
            "ignored": "ignore" in words, "cfg_test": it["cfg_test"] or "test" in words,
            "reachable": file["reachable"], "loops": len(it["loops"]), "proves": it["proves"],
            "closures": it["closures"],
        }
        self.facts["items"].append(row)
        self.parsed_items[own] = (file["parser"], it)
        table = {"struct": self.structs, "enum": self.enums, "const": self.constants, "static": self.constants}.get(it["kind"])
        if table is not None:
            table.setdefault((crate["id"], name if table is self.constants else it["name"]), []).append(row)
        for number, clause in enumerate(clauses):
            line = source.line(clause["start"])
            self.facts["clauses"].append({
                "id": f"{own}/{number}", "item": own, "position": number, "kind": clause["kind"],
                "name": clause["name"], "text": clause["text"], "line": line,
                "start": source.byte(clause["start"]), "end": source.byte(clause["end"]),
            })
            self.add_references(
                crate, f"{own}/{number}", "clause", clause["text"], path, line, imports, it["module"],
            )
        if is_function:
            for number, call in enumerate(it["callees"]):
                before = source.text[:call["start"]]
                receiver = receiver_of(before) if call["kind"] == "method" else None
                self.facts["calls"].append({
                    "caller": own, "position": number, "kind": call["kind"], "name": call["name"],
                    "line": source.line(call["start"]), "start": source.byte(call["start"]),
                    "on_self": before.rstrip().endswith("self."),
                    "receiver": receiver,
                    "receiver_type": declared_type(receiver, it["parameters"], source.text[it["start"]:call["start"]]) if receiver else None,
                    "arity": arity(source.text, call["open"]) if call.get("open") is not None else None,
                })

    def add_references(self, crate, owner, kind, text, file, line, imports, module):
        """The definitions of `specs/` that a clause names, directly or by a `ghost` import."""
        names, library = self.names_for(crate), inside(crate["package"], f"specs/Lib.antt")
        local = {}
        for where, name, form, path, outer in imports:
            if module[:len(where)] == where:
                local[name] = (form, path, outer)
        done = set()
        for name, _ in antt_names(text):
            if name in done:
                continue
            done.add(name)
            first, _, rest = name.partition(".")
            if first in ("specs", "ForTests") and rest:
                via, base = first, library
                if first == "ForTests":
                    base = inside(crate["package"], f"specs/ForTests.antt")
                found = {"status": "unresolved"}
                if self.workspace.is_file(base):
                    found = names.dotted(base, rest)
            elif first in local:
                form, path, outer = local[first]
                if not path.startswith("Rattle.") or ".types" in path:
                    continue
                status, base = names.module(path)
                via, found = "import", {"status": status if status != "file" else "unresolved"}
                if base and form == "from":
                    found = names.dotted(base, outer + ("." + rest if rest else ""))
                elif base:
                    found = names.dotted(base, rest) if rest else {"status": "module", "file": base}
            else:
                continue
            self.facts["spec_references"].append({
                "owner": owner, "owner_kind": kind, "crate": crate["id"], "name": name, "via": via,
                "status": found["status"], "definition_file": found.get("file"),
                "definition_name": found.get("name"), "definition_line": found.get("line"),
                "file": file, "line": line,
            })

    def read_loose_files(self):
        """Files that no crate has, such as the inputs of `errors_test`. They are only scanned."""
        known = {it["path"] for it in self.facts["files"]}
        tested = set()
        for rule in self.facts["rules"]:
            source = rule["attributes"].get("src")
            if rule["kind"] == "errors_test" and isinstance(source, str):
                tested.add(inside(rule["package"], source.lstrip(":")))
        for folder in self.folders:
            for path in self.workspace.files(folder, (".rt", ".rs")):
                if path in known:
                    continue
                crate = {
                    "id": f"loose:{path}", "name": os.path.basename(path)[:-3], "kind": "loose",
                    "origin": "project", "uses_core": False,
                    "package": os.path.dirname(path), "root": path, "proved": False,
                    "rule_kinds": ["errors_test"] if path in tested else [], "rule_names": [],
                    "deps": [], "test_deps": [], "unproved": [], "unproved_tests": [], "axioms": [],
                    "o3": False, "optimize_too": False, "foreign_deps": [], "dep_crates": [],
                    "marks": [], "settings": [], "dialect": "", "unconfined": False,
                    "limited_modules": [], "default_tactics": [], "has_foreign": False,
                }
                self.crates.append(crate)
                scope = Scope([], [])
                parser = FileParser(self.workspace.read(path), scope)
                usual = "rust" if path.endswith(".rs") else "rattle"
                scope.dialect = inner_dialect(parser, 0) or usual
                parser.run()
                file = {"path": path, "module": [], "dialect": scope.dialect, "reachable": True, "parser": parser}
                texts = [squeeze(it["text"]) for it in parser.inner_attributes if not it["module"]]
                crate["marks"] = sorted({it for it in texts if it in ("total", "never_panics")})
                crate["settings"], crate["dialect"] = texts, scope.dialect
                self.read_file(crate, file, set(crate["marks"]), False, {})
                self.facts["crates"].append(crate)

    # Specs

    def read_spec_definitions(self, crate):
        if crate["kind"] == "loose":
            return
        for folder in ("specs", "lemmas"):
            for path in self.workspace.files(inside(crate["package"], f"{folder}"), (".antt",)):
                for it in self.workspace.parsed(path)["declarations"]:
                    self.facts["spec_definitions"].append({
                        "crate": crate["id"], "file": path, "name": it["name"], "kind": it["kind"],
                        "public": it["public"], "modifiers": it["modifiers"], "folder": folder,
                        "line": self.workspace.line(path, it["start"]),
                        "signature": it["signature"], "holes": it["holes"],
                        "link_target": self.link_target(path), "use": "",
                    })

    def mark_used_specs(self):
        """Says of each definition whether a clause reaches it, through other definitions or not."""
        by_id = {it["id"]: it for it in self.crates}
        packages = sorted({(it["package"], it["id"]) for it in self.crates if it["kind"] != "loose"}, reverse=True)

        def crate_of(path):
            for package, name in packages:
                if not package or path.startswith(package + "/"):
                    return by_id[name]
            return None

        direct, reached = set(), set()
        for it in self.facts["spec_references"]:
            if it["status"] == "resolved":
                direct.add((it["definition_file"], it["definition_name"]))
        waiting = sorted(direct)
        while waiting:
            file, name = waiting.pop()
            if (file, name) in reached:
                continue
            reached.add((file, name))
            crate = crate_of(file)
            if crate is None:
                continue
            names = self.names_for(crate)
            for declared in self.workspace.parsed(file)["declarations"]:
                if declared["name"] != name:
                    continue
                for reference in declared["references"]:
                    found = names.dotted(file, reference, private=True)
                    if found["status"] == "resolved":
                        key = (found["file"], found["name"])
                        if key not in reached:
                            waiting.append(key)
        cited = self.names_cited_by_proofs()
        for it in self.facts["spec_definitions"]:
            key = (it["file"], it["name"])
            if key in direct:
                it["use"] = "clause"
            elif key in reached:
                it["use"] = "through a definition"
            elif (it["crate"], it["name"]) in cited:
                it["use"] = "proofs only"
            else:
                it["use"] = "none"

    def names_cited_by_proofs(self):
        """Words that `proofs/`, or another file of `specs/`, of a crate or of one above it has."""
        cited, words = set(), {}
        for crate in self.crates:
            if crate["kind"] == "loose":
                continue
            found = set()
            for folder in ("proofs", "specs", "lemmas"):
                for path in self.workspace.files(inside(crate["package"], f"{folder}"), (".antt",)):
                    parsed = self.workspace.parsed(path)
                    for it in parsed["imports"]:
                        found.update(outer for outer, _ in it["names"])
                    for it in parsed["declarations"]:
                        found.update(part for name in it["references"] if name != it["name"] for part in name.split("."))
            words[crate["id"]] = found
        for crate in self.crates:
            if crate["kind"] != "loose":
                for below in self.crates_below(crate):
                    cited.update((below["id"], name) for name in words[crate["id"]])
        return cited


def extract(folders, revision="", jobs=1, rattle=None, library=True):
    """The facts of every crate in `folders`, as {table: rows}. `rattle` is Rattle's `rattle/`
    folder; by default the folder that holds the project, or the one its `MODULE.bazel` overrides.
    """
    root = find_workspace(folders[0])
    workspace = Workspace(root, rattle or find_rattle(root))
    return Extraction(workspace, folders, revision, jobs, library).run()


# Calls: cheap, sound signals only (P2, task A5). Each gives None when it cannot be sure.

_RECEIVER = re.compile(r"(?<![\w.:)\]>?'\"])([A-Za-z_]\w*)\s*\.\s*\Z")
_PARAMETER = re.compile(r"^\s*(?:mut\s+)?([A-Za-z_]\w*)\s*:\s*(.+?)\s*\Z", re.S)
_LET = re.compile(r"\blet\s+(?:mut\s+)?([A-Za-z_]\w*)\s*(:\s*([^=;]+?))?\s*(?:=|;)")


def receiver_of(before):
    """The plain variable before `.name(`: `x` in `x.len()`, but nothing in `a.b.len()`, `f().len()`,
    `self.len()` or `x?.len()`."""
    found = _RECEIVER.search(before)
    if not found or found.group(1) in ("self", "Self", "super", "crate"):
        return None
    return found.group(1)


def split_top(text, separator=","):
    """`text` split at `separator` outside brackets, or None if a `|`, `<` or quote makes that unsure."""
    parts, depth, last = [], 0, 0
    for index, char in enumerate(text):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif depth == 0 and char in "|<\"'":
            return None
        elif depth == 0 and char == separator:
            parts.append(text[last:index])
            last = index + 1
    parts.append(text[last:])
    return parts


def arity(text, opening):
    """How many arguments a call at `(` has, or None if it cannot be counted without guessing."""
    depth, index = 0, opening
    while index < len(text):
        char = text[index]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                break
        index += 1
    else:
        return None
    inner = text[opening + 1:index]
    if not inner.strip():
        return 0
    parts = split_top(inner)
    if parts is None:
        return None
    return len([it for it in parts if it.strip()])


def declared_type(name, parameters, body):
    """The type that a parameter or an annotated `let` declares for `name`, or None. The last `let`
    of that name before the call decides; if it has no annotation, or the name is bound any other
    way in between (a pattern, a closure's parameter, `for`), the type is unknown."""
    declared = None
    for part in split_top(parameters.strip().strip("()")) or []:
        found = _PARAMETER.match(part)
        if found and found.group(1) == name:
            declared = found.group(2)
    lets = [it for it in _LET.finditer(body) if it.group(1) == name]
    after = 0
    if lets:
        last = lets[-1]
        declared, after = (last.group(3) if last.group(2) else None), last.end()
    rest = body[after:]
    rebinding = re.compile(rf"\bfor\s+(?:mut\s+)?{name}\b|\|[^|]*\b{name}\b[^|]*\||\b[A-Z]\w*\(\s*(?:mut\s+|ref\s+)?{name}\s*[,)]"
                           rf"|\blet\s+[^=;]*[(,{{]\s*(?:mut\s+)?{name}\b|\b{name}\s*@")
    if declared and rebinding.search(rest):
        return None
    return " ".join(declared.split()) if declared else None


def uses_of(parser):
    """Each module's `use` names, as {module path: {local name: full path}}."""
    found = {}
    for it in parser.uses:
        found.setdefault(tuple(it["module"]), {}).update(use_tree(it["text"]))
    return found


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v.extract", description=__doc__.split("\n")[0])
    options.add_argument("folders", nargs="+", metavar="FOLDER")
    options.add_argument("--out", default="out/facts", help="the outputs' path, without an ending")
    options.add_argument("--revision", default="", help="the source's revision, to record")
    options.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    options.add_argument("--rattle", help="Rattle's `rattle/` folder, if the project isn't inside it "
                         "and its MODULE.bazel doesn't override `rattle` with a local path")
    options.add_argument("--no-library", action="store_true", help="don't read Rattle's library")
    given = options.parse_args(arguments)
    for folder in given.folders + ([given.rattle] if given.rattle else []):
        if not os.path.isdir(folder):
            options.error(f"no folder {folder}")
    facts = extract(given.folders, given.revision, given.jobs, given.rattle, not given.no_library)
    for line in store.write(facts, given.out):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
