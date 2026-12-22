"""The Proof tab in plain English: for each crate, four short blocks and its evidence, from templates.

1. What was checked: who checked what, against what, and the result; on a failure, each error by its
   kind (the diagnostic catalog's code), then the compiler's own line.
2. What that means, function by function: what is proved of it, and what isn't claimed.
3. What the proof rests on: the library's contracts, what is assumed, the grain, and what Rattle's
   authors say of their own tool, quoted.
4. What it doesn't tell you.

The evidence (command, exit status, file, hash) comes once per crate, folded. No model has a part in
any of it: a sentence here is a template of `rad2v.templates` filled from the facts it cites.
"""

import re

from . import templates as tpl
from . import toolchain
from .story import short

MOST_ERRORS, MOST_NAMES = 5, 8


def quoted(text):
    text = " ".join(text.split())
    fence = "``" if "`" in text else "`"
    pad = " " if text[:1] == "`" or text[-1:] == "`" else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def words_of(code):
    """`typeck::Error::UnsatisfiedBound` -> `unsatisfied bound`; `check@axioms.rt` -> `check`."""
    name = code.split("@")[0].split("::")[-1]
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|_", " ", name).lower()


class ProofView:
    """Mixed into `Pack`: `proof_view` writes the `proof` document."""

    def names_text(self, items):
        names = [f"`{self.name(it)}`" for it in items[:MOST_NAMES]]
        if len(items) > MOST_NAMES:
            names.append(f"{len(items) - MOST_NAMES} more")
        return ", ".join(names)

    def proof_view(self):
        self.doc("proof")
        for number, crate in enumerate(self.scope):
            node = f"crate:{crate}"
            self.h(f"Crate `{crate}`", 3, node=node, anchor=f"crate-{crate}")
            items = [it for it in self.part_items if self.items[it]["crate"] == crate]
            cid = self.crate_status_fact(crate)
            self.h("What was checked", 4, anchor=f"checked-{crate}")
            self.what_was_checked(crate, cid, items)
            self.h("What that means, function by function", 4, anchor=f"means-{crate}")
            self.table(["Function", "What is proved about it, in plain words", "What is not claimed"], [self.proof_row(it) for it in items])
            words = [f["basis"][0] for f in self.features if f["group"] in ("promises", "needs") and f["source"] == "author" and self.item_of(f["part"]) in items]
            if words:
                text = tpl.render("proof.authors_words")
                self.p(text, [self.rule_fact("proof.authors_words", text, "docs/HOW-RAD2V-WORKS.md")], nodes=[node])
            proved = self.value_of(cid, "value") == "success"
            self.h("What the proof rests on" if proved else "What a proof would rest on", 4, anchor=f"rests-{crate}")
            self.what_it_rests_on(crate, cid, items, first=number == 0)
            self.h("What it does not tell you", 4, anchor=f"not-{crate}")
            self.what_it_leaves_open(items)
            self.evidence_once(crate, cid, node)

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
        if len(errors) > MOST_ERRORS:
            self.p(tpl.render("proof.more_errors", count=len(errors) - MOST_ERRORS), errors[MOST_ERRORS:], nodes=node)
        note = next(iter(self.status.get("compiler", [])), None)
        if errors and note and not note["matches"]:
            self.p(note["note"], [self.rule_fact("catalog.compiler", note["note"], "rad2v/diagnostics.json")], nodes=node)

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
                              evidence=tpl.render("evidence", file=row["file"], at=at, sha=(row["sha256"] or "")[:12], command=short(command, 400), exit=about_run.get("exit")),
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

    def proof_row(self, item):
        fn, row = self.fid(item), self.rows[item]
        sid = self.status_fact(item)
        status, name = self.value_of(sid, "value"), self.name(item)
        axes = self.axis_facts(item)
        features = [f for f in self.features if f["part"] == fn]
        promises = [f for f in features if f["group"] == "promises"]
        needs = " ".join(f["text"].rstrip() for f in features if f["group"] == "needs")
        said = " ".join(f["text"].rstrip() for f in promises)
        kinds = {f["how"].strip("`").split(" ")[0] for f in promises}
        behavior = []
        if row["panics"] == "never" and "panics_only_if" not in kinds:
            behavior.append(tpl.render("proof.never_panics"))
        if row["ends"] == "always" and "total_if" not in kinds:
            behavior.append(tpl.render("proof.ends"))
        if row["io"] == "confined":
            behavior.append(tpl.render("proof.confined"))
        said = " ".join([said] * bool(said) + behavior + ([tpl.render("proof.needs", needs=needs)] if needs else []))
        if status == "verdict":
            proved = tpl.render("proof.row.proved", said=said)
        elif status == "assumed":
            proved = tpl.render("proof.row.assumed", said=said)
        else:
            proved = tpl.render("proof.row.not_proved", why=self.why_not_proved(item, status), said=said)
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
        basis = list(dict.fromkeys([fn, sid] + [it for f in promises for it in f["basis"]] + [it for f in features if f["group"] == "needs" for it in f["basis"]] + axes))
        return ([f"`{name}`", proved, listed[0].upper() + listed[1:] + "."], basis, [], [fn])

    def why_not_proved(self, item, status):
        """The clause after "Not proved:", from the status and what the compiler named."""
        crate = self.items[item]["crate"]
        proof = self.proof.get(item) or {}
        if status == "trial-passed":
            return tpl.render("proof.why.trial")
        if status not in ("build-failed", "unanswered-goal", "tactic-failed"):
            return tpl.render("proof.why.not_run", reason=(proof.get("reason") or "no evidence folder was given").rstrip("."))
        named = self.named_in(crate)
        if item in named:
            return tpl.render("proof.why.named")
        if named:
            return tpl.render("proof.why.other_named", names=self.names_text(named))
        return tpl.render("proof.why.crate")

    # Block 3

    def what_it_rests_on(self, crate, cid, items, first):
        node = [f"crate:{crate}"]
        mine, outside = {self.fid(it) for it in items}, {}
        for process in self.tree["processes"]:
            for leaf in process["leaves"]:
                if leaf["from"] in mine and leaf["origin"] == "library":
                    outside.setdefault(leaf["name"], self.leaf_items[leaf["name"]])
        if outside:
            names = [f"`{it}`" for it in list(outside)[:MOST_NAMES]] + ([f"{len(outside) - MOST_NAMES} more"] if len(outside) > MOST_NAMES else [])
            self.li(tpl.render("proof.library", count=len(outside), names=", ".join(names)), [self.status_fact(it) for it in outside.values()][:40], nodes=node)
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
        if first:
            self.toolchain_ids = []
            for path, file, line, quote in toolchain.quotes(self.workspace):
                ident = self.fact("toolchain", f"toolchain:{file}:{line}:{quote[:24]}", tpl.TOOLCHAIN, "toolchain.quote", tpl.render("toolchain.quote", text=quote),
                                  original=quote, source={"file": path, "line": line})
                self.toolchain_ids.append(ident)
                self.li(f"{self.reading(ident)} (`{file}:{line}`)", [ident], nodes=node)
        elif self.toolchain_ids:
            self.li(tpl.render("proof.quotes_above", crate=self.scope[0]), self.toolchain_ids, nodes=node)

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
                f"`{path}`" + (f" line {line}" if line else "") + f" (sha256 `{(sha or '')[:12]}`)" for path, (sha, line) in files.items())))
        self.p(" ".join(text) or self.value_of(cid, "evidence"), ids or [cid], nodes=[node])
        self.current_doc[-1]["fold"] = "Show evidence"
