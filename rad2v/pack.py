"""Process and Pack: signals and insights of a project, written as one viz file (`.rad2v`).

    python -m rad2v build PROJECT --evidence FOLDER --out FILE.rad2v [--gzip] [--readme PATH] [--llm anthropic,google|vertex]

The pipeline (see `docs/FORMAT.md` and `CLAUDE.md`, "Pipeline"):
1. Fetch: the project's sources (`.rt`, `.antt`, build files, README) and the captured evidence.
2. Process: signals (facts: contracts, comments, statuses, control, values, calls) and insights
   (features, the story tree, findings), all deterministic.
3. Pack: this module writes them, with the text of every rendering unit, into one JSON file.
4. Render: `rad2v html FILE` and `rad2v story FILE` read that file and nothing else.

A model, if asked (`--llm`), words only features that no template and no author's comment can
word; its texts go to the file's `model` section, which a reader can drop without losing a fact.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import sys

from . import __version__, antt_words, control, meaning, metrics
from . import llm as llm_module
from . import story as story_module
from . import templates as tpl
from .extract import Extraction
from .proof import ProofView
from .workspace_view import WorkspaceView
from .story import Story, dependency_folders, short
from .workspace import Workspace, find_rattle, find_workspace

FORMAT = "rad2v/0.6"
FUNCTION_KINDS = ("fn", "async fn", "asm fn")
story_module.PREFIXES.update({"control": "X", "value": "V"})
FACT_ORDER = "ACMDSFKRXVGQ"

# How a clause's kind leads its words, in plain English.
CLAUSE_LEADS = {
    "requires": "It needs: ", "requires*": "It takes raw memory (proved by hand): ",
    "requires io": "Before the call, of the system calls so far: ",
    "ensures": "When it returns: ", "ensures*": "It gives back raw memory (proved by hand): ",
    "ensures io": "Of its system calls, once it returns: ", "always io": "After each system call: ",
    "total_if": "It ends if: ", "panics_only_if": "It may panic only if: ", "canceled": "If its future is dropped: ",
}
NEEDS = ("requires", "requires*", "requires io")
PROMISES = ("ensures", "ensures*", "ensures io", "always io", "canceled", "total_if", "panics_only_if")
TRIVIAL = ("clause.ensures.trivial", "clause.always io.trivial", "clause.panics_only_if.never", "clause.panics_only_if.any",
           "clause.total_if.always", "clause.total_if.never")
PANICS_WORDS = {"never": "never panics", "may": "may panic", "conditional": "panics only under its `panics_only_if`"}
ENDS_WORDS = {"always": "ends", "may": "may not end", "conditional": "ends under its `total_if`"}
WORDING = {"template": "template", "unfolded": "template", "author": "author's words", "model": "model-worded", "original": "original"}


def code(text):
    """Inline code for any text: a fence longer than the backticks inside it."""
    text = " ".join(str(text).split())
    fence = "``" if "`" in text else "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


class Pack(ProofView, WorkspaceView, Story):
    """Builds the signals, insights and rendering units of one project."""

    LEADS, NEEDS, TRIVIAL = CLAUSE_LEADS, NEEDS, TRIVIAL

    def __init__(self, extraction, facts, status, project, readme=None):
        self.readme_path = readme
        super().__init__(extraction, facts, status, project)
        self.units, self.unit_order = {}, []
        self.docs = {}
        self.parts, self.features, self.findings = [], [], []
        self.control, self.item_by_fn = {}, {}
        self.model_slots = []

    def read_meaning(self):
        super().read_meaning()
        names = sorted({self.crates[it]["name"] for it in self.scope})
        if self.readme_path:
            self.readme = meaning.readme_file(self.workspace, self.readme_path, names)
        else:
            self.readme = meaning.readme_here(self.workspace, self.workspace.full(self.project), names)

    # Units: every sentence, row and heading a renderer shows

    def unit(self, text=None, ids=(), steps=(), nodes=(), source=None, cells=None, label=None, more=(), names=(), slots=()):
        ident = f"u{len(self.unit_order) + 1}"
        row = {"ids": [it for it in dict.fromkeys(ids) if it]}
        if text is not None:
            row["text"] = re.sub(r"\s*\n\s*", " ", text)  # One unit is one line; an author's words may have several.
        if cells is not None:
            row["cells"] = cells
        if steps:
            row["steps"] = list(dict.fromkeys(steps))
        if nodes:
            row["nodes"] = list(dict.fromkeys(nodes))
        if source:
            row["source"] = source
        if label:
            row["label"] = label
        if more:
            row["more"] = list(more)  # Longer material, folded under the sentence or row.
        if names:
            row["names"] = [list(it) for it in dict.fromkeys(tuple(it) for it in names)]  # [definition's name, its fact, how it is worded]
        if slots:
            row["slots"] = [list(it) for it in slots]  # [feature, its text here]: where a model's wording may stand, if asked for.
        self.units[ident] = row
        self.unit_order.append(ident)
        return ident

    def doc(self, name):
        self.current_doc = self.docs.setdefault(name, [])
        return self.current_doc

    def h(self, text, level=3, node=None, anchor=None):
        block = {"t": "h", "level": level, "text": text}
        if node:
            block["node"] = node
        if anchor:
            block["anchor"] = anchor
        self.current_doc.append(block)

    def fold(self, text):
        """Everything up to `fold_end` is folded under `text`."""
        self.current_doc.append({"t": "fold", "text": text})

    def fold_end(self):
        self.current_doc.append({"t": "end"})

    def li(self, text, ids, steps=(), nodes=(), source=None, label=None, more=(), names=()):
        self.current_doc.append({"t": "li", "u": self.unit(text, ids, steps, nodes, source, label=label, more=more, names=names)})

    def p(self, text, ids, steps=(), nodes=(), source=None, label=None):
        self.current_doc.append({"t": "p", "u": self.unit(text, ids, steps, nodes, source, label=label)})

    def table(self, columns, rows, caption=None):
        """rows: [(cells, ids, steps, nodes[, label])], or the arguments of `unit` as a dict"""
        if not rows:
            return
        block = {"t": "table", "cols": columns,
                 "rows": [self.unit(**row) if isinstance(row, dict) else self.unit(None, row[1], row[2], row[3], cells=row[0], label=row[4] if len(row) > 4 else None) for row in rows]}
        if caption:
            block["caption"] = caption
        self.current_doc.append(block)

    # Helpers

    def fid(self, item):
        return self.function_fact(item)

    def short_name(self, item):
        return self.name(item)

    def is_part(self, item):
        return item in self.part_items

    def reading(self, ident):
        return self.facts_reading(ident)

    # Process: the control skeleton of every project function

    def build_control(self):
        consts = {}
        for crate in sorted(self.scope):
            rows = []
            for it in self.data["items"]:
                if it["kind"] == "const" and it["crate"] == crate:
                    text = self.workspace.read(it["file"]).encode("utf-8")[it["start"]:it["end"]].decode("utf-8", "ignore")
                    rows.append(dict(it, text=text))
            consts[crate] = control.const_values(None, rows)
        self.consts = consts
        self.part_items = []
        for row in self.functions:
            item = row["item"]
            it = self.items[item]
            if it["kind"] not in FUNCTION_KINDS:
                continue
            self.part_items.append(item)
            if not it["has_body"]:
                continue
            text = self.workspace.read(it["file"])
            self.control[item] = control.function_skeleton(text, it, self.clauses.get(item, []), consts[it["crate"]], self.calls.get(item, []))

    def call_row(self, item, call):
        """The extraction's call row of a skeleton call, or None."""
        if call.get("fact_call") is None:
            return None
        return next((it for it in self.calls.get(item, []) if it["position"] == call["fact_call"]), None)

    def is_constructor(self, item, call):
        row = self.call_row(item, call)
        if row is not None:
            return row["resolution"] == "constructor"
        return call["callee"].split("::")[-1][:1].isupper() and not call["macro"]

    def after_unsure(self, item):
        """{call id: the fact of the first ambiguous call before it} in one function, in the order of its text: such a
        step is reached only after a call that may lead somewhere rad2v doesn't show."""
        found, first, ids = {}, None, self.control_facts(item)
        for call in (self.control.get(item) or {"calls": []})["calls"]:
            if first:
                found[call["id"]] = first
            row = self.call_row(item, call)
            if row and row["resolution"] == "ambiguous" and not first:
                first = ids.get(call["id"])
        return found

    def call_target(self, item, call):
        row = self.call_row(item, call)
        return row["target"] if row else None

    # Guards in words (conditions verbatim, as code)

    def when(self, guard, empty="once, unguarded"):
        if not guard:
            return empty
        words = []
        for it in guard:
            kind = it["k"]
            if kind == "loop":
                words.append(f"in each iteration of {code(it['head'])}")
            elif kind == "if":
                words.append(f"when {code(it['cond'])}" + ("" if it["branch"] else " is false"))
            elif kind == "after-if":
                words.append(f"when {code(it['cond'])} is false")
            elif kind == "arm":
                words.append(f"on arm {code(it['pattern'])} of {code('match ' + it['scrutinee'])}" +
                             (f" if {code(it['guard'])}" if it.get("guard") else ""))
            elif kind == "let-else":
                words.append(f"when {code(it['value'])} does not match {code(it['pattern'])}")
            elif kind == "let-match":
                words.append(f"when {code(it['value'])} matches {code(it['pattern'])}")
            elif kind == "after-loop":
                words.append(f"after the loop {code(it['head'])} ends")
            elif kind == "short":
                words.append(f"when {code(it['cond'])}" + ("" if it["branch"] else " is false"))
            elif kind == "closure":
                words.append(f"when the closure {code(it['text'])} is called")
            elif kind == "async":
                words.append("when the `async` block runs")
        return ", ".join(words)

    def end_when(self, sk, end):
        """What must be true for this end to be the one that happens: its guard, and that no end before it happened."""
        guard = end["guard"]
        if not end["earlier"]:
            return self.when(guard, empty="always")
        if end["passed"]:
            at, words = end["passed"]["at"], []
            for it in end["passed"]["over"]:
                if it["k"] == "arm":
                    arm = code(it["pattern"]) + (f" if {code(it['guard'])}" if it.get("guard") else "")
                    if words and words[-1][0] == it["scrutinee"]:
                        words[-1][1].append(arm)
                    else:
                        words.append((it["scrutinee"], [arm]))
                elif it["k"] == "if":
                    words.append((None, f"when {code(it['cond'])}" + (" is false" if it["branch"] else "")))
                else:
                    words.append((None, f"when {code(it['value'])} matches {code(it['pattern'])}"))
            said = [it if of is None else f"when {code('match ' + of)} takes " + (f"another arm than {it[0]}" if len(it) == 1 else "none of the arms " + ", ".join(it)) for of, it in words]
            return ", ".join(it for it in [self.when(guard[:at], empty="")] + said + [self.when(guard[at:], empty="")] if it)
        kinds = {it["id"]: it["kind"] for it in sk["ends"]}
        found = [word for kind, word in (("return", "return"), ("try", "`?` exit"), ("panic", "panic")) if any(kinds[it] == kind for it in end["earlier"])]
        if len(end["earlier"]) == 1:
            said = f"if the {found[0]} above did not happen"
        else:
            said = f"if none of the {' and '.join(word + 's' for word in found)} above happened"
        return said + (f", and {self.when(guard)}" if guard else "")

    def guard_steps(self, item, guard):
        found = []
        for it in guard:
            if it.get("step"):
                found.append(f"{self.fid(item)}:{it['step']}")
            if it.get("match"):
                found.append(f"{self.fid(item)}:{it['match']}")
        return found

    # Signals: control facts

    def control_facts(self, item):
        """Facts for the skeleton of `item`, made once: {skeleton id: fact id}."""
        if hasattr(self, "_control_ids") and item in self._control_ids:
            return self._control_ids[item]
        self._control_ids = getattr(self, "_control_ids", {})
        ids = self._control_ids[item] = {}
        sk = self.control.get(item)
        if sk is None:
            return ids
        name, it = self.short_name(item), self.items[item]
        path = it["file"]
        here = lambda line: {"file": path, "line": line}
        fn = self.fid(item)
        call_ids = dict(self.call_facts(item) and [(c["position"], cid) for c, cid in self.call_facts(item)])
        for value in sk["values"]:
            if value["kind"] == "constant":
                if value["resolved"]:
                    reading = tpl.render("value.constant", name=value["name"], value=value["value"], file=value["source"]["file"], line=value["source"]["line"])
                    template = "value.constant"
                else:
                    reading = tpl.render("value.unresolved", name=value["name"], text=self.consts[it["crate"]][value["name"]]["text"],
                                         file=value["source"]["file"], line=value["source"]["line"])
                    template = "value.unresolved"
                ids[value["id"]] = self.fact("value", f"const:{it['crate']}:{value['name']}", tpl.DERIVED, template, reading,
                                             subject=item, rule="control.values", source=value["source"], value=value.get("value"))
        for call in sk["calls"]:
            if self.is_constructor(item, call):
                continue
            reading = tpl.render("control.call", caller=name, callee=self.callee_words(item, call), when=self.when(call["guard"]),
                                 checked=self.checked_words(item, call))
            ids[call["id"]] = self.fact("control", f"ctl:{item}:{call['id']}", tpl.DERIVED, "control.call", reading, subject=item,
                                        rule="control.skeleton", source=here(call["line"]), fn=fn, ref=call["id"],
                                        steps=[f"{fn}:{call['step']}"] + self.guard_steps(item, call["guard"]),
                                        call_fact=call_ids.get(call["fact_call"]), target=self.call_target(item, call),
                                        original=call["text"])
        for loop in sk["loops"]:
            exits = [e for e in loop["exits"] if e["kind"] != "condition"]
            counted = {}
            for e in exits:
                counted.setdefault(e["kind"], []).append(e)
            parts = []
            for kind in ("return", "break", "try", "panic"):
                group = counted.get(kind, [])
                if not group:
                    continue
                if kind == "try":
                    parts.append(f"{len(group)} `?`")
                elif kind == "panic":
                    parts.append(f"{len(group)} panic(s)")
                elif len(group) == 1:
                    parts.append(code(group[0]["text"]))
                else:
                    parts.append(f"{len(group)} `{kind}`")
            condition_exit = next((e["text"] for e in loop["exits"] if e["kind"] == "condition"), None)
            if not parts and not condition_exit:
                reading = tpl.render("control.loop.no_exit", name=name, head=loop["head"])
                template = "control.loop.no_exit"
            else:
                listed = " and ".join(parts) if len(parts) < 3 else ", ".join(parts[:-1]) + " and " + parts[-1]
                if condition_exit:
                    exits_text = f"when {condition_exit}" + (f", or by {listed}" if parts else "")
                    condition = ""
                else:
                    exits_text = f"only by {listed}"
                    condition = ", which has no condition"
                reading = tpl.render("control.loop", name=name, head=loop["head"], condition=condition, exits=exits_text)
                template = "control.loop"
            step = next(s for s in sk["steps"] if s["id"] == loop["step"])
            ids[loop["id"]] = self.fact("control", f"ctl:{item}:{loop['id']}", tpl.DERIVED, template, reading, subject=item,
                                        rule="control.skeleton", source=here(step["line"]), fn=fn, ref=loop["id"],
                                        steps=[f"{fn}:{loop['step']}"] + [f"{fn}:{e['step']}" for e in loop["exits"] if e.get("step")],
                                        original=loop["head"])
        for end in sk["ends"]:
            value = code(end["value"]) if end["kind"] in ("tail", "return") else end["value"]
            if end["kind"] == "try":
                value = f"the error of {code(end['value'][len('the error of `'):-1])}"
            reading = tpl.render("control.end", name=name, value=value, when=self.end_when(sk, end))
            ids[end["id"]] = self.fact("control", f"ctl:{item}:{end['id']}", tpl.DERIVED, "control.end", reading, subject=item,
                                       rule="control.skeleton", source=here(end["line"]), fn=fn, ref=end["id"],
                                       steps=[f"{fn}:{end['step']}"] + self.guard_steps(item, end["guard"]), original=end["text"],
                                       end_kind=end["kind"], basis=[ids[it] for it in end["earlier"]])
        if sk["ends"]:
            # A value that a constructor builds is no call, and a panicking macro is an end that is listed.
            calls = any(not self.is_constructor(item, it) and not (it["macro"] and it["callee"].rstrip("!").split("::")[-1] in control.PANICS) for it in sk["calls"])
            risky = [] if calls else self.risky_steps(item, sk)
            template = "control.only_ends" if calls else "control.only_ends.operator" if risky else "control.only_ends.no_call"
            reading = tpl.render(template, name=name, count=len(sk["ends"]))
            ends = [e["step"] for e in sk["ends"]]
            ids["only"] = self.fact("control", f"ctl:{item}:only", tpl.DERIVED, template, reading, subject=item,
                                    rule="control.skeleton", source=here(it["line"]), fn=fn, ref="only",
                                    steps=[f"{fn}:{it}" for it in ends + [it for it in risky if it not in ends]])
        for step in sk["steps"]:
            if step["kind"] == "opaque":
                reading = tpl.render("control.opaque", name=name, why=step.get("why", ""), text=short(step["text"], 200))
                ids[step["id"]] = self.fact("control", f"ctl:{item}:{step['id']}", tpl.DERIVED, "control.opaque", reading,
                                            subject=item, rule="control.skeleton", source=here(step["line"]), fn=fn, ref=step["id"],
                                            steps=[f"{fn}:{step['id']}"], original=step["text"])
        for binding in sk["bindings"]:
            fact = self.binding_fact(item, binding, sk)
            if fact:
                ids[binding["id"]] = fact
        return ids

    def risky_steps(self, item, sk):
        """The steps with an index, or arithmetic on what isn't known to be a float, that may panic.

        Only in the Rust dialect do these operators panic (Rattle's `tests/dialect/README.md:3`). Plain Rattle checks none of
        them at run time: each is a goal of the proof (`docs/REFERENCE.md:399`). And none may, where the contract says so."""
        if self.items[item].get("dialect") != "rust" or self.rows[item]["panics"] == "never" or not sk["risks"]:
            return []
        found, types = [], None
        for it in sk["risks"]:
            if it["kind"] == "arithmetic" and it["number"] is None:
                types = self.extraction.receivers.operands(self.items[item]) if types is None else types
                kind = types.get(it["at"])
                if kind and kind[0] == "name" and (control.number_named(kind[2]) == "float" or kind[2] == "Simd" and it["op"] not in ("/", "%")):
                    continue
            found.append(it["step"])
        return list(dict.fromkeys(found))

    def callee_words(self, item, call):
        target = self.call_target(item, call)
        text = code(call["text"]) if len(call["text"]) <= 90 else code(call["callee"] + "(…)")
        if call["macro"]:
            return f"the library's macro {text}" if target else f"the macro {text}"
        if target and self.origin(target) == "library":
            return f"the library's {text}"
        row = self.call_row(item, call)
        if row and row["resolution"] == "ambiguous":
            n = row['candidates']
            return f"{text} (ambiguous: {n} candidate{'' if n == 1 else 's'})"
        if row and row["resolution"] == "external":
            return f"{text} (not found in what rad2v read)"
        return text

    def checked_words(self, item, call):
        name = self.short_name(item)
        checked = call["checked"] or ""
        words = ""
        if checked == "?":
            words = f"; `?` ends `{name}` with its error" if not call["in_closure"] else "; `?` ends the closure with its error"
        elif checked == "match":
            words = f", as the scrutinee of {code('match ' + (call['role_text'] or call['text']))}"
        elif checked.startswith("bound to"):
            words = f", and binds its result to {checked[len('bound to '):]}"
        elif checked == "ignored":
            words = ", and does not use its result"
        elif checked == "returned":
            words = ", and returns its result"
        elif checked == "condition":
            words = f", in the condition {code(call['role_text'])}"
        elif checked.startswith("passed to"):
            words = f", in the argument {code(call['role_text'])} of `{call['role_callee']}`"
        elif checked.startswith("assigned to"):
            words = f", in the value assigned to {checked[len('assigned to '):]}"
        elif checked.startswith("receiver of"):
            words = f", and calls `.{call['role_callee']}` on its result in {code(call['role_text'])}"
        elif checked == "operand":
            words = f", as an operand of {code(call['role_text'])}"
        elif checked.startswith("field"):
            words = f", as field `{call['role_callee']}` of {code(call['role_text'])}"
        elif checked == "target":
            words = f", in the place {code(call['role_text'])} that is assigned"
        if call["awaited"]:
            words += ", and waits for it (`.await`)"
        if call["spawned"]:
            words += ", without waiting for it (it is spawned)"
        return words

    def uses_words(self, binding):
        if not binding["uses"]:
            return ""
        parts = []
        for use in binding["uses"]:
            role = use["role"]
            if role == "condition":
                parts.append(f"in the condition {code(use['text'])}")
            elif role == "argument":
                parts.append(f"in the argument {code(use['text'])}" + (f" of `{use['callee']}`" if use.get("callee") else ""))
            elif role == "assigned":
                parts.append(f"in {code(use['text'])}, which is assigned to `{use['target']}`")
            elif role == "returned":
                parts.append(f"in the returned value {code(use['text'])}")
            elif role == "scrutinee":
                parts.append(f"as the scrutinee {code(use['text'])}")
            elif role in ("receiver", "operand", "field"):
                parts.append(f"in {code(use['text'])}")
            elif role == "iterator":
                parts.append(f"in the iterator {code(use['text'])}")
        parts = list(dict.fromkeys(parts))
        if not parts:
            return ""
        if len(parts) > 4:
            parts = parts[:4] + [f"and {len(parts) - 4} more place(s)"]
        return "; it is used " + ", and ".join(parts) if len(parts) <= 2 else "; it is used " + ", ".join(parts)

    def binding_fact(self, item, binding, sk):
        name, it, fn = self.short_name(item), self.items[item], self.fid(item)
        origin = binding["from"]
        steps = [f"{fn}:{binding['step']}"] if binding.get("step") else []
        steps += [f"{fn}:{use['step']}" for use in binding["uses"]]
        source = {"file": it["file"], "line": binding["line"] or it["line"]}
        if binding.get("assignment"):
            reads = binding.get("reads") or []
            reads_text = (", which reads " + " and ".join(f"`{r}`" for r in reads)) if reads else ""
            loops = [l for l in sk["loops"] if l["id"] in binding.get("loop_condition", [])]
            loop_text = "".join(f"; `{binding['name']}` is in the condition of {code(l['head'])}" for l in loops)
            reading = tpl.render("flow.assign", target=binding["name"], value=binding["value"] if binding["op"] == "=" else
                                 f"{binding['name']} {binding['op'][:-1]} {binding['value']}", reads=reads_text, loop=loop_text)
            steps += [f"{fn}:{l['step']}" for l in loops]
            return self.fact("value", f"flow:{item}:{binding['id']}", tpl.DERIVED, "flow.assign", reading, subject=item,
                             rule="control.flow", source=source, fn=fn, ref=binding["id"], steps=steps)
        uses = self.uses_words(binding)
        kind = origin["kind"]
        if kind == "parameter":
            if not binding["uses"] or origin.get("of") == "closure":
                return None
            reading = tpl.render("flow.parameter", var=binding["name"], uses=uses)
            template = "flow.parameter"
        elif kind == "call":
            reading = tpl.render("flow.result", var=binding["name"], call=origin["text"], uses=uses)
            template = "flow.result"
        elif kind == "literal":
            value = origin["value"]
            words = ""
            if isinstance(value, dict):
                words = f" (an array of {value['count']} copies of `{value['repeat']}`)"
            reading = tpl.render("flow.literal", var=binding["name"], value=origin["text"], words=words, uses=uses)
            template = "flow.literal"
        else:
            if not binding["uses"]:
                return None
            shown = origin.get("text") or origin.get("of") or ""
            if kind == "pattern":
                shown = f"{origin['of']}` through the pattern `{origin['pattern']}"
            reading = tpl.render("flow.other", var=binding["name"], value=short(shown, 120), uses=uses)
            template = "flow.other"
        return self.fact("value", f"flow:{item}:{binding['id']}", tpl.DERIVED, template, reading, subject=item,
                         rule="control.flow", source=source, fn=fn, ref=binding["id"], steps=steps)

    # What a callee's contract means for a call

    def callee_meaning(self, item, call):
        """A fact for what the callee's contract says of this call, with parameters bound; or None."""
        target = self.call_target(item, call)
        if not target or target not in self.items or call["macro"]:
            return None
        clauses = sorted(self.clauses.get(self.rows.get(target, {}).get("contract_item") or target, []), key=lambda it: it["position"])
        chosen = next((c for c in clauses if c["kind"] == "always io"), None) or next((c for c in clauses if c["kind"] == "ensures io"), None)
        if chosen is None or " ".join(chosen["text"].split()) == "⊤":
            return None
        callee = self.items[target]
        parameters = control.parameter_names(callee["parameters"])
        arguments = list(call["args"])
        if call.get("receiver") is not None and parameters and parameters[0] == "self":
            arguments = [call["receiver"]] + arguments
        bound = []
        consts = self.consts.get(self.items[item]["crate"], {})
        same = []
        for name, argument in zip(parameters, arguments):
            if name == "self" or not any(word == name for word in chosen["text"].replace("(", " ").replace(")", " ").split()):
                continue
            value = consts.get(argument, {}).get("value") if argument in consts else None
            text = f"`{name}` = {code(argument)}" + (f" = `{value}`" if value is not None and value != argument else "")
            literal = value if value is not None else (argument if argument.isdigit() else None)
            if literal is not None:
                found = self.same_value(callee, name, literal)
                if found:
                    same.append(found)
                    text += f" (`{found['name']}` in the callee's file)"
            bound.append(text)
        kind = {"always io": "after each system call", "ensures io": "of its system calls, once it returns"}[chosen["kind"]]
        owner = "the library's " if self.origin(target) == "library" else ""
        reading = tpl.render("callee.contract", owner=owner, callee=self.items[target]["path"] if owner == "" else call["callee"],
                             kind=kind, words=code(" ".join(chosen["text"].split())), bindings=(", with " + ", ".join(bound)) if bound else "")
        clause_id = self.clause_fact(chosen)
        same_ids = []
        for found in same:
            same_reading = tpl.render("callee.same_value", value=found["value"], const=found["name"], file=found["file"], line=found["line"])
            same_ids.append(self.fact("value", f"same:{found['file']}:{found['name']}", tpl.DERIVED, "callee.same_value", same_reading,
                                      subject=target, rule="control.same_value", source={"file": found["file"], "line": found["line"]}))
        fn = self.fid(item)
        ident = self.fact("control", f"meaning:{item}:{call['id']}", tpl.CONTRACT, "callee.contract", reading, subject=item,
                          rule="control.callee_contract", source={"file": callee["file"], "line": chosen["line"]}, fn=fn,
                          ref=call["id"], steps=[f"{fn}:{call['step']}"], basis=[clause_id] + same_ids, target=target)
        return ident, [clause_id] + same_ids

    def same_value(self, callee, parameter, literal):
        """A `const` in the callee's own file with this value and the parameter's declared type."""
        if not hasattr(self, "_file_consts"):
            self._file_consts = {}
        path = callee["file"]
        if path not in self._file_consts:
            rows = []
            for it in self.data["items"]:
                if it["kind"] == "const" and it["file"] == path:
                    text = self.workspace.read(path).encode("utf-8")[it["start"]:it["end"]].decode("utf-8", "ignore")
                    rows.append(dict(it, text=text))
            values = control.const_values(None, rows)
            types = {}
            for row in rows:
                head = row["text"].split("=", 1)[0]
                if ":" in head:
                    types[row["name"]] = head.split(":", 1)[1].strip()
            self._file_consts[path] = [(name, info, types.get(name)) for name, info in sorted(values.items())]
        declared = None
        for part in callee["parameters"].split(","):
            if ":" in part and part.split(":", 1)[0].strip().split()[-1] == parameter:
                declared = part.split(":", 1)[1].strip()
        found = [(name, info) for name, info, kind in self._file_consts[path]
                 if info["value"] is not None and strip_suffix(info["value"]) == strip_suffix(str(literal)) and kind == declared]
        if len(found) != 1:
            return None
        name, info = found[0]
        return {"name": name, "value": str(literal), "file": info["file"], "line": info["line"]}

    # Insights: features

    def clause_words(self, clause):
        """(text, source, template ids, basis) for a clause, by the fixed priority, and whether a model may word it."""
        kind = clause["kind"]
        ident, sentence = tpl.clause_sentence(kind, clause["text"], clause["name"] or "")
        cid = self.clause_fact(clause)
        definitions = self.clause_definitions.get(clause["id"], [])
        dids = [self.definition_fact(key) for key in definitions]
        lead = CLAUSE_LEADS.get(kind, f"Its `{kind}` clause: ")
        if clause["name"]:
            lead = lead[:-2] + f" (`{clause['name']}`): "
        if ident in TRIVIAL:
            return sentence, "template", [ident], [cid], False
        worded = antt_words.word(clause["text"])
        if worded:
            text = tpl.render("feature.body", lead=lead, words=worded[0])
            return text, "template", ["feature.body"] + worded[1], [cid] + dids, False
        application = antt_words.application(" ".join(clause["text"].split()))
        if application:
            head = application[0].split(".")[-1]
            for key in definitions:
                row = self.definitions[key]
                if row["logic"] or row["name"] != head or "abbrev" not in (row["text"] or "").split("\n")[0]:
                    continue
                parsed = antt_words.definition_body(row["text"], row["name"])
                if not parsed:
                    continue
                body = antt_words.substitute(parsed[1], parsed[0], application[1])
                worded = antt_words.word(body) if body else None
                if worded:
                    text = tpl.render("feature.unfolded", lead=lead, words=worded[0], name=row["name"])
                    return text, "unfolded", ["feature.unfolded"] + worded[1], [cid, self.definition_fact(key)] + dids, False
        for key in definitions:
            if self.definitions[key]["logic"]:
                continue
            comments = self.comments_of(key)
            if comments:
                comment = comments[0]
                aid = self.comment_fact(comment)
                text = tpl.render("feature.author", lead=lead, text=comment["text"], target=self.definitions[key]["name"])
                return text, "author", ["feature.author"], [cid, aid, self.definition_fact(key)] + dids, False
        text = tpl.render("feature.original", lead=lead, text=" ".join(clause["text"].split()))
        return text, "original", ["feature.original"], [cid] + dids, True

    def feature(self, part, group, text, how, basis, source, status, templates=(), steps=(), model=False, flag=None):
        ident = f"T{len(self.features) + 1}"
        row = {"id": ident, "part": part, "group": group, "text": text, "how": how, "basis": [it for it in dict.fromkeys(basis) if it],
               "source": source, "status": status}
        if templates:
            row["templates"] = list(dict.fromkeys(templates))
        if steps:
            row["steps"] = list(dict.fromkeys(steps))
        if model:
            row["model_slot"] = True
            self.model_slots.append(ident)
        if flag:
            row["flag"] = flag
        self.features.append(row)
        return row

    def function_features(self, item):
        """The features of a function: what it does (code), promises and needs (contract), may, status."""
        fn = self.fid(item)
        it, row = self.items[item], self.rows[item]
        sid = self.status_fact(item)
        status = self.value_of(sid, "value")
        found = []
        ids = self.control_facts(item)
        sk = self.control.get(item)
        backed = bool(self.clauses.get(row["contract_item"] or item)) or bool(ids)
        for comment in self.comments_of(item):
            aid = self.comment_fact(comment)
            flag = None if backed else "author-only"
            found.append(self.feature(fn, "does", f"\"{comment['text']}\" (author's words)", code(comment["form"] + " comment"), [aid],
                                      "author", "unchecked", flag=flag))
        if sk:
            for loop in sk["loops"]:
                fact = ids[loop["id"]]
                found.append(self.feature(fn, "does", self.reading(fact), code(loop["head"]), [fact], "template", "code",
                                          ["control.loop"], steps=self.value_of(fact, "steps")))
            for call in sk["calls"]:
                if call["id"] not in ids or self.is_constructor(item, call):
                    continue
                meaning = self.callee_meaning(item, call) if self.call_target(item, call) not in self.part_items else None
                if meaning:
                    mid, basis = meaning
                    found.append(self.feature(fn, "does", self.reading(mid), code(call["text"]) + " and the callee's clause",
                                              [ids[call["id"]], mid] + basis, "template", "code", ["callee.contract"],
                                              steps=self.value_of(mid, "steps")))
        holder = row["contract_item"]
        crate = self.crates[it["crate"]]
        for mark in crate.get("marks", []):
            if mark in ("never_panics", "total"):
                mid = self.crate_mark_fact(it["crate"], mark)
                found.append(self.feature(fn, "may", self.reading(mid), code(f"#![{mark}]"), [mid], "template", status, [f"crate_mark.{mark}"]))
        for mark in it["marks"]:
            mid = self.mark_fact(item, mark)
            found.append(self.feature(fn, "may", self.reading(mid), code(f"#[{mark}]"), [mid], "template", status, [f"mark.{mark}"]))
        if row["contract_source"] in ("trait", "trait without clauses") and holder and holder != item:
            template = "contract.from_trait" if row["contract_source"] == "trait" else "contract.trait_without_clauses"
            reading = tpl.render(template, name=self.name(item), holder=self.name(holder), crate=self.items[holder]["crate"])
            mid = self.fact("mark", f"contract_source:{item}", tpl.CONTRACT, template, reading, subject=item,
                            source={"file": self.items[holder]["file"], "line": self.items[holder]["line"]})
            found.append(self.feature(fn, "promises", reading, "contract source", [mid], "template", status, [template]))
        clauses = sorted(self.clauses.get(holder or "", []), key=lambda it: it["position"])
        if not clauses and not it["marks"]:
            reading = tpl.render("contract.nothing", name=self.name(item))
            mid = self.fact("mark", f"nothing:{item}", tpl.CONTRACT, "contract.nothing", reading, subject=item,
                            source={"file": it["file"], "line": it["line"]})
            found.append(self.feature(fn, "promises", reading, "no clause", [mid], "template", status, ["contract.nothing"]))
        for clause in clauses:
            text, source, templates, basis, model = self.clause_words(clause)
            group = "needs" if clause["kind"] in NEEDS else "promises" if clause["kind"] in PROMISES else "promises"
            how = code(f"{clause['kind']} {{ {' '.join(clause['text'].split())} }}")
            found.append(self.feature(fn, group, text, how, basis, source, status, templates, model=model))
        axes = self.axis_facts(item)
        for ident in axes:
            found.append(self.feature(fn, "may", self.reading(ident), f"rule `{self.value_of(ident, 'rule')}`", [ident], "template", status,
                                      [self.value_of(ident, "template") or ""]))
        found.append(self.feature(fn, "status", self.reading(sid), "the build's evidence, under Proof", [sid],
                                  "template", status, [self.facts_of_value(sid, "template")]))
        return found

    # Insights: the story tree

    def build_tree(self):
        self.made_of, self.called_by = {}, {}
        for item in self.part_items:
            sk = self.control.get(item)
            if not sk:
                continue
            ids = self.control_facts(item)
            for call in sk["calls"]:
                target = self.call_target(item, call)
                if target and target in self.part_items and target != item and call["id"] in ids:
                    self.made_of.setdefault(item, [])
                    if target not in self.made_of[item]:
                        self.made_of[item].append(target)
                    self.called_by.setdefault(target, []).append((item, call, ids[call["id"]]))
        self.tree, self.leaf_items = {"system": "SYS", "processes": []}, {}
        for process in self.processes:
            order, waiting = [], [process["item"]]
            while waiting:
                item = waiting.pop(0)
                if item in order or item not in self.part_items:
                    continue
                order.append(item)
                waiting = [it for it in self.made_of.get(item, []) if it not in order] + waiting
            edges, unsure = [], {it: self.after_unsure(it) for it in order}
            for item in order:
                for caller, call, cid in self.called_by.get(item, []):
                    if caller in order:
                        edges.append({"from": self.fid(caller), "to": self.fid(item), "fact": cid,
                                      **({"after": unsure[caller][call["id"]]} if call["id"] in unsure[caller] else {})})
            leaves = []
            for item in order:
                sk = self.control.get(item) or {"calls": []}
                for call in sk["calls"]:
                    target = self.call_target(item, call)
                    if target and target not in self.part_items and target in self.items and not self.is_constructor(item, call):
                        key = (self.fid(item), self.leaf_name(target), self.origin(target))
                        if key not in leaves:
                            leaves.append(key)
            self.tree["processes"].append({
                "id": f"P{len(self.tree['processes']) + 1}", "entry": self.fid(process["item"]), "kind": process["entry_kind"],
                "crate": process["crate"], "parts": [self.fid(it) for it in order], "edges": edges,
                "leaves": [{"from": a, "name": b, "origin": c, "status": self.status_fact(self.leaf_items[b])} for a, b, c in leaves],
            })
        reached = {it for p in self.tree["processes"] for it in p["parts"]}
        self.tree["unreached"] = [self.fid(it) for it in self.part_items if self.fid(it) not in reached]

    def leaf_name(self, target):
        """A library or dependency function's source name; with its crate when another has the same name."""
        name = self.name(target)
        if self.leaf_items.setdefault(name, target) != target:
            name = f"{name} ({self.items[target]['crate']})"
            self.leaf_items[name] = target
        return name

    # The documents

    def run(self):
        self.build_control()
        self.system_part()
        for item in self.part_items:
            self.function_features(item)
        self.build_tree()
        self.read_outside()
        if self.is_workspace:
            self.read_workspace()
            self.workspace_topdown()
        else:
            self.topdown_view()
        self.parts_view()
        self.proof_view()
        self.look_view()
        self.howto_view()
        self.definitions_view()
        return self

    def system_part(self):
        self.system_ids = []
        self.system_description = []
        # The project's own module comments first: they are about this project, a README may be about more.
        own = {it["path"] for it in self.data["files"] if it["crate"] in self.scope}
        for it in sorted(self.comments, key=lambda it: (it["file"], it["line"])):
            if it["scope"] in ("module",) and it["file"] in own:
                self.system_description.append(self.comment_fact(it))
        if self.readme and self.readme["paragraphs"]:
            for it in self.readme["paragraphs"]:
                self.system_description.append(self.comment_fact(it))

    def entry_items(self):
        return [p["item"] for p in self.processes]

    def topdown_view(self):
        self.doc("topdown")
        title = self.title()
        entries = self.entry_items()
        description = self.system_description
        if description:
            texts = " ".join(f"\"{self.value_of(a, 'original')}\"" for a in description[:2])
            self.p(f"**`{title}`**: {texts} (author's words)", description[:2], nodes=["SYS"], source="author")
        else:
            size = tpl.render("size.project", crates=len(self.scope), functions=len(self.part_items), entries=len(self.processes),
                              entry_list=", ".join(f"`{self.name(it)}`" for it in entries) or "none")
            sid = self.fact("derived", "size", tpl.DERIVED, "size.project", size, rule="extract.items")
            self.p(f"**`{title}`**: {size}", [sid], nodes=["SYS"], source="template")
        # What it promises: the entry points' promise features.
        for item in entries:
            fn = self.fid(item)
            promises = [f for f in self.features if f["part"] == fn and f["group"] == "promises"]
            label = "It promises" if len(entries) == 1 else f"`{self.name(item)}` promises"
            for feature in promises:
                self.li(f"{label}: {lower_first(feature['text'])}", feature["basis"], nodes=["SYS", fn], source=feature["source"],
                        label=feature["id"])
        marks = []
        for crate in self.scope:
            for mark in self.crates[crate].get("marks", []):
                if mark in ("never_panics", "total"):
                    marks.append(self.crate_mark_fact(crate, mark))
        behaviors = [(it, self.axis_facts(it)[1]) for it in entries]
        parts = [self.reading(m).rstrip(".") for m in marks]
        if len(entries) == 1:
            parts += [self.reading(i).rstrip(".") for _, i in behaviors]
        else:
            ends = {}
            for item, ident in behaviors:
                ends.setdefault(self.value_of(ident, "value"), []).append((item, ident))
            for value, group in sorted(ends.items()):
                names = ", ".join(f"`{self.name(it)}`" for it, _ in group)
                parts.append(f"behavior `{value}`: {names}")
        if parts:
            self.li("; ".join(parts) + ".", marks + [i for _, i in behaviors], nodes=["SYS"])
        for crate in self.scope:
            cid = self.crate_status_fact(crate)
            outside, more = self.outside_words()
            self.li(f"Proof: {self.reading(cid)}{outside}", [cid] + more, nodes=["SYS", f"crate:{crate}"])
        listed = ", ".join(f"`{self.name(it)}`" for it in entries) or "none"
        reading = tpl.render("topdown.processes", count=len(entries), list=listed)
        pid = self.fact("derived", "processes", tpl.DERIVED, "topdown.processes", reading, rule="metrics.build_processes")
        self.li(reading, [pid] + [self.fact("derived", f"entry:{it}", tpl.DERIVED, "entry.main" if self.items[it]["name"] == "main" else "entry.pub",
                                            tpl.render("entry.main" if self.items[it]["name"] == "main" else "entry.pub", name=self.name(it)),
                                            subject=it, rule="metrics.build_processes") for it in entries],
                nodes=["SYS"] + [f"process:{p['id']}" for p in self.tree["processes"]])
        shown = set()
        for process in self.tree["processes"]:
            entry = process["entry"]
            self.h(f"Process `{self.name(self.item_of(entry))}`", 3, node=f"process:{process['id']}", anchor=f"process-{process['id']}")
            for fn in process["parts"]:
                self.part_story(self.item_of(fn), process, fn in shown)
                shown.add(fn)
        if self.tree["unreached"]:
            listed = ", ".join(f"`{self.name(self.item_of(it))}`" for it in self.tree["unreached"])
            rid = self.rule_fact("story.unreached", "A project function that no process reaches by a call that rad2v resolved is "
                                 "shown in the parts view only.", "rad2v/pack.py")
            self.p(f"No process reaches {listed} by a call that rad2v resolved; see the parts view.", [rid] + self.tree["unreached"],
                   nodes=self.tree["unreached"])

    def item_of(self, fn):
        if fn not in self.item_by_fn:
            self.item_by_fn.update({self.fid(it): it for it in self.part_items})
        return self.item_by_fn[fn]

    def part_story(self, item, process, again):
        """The fixed sentence patterns for one part: made of, called by, inside, ends, needs, guarantees, may, status."""
        fn, name = self.fid(item), self.name(item)
        if again:
            self.li(f"`{name}`: as above.", [fn], nodes=[fn])
            return
        ids = self.control_facts(item)
        sk = self.control.get(item)
        made = self.made_of.get(item, [])
        if made:
            reading = tpl.render("topdown.made_of", name=name, parts=", ".join(f"`{self.name(it)}`" for it in made))
            calls = [cid for target in made for caller, call, cid in self.called_by.get(target, []) if caller == item]
            self.li(reading, calls, nodes=[fn] + [self.fid(it) for it in made])
        by_caller = {}
        for caller, call, cid in self.called_by.get(item, []):
            if self.fid(caller) in process["parts"]:
                by_caller.setdefault(caller, []).append((call, cid))
        for caller, sites in by_caller.items():
            whens = list(dict.fromkeys(self.when(call["guard"]) for call, _ in sites))
            when = whens[0] if len(sites) == 1 else (
                f"at {len(sites)} call sites, each " + whens[0].replace("once, ", "") if len(whens) == 1 else
                f"at {len(sites)} call sites: " + "; ".join(whens))
            cids = [cid for _, cid in sites]
            steps = [st for cid in cids for st in self.value_of(cid, "steps")]
            reading = tpl.render("topdown.called_by", name=name, caller=self.name(caller), when=when)
            self.li(reading, cids, steps=list(dict.fromkeys(steps)), nodes=[fn, self.fid(caller)])
        for feature in [f for f in self.features if f["part"] == fn and f["source"] == "author" and f["group"] == "does"]:
            self.li(f"Of `{name}`, its author says: {feature['text']}", feature["basis"], nodes=[fn], source="author", label=feature["id"])
        if sk:
            self.narrate(item, sk, ids)
        entry = item in self.entry_items()
        for feature in [f for f in self.features if f["part"] == fn and f["group"] in ("needs", "promises")]:
            if entry and feature["group"] == "promises" and len(self.entry_items()) == 1:
                continue  # Said as the system's promise.
            word = "needs" if feature["group"] == "needs" else "guarantees"
            self.li(f"`{name}` {word}: {lower_first(feature['text'])}", feature["basis"], nodes=[fn], source=feature["source"],
                    label=feature["id"])
        may = [f for f in self.features if f["part"] == fn and f["group"] in ("may", "status")]
        if may:
            row = self.rows[item]
            sid = self.status_fact(item)
            reading = tpl.render("topdown.may", name=name, panics=PANICS_WORDS.get(row["panics"], row["panics"]),
                                 ends=ENDS_WORDS.get(row["ends"], row["ends"]), io=row["io"], status=self.value_of(sid, "value"),
                                 grain=self.value_of(sid, "grain") or "function")
            self.li(reading, [i for f in may for i in f["basis"]], nodes=[fn])

    def narrate(self, item, sk, ids):
        """The inside of a part, step by step, in fixed patterns: values, loops, calls, data flow, ends."""
        fn = self.fid(item)
        said_values = set()
        bindings_by_step = {}
        for binding in sk["bindings"]:
            if binding.get("step"):
                bindings_by_step.setdefault(binding["step"], []).append(binding)
        calls_by_step = {}
        for call in sk["calls"]:
            calls_by_step.setdefault(call["step"], []).append(call)
        ends_by_step = {}
        for end in sk["ends"]:
            ends_by_step.setdefault(end["step"], []).append(end)
        loops_by_step = {loop["step"]: loop for loop in sk["loops"]}
        unsure = self.after_unsure(item)
        for step in sk["steps"]:
            if step["kind"] == "opaque" and step["id"] in ids:
                self.li(self.reading(ids[step["id"]]), [ids[step["id"]]], steps=[f"{fn}:{step['id']}"], nodes=[fn])
                continue
            if step["id"] in loops_by_step:
                loop = loops_by_step[step["id"]]
                fact = ids[loop["id"]]
                self.li(self.reading(fact), [fact], steps=self.value_of(fact, "steps"), nodes=[fn])
            for binding in bindings_by_step.get(step["id"], []):
                if binding["from"]["kind"] == "literal" and binding["id"] in ids:
                    fact = ids[binding["id"]]
                    self.li(self.reading(fact), [fact], steps=self.value_of(fact, "steps"), nodes=[fn])
            for call in calls_by_step.get(step["id"], []):
                if call["id"] not in ids:
                    continue
                target = self.call_target(item, call)
                top = call["role"] in ("statement", "init", "returned", "scrutinee") or (target in self.part_items)
                if not top or call["checked"] == "match" and target in self.part_items:
                    # A call of a part that is a scrutinee is said by "made of"/"called by" and the ends.
                    if not (call["checked"] == "match"):
                        continue
                fact = ids[call["id"]]
                extra = []
                for value in sk["values"]:
                    if value["kind"] == "constant" and value["id"] in ids and value["name"] in call["text"] and value["name"] not in said_values:
                        said_values.add(value["name"])
                        extra.append(ids[value["id"]])
                text = self.reading(fact)
                if extra:
                    text = text[:-1] + " (" + "; ".join(self.reading(e).rstrip(".") for e in extra) + ")."
                if call["id"] in unsure:
                    text += " " + tpl.render("topdown.after_unsure")
                    extra = extra + [unsure[call["id"]]]
                self.li(text, [fact] + extra, steps=self.value_of(fact, "steps"), nodes=[fn] + ([self.fid(target)] if target in self.part_items else []))
                meaning = self.callee_meaning(item, call) if target not in self.part_items else None
                if meaning:
                    mid, basis = meaning
                    self.li(self.reading(mid), [mid] + basis, steps=self.value_of(mid, "steps"), nodes=[fn], source="callee contract")
            for binding in bindings_by_step.get(step["id"], []):
                if binding["id"] not in ids or binding["from"]["kind"] == "literal":
                    continue
                important = binding.get("loop_condition") or any(u["role"] in ("condition", "assigned") for u in binding["uses"]) or (
                    binding["from"]["kind"] == "call" and any(u["role"] == "argument" and u.get("callee") and self.callee_is_part(item, u["callee"]) for u in binding["uses"]))
                if important:
                    fact = ids[binding["id"]]
                    self.li(self.reading(fact), [fact], steps=self.value_of(fact, "steps"), nodes=[fn])
            for end in ends_by_step.get(step["id"], []):
                if end["kind"] == "try":
                    continue  # Said with its call.
                fact = ids[end["id"]]
                self.li(self.reading(fact), [fact] + [ids[it] for it in end["earlier"]], steps=self.value_of(fact, "steps"), nodes=[fn])
        if "only" in ids:
            self.li(self.reading(ids["only"]), [ids["only"]] + [ids[e["id"]] for e in sk["ends"]], steps=self.value_of(ids["only"], "steps"), nodes=[fn])

    def callee_is_part(self, item, callee):
        return any(self.items[it]["name"] == callee.split("::")[-1] for it in self.made_of.get(item, []))

    # Parts view

    def parts_view(self):
        self.doc("parts")
        order = []
        for process in self.tree["processes"]:
            for fn in process["parts"]:
                if fn not in order:
                    order.append(fn)
        order += [it for it in self.tree["unreached"] if it not in order]
        self.part_rows = []
        if self.is_workspace:
            for crate in self.crate_order:
                mine = [fn for fn in order if self.crate_of(fn) == crate]
                if mine:
                    self.fold(f"`{self.label(crate)}`: {len(mine)} function{'' if len(mine) == 1 else 's'}")
                    self.parts_of(mine)
                    self.fold_end()
        else:
            self.parts_of(order)

    def parts_of(self, order):
        for fn in order:
            item = self.item_of(fn)
            it = self.items[item]
            self.h(f"`{self.name(item)}` (`{it['file']}:{it['line']}`, crate `{it['crate']}`)", 3, node=fn, anchor=f"part-{fn}")
            features = [f for f in self.features if f["part"] == fn]
            description = next((f for f in features if f["source"] == "author" and f["group"] == "does"), None)
            if description:
                self.p(description["text"], description["basis"], nodes=[fn], source="author", label=description["id"])
            else:
                self.p(*self.summary(item), nodes=[fn], source="template")
            rows = []
            for f in features:
                if f["group"] in ("needs", "promises") and f["how"].startswith("`"):
                    continue  # A clause: in the needs and guarantees table below.
                rows.append(([f["group"], f["text"], f["how"], basis_text(f["basis"]), proved(f["status"])], f["basis"], f.get("steps", []), [fn], f["id"]))
            self.table(["Group", "Feature", "How it is established", "Basis", "Proved?"], rows, caption="Features")
            # Needs and guarantees.
            holder = self.rows[item]["contract_item"]
            clauses = sorted(self.clauses.get(holder or "", []), key=lambda it: it["position"])
            rows = []
            for clause in clauses:
                text, source, templates, basis, _ = self.clause_words(clause)
                definitions = self.clause_definitions.get(clause["id"], [])
                defs = ", ".join(f"`{self.definitions[k]['name']}` [{self.definition_fact(k)}]" for k in definitions if not self.definitions[k]["logic"]) or "none"
                label = next((f["id"] for f in features if f["how"] == code(f"{clause['kind']} {{ {' '.join(clause['text'].split())} }}")), None)
                shown = text if source in ("author", "unfolded", "original") else f"{text} ({WORDING[source]})"
                rows.append(([shown, code(f"{clause['kind']} {{ {' '.join(clause['text'].split())} }}"), defs], basis, [], [fn], label))
            self.table(["Plain words", "Original clause", "Definitions"], rows, caption="Needs and guarantees")
            sk = self.control.get(item)
            if sk:
                ids = self.control_facts(item)
                rows = []
                for call in sk["calls"]:
                    if call["id"] not in ids:
                        continue
                    row = self.call_row(item, call)
                    resolution = row["resolution"] if row else ("macro" if call["macro"] else "not linked")
                    target = self.call_target(item, call)
                    where = ""
                    if target:
                        where = f" ({self.origin(target)})" if self.origin(target) != "project" else f" to `{self.name(target)}`"
                    elif row and row["resolution"] == "ambiguous":
                        where = f": {row['candidates']} candidate{'' if row['candidates'] == 1 else 's'}, listed in the `.rad2v`"
                    fact = ids[call["id"]]
                    result = self.checked_words(item, call).lstrip(";, ") or "—"
                    rows.append(([code(call["text"]), self.when(call["guard"]), result, resolution + where],
                                 [fact] + ([self.value_of(fact, "call_fact")] if self.value_of(fact, "call_fact") else []),
                                 self.value_of(fact, "steps"), [fn]))
                self.table(["Call", "When", "Result", "Resolution"], rows, caption="Calls")
                rows = []
                for end in sk["ends"]:
                    fact = ids[end["id"]]
                    value = end["value"] if end["kind"] != "try" else end["value"].replace("`", "'")
                    rows.append(([code(value) if end["kind"] != "try" else value, self.end_when(sk, end), end["kind"]],
                                 [fact] + [ids[it] for it in end["earlier"]], self.value_of(fact, "steps"), [fn]))
                self.table(["Ends with", "When", "How"], rows, caption="Ends")
                rows = []
                for binding in sk["bindings"]:
                    if binding["id"] in ids:
                        fact = ids[binding["id"]]
                        rows.append(([code(binding["name"]), self.reading(fact)], [fact], self.value_of(fact, "steps"), [fn]))
                for value in sk["values"]:
                    if value["id"] in ids:
                        fact = ids[value["id"]]
                        rows.append(([code(value["name"]), self.reading(fact)], [fact], [], [fn]))
                self.table(["Name", "Where its value comes from, and where it goes"], rows, caption="Values and data flow")

    def summary(self, item):
        """A one-line description of a part without a comment: what it calls, and how it ends."""
        name, fn = self.name(item), self.fid(item)
        ids = self.control_facts(item)
        sk = self.control.get(item)
        if not sk:
            return self.reading(fn), [fn]
        callees, cids = [], []
        for call in sk["calls"]:
            # Every call it makes, nested ones too; constructors such as `Some(..)` build a value and are left out.
            if call["id"] in ids and not call["in_closure"] and not self.is_constructor(item, call):
                callee = f"`{call['callee']}`"
                if callee not in callees:
                    callees.append(callee)
                    cids.append(ids[call["id"]])
        values = []
        for end in sk["ends"]:
            if end["kind"] in ("tail", "return") and code(end["value"]) not in values:
                values.append(code(end["value"]))
        eids = [ids[e["id"]] for e in sk["ends"]]
        if len(callees) > 5:
            callees = callees[:5] + [f"{len(callees) - 5} more"]
        calls_text = ", ".join(callees) if callees else "nothing"
        ends_text = " or ".join(values[:4]) + (" (or more)" if len(values) > 4 else "") if values else "no value of its own"
        reading = tpl.render("part.summary", name=name, calls=calls_text, ends=ends_text)
        return reading, cids + eids

    def look_view(self):
        self.doc("look")
        prompts = sorted((it for it in self.data["review_prompts"] if it["crate"] in self.scope),
                         key=lambda it: (it["rule"], it["crate"], it["file"], it["line"]))
        for it in prompts:
            if not it["shown"]:
                continue
            reading = tpl.render(f"prompt.{it['rule']}", subject=it["subject"], detail=it["detail"])
            ident = self.fact("derived", f"prompt:{it['rule']}:{it['crate']}:{it['subject']}:{it['line']}", tpl.DERIVED, f"prompt.{it['rule']}",
                              reading, subject=it["subject"], rule=it["rule"], source={"file": it["file"], "line": it["line"]})
            self.li(f"Review: {reading} (`{it['file']}:{it['line']}`)", [ident])
            self.findings.append({"kind": "review", "ids": [ident]})
        hidden = {}
        for it in prompts:
            if not it["shown"]:
                hidden.setdefault(it["rule"], []).append(it)
        why = {"D04": "they are mostly lemmas that proofs use (P0).",
               "D06": "in P1 the compiler confirmed 2 of 8 on edited code and all 4 in the corpus vanished; the compiler's own unanswered-goal errors are ingested instead."}
        for rule, found in sorted(hidden.items()):
            reading = tpl.render("prompt.hidden", count=len(found), rule=rule, why=why.get(rule, ""))
            ident = self.fact("derived", f"hidden:{rule}", tpl.DERIVED, "prompt.hidden", reading, rule=rule)
            self.li(reading, [ident])
        for feature in self.features:
            if feature.get("flag") == "author-only":
                item = self.item_of(feature["part"])
                reading = tpl.render("finding.author_only", target=self.name(item))
                ident = self.fact("derived", f"author_only:{item}", tpl.DERIVED, "finding.author_only", reading, subject=item, rule="features.author_only")
                self.li(f"{reading} {feature['text']}", [ident] + feature["basis"], nodes=[feature["part"]])
                self.findings.append({"kind": "author-only", "ids": [ident] + feature["basis"], "feature": feature["id"]})
        for item in self.part_items:
            for call, cid in self.call_facts(item):
                if call["resolution"] != "ambiguous":
                    continue
                count = call["candidates"]
                self.li(f"Ambiguous call: `{self.name(item)}` calls `{call['name']}`, which {count} functions could be; "
                        "the candidates are listed in the `.rad2v`, and a process may miss steps after it.", [cid], nodes=[self.fid(item)])
                self.findings.append({"kind": "ambiguous", "ids": [cid]})
            ids = self.control_facts(item)
            for step in (self.control.get(item) or {"steps": []})["steps"]:
                if step["kind"] == "opaque" and step["id"] in ids:
                    self.li(self.reading(ids[step["id"]]), [ids[step["id"]]], steps=[f"{self.fid(item)}:{step['id']}"], nodes=[self.fid(item)])
                    self.findings.append({"kind": "opaque", "ids": [ids[step["id"]]]})
        if not self.current_doc:
            ident = self.fact("derived", "prompt:none", tpl.DERIVED, "prompt.none", tpl.render("prompt.none"), rule="metrics.find_discrepancies")
            self.li(tpl.render("prompt.none"), [ident])
        if self.is_workspace:
            # Counts first; the long lists are folded by kind.
            blocks, kinds = self.current_doc[:], {}
            self.current_doc.clear()
            sid = self.split_fact()
            self.li(self.reading(sid), [sid], nodes=["SYS"])
            for alias, chosen, choices, _, _ in self.extraction.alias_choices(self.scope):
                reading = tpl.render("workspace.alias", alias=alias, count=len(choices), chosen=self.label(chosen))
                self.li(reading, [self.fact("derived", f"alias:{alias}", tpl.DERIVED, "workspace.alias", reading, rule="extract.real_targets")], nodes=[f"crate:{chosen}"])
            for block in blocks:
                text = self.units[block["u"]]["text"]
                kinds.setdefault("Review prompts" if text.startswith("Review:") else "Ambiguous calls" if text.startswith("Ambiguous call") else
                                 "Steps that rad2v can't read" if "opaque" in text else "Other notes", []).append(block)
            for kind, found in kinds.items():
                if kind == "Other notes":
                    self.current_doc += found
                    continue
                self.fold(f"{kind}: {len(found)}")
                self.current_doc += found
                self.fold_end()

    def howto_view(self):
        self.doc("howto")
        lines = [
            ("howto.views", "The story, top-down, says what the system does and walks each process part by part; the parts view gives each "
             "function's features, contract, calls and ends as tables."),
            ("howto.ids", "Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, "
             "K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them."),
            ("howto.words", "A feature says where its words come from: template (a fixed pattern on the fact's content), author's words "
             "(a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original."),
            ("howto.code", "Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run "
             "time is said to be so."),
            ("howto.proof", "Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what "
             "the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means "
             "for each function and what is not claimed, what the proof rests on, and what it does not tell you."),
            ("howto.limits", "rad2v infers no types and does not track aliases, fields, references or flow between functions; an "
             "ambiguous call may hide steps."),
        ]
        for key, text in lines:
            self.li(text, [self.rule_fact(key, text, "docs/HOW-RAD2V-WORKS.md")])

    def definitions_view(self):
        self.doc("definitions")
        # The authors' notes the top-down story leaves out: README paragraphs after its first two
        # lines, and the comments at the top of the project's spec files.
        own = {it["path"] for it in self.data["files"] if it["crate"] in self.scope}
        notes = list(self.system_description[2:])
        for it in sorted(self.comments, key=lambda it: (it["file"], it["line"])):
            if it["scope"] == "file" and (it["file"] in own or it["file"].endswith(".antt") and
                                          any(it["file"].startswith(path.split("/src/")[0] + "/") for path in own)):
                notes.append(self.comment_fact(it))
        if notes:
            self.h("The authors' other notes on the project", 4, anchor="notes")
            for aid in notes:
                place = self.value_of(aid, "source") or {}
                where = f" (`{place['file']}:{place['line']}`)" if place.get("file") else ""
                self.p(f"\"{self.value_of(aid, 'original')}\"{where} (author's words)", [aid], nodes=["SYS"], source="author")
        self.types_view()
        if self.is_workspace:
            self.fold(f"{sum(not self.definitions[key]['logic'] for key, _, _ in self.definition_order)} definitions that the contracts use")
        for key, depth, cut in self.definition_order:
            row = self.definitions[key]
            if row["logic"]:
                continue
            ident = self.definition_fact(key)
            self.h(f"`{row['name']}` (`{row['file']}:{row['line']}`)", 4, anchor=f"def-{ident}")
            self.current_doc.append({"t": "code", "text": row["text"] or "(text not found)", "ids": [ident]})
            for comment in self.comments_of(key):
                aid = self.comment_fact(comment)
                self.p(f"Author's comment: \"{comment['text']}\"", [aid, ident], source="author")
            parsed = antt_words.definition_body(row["text"], row["name"])
            worded = antt_words.word(parsed[1]) if parsed and antt_words.is_statement(row["text"], row["name"]) else None
            if worded:
                self.p(f"In words: {worded[0]}.", [ident], source="template")
        if self.is_workspace:
            self.fold_end()

    def types_view(self):
        """The project's types that their authors describe: the comment on each type, and on its fields or variants."""
        of_type = {}
        for it in sorted(self.comments, key=lambda it: (it["file"], it["line"])):
            owner = it.get("type") or it["target"]
            if it["form"] == "///" and it["scope"] in ("item", "member") and self.items[owner]["kind"] in ("struct", "enum"):
                of_type.setdefault(owner, []).append(it)
        if not of_type:
            return
        self.h("The types that the authors describe", 4, anchor="types")
        if self.is_workspace:
            self.fold(f"{len(of_type)} types")
        for owner, comments in of_type.items():
            it = self.items[owner]
            about = [c for c in comments if c["scope"] == "item"]
            said = " ".join(f"\"{c['text']}\"" for c in about) + " (author's words)" if about else ("its fields" if it["kind"] == "struct" else "its variants") + ", in the author's words:"
            self.p(f"`{it['name']}` (`{it['file']}:{it['line']}`): {said}", [self.comment_fact(c) for c in about] or [self.comment_fact(comments[0])], source="author")
            for c in comments:
                if c["scope"] == "member":
                    self.li(f"`{it['name']}.{c['member']}`: \"{c['text']}\" (author's words)", [self.comment_fact(c)], source="author")
        if self.is_workspace:
            self.fold_end()

    # The viz file

    def to_pack(self, model=None, prose_checks=()):
        files = sorted({f["source"]["file"] for f in self.facts if f.get("source") and f["source"].get("file")}
                       | {self.items[it]["file"] for it in self.part_items})
        index = {path: n for n, path in enumerate(files)}
        runs = {}
        facts = []
        for f in sorted(self.facts, key=lambda it: fact_order(it["id"])):
            row = {"id": f["id"], "kind": f["kind"], "template": f["template"], "text": f["reading"]}
            source = f.get("source") or {}
            if source.get("file"):
                row["at"] = [index[source["file"]], source.get("line")]
            for key in ("original", "rule", "value", "subject", "evidence", "steps", "basis", "fn", "ref", "call_fact", "target",
                        "end_kind", "code", "depth", "logic", "cut", "grain", "origin", "form", "clause_kind", "clause_name", "definitions", "options", "name", "place"):
                value = f.get(key)
                if value not in (None, "", [], {}):
                    row[key] = value
            evidence = f.get("evidence_row")
            if evidence and evidence.get("file"):
                run = evidence.get("run")
                if run:
                    runs[run] = {"command": evidence.get("command") or " ".join(self.runs.get(run, {}).get("command") or []),
                                 "exit": evidence.get("exit") if evidence.get("exit") is not None else self.runs.get(run, {}).get("exit")}
                row["proof"] = {"run": run, "file": evidence["file"], "sha256": evidence.get("sha256"), "line": evidence.get("line"),
                                **({"redacted": True} if evidence["file"] in self.redacted else {})}
            facts.append(row)
        functions = []
        for item in self.part_items:
            it, row = self.items[item], self.rows[item]
            sid = self.keys.get(f"status:{item}")
            functions.append({"id": self.fid(item), "item": item, "name": self.name(item), "crate": it["crate"], "module": it.get("module") or "", "kind": it["kind"],
                              "at": [index[it["file"]], it["line"]], "status": self.value_of(sid, "value") if sid else None,
                              "behavior": row["behavior"], "panics": row["panics"], "io": row["io"], "claim": row["claim"], "origin": self.origin(item),
                              "made_of": [self.fid(t) for t in self.made_of.get(item, [])]})
        control_out = {}
        for item, sk in self.control.items():
            ids = self.control_facts(item)
            out = {"steps": [], "facts": {k: v for k, v in sorted(ids.items())}}
            for step in sk["steps"]:
                row = {k: v for k, v in step.items() if k not in ("span",) and v not in (None, [], "")}
                row["span"] = step["span"]
                out["steps"].append(row)
            for key in ("calls", "ends", "loops", "bindings", "values"):
                out[key] = [{k: v for k, v in it.items() if v not in (None, [], "", False)} for it in sk[key]]
            out["opaque"] = sk["opaque"]
            control_out[self.fid(item)] = out
        sources = []
        for path in files:
            try:
                digest = self.workspace.digest(path)
            except OSError:
                digest = None
            sources.append({"path": path, "sha256": digest})
        templates = sorted({f["template"] for f in self.facts} | {t for f in self.features for t in f.get("templates", [])})
        template_texts = {t: tpl.T[t]["text"] for t in templates if t in tpl.T}
        template_texts.update({t: antt_words.TEMPLATES[t][0] for t in templates if t in antt_words.TEMPLATES})
        parts = [{"id": "SYS", "kind": "system", "name": self.title(), "description": self.system_description}]
        parts += [{"id": f"crate:{crate}", "kind": "crate", "name": crate, "status": self.crate_status_fact(crate)} for crate in self.scope]
        parts += [{"id": self.fid(item), "kind": "function", "name": self.name(item), "crate": self.items[item]["crate"],
                   "features": [f["id"] for f in self.features if f["part"] == self.fid(item)]} for item in self.part_items]
        data = {
            "format": FORMAT,
            "generator": {"name": "rad2v", "version": __version__},
            "project": {"title": self.title(), "path": self.project, "crates": self.scope,
                        **({"uses": self.uses, "labels": {it: self.label(it) for it in self.scope}, "calls": self.call_split()} if self.is_workspace else {}),
                        "outside": [{"crate": crate, "name": self.crates[crate]["name"], "origin": row["origin"], "status": self.outside_fact(crate),
                                     "functions": [self.name(it) for it in row["calls"]], "callers": sorted({self.fid(it) for found in row["calls"].values() for it in found}, key=fact_order)}
                                    for crate, row in sorted(self.outside.items())]},
            "files": sources,
            "runs": dict(sorted(runs.items())),
            "templates": dict(sorted(template_texts.items())),
            "signals": {"facts": facts, "functions": functions, "control": control_out},
            "insights": {"parts": parts, "features": self.features, "tree": self.tree, "findings": self.findings},
            "renderings": {"units": self.units, "documents": self.docs},
            "prose_checks": list(prose_checks),
        }
        if model:
            data["model"] = model
        return data


def strip_suffix(value):
    """An integer literal without its type suffix and `_`: `4_096usize` is `4096`."""
    return re.sub(r"(?:[iu](?:8|16|32|64|128|size))$", "", value).replace("_", "")


def lower_first(text):
    if not text:
        return text
    if text[0] == "`" or text[0] == '"':
        return text
    return text[0].lower() + text[1:]


def basis_text(ids):
    return ", ".join(ids)


def proved(status):
    if status in ("code", "unchecked"):
        return "n/a (" + ("code" if status == "code" else "comment") + ")"
    return f"`{status}`"


def fact_order(ident):
    return (FACT_ORDER.index(ident[0]), int(ident[1:]))


def dumps(data):
    """Compact, sorted and byte-stable JSON."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def write_pack(data, out, compress=False):
    text = dumps(data).encode("utf-8")
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    if compress:
        with open(out, "wb") as file:
            with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as packed:
                packed.write(text)
    else:
        with open(out, "wb") as file:
            file.write(text)
    return out


def read_pack(path):
    with open(path, "rb") as file:
        raw = file.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw.decode("utf-8"))
    if not str(data.get("format", "")).startswith("rad2v/"):
        raise ValueError(f"{path} is not a rad2v viz file")
    return data


def build(project, evidence=None, rattle=None, jobs=4, readme=None, variant=False):
    projects = [project] if isinstance(project, str) else list(project)
    root = find_workspace(projects[0])
    workspace = Workspace(root, rattle or find_rattle(root))
    shallow = [workspace.full(it) for it in dependency_folders(workspace, projects)]
    extraction = Extraction(workspace, projects, jobs=jobs, shallow=shallow)
    facts = extraction.run()
    from . import ingest
    status = ingest.ingest(evidence, facts, variant) if evidence else None
    if readme:
        readme = workspace.relative(os.path.abspath(readme))
    return Pack(extraction, facts, status, projects, readme=readme).run()


def worded(pack, given):
    """The `model` and `prose_checks` sections, if `--llm` asks for wording: the text, then its claims checked."""
    llm = [it for it in given.llm.split(",") if it]
    if not llm:
        return None, []
    from . import claims, wording
    asked = wording.estimate(pack, llm, given.budget)
    if asked and not llm_module.disclose(asked, given.budget, given.yes):
        raise SystemExit(3)
    model, checks = wording.model_sections(pack, llm, given.cache, given.budget), []
    if model:
        checks = claims.check_sections(pack.to_pack(), model, given.cache, given.budget, os.environ, wording.model_features.clients)
    print(wording.ledger(), file=sys.stderr)
    return model, checks


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v build", description=__doc__.split("\n")[0])
    options.add_argument("project", metavar="PROJECT", nargs="*", help="a crate's folder, or a workspace: a folder with several crates")
    options.add_argument("--crate", action="append", default=[], metavar="PATH", help="one more crate or folder of the workspace; repeat it for each")
    options.add_argument("--evidence", action="append", help="a folder of captured toolchain runs, as `rad2v capture` writes; repeat it for more, such as a build of Rattle's library")
    options.add_argument("--out", required=True, help="the viz file to write, such as cat.rad2v")
    options.add_argument("--gzip", action="store_true", help="write it gzip-compressed")
    options.add_argument("--readme", help="a README above the project to quote (by default only the project's own README is read)")
    options.add_argument("--variant", action="store_true", help="PROJECT is the edited copy that a captured variant build was about: read that build as its verdict build")
    options.add_argument("--rattle", help="Rattle's `rattle/` folder, if rad2v can't find it")
    options.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    options.add_argument("--llm", default="", help="providers that word features no template or comment words: anthropic, google (Gemini API key) or vertex (Vertex AI, global only)")
    options.add_argument("--yes", action="store_true", help="with --llm: don't pause after the notice of what is sent, to whom and for how much")
    options.add_argument("--budget", type=float, default=0.25, help="USD per provider for --llm")
    options.add_argument("--cache", default="out/llm_cache")
    given = options.parse_args(arguments)
    projects = given.project + given.crate
    if not projects:
        options.error("give a PROJECT folder, or one or more --crate PATH")
    pack = build(projects, given.evidence, given.rattle, given.jobs, given.readme, given.variant)
    model, checks = worded(pack, given)
    write_pack(pack.to_pack(model, checks), given.out, given.gzip)
    print(given.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
