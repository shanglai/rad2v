"""The Proof tab in plain English: for each crate, four short blocks and its evidence, from templates.

1. What was checked: who checked what, against what, and the result; on a failure, each error by its
   kind (the diagnostic catalog's code), then the compiler's own line.
2. Function by function: what several functions share, once; then a short row for each,
   with what is its own and what isn't claimed. `rad2v.proof_words` words the definitions.
3. What the proof rests on: the library's contracts, what is assumed, and the grain.
4. What it doesn't tell you.

After the crates, once per project: what Rattle's authors say of their own tool, quoted.

The evidence (command, exit status, file, hash) comes once per crate, folded. No model has a part in
any of it: a sentence here is a template of `rad2v.templates` filled from the facts it cites.
"""

import re

from . import templates as tpl
from . import toolchain
from .proof_words import ProofWords, Said
from .story import short

MOST_ERRORS, MOST_NAMES = 5, 8
MOST_SENTENCES, SHOWN_CAVEATS = 2, 2
CAVEATS = "What Rattle's authors say about its guarantees"
PROMISE_ORDER = ("ensures", "ensures*", "ensures io", "total_if", "panics_only_if", "canceled", "always io")
# The Proof tab's own leads, shorter than the parts view's.
PLAIN_LEADS = {"requires": "It needs: ", "requires io": "It needs, before the call: ", "ensures io": "When it returns: "}
QUOTED = re.compile(r'"([^"]+)" \(author\'s words, on `([^`]+)`((?:, with [^()]*?`[^`]*`)?)\)')
# An error whose text lists items that are missing, after a colon.
MISSING = re.compile(r"missing field\(s\) of `[^`]+`: (.+)$")
KEYWORDS = ("loop", "while", "for", "match", "if", "return", "break", "continue")


def quoted(text):
    text = " ".join(text.split())
    fence = "``" if "`" in text else "`"
    pad = " " if text[:1] == "`" or text[-1:] == "`" else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def once(text, before):
    """A comment that the row quoted already, on the same definition, isn't quoted again."""
    def shorter(found):
        if f'"{found.group(1)}" (author\'s words, on `{found.group(2)}`' not in before:
            return found.group()
        return tpl.render("proof.author.again", name=found.group(2), given=found.group(3))
    return QUOTED.sub(shorter, text)


def words_of(code):
    """`typeck::Error::UnsatisfiedBound` -> `unsatisfied bound`; `check@axioms.rt` -> `check`."""
    name = code.split("@")[0].split("::")[-1]
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|_", " ", name).lower()


class ProofView(ProofWords):
    """Mixed into `Pack`: `proof_view` writes the `proof` document."""

    def names_text(self, items):
        names = [f"`{self.name(it)}`" for it in items[:MOST_NAMES]]
        if len(items) > MOST_NAMES:
            names.append(f"{len(items) - MOST_NAMES} more")
        return ", ".join(names)

    def proof_view(self):
        self.doc("proof")
        if self.is_workspace:
            self.workspace_proof_top()
        for crate in self.crate_order if self.is_workspace else self.scope:
            node = f"crate:{crate}"
            self.h(f"Crate `{crate}`", 3, node=node, anchor=f"crate-{crate}")
            items = [it for it in self.part_items if self.items[it]["crate"] == crate]
            cid = self.crate_status_fact(crate)
            if self.is_workspace:
                self.fold("Show what was checked, function by function")
            self.h("What was checked", 4, anchor=f"checked-{crate}")
            self.what_was_checked(crate, cid, items)
            self.h("Function by function", 4, anchor=f"means-{crate}")
            self.function_by_function(crate, items)
            proved = self.value_of(cid, "value") == "success"
            self.h("What the proof rests on" if proved else "What a proof would rest on", 4, anchor=f"rests-{crate}")
            self.what_it_rests_on(crate, cid, items)
            self.h("What it does not tell you", 4, anchor=f"not-{crate}")
            self.what_it_leaves_open(items)
            self.evidence_once(crate, cid, node)
            if self.is_workspace:
                self.fold_end()
        self.caveats()

    # Block 1

    def what_was_checked(self, crate, cid, items):
        outcome, row = self.value_of(cid, "value"), self.crate_status.get(crate) or {}
        statuses = {it: self.value_of(self.status_fact(it), "value") for it in items}
        covered = [it for it in items if statuses[it] == "verdict"]
        node = [f"crate:{crate}"]
        errors = self.diagnostics_of(crate)
        if outcome == "success" and row.get("proved"):
            text = tpl.render("proof.checked", count=len(covered), total=len(items), crate=crate)
            self.p(text, [cid] + [self.status_fact(it) for it in covered[:MOST_NAMES]], nodes=node)
        elif outcome == "success":
            self.p(tpl.render("proof.unproved_crate", crate=crate), [cid], nodes=node)
        elif outcome in ("incompatible", "not-run", "unknown"):
            self.p(self.reading(cid), [cid], nodes=node)
            passed = [it for it in items if statuses[it] == "trial-passed"]
            if passed:
                self.p(tpl.render("proof.trial", names=self.names_text(passed)), [self.status_fact(it) for it in passed[:MOST_NAMES]], nodes=node)
        else:
            self.p(tpl.render("proof.failed", crate=crate, count=len(items)), [cid], nodes=node)
            if not errors:
                self.p(tpl.render("proof.failed.elsewhere", detail=short(row.get("detail") or outcome, 300)), [cid], nodes=node)
        for ident in errors[:MOST_ERRORS]:
            about = self.item_named_by(ident)
            place = self.value_of(ident, "place")
            self.li(f"{self.reading(ident)} The compiler's line: {quoted(short(self.value_of(ident, 'original'), 300))}" + (f" (`{place}`)." if place else "."),
                    [ident], nodes=node + ([self.fid(about)] if about else []))
            self.missing_items(ident, about, node)
        if len(errors) > MOST_ERRORS:
            self.p(tpl.render("proof.more_errors", count=len(errors) - MOST_ERRORS), errors[MOST_ERRORS:], nodes=node)
        note = next(iter(self.status.get("compiler", [])), None)
        if errors and note and not note["matches"]:
            self.p(note["note"], [self.rule_fact("catalog.compiler", note["note"], "rad2v/diagnostics.json")], nodes=node)

    def missing_items(self, ident, about, node):
        """The item that the error says is missing, and each step of the named function whose callee or keyword is in that
        item's name: two facts side by side. rad2v doesn't know whether one leads to the other, and doesn't say so."""
        found = MISSING.search(self.value_of(ident, "original") or "")
        if not found or not about:
            return
        name, sk, ids = self.name(about), self.control.get(about) or {"calls": [], "steps": []}, self.control_facts(about)
        for missing in [it.strip(" `.") for it in found.group(1).split(",")]:
            parts = re.split(r"[-_]", missing.lower())
            steps, basis, places = [], [ident], []
            for call in sk["calls"]:
                words = call["callee"].split("::")[-1].split(".")[-1].lower().split("_")
                if call["id"] in ids and any(parts[i:i + len(words)] == words for i in range(len(parts))):
                    steps.append(tpl.render("proof.missing_item.step", name=name, call=call["text"], place=f"{self.items[about]['file']}:{call['line']}", when=self.when(call["guard"])))
                    basis.append(ids[call["id"]])
                    places += self.value_of(ids[call["id"]], "steps")
            for step in sk["steps"]:
                if step["kind"] in KEYWORDS and step["kind"] in parts:
                    steps.append(tpl.render("proof.missing_item.keyword", name=name, word=step["kind"], place=f"{self.items[about]['file']}:{step['line']}"))
                    basis.append(self.fid(about))
                    places.append(f"{self.fid(about)}:{step['id']}")
            if not steps:
                steps, basis = [tpl.render("proof.missing_item.none", name=name)], basis + [self.fid(about)]
            self.li(tpl.render("proof.missing_item", missing=missing, steps=" ".join(steps)), basis, steps=places, nodes=node + [self.fid(about)])

    def item_named_by(self, ident):
        subject = self.value_of(ident, "subject")
        return subject if subject in self.items else None

    def diagnostics_of(self, crate):
        """The facts of the errors that the crate's build printed, in the order it printed them."""
        found = []
        run = (self.crate_status.get(crate) or {}).get("run")
        for row in self.status.get("diagnostics", []):
            if row["crate"] != crate or row["run"] != run:
                continue
            item, code = row["item"], row["code"]
            about = f" about `{self.name(item)}`" if item else ""
            words = self.error_docs.get(code)
            if code == "unclassified":
                template, fields = "diagnostic.unclassified", {"about": about}
            elif item and code in ("prover::Error::Unanswered", "prover::Error::TacticFailed"):
                template, fields = "diagnostic." + code.split("::")[-1], {"name": self.name(item), "code": code}
            elif words:
                template, fields = "diagnostic.described", {"about": about, "code": code, "doc": words.rstrip(".")}
            else:
                template, fields = "diagnostic.named", {"about": about, "code": code, "words": words_of(code)}
            at = f", line {row['line']}" if row["line"] else ""
            about_run = self.runs.get(row["run"], {})
            command = " ".join(about_run.get("command") or [])
            ident = self.fact("status", f"diagnostic:{row['run']}:{row['line']}", tpl.STATUS, template, tpl.render(template, **fields),
                              subject=item or crate, value=code, code=code, original="error: " + row["message"], place=row["place"],
                              evidence=tpl.render("evidence", file=row["file"], at=at, sha=(row["sha256"] or "")[:12], copy=self.copy_words(row["file"]), command=short(command, 400), exit=about_run.get("exit")),
                              evidence_row={k: row.get(k) for k in ("run", "file", "sha256", "line", "place")})
            if ident not in found:
                found.append(ident)
        return found

    @property
    def error_docs(self):
        if not hasattr(self, "_error_docs"):
            from .catalog import Catalog
            self._error_docs = Catalog().docs if self.status.get("diagnostics") else {}
        return self._error_docs

    # Block 2

    def promise_lines(self, item):
        """What a function's contract promises, as [{text, ids, names, notes, first, label}]: its own words first, then
        what holds after each system call, then its behavior."""
        row, fn = self.rows[item], self.fid(item)
        features = {f["how"]: f["id"] for f in self.features if f["part"] == fn}
        holder, lines, kinds = row["contract_item"], [], set()
        clauses = sorted(self.clauses.get(holder or "", []), key=lambda it: it["position"])
        for clause in clauses:
            if clause["kind"] not in PROMISE_ORDER:
                continue
            kinds.add(clause["kind"])
            text, said = self.clause_line(clause)
            how = "`" + f"{clause['kind']} {{ {' '.join(clause['text'].split())} }}" + "`"
            lines.append({"text": text, "ids": said.ids, "names": said.names, "notes": said.notes, "templates": said.templates,
                          "order": PROMISE_ORDER.index(clause["kind"]), "label": features.get(how)})
        axes = dict(zip(("claim", "behavior", "io"), self.axis_facts(item)))
        if not clauses:
            text = tpl.render("proof.default")
            lines.append({"text": text, "ids": [self.rule_fact("proof.default", text, "docs/HOW-RAD2V-WORKS.md")], "order": 7})
        if row["panics"] == "never" and "panics_only_if" not in kinds:
            lines.append({"text": tpl.render("proof.never_panics"), "ids": [axes["behavior"]], "order": 8})
        if row["ends"] == "always" and "total_if" not in kinds:
            lines.append({"text": tpl.render("proof.ends"), "ids": [axes["behavior"]], "order": 8})
        if row["io"] == "confined":
            lines.append({"text": tpl.render("proof.confined"), "ids": [axes["io"]], "order": 9})
        return sorted(lines, key=lambda it: it["order"])

    def clause_line(self, clause):
        """(sentence, Said) for a clause, its definitions unfolded one level (`rad2v.proof_words`)."""
        ident, sentence = tpl.clause_sentence(clause["kind"], clause["text"], clause["name"] or "")
        if ident in self.TRIVIAL:
            said = Said()
            said.ids.append(self.clause_fact(clause))
            return sentence, said
        lead = PLAIN_LEADS.get(clause["kind"]) or self.LEADS.get(clause["kind"], f"Its `{clause['kind']}` clause: ")
        if clause["name"]:
            lead = lead[:-2] + f" (`{clause['name']}`): "
        return self.said_by(clause, lead)

    def function_by_function(self, crate, items):
        """What several functions share, once; then one short row for each, with what is its own."""
        lines, how, holders = {}, {}, {}
        for item in items:
            status = self.value_of(self.status_fact(item), "value")
            how[item] = "" if status == "verdict" else tpl.render("proof.shared.assumed" if status == "assumed" else "proof.shared.stated")
            lines[item] = self.promise_lines(item)
            for line in lines[item]:
                found = holders.setdefault((line["text"], how[item]), [])
                if item not in found:
                    found.append(item)
        # Lines that the same functions share are said together.
        groups = {}
        for (text, state), found in holders.items():
            if len(found) > 1:
                groups.setdefault((tuple(found), state), []).append(text)
        for (found, state), texts in sorted(groups.items(), key=lambda it: -len(it[0][0])):
            first = {line["text"]: line for line in lines[found[0]]}
            ids = [i for text in texts for it in found for line in lines[it] if line["text"] == text for i in line["ids"]]
            who, more = self.who(found, items)
            notes = [n for text in texts for n in first[text].get("notes", [])]
            self.li(tpl.render("proof.shared", who=who, how=state, said=" ".join(texts)), ids + [self.status_fact(it) for it in found],
                    nodes=[f"crate:{crate}"] + [self.fid(it) for it in found], more=more + notes,
                    names=[n for text in texts for n in first[text].get("names", [])])
        shared = {(text, it) for (found, _), texts in groups.items() for text in texts for it in found}
        rows = [self.proof_row(it, [line for line in lines[it] if (line["text"], it) not in shared], bool(how[it])) for it in items]
        used = {i for item in items for line in lines[item] for i in line["ids"]}
        if any(i[0] == "A" for i in used) or any("author's words" in row["cells"][1] for row in rows):
            text = tpl.render("proof.authors_words")
            self.li(text, [self.rule_fact("proof.authors_words", text, "docs/HOW-RAD2V-WORKS.md")], nodes=[f"crate:{crate}"])
        self.table(["Function", "What is proved", "Not claimed"], rows)

    def who(self, found, items):
        """(the functions a shared line is about, in a few words; the names that go under it)"""
        rest = [it for it in items if it not in found]
        if not rest:
            return f"All {len(items)} functions", []
        if len(found) > 4 and len(rest) <= 3:
            return "Every function but " + ", ".join(f"`{self.name(it)}`" for it in rest), []
        names = [f"`{self.name(it)}`" for it in found]
        if len(found) <= 4:
            return ", ".join(names), []
        return f"{len(found)} of {len(items)} functions", ["They are " + ", ".join(names) + "."]

    def proof_row(self, item, own, unproved):
        """One row: at most two sentences of what is the function's own, then its needs; the rest under the row."""
        fn, row = self.fid(item), self.rows[item]
        sid = self.status_fact(item)
        status, name = self.value_of(sid, "value"), self.name(item)
        needs, names, notes = [], [], []
        for clause in sorted(self.clauses.get(row["contract_item"] or "", []), key=lambda it: it["position"]):
            if clause["kind"] in self.NEEDS:
                text, said = self.clause_line(clause)
                needs.append({"text": text, "ids": said.ids, "names": said.names, "notes": said.notes})
        shown, below = own[:MOST_SENTENCES], own[MOST_SENTENCES:]
        for it in needs:
            it["text"] = once(it["text"], " ".join(line["text"] for line in shown))
        parts = [it["text"] for it in shown] or [tpl.render("proof.row.above")]
        if needs:
            parts.append(needs[0]["text"])
        below += needs[1:]
        for it in own + needs:
            names += [n for n in it.get("names", []) if n not in names]
        for it in shown + needs[:1]:
            notes += [n for n in it.get("notes", []) if n not in notes]
        more = [it["text"] for it in below] + notes + [n for it in below for n in it.get("notes", []) if n not in notes]
        if row["contract_item"] and row["contract_item"] != item and row["contract_source"] in ("trait", "trait without clauses"):
            template = "contract.from_trait" if row["contract_source"] == "trait" else "contract.trait_without_clauses"
            more.append(tpl.render(template, name=name, holder=self.name(row["contract_item"]), crate=self.items[row["contract_item"]]["crate"]))
        said = " ".join(parts)
        if status == "verdict":
            proved = tpl.render("proof.row.proved", said=said)
        elif status == "assumed":
            proved = tpl.render("proof.row.assumed", said=said)
        else:
            why = self.why_not_proved(item, status)
            proved = tpl.render("proof.row.not_proved", why=why, said=said)
        gaps = []
        if row["ends"] != "always":
            gaps.append("proof.gap.ends" if row["ends"] == "may" else "proof.gap.ends_if")
        if row["panics"] != "never":
            gaps.append("proof.gap.panics" if row["panics"] == "may" else "proof.gap.panics_if")
        if row["claim"] == "none":
            gaps.append("proof.gap.nothing")
        elif row["claim"] == "safe":
            gaps.append("proof.gap.result")
        if row["io"] == "unconfined":
            gaps.append("proof.gap.io")
        listed = "; ".join(tpl.render(it) for it in gaps) or tpl.render("proof.gap.none")
        basis = list(dict.fromkeys([fn, sid] + [i for it in own + needs for i in it["ids"]] + self.axis_facts(item)))
        cells = [f"`{name}`", proved, listed[0].upper() + listed[1:] + "."]
        slots = [[it["label"], it["text"]] for it in own if it.get("label") in self.model_slots]
        return {"cells": cells, "ids": basis, "nodes": [fn], "more": more, "names": names, "slots": slots}

    def why_not_proved(self, item, status):
        """What follows "Not proved", from the status and what the compiler named. The crate's reason is said above."""
        proof = self.proof.get(item) or {}
        if status == "trial-passed":
            return ": " + tpl.render("proof.why.trial")
        if status not in ("build-failed", "unanswered-goal", "tactic-failed"):
            return ": " + tpl.render("proof.why.not_run", reason=(proof.get("reason") or "no evidence folder was given").rstrip("."))
        return tpl.render("proof.why.named") if item in self.named_in(self.items[item]["crate"]) else ""

    # Block 3

    def at_least(self, items):
        """`at least ` when some call of these functions leads to nothing that rad2v resolved: it may be one more."""
        return "at least " if self.unresolved_calls(items) else ""

    def unresolved_calls(self, items):
        return sum(call["resolution"] in ("ambiguous", "external") for it in items for call in self.calls.get(it, []))

    def what_it_rests_on(self, crate, cid, items):
        node = [f"crate:{crate}"]
        mine, outside, beside = {self.fid(it) for it in items}, {}, {}
        for process in self.tree["processes"]:
            for leaf in process["leaves"]:
                if leaf["from"] in mine and leaf["origin"] == "library":
                    outside.setdefault(leaf["name"], self.leaf_items[leaf["name"]])
                elif leaf["from"] in mine and leaf["origin"] == "dependency":
                    target = self.leaf_items[leaf["name"]]
                    state = "verdict" if self.value_of(self.status_fact(target), "value") == "verdict" else "other"
                    beside.setdefault(state, {}).setdefault(target, leaf["name"])
        if outside:
            self.library_line(outside, node, self.at_least(items))
        for state, found in sorted(beside.items()):
            crates = sorted({self.items[it]["crate"] for it in found})
            self.li(tpl.render(f"proof.dependency.{state}", least=self.at_least(items), count=len(found), names=", ".join(f"`{it}`" for it in found.values()), crates=", ".join(f"`{it}`" for it in crates)),
                    [self.status_fact(it) for it in found] + [i for it in crates if it in self.outside for i in (self.crate_status_fact(it), self.outside_fact(it))], nodes=node)
        assumed = [it for it in self.part_items if self.value_of(self.status_fact(it), "value") == "assumed" and self.items[it]["crate"] == crate]
        listed = (self.crate_status.get(crate) or {}).get("axioms")
        if listed:
            self.li(tpl.render("proof.assumed", count=len(listed), names=", ".join(f"`{it}`" for it in listed[:MOST_NAMES]) + (f", {len(listed) - MOST_NAMES} more" if len(listed) > MOST_NAMES else "")),
                    [cid] + [self.status_fact(it) for it in assumed], nodes=node)
        elif assumed:
            self.li(tpl.render("proof.assumed_here", names=self.names_text(assumed)), [self.status_fact(it) for it in assumed], nodes=node)
        elif self.value_of(cid, "value") == "success":
            text = tpl.render("proof.no_axioms")
            self.li(text, [cid, self.rule_fact("proof.no_axioms", text, self.workspace.rattle("bazel/rules.bzl"))], nodes=node)
        text = tpl.render("proof.grain")
        self.li(text, [self.rule_fact("status.grain", text, "rad2v/ingest.py")], nodes=node)

    def caveats(self):
        """What Rattle's authors say about its guarantees: once per project, the first two shown, the others folded."""
        self.h(CAVEATS, 3, anchor="caveats")
        quotes = toolchain.quotes(self.workspace)
        for number, (path, file, line, quote) in enumerate(quotes):
            if number == SHOWN_CAVEATS:
                self.fold(f"Show {len(quotes) - SHOWN_CAVEATS} more")
            ident = self.fact("toolchain", f"toolchain:{file}:{line}:{quote[:24]}", tpl.TOOLCHAIN, "toolchain.quote", tpl.render("toolchain.quote", text=quote),
                              original=quote, source={"file": path, "line": line})
            self.li(tpl.render("proof.caveats.quote", text=quote, file=file, line=line), [ident])
        if len(quotes) > SHOWN_CAVEATS:
            self.fold_end()

    def library_line(self, outside, node, least):
        """The library functions the crate calls, and what the project's own build says of their crates."""
        names = [f"`{it}`" for it in list(outside)[:MOST_NAMES]] + ([f"{len(outside) - MOST_NAMES} more"] if len(outside) > MOST_NAMES else [])
        crates = sorted({self.items[it]["crate"] for it in outside.values()})
        facts = {it: self.library_fact(it) for it in crates}
        by_value = {}
        for crate, ident in facts.items():
            by_value.setdefault(self.value_of(ident, "value"), []).append(f"`{self.crates[crate]['name']}`")
        said = [tpl.render(f"proof.library.{value}", crates=("crate " if len(found) == 1 else "crates ") + ", ".join(found) + ("" if value == "library-no-record" else " was" if len(found) == 1 else " were"),
                           verdict="a verdict of its" if len(found) == 1 else "verdicts of their")
                for value, found in sorted(by_value.items())]
        left_out = [name for name, it in outside.items() if self.value_of(self.status_fact(it), "value") == "library-unproved"]
        if left_out:
            said.append(tpl.render("proof.library.unproved_call", names=", ".join(f"`{it}`" for it in left_out)))
        declared = [it for it in (self.library_unproved_fact(crate) for crate in crates) if it]
        self.li(tpl.render("proof.library", least=least, count=len(outside), names=", ".join(names), status=" ".join(said)),
                list(facts.values()) + [self.status_fact(it) for it in outside.values()][:40] + declared, nodes=node,
                more=[f"{self.reading(it)} (`{self.value_of(it, 'source')['file']}:{self.value_of(it, 'source')['line']}`)" for it in declared])

    # Block 4

    def what_it_leaves_open(self, items):
        for key in ("proof.open.contract", "proof.open.runtime"):
            text = tpl.render(key)
            self.li(text, [self.rule_fact(key, text, "docs/HOW-RAD2V-WORKS.md")])
        out = [it for it in items if self.value_of(self.status_fact(it), "value") != "verdict"]
        if out:
            self.li(tpl.render("proof.open.uncovered", names=self.names_text(out)), [self.status_fact(it) for it in out])
        else:
            text = tpl.render("proof.open.outside")
            self.li(text, [self.rule_fact("proof.open.outside", text, "docs/HOW-RAD2V-WORKS.md")])

    def evidence_once(self, crate, cid, node):
        """One unit for the crate: each command with its exit status and the files that hold what it printed."""
        runs, ids = {}, []
        for ident in [cid] + [self.status_fact(it) for it in self.part_items if self.items[it]["crate"] == crate] + self.diagnostics_of(crate):
            row = self.facts_of_value(ident, "evidence_row") or {}
            if not row.get("file"):
                continue
            files = runs.setdefault(row["run"], {})
            if row["file"] not in files:
                files[row["file"]] = (row.get("sha256"), row.get("line"))
                ids.append(ident)
        text = []
        for run, files in runs.items():
            about = self.runs.get(run, {})
            text.append(tpl.render("proof.evidence", command=short(" ".join(about.get("command") or []), 400), exit=about.get("exit"), files=", ".join(
                f"`{path}`" + (f" line {line}" if line else "") + f" (sha256 `{(sha or '')[:12]}`{', redacted copy' if path in self.redacted else ''})" for path, (sha, line) in files.items())))
        self.p(" ".join(text) or self.value_of(cid, "evidence"), ids or [cid], nodes=[node])
        self.current_doc[-1]["fold"] = "Show evidence"
