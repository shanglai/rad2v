"""Metrics, the two axes of each function, and review prompts, each computed from facts by a rule
stated here.

None of them says that code meets its contract. Only Rattle's compiler decides that. A review prompt
is a question for a reader, never a verdict on the program.
"""

import re

from .contracts import IO_KINDS, effective_mark, is_functional, names_limit

FUNCTIONS = ("fn", "async fn", "asm fn", "closure", "async block")

# Two independent axes. `claim` is what its contract states beyond safety; `behavior` is what it
# promises of panics and ending. Each value names the line of Rattle's `docs/REFERENCE.md` (at the
# pinned commit) that its rule rests on. The first rule that holds, from the top, gives the value.
CLAIMS = {
    "none": "No build proves it: its crate's rule has `proved = False`, it is in a file of no "
    "crate, or its module is in the rule's `unproved` or `unproved_tests` (REFERENCE.md:54; "
    "`bazel/rules.bzl`).",
    "functional+effects": "`functional`, and confined, with a clause on IO or a limit: `requires "
    "io`, `always io`, `ensures io`, a `spec` with `this-clauses`, or an entry for its module in "
    "`specs/Allows.antt` (REFERENCE.md:193-197).",
    "functional": "A clause states a result: an `ensures`, `ensures io` or `ensures*` other than "
    "`⊤`, or a `spec` that is more than a limit (REFERENCE.md:131-132, 189, 195-196).",
    "safe": "Nothing above: Rattle's default promise, no undefined behavior and no IO of its own "
    "(REFERENCE.md:130).",
}
BEHAVIORS = {
    "total": "Its effective mark says that it never panics and always ends (REFERENCE.md:134, 143).",
    "may-not-end": "It never panics, but may not end: `#[never_panics]`, `#![never_panics]` or "
    "`panics_only_if { ⊥ }` without `total_if { ⊤ }` (REFERENCE.md:133, 191).",
    "may-panic": "It ends if it doesn't panic: `total_if { ⊤ }` with no promise against panics "
    "(REFERENCE.md:190-191).",
    "may-panic-may-not-end": "Nothing above: the default, which may panic or never return "
    "(REFERENCE.md:130). A condition in `total_if` or `panics_only_if` counts as `may`, and adds "
    "the deduction `conditional`.",
}

DEDUCTIONS = {
    "axioms-in-scope": "Its crate, or one that it depends on, lists `axioms`.",
    "foreign-assumed": "It is foreign, so its contract is assumed.",
    "foreign-in-crate": "Its crate declares foreign functions or links foreign code.",
    "unproved-module": "Its crate's `unproved` or `unproved_tests` covers it.",
    "holes": "An answer for it has a hole.",
    "unconfined": "It may do any IO (REFERENCE.md:135, 139).",
    "conditional": "It panics, or ends, only under a condition that its clauses state "
    "(REFERENCE.md:190-191).",
    "macro-template": "It is in a `macro_rules!` body, so each expansion differs.",
    "external-trait": "Its contract is in a trait that neither the project nor Rattle's library "
    "has, and isn't counted.",
    "library-trait": "Its contract comes from a trait of Rattle's library.",
}

RULES = {
    "D01": "A `pub` function has no clause, of its own or from its trait.",
    "D02": "A contract names something of `specs` that isn't defined.",
    "D03": "Nothing uses a definition of `specs`: no contract, proof or other definition.",
    "D04": "No contract reaches a definition of `specs`, but a proof or a dead definition uses it.",
    "D05": "An answer in `proofs/` names no function of the crate.",
    "D06": "A function with a body has clauses, but no answer and no default tactic.",
    "D07": "`unproved_tests` lists a module.",
    "D08": "The crate is `#![total]`, but its `main` is unconfined.",
}

# What each rule asks a reader to look at. None of them is a verdict on the program.
CATEGORIES = {
    "missing contract": ("D01",),
    "missing answer": ("D06",),
    "broken link": ("D02", "D05"),
    "unused spec": ("D03",),
    "spec outside contracts": ("D04",),
    "exempt from proof": ("D07",),
    "conflicting claims": ("D08",),
}
CATEGORY_OF = {rule: name for name, rules in CATEGORIES.items() for rule in rules}
# Prompts that a viewer hides unless asked: D04 is mostly lemmas that proofs use.
HIDDEN_BY_DEFAULT = ("D04",)

MAX_DEPTH, MAX_STEPS = 12, 200


def last_word(text):
    """`&mut a::Vec<T>` is `Vec`."""
    words = re.findall(r"[A-Za-z_]\w*", re.sub(r"<.*", "", text, flags=re.S))
    return words[-1] if words else ""


def compute(extraction):
    Metrics(extraction).run()


class Metrics:
    def __init__(self, extraction):
        self.extraction, self.facts = extraction, extraction.facts
        self.crates = {it["id"]: it for it in extraction.crates}
        self.library = {it for it, crate in self.crates.items() if crate.get("origin") == "library"}
        self.items = [it for it in self.facts["items"] if it["kind"] in FUNCTIONS]
        self.by_id = {it["id"]: it for it in self.items}
        self.of_crate, self.paths, self.methods = {}, {}, {}
        for it in self.items:
            self.of_crate.setdefault(it["crate"], []).append(it)
            if it["kind"] in ("closure", "async block"):
                continue
            self.paths.setdefault((it["crate"], it["path"]), it)
            if it["container_kind"] in ("impl", "trait"):
                self.methods.setdefault((it["crate"], it["name"]), []).append(it)
        self.clauses = {}
        for it in self.facts["clauses"]:
            self.clauses.setdefault(it["item"], []).append(it)
        self.below = {
            it: [found["id"] for found in extraction.crates_below(crate)]
            for it, crate in self.crates.items()
        }
        self.rows = {}

    def run(self):
        self.match_answers()
        self.resolve_calls()
        self.measure_functions()
        self.find_discrepancies()
        self.summarize()
        self.build_processes()

    def find(self, rule, crate, subject, file, line, detail):
        self.facts["review_prompts"].append({
            "rule": rule, "category": CATEGORY_OF[rule], "crate": crate, "subject": subject,
            "file": file, "line": line, "detail": detail, "shown": rule not in HIDDEN_BY_DEFAULT,
        })

    # Proofs

    def match_answers(self):
        """The function of each answer: the one with its name, or with the longest that begins it."""
        self.answers = {}
        types = {}
        macros = {it["crate"] for it in self.facts["items"] if it["kind"] == "macro" or it["in_macro"]}
        for it in self.facts["items"]:
            if it["kind"] in ("struct", "enum"):
                types.setdefault(it["crate"], set()).add(it["path"])
        values = {}
        for it in self.facts["items"]:
            if it["kind"] in ("const", "static"):
                values.setdefault(it["crate"], set()).add(it["path"])
        for answer in self.facts["proof_answers"]:
            parts, crate = answer["target"].split("-"), answer["crate"]
            answer["item"], answer["match"] = None, "none"
            for size in range(len(parts), 0, -1):
                name = "-".join(parts[:size])
                found = self.paths.get((crate, name))
                if found:
                    answer["item"] = found["id"]
                    answer["match"] = "exact" if size == len(parts) else "prefix"
                    self.answers.setdefault(found["id"], []).append(answer)
                    break
                if name in values.get(crate, ()):
                    answer["match"] = "value"
                    break
                if name in types.get(crate, ()):
                    # A derived function, or a goal about the type: `-threads`, `-agrees`.
                    answer["match"] = "derived" if parts[size:size + 1] == ["impl"] else "type"
                    break
            else:
                if "!" in answer["target"] or crate in macros:
                    answer["match"] = "maybe macro"

    def covered_by(self, item):
        """The default tactic with the longest prefix that the function's name begins with."""
        best = None
        for name in self.crates[item["crate"]]["default_tactics"]:
            prefix = name[:-len("default_tactic")].rstrip("-")
            if not prefix or item["path"] == prefix or item["path"].startswith(prefix + "-"):
                if best is None or len(name) > len(best):
                    best = name
        return best

    # Calls

    def resolve_calls(self):
        """`resolved` is by path or by `self`'s type. `by name` means that no other function that the
        crate can see, nor any of Rattle's library, has the method's name. No types are inferred.
        """
        library = self.extraction.workspace.library_names()
        for call in self.facts["calls"]:
            call["approximate"], call["target"], call["candidates"] = True, None, 0
            caller, name = self.by_id[call["caller"]], call["name"]
            if caller["crate"] in self.library:
                call["resolution"] = "not resolved: in the library"
                continue
            if call["kind"] in ("macro", "constructor"):
                call["resolution"] = call["kind"]
                continue
            by_name = call["kind"] == "method" or name.startswith("<..>")
            found = []
            if call["on_self"]:
                subject = last_word(caller["subject"] or caller["container"])
                found = self.associated([caller["crate"]], subject, name)
                by_name = by_name and not found
            found = found or self.callees(caller, call["kind"], name)
            call["candidates"] = len(found)
            if not found:
                call["resolution"] = "external"
            elif len(found) > 1 or by_name and name.split("::")[-1] in library:
                call["resolution"] = "ambiguous"
            else:
                call["resolution"] = "by name" if by_name else "resolved"
                call["target"] = found[0]["id"]

    def callees(self, caller, kind, name):
        crates = self.below[caller["crate"]]
        if kind == "method":
            return [it for crate in crates for it in self.methods.get((crate, name), [])]
        parts = name.split("::")
        if parts[0] == "<..>":
            return self.callees(caller, "method", parts[-1])
        module = caller["module"].split("::") if caller["module"] else []
        if parts[0] == "Self":
            subject = caller["subject"] or caller["container"]
            return self.associated([caller["crate"]], last_word(subject), parts[-1])
        uses = self.extraction.uses.get((caller["crate"], tuple(module)), {})
        tries = []
        if parts[0] in uses:
            tries.append(list(uses[parts[0]]) + parts[1:])
        # An inner function is named from its outer one.
        inner = caller["path"].split("-")
        tries += [inner[:size] + parts for size in range(len(inner), len(module) - 1, -1)]
        tries.append(parts)
        tries += [path[:-1] + parts if path[-1] == parts[0] else path + parts
                  for local, path in sorted(uses.items()) if local.startswith("*::")]
        for path in tries:
            found = self.at_path(caller, module, path)
            if found:
                return [found]
        if len(parts) > 1:
            owner = uses.get(parts[-2], [parts[-2]])[-1]
            return self.associated(crates, owner, parts[-1])
        return []

    def at_path(self, caller, module, path):
        crate, path = caller["crate"], list(path)
        if path and path[0] in ("crate", "self", "super"):
            at = [] if path[0] == "crate" else list(module)
            while path and path[0] in ("crate", "self", "super"):
                if path.pop(0) == "super":
                    at = at[:-1]
            path = at + path
        found = self.paths.get((crate, "-".join(path)))
        if found:
            return found
        for below in self.below[crate][1:]:
            if path and path[0] == self.crates[below]["name"]:
                return self.paths.get((below, "-".join(path[1:])))
        return None

    def associated(self, crates, subject, name):
        for crate in crates:
            found = [
                it for it in self.methods.get((crate, name), [])
                if subject in (last_word(it["subject"]), last_word(it["container"]))
            ]
            if found:
                return found
        return []

    # Levels

    def contract_of(self, item):
        """The function's clauses, what they come from, and the function that has them."""
        own = self.clauses.get(item["id"], [])
        if own or not item["trait"]:
            return own, "own" if own else "none", item["id"] if own else None
        trait = last_word(item["trait"])
        crates = self.below[item["crate"]]
        # A trait of the library that a crate's code names without its crate's own deps, such as
        # `Drop`, is in `core`, which every crate has unless `uses_core = False`.
        crates = crates + sorted(self.library - set(crates))
        for crate in crates:
            for it in self.methods.get((crate, item["name"]), []):
                if it["container_kind"] == "trait" and it["container"] == trait:
                    found = self.clauses.get(it["id"], [])
                    return found, "trait" if found else "trait without clauses", it["id"]
        return [], "external trait", None

    def measure_functions(self):
        tests = {}
        for call in self.facts["calls"]:
            if call["target"] and self.by_id[call["caller"]]["is_test"]:
                tests.setdefault(call["target"], set()).add(call["caller"])
        vocabulary = {}
        for it in self.facts["spec_references"]:
            if it["owner_kind"] == "clause":
                vocabulary.setdefault(it["owner"].rsplit("/", 1)[0], set()).add(it["name"])
        for item in self.items:
            crate = self.crates[item["crate"]]
            clauses, source, holder = self.contract_of(item)
            promise = {name: item[name] for name in ("panics", "ends", "io")}
            if source == "trait":
                has_io = any(it["kind"] in IO_KINDS + ("spec",) for it in clauses)
                unconfined = "unconfined" in item["marks"] or (crate["unconfined"] and not has_io)
                promise = effective_mark(item["marks"], clauses, crate["marks"], unconfined)
            functional = is_functional(clauses)
            answers = self.answers.get(item["id"], [])
            holes = sum(it["holes"] for it in answers)
            row = {
                "item": item["id"], "crate": item["crate"], "module": item["module"],
                "has_contract": bool(clauses), "contract_source": source, "contract_item": holder,
                "functional": functional, "spec_names": sorted(vocabulary.get(holder, ())),
                "answers": len(answers), "answer_holes": holes,
                "answer_styles": sorted({it["style"] for it in answers if it["style"]}),
                "covered_by": self.covered_by(item), "tests": len(tests.get(item["id"], ())),
                "panics": promise["panics"], "ends": promise["ends"], "io": promise["io"],
            }
            row["deductions"] = self.deductions(item, crate, row)
            row["claim"] = self.claim(item, crate, clauses, row)
            row["behavior"] = behavior(row)
            self.rows[item["id"]] = row
            self.facts["functions"].append(row)

    def claim(self, item, crate, clauses, row):
        if not crate["proved"] or "unproved-module" in row["deductions"]:
            return "none"
        if row["functional"]:
            limits = item["module"] in crate["limited_modules"] or any(
                it["kind"] in IO_KINDS or (it["kind"] == "spec" and names_limit(it["text"]))
                for it in clauses
            )
            return "functional+effects" if limits and row["io"] == "confined" else "functional"
        return "safe"

    def deductions(self, item, crate, row):
        names = [item["module"], item["path"].replace("-", "::")]
        lists = crate["unproved"] + crate["unproved_tests"]
        unproved = any(
            name == it or name.startswith(it + "::")
            for it in (entry.replace("-", "::").rstrip(":") for entry in lists) for name in names
        )
        found = {
            "axioms-in-scope": any(self.crates[it]["axioms"] for it in self.below[item["crate"]]),
            "foreign-assumed": item["foreign"],
            "foreign-in-crate": crate["has_foreign"] and not item["foreign"],
            "unproved-module": unproved,
            "holes": row["answer_holes"] > 0,
            "unconfined": row["io"] == "unconfined",
            "conditional": "conditional" in (row["panics"], row["ends"]),
            "macro-template": item["in_macro"] == "rules",
            "external-trait": row["contract_source"] == "external trait",
            "library-trait": bool(row["contract_item"]) and row["contract_source"].startswith("trait")
            and self.by_id[row["contract_item"]]["crate"] in self.library
            and item["crate"] not in self.library,
        }
        return [name for name in DEDUCTIONS if found[name]]

    # Discrepancies

    def find_discrepancies(self):
        for item in self.items:
            row, where = self.rows[item["id"]], (item["file"], item["line"])
            if self.crates[item["crate"]]["kind"] == "loose" or item["in_macro"] == "rules":
                continue
            if item["crate"] in self.library:
                continue
            is_public = item["visibility"] == "pub" and not item["foreign"]
            if is_public and row["contract_source"] in ("none", "trait without clauses"):
                detail = f"claim {row['claim']}, {row['behavior']}, {row['io']}, in a {self.crates[item['crate']]['kind']}"
                self.find("D01", item["crate"], item["path"], *where, detail)
            own = [it["kind"] for it in self.clauses.get(item["id"], []) if it["kind"] != "for"]
            if own and item["has_body"] and not row["answers"] and not row["covered_by"]:
                # An inner closure's goals may be answered under its owner's name.
                owner = item["owner"] and self.rows.get(item["owner"])
                if not (item["kind"] in ("closure", "async block") and owner and owner["answers"]):
                    self.find("D06", item["crate"], item["path"], *where, "clauses: " + ", ".join(own))
        seen = set()
        for it in self.facts["spec_references"]:
            key = (it["crate"], it["name"], it["owner"])
            if it["crate"] in self.library:
                continue
            if it["status"] in ("missing", "unresolved") and key not in seen:
                seen.add(key)
                self.find("D02", it["crate"], it["name"], it["file"], it["line"], f"{it['status']}, via {it['via']}")
        for it in self.facts["spec_definitions"]:
            if it["crate"] in self.library:
                continue
            inner = it["file"].rsplit("/", 1)[-1]
            # An operator such as `◌∼◌` is used as `a ∼ b`, which isn't matched to its name.
            # The compiler itself reads `main-lock_limit`.
            if "◌" in it["name"] or it["name"] == "main-lock_limit" or it["folder"] != "specs" or inner in ("Allows.antt", "Impls.antt") or it["kind"] == "ruleset":
                continue
            if it["use"] in ("none", "proofs only"):
                rule = "D03" if it["use"] == "none" else "D04"
                detail = f"{'pub ' if it['public'] else ''}{it['kind']}"
                self.find(rule, it["crate"], it["name"], it["file"], it["line"], detail)
        for it in self.facts["proof_answers"]:
            if it["crate"] in self.library:
                continue
            if it["match"] in ("none", "maybe macro"):
                detail = f"answers `{it['target']}`"
                if it["match"] == "maybe macro":
                    detail += ", which a macro of the crate may write"
                self.find("D05", it["crate"], it["name"], it["file"], it["line"], detail)
        builds = {}
        for it in self.facts["rules"]:
            builds.setdefault((it["package"], it["name"]), it)
        for crate in self.crates.values():
            if crate["id"] in self.library:
                continue
            for module in crate["unproved_tests"]:
                rule = builds[crate["package"], crate["rule_names"][0]]
                self.find("D07", crate["id"], module, rule["file"], rule["line"], "in `unproved_tests`")
            main = self.paths.get((crate["id"], "main"))
            if "total" in crate["marks"] and main and self.rows[main["id"]]["io"] == "unconfined":
                self.find("D08", crate["id"], "main", main["file"], main["line"], "unconfined `main`")

    # Totals

    def summarize(self):
        modules, crates = {}, {}
        for item in self.items:
            if item["crate"] in self.library:
                continue
            row = self.rows[item["id"]]
            modules.setdefault((item["crate"], item["module"]), []).append((item, row))
            crates.setdefault(item["crate"], []).append((item, row))

        def totals(pairs):
            claims, behaviors = {}, {}
            for _, row in pairs:
                claims[row["claim"]] = claims.get(row["claim"], 0) + 1
                behaviors[row["behavior"]] = behaviors.get(row["behavior"], 0) + 1
            return {
                "functions": len(pairs), "claims": claims, "behaviors": behaviors,
                "public": sum(item["visibility"] == "pub" for item, _ in pairs),
                "with_contract": sum(row["has_contract"] for _, row in pairs),
                "functional": sum(row["functional"] for _, row in pairs),
                "with_answer": sum(row["answers"] > 0 for _, row in pairs),
                "tested": sum(row["tests"] > 0 for _, row in pairs),
            }

        for (crate, module), pairs in modules.items():
            self.facts["modules"].append({"crate": crate, "module": module, **totals(pairs)})
        prompts = {}
        for it in self.facts["review_prompts"]:
            counts = prompts.setdefault(it["crate"], {})
            counts[it["rule"]] = counts.get(it["rule"], 0) + 1
        for crate in self.crates:
            if crate in self.library:
                continue
            pairs, deductions = crates.get(crate, []), {}
            for _, row in pairs:
                for name in row["deductions"]:
                    deductions[name] = deductions.get(name, 0) + 1
            self.facts["crate_metrics"].append({
                "crate": crate, **totals(pairs), "tests": sum(item["is_test"] for item, _ in pairs),
                "deductions": deductions, "review_prompts": prompts.get(crate, {}),
            })

    # Processes

    def build_processes(self):
        self.calls = {}
        for it in sorted(self.facts["calls"], key=lambda it: (it["caller"], it["position"])):
            self.calls.setdefault(it["caller"], []).append(it)
        for item in self.items:
            crate = self.crates[item["crate"]]
            if crate["kind"] == "loose" or item["in_macro"] == "rules" or item["crate"] in self.library:
                continue
            kind = None
            if item["is_test"]:
                kind = "test"
            elif item["path"] == "main" and crate["kind"] == "binary":
                kind = "main"
            elif crate["kind"] == "library" and item["visibility"] == "pub" and not item["foreign"]:
                kind = "pub fn"
            if kind:
                self.build_process(item, kind)

    def build_process(self, entry, kind):
        steps, seen = [], set()
        counts = {"external": 0, "ambiguous": 0, "cut": False}

        def visit(name, depth):
            if len(steps) >= MAX_STEPS or depth > MAX_DEPTH:
                counts["cut"] = True
                return
            row, is_repeat = self.rows[name], name in seen
            holder = row["contract_item"]
            # The skeleton stops at Rattle's library: its step shows the contract, not the inside.
            in_library = row["crate"] in self.library
            steps.append({
                "process": entry["id"], "position": len(steps), "depth": depth, "item": name,
                "clauses": [it["id"] for it in self.clauses.get(holder, [])],
                "claim": row["claim"], "behavior": row["behavior"],
                "note": "repeat" if is_repeat else "library" if in_library else "",
            })
            if is_repeat or in_library:
                return
            seen.add(name)
            for call in self.calls.get(name, []):
                if call["resolution"] in counts:
                    counts[call["resolution"]] += 1
                if call["target"]:
                    visit(call["target"], depth + 1)

        visit(entry["id"], 0)
        self.facts["process_steps"] += steps
        self.facts["processes"].append({
            "id": entry["id"], "crate": entry["crate"], "entry_kind": kind, "item": entry["id"],
            "steps": len(steps), "external_calls": counts["external"],
            "ambiguous_calls": counts["ambiguous"], "is_cut": counts["cut"],
        })


def behavior(row):
    """The `BEHAVIORS` value of a row's effective `panics` and `ends`."""
    never_panics, always_ends = row["panics"] == "never", row["ends"] == "always"
    if never_panics and always_ends:
        return "total"
    if never_panics:
        return "may-not-end"
    if always_ends:
        return "may-panic"
    return "may-panic-may-not-end"
