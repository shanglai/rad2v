"""The story of a whole workspace: several crates in one viz file (P7, Part D).

It starts at the workspace: what it is (the README's words), its crates and what each is for (the
authors' words at the top of each crate's root file), which crates use which, the programs and the
crates that each one goes through, then every process as in a small project, folded by crate. A
function's inside is told once, in its own crate; a process that leaves its crate says where it goes on.

A project of one crate keeps the plain story of `rad2v.pack`. Everything here is a template over facts.
"""

from . import templates as tpl

MOST_LISTED, MOST_PROMISES = 8, 14
RESOLUTIONS = (("own", "inside one crate"), ("across", "from one of the workspace's crates to another"), ("below", "to a crate outside this folder that it depends on"),
               ("library", "to Rattle's library"), ("ambiguous", "ambiguous, with the candidates listed"), ("external", "external: to nothing that rad2v read"))


def listed(names, most=MOST_LISTED):
    names = list(names)
    shown = [f"`{it}`" for it in names[:most]]
    if len(names) > most:
        shown.append(f"{len(names) - most} more")
    return ", ".join(shown)


class WorkspaceView:
    """Mixed into `Pack`; used when the project has more than one crate."""

    @property
    def is_workspace(self):
        return len(self.scope) > 1

    def label(self, crate):
        """The crate's id without the workspace's folder: `examples/zlib/compress` -> `compress`."""
        prefix = "" if self.project in (".", "") else self.project + "/"
        short = crate[len(prefix):] if prefix and crate.startswith(prefix) else crate
        return self.crates[crate]["name"] if short in ("", self.project) else short

    def read_workspace(self):
        """Which crates each one uses, in its own words' order, and the order to tell them in: programs, then what they use."""
        inside = set(self.scope)
        self.uses = {it: [d for d in self.crates[it]["dep_crates"] if d in inside] for it in self.scope}
        programs = [it for it in self.scope if self.crates[it]["kind"] == "binary"]
        order, waiting = [], programs + [it for it in self.scope if not any(it in found for found in self.uses.values())]
        while waiting:
            crate = waiting.pop(0)
            if crate not in order:
                order.append(crate)
                waiting += self.uses[crate]
        self.crate_order = order + [it for it in self.scope if it not in order]
        self.programs = programs

    def crate_fact(self, crate):
        row = self.crates[crate]
        used = [self.label(it) for it in self.uses[crate]]
        reading = tpl.render("workspace.crate", crate=self.label(crate), kind="program" if row["kind"] == "binary" else "library",
                             uses=listed(used, 99) or "no other crate of this workspace")
        return self.fact("crate", f"crate:{crate}", tpl.DERIVED, "workspace.crate", reading, subject=crate, value=[it for it in self.uses[crate]],
                         rule="extract.link_deps", source={"file": f"{row['package']}/BUILD.bazel" if row["package"] not in ("", ".") else "BUILD.bazel", "line": row.get("line")})

    def purpose(self, crate):
        """The authors' words on the crate: the `//!` comment of its root file, as facts."""
        root = self.crates[crate]["root"]
        return [self.comment_fact(it) for it in self.comments if it["scope"] == "module" and it["file"] == root]

    def proof_summary(self):
        """(sentence, ids): how many crates are proved, and how many are not, by outcome."""
        ids = [self.crate_status_fact(it) for it in self.scope]
        by_state = {}
        for crate, ident in zip(self.scope, ids):
            value = self.value_of(ident, "value")
            state = "proved" if value == "success" and (self.crate_status.get(crate) or {}).get("proved") else \
                "with proofs turned off" if value == "success" else "not run" if value in ("not-run", "unknown", "incompatible") else "failed"
            by_state.setdefault(state, []).append(crate)
        rest = "; ".join(f"{len(by_state[state])} {state} ({listed(self.label(it) for it in by_state[state])})"
                         for state in ("failed", "not run", "with proofs turned off") if state in by_state)
        return tpl.render("workspace.proof", proved=len(by_state.get("proved", [])), total=len(self.scope), rest="; " + rest if rest else ""), ids

    def call_split(self):
        """Every call in the workspace's own functions, by where it leads: {kind: count}."""
        counts = {kind: 0 for kind, _ in RESOLUTIONS}
        for item in self.part_items:
            for call in self.calls.get(item, []):
                if call["resolution"] in ("ambiguous", "external"):
                    counts[call["resolution"]] += 1
                elif call["target"]:
                    crate = self.items[call["target"]]["crate"]
                    kind = "own" if crate == self.items[item]["crate"] else "across" if crate in self.uses else \
                        "library" if self.crates[crate]["origin"] == "library" else "below"
                    counts[kind] += 1
        return counts

    def split_fact(self):
        counts = self.call_split()
        said = "; ".join(f"{counts[kind]} {words}" for kind, words in RESOLUTIONS if counts[kind])
        reading = tpl.render("workspace.calls", count=sum(counts.values()), split=said)
        return self.fact("derived", "workspace.calls", tpl.DERIVED, "workspace.calls", reading, value=counts, rule="metrics.resolve_calls")

    def crates_through(self, process):
        """The workspace's crates that a process goes through, in the order it reaches them."""
        return list(dict.fromkeys(self.items[self.item_of(fn)]["crate"] for fn in process["parts"]))

    def first_steps(self, process):
        """The call by which the process first enters each other crate, as fact ids."""
        found = {}
        for edge in process["edges"]:
            there = self.crate_of(edge["to"])
            if there != self.crate_of(edge["from"]) and there != process["crate"]:
                found.setdefault(there, edge["fact"])
        return list(found.values())

    def told(self, crate):
        return [p for p in self.tree["processes"] if p["crate"] == crate]

    # The top-down story

    def workspace_topdown(self):
        self.doc("topdown")
        title, readme = self.title(), [it for it in self.system_description if (self.value_of(it, "source") or {}).get("file", "").endswith("README.md")]
        about = readme[:1] or self.system_description[:1]
        if about:
            self.p(f"**`{title}`**: \"{self.value_of(about[0], 'original')}\" (author's words)", about, nodes=["SYS"], source="author")
        kfacts = {it: self.crate_fact(it) for it in self.crate_order}
        size = tpl.render("workspace.size", title=title, crates=len(self.scope), programs=len(self.programs),
                          libraries=len(self.scope) - len(self.programs), functions=len(self.part_items))
        sid = self.fact("derived", "size", tpl.DERIVED, "workspace.size", size, rule="extract.items")
        self.li(size, [sid], nodes=["SYS"])
        text, ids = self.proof_summary()
        self.li(text, ids, nodes=["SYS"])
        if self.loose:
            files = [it.partition(":")[2] for it in self.loose]
            reading = tpl.render("workspace.loose", count=len(files), files=listed(files))
            self.li(reading, [self.fact("derived", "loose", tpl.DERIVED, "workspace.loose", reading, value=files, rule="extract.read_loose_files")], nodes=["SYS"])
        self.h("The crates, and what each is for", 3, node="SYS", anchor="crates")
        for crate in self.crate_order:
            words = self.purpose(crate)
            said = f" \"{' '.join(self.value_of(words[0], 'original').split())}\" (author's words)" if words else " " + tpl.render("workspace.no_words")
            uses = [self.label(it) for it in self.uses[crate]]
            self.li(f"`{self.label(crate)}` ({'program' if crate in self.programs else 'library'}):{said}" + (f" It uses {listed(uses)}." if uses else ""),
                    words[:1] + [kfacts[crate]], nodes=[f"crate:{crate}"], source="author" if words else None)
        self.h("Where it starts", 3, node="SYS", anchor="starts")
        mains = [p for p in self.tree["processes"] if p["kind"] == "main"]
        for process in mains:
            item = self.item_of(process["entry"])
            through = self.crates_through(process)
            ends, io = self.rows[item]["ends"], self.axis_facts(item)
            path = " → ".join(f"`{self.label(it)}`" for it in through)
            self.li(tpl.render("workspace.main", crate=self.label(process["crate"]), path=path, count=len(process["parts"]),
                               ends={"always": "It ends on every run", "may": "It may never end"}.get(ends, "It ends on the runs its contract names")),
                    [process["entry"], io[1]] + self.first_steps(process),
                    nodes=[f"process:{process['id']}"] + [f"crate:{it}" for it in through])
        others = [p for p in self.tree["processes"] if p["kind"] != "main"]
        if others:
            crates = [it for it in self.crate_order if any(p["crate"] == it for p in others)]
            self.li(tpl.render("workspace.public", count=len(others), crates=listed((self.label(it) for it in crates), 99)),
                    [self.fact("derived", "processes", tpl.DERIVED, "topdown.processes",
                               tpl.render("topdown.processes", count=len(self.tree["processes"]), list=f"{len(mains)} `main` and {len(others)} public functions"),
                               rule="metrics.build_processes")] + [kfacts[it] for it in crates], nodes=["SYS"])
        self.crossings(mains)
        self.h("Each process, crate by crate", 3, node="SYS", anchor="processes")
        shown = set()
        for crate in self.crate_order:
            processes = self.told(crate)
            mine = [self.fid(it) for it in self.part_items if self.items[it]["crate"] == crate]
            if not mine:
                self.li(tpl.render("workspace.empty", crate=self.label(crate)), [kfacts[crate]], nodes=[f"crate:{crate}"])
                continue
            names = listed((self.name(self.item_of(p["entry"])) for p in processes), 4)
            self.fold(f"`{self.label(crate)}`: {len(processes)} process{'' if len(processes) == 1 else 'es'}" + (f" ({names})" if names else "") + f", {len(mine)} function{'' if len(mine) == 1 else 's'}")
            self.crate_story(crate, processes, mine, shown)
            self.fold_end()

    def crossings(self, mains):
        """What the functions promise that a program calls in another crate, first in the order it reaches them: the
        contracts that the programs stand on. Those with no promise of their own are only counted."""
        found, rest, room = [], [], MOST_PROMISES
        for process in mains:
            for edge in process["edges"]:
                if self.crate_of(edge["from"]) == process["crate"] != self.crate_of(edge["to"]) and edge["to"] not in found + rest:
                    own = [f for f in self.features if f["part"] == edge["to"] and f["group"] == "promises" and f["how"].startswith("`ensures")]
                    (found if own else rest).append(edge["to"])
        if not found and not rest:
            return
        self.h("What the programs call in other crates, and what that promises", 3, node="SYS", anchor="crossings")
        for fn in found:
            name, crate = self.name(self.item_of(fn)), self.crate_of(fn)
            for feature in [f for f in self.features if f["part"] == fn and f["group"] == "promises" and f["how"].startswith("`ensures")]:
                if not room:
                    break
                room -= 1
                text = feature["text"]
                self.li(f"`{name}` of `{self.label(crate)}`: {text}", feature["basis"] + [fn], nodes=[fn, f"crate:{crate}"], source=feature["source"], label=feature["id"])
        if rest:
            self.li(tpl.render("workspace.no_promise", names=listed(f"{self.label(self.crate_of(it))}: {self.name(self.item_of(it))}" for it in rest)), rest, nodes=rest)

    def crate_of(self, fn):
        return self.items[self.item_of(fn)]["crate"]

    def crate_story(self, crate, processes, mine, shown):
        """The crate's processes, each part told as in a small project; parts of other crates are told in theirs."""
        for process in processes:
            entry = process["entry"]
            self.h(f"Process `{self.name(self.item_of(entry))}`", 4, node=f"process:{process['id']}", anchor=f"process-{process['id']}")
            for feature in [f for f in self.features if f["part"] == entry and f["group"] == "promises"]:
                self.li(f"`{self.name(self.item_of(entry))}` promises: {feature['text'][0].lower() + feature['text'][1:] if feature['text'][:1] not in '`\"' else feature['text']}",
                        feature["basis"], nodes=[entry], source=feature["source"], label=feature["id"])
            for fn in process["parts"]:
                if self.crate_of(fn) == crate and fn not in shown:
                    shown.add(fn)
                    self.part_story(self.item_of(fn), process, False)
            away = {}
            for edge in process["edges"]:
                there = self.crate_of(edge["to"])
                if self.crate_of(edge["from"]) == crate and there != crate:
                    away.setdefault(there, []).append(edge)
            for there, edges in away.items():
                self.li(tpl.render("workspace.goes_on", name=self.name(self.item_of(entry)), crate=self.label(there),
                                   names=listed(dict.fromkeys(self.name(self.item_of(e["to"])) for e in edges))),
                        [e["fact"] for e in edges], nodes=[f"process:{process['id']}", f"crate:{there}"] + [e["to"] for e in edges])
        rest = [fn for fn in mine if fn not in shown]
        reached = [fn for fn in rest if fn not in self.tree["unreached"]]
        if reached:
            self.h("Functions that only other crates' processes reach", 4)
            for fn in reached:
                shown.add(fn)
                process = next(p for p in self.tree["processes"] if fn in p["parts"])
                self.part_story(self.item_of(fn), process, False)
        lost = [fn for fn in rest if fn in self.tree["unreached"]]
        if lost:
            rid = self.rule_fact("story.unreached", "A project function that no process reaches by a call that rad2v resolved is shown in the parts view only.", "rad2v/pack.py")
            self.p(f"No process reaches {listed(self.name(self.item_of(it)) for it in lost)} by a call that rad2v resolved; see the parts view.", [rid] + lost, nodes=lost)

    # The Proof tab's first lines

    def workspace_proof_top(self):
        text, ids = self.proof_summary()
        self.p(text, ids, nodes=["SYS"], source="template")
        for crate in self.crate_order:
            mine = [it for it in self.part_items if self.items[it]["crate"] == crate]
            cid = self.crate_status_fact(crate)
            covered = sum(self.value_of(self.status_fact(it), "value") == "verdict" for it in mine)
            outcome = self.value_of(cid, "value")
            proved = outcome == "success" and (self.crate_status.get(crate) or {}).get("proved")
            state = tpl.render("workspace.proof.proved", covered=covered, total=len(mine)) if proved else tpl.render("workspace.proof.other", outcome=outcome)
            self.li(f"`{self.label(crate)}`: {state}", [cid], nodes=[f"crate:{crate}"])
