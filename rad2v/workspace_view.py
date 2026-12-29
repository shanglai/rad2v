"""The story of a whole workspace: several crates in one viz file (P7, Part D).

It starts at the workspace: what it is (the README's words), its crates and what each is for (the
authors' words at the top of each crate's root file), which crates use which, the programs and the
crates that each one goes through, then every process as in a small project, folded by crate. A
function's inside is told once, in its own crate; a process that leaves its crate says where it goes on.

A project of one crate keeps the plain story of `rad2v.pack`. Everything here is a template over facts.
"""

from . import meaning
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

    # Crates outside the project that its functions call (P8a, Part A). For every project, of one crate or of several.

    def read_outside(self):
        """{crate outside the project: {"origin", "calls": {called item: [calling items]}}}, from every call that rad2v
        resolved in the body of any of the project's functions, whether a process reaches the function or not."""
        self.outside = {}
        for item in self.part_items:
            for call in (self.control.get(item) or {"calls": []})["calls"]:
                target = self.call_target(item, call)
                if not target or target not in self.items or self.origin(target) == "project" or self.is_constructor(item, call):
                    continue
                row = self.outside.setdefault(self.items[target]["crate"], {"origin": self.origin(target), "calls": {}})
                callers = row["calls"].setdefault(target, [])
                if item not in callers:
                    callers.append(item)

    def has_verdict(self, crate):
        if self.crates[crate]["origin"] == "library":
            return self.value_of(self.library_fact(crate), "value") == "library-verdict"
        return self.value_of(self.crate_status_fact(crate), "value") == "success" and bool((self.crate_status.get(crate) or {}).get("proved"))

    def outside_fact(self, crate):
        """The status of a crate outside the project, with the functions called there and how many call them."""
        row = self.outside[crate]
        library = row["origin"] == "library"
        sid = self.library_fact(crate) if library else self.crate_status_fact(crate)
        callers = sorted({it for found in row["calls"].values() for it in found})
        reading = tpl.render("outside.crate", count=len(callers), names=listed(self.name(it) for it in row["calls"]), where="Rattle's library crate" if library else "crate",
                             crate=self.crates[crate]["name"] if library else crate, status=self.reading(sid))
        return self.fact("status", f"outside:{crate}", tpl.STATUS, "outside.crate", reading, subject=crate, origin=row["origin"], basis=[sid],
                         value=self.value_of(sid, "value"), evidence=self.value_of(sid, "evidence"), rule="workspace_view.read_outside")

    def outside_words(self, who="its functions", callers=None):
        """(sentences, fact ids): the crates outside the project that `callers` (all of the project's functions by default)
        call, each with the count of calling functions: first those with no verdict captured, and what a verdict leaves
        out, then those with a verdict. Empty when there is none."""
        others, library, ids, proved, left_out = [], {}, [], ([], []), []
        for crate, row in sorted(self.outside.items(), key=lambda it: (it[1]["origin"] == "library", it[0])):
            calling = {it for found in row["calls"].values() for it in found if callers is None or it in callers}
            if not calling:
                continue
            ids.append(self.outside_fact(crate))
            if self.has_verdict(crate):
                inner = row["origin"] == "library"
                name = self.crates[crate]["name"] if inner else crate
                proved[inner].append(f"`{name}` ({len(calling)} function{'' if len(calling) == 1 else 's'})")
                missed = {it: [c for c in found if callers is None or c in callers] for it, found in row["calls"].items()
                          if inner and "unproved-module" in (self.rows.get(it) or {}).get("deductions", [])}
                missed = {it: found for it, found in missed.items() if found}
                if missed:
                    ids += [self.status_fact(it) for it in missed]
                    count = len(set().union(*missed.values()))
                    left_out.append(tpl.render("outside.left_out", names=listed(self.name(it) for it in missed), crate=name, count=count, s="" if count == 1 else "s"))
                continue
            if row["origin"] == "library":
                library.setdefault(self.value_of(ids[-1], "value"), []).append((self.crates[crate]["name"], calling))
            else:
                others.append(f"`{crate}` ({len(calling)} function{'' if len(calling) == 1 else 's'})")
        said = [("crate " if len(others) == 1 else "crates ") + ", ".join(others)] if others else []
        for value, found in sorted(library.items()):
            calling = set().union(*(it for _, it in found))
            said.append(f"Rattle's library crate{'' if len(found) == 1 else 's'} {', '.join(f'`{name}`' for name, _ in found)} ({len(calling)} function{'' if len(calling) == 1 else 's'})"
                        + tpl.render(f"outside.library.{value}"))
        said += left_out
        text = tpl.render("workspace.proof.outside", who=who, crates="; ".join(said)) if said else ""
        good = [("crate " if len(found) == 1 else "crates ") + ", ".join(found) for found in proved[:1] if found]
        good += [f"Rattle's library crate{'' if len(found) == 1 else 's'} " + ", ".join(found) for found in proved[1:] if found]
        if good:
            text += tpl.render("workspace.proof.outside.proved", lead="By the same calls" if said else "By the calls that rad2v resolved", who="they" if said else who, crates="; ".join(good))
        return text, ids

    def proof_summary(self):
        """(sentence, ids): how many of the workspace's crates have a verdict, how many have none, by outcome, and which
        crates outside it, with no verdict captured, its functions call."""
        ids = [self.crate_status_fact(it) for it in self.scope]
        by_state = {}
        for crate, ident in zip(self.scope, ids):
            value = self.value_of(ident, "value")
            state = "proved" if self.has_verdict(crate) else \
                "with proofs turned off" if value == "success" else "not run" if value in ("not-run", "unknown", "incompatible") else "failed"
            by_state.setdefault(state, []).append(crate)
        proved = len(by_state.get("proved", []))
        left = len(self.scope) - proved
        rest = "; ".join(f"{len(by_state[state])} {state}: {listed(self.label(it) for it in by_state[state])}"
                         for state in ("failed", "not run", "with proofs turned off") if state in by_state)
        outside, more = self.outside_words()
        return tpl.render("workspace.proof", proved=proved, total=len(self.scope), have="has" if proved == 1 else "have",
                          without=f"{left} {'does not' if left == 1 else 'do not'} ({rest})" if left else "0 do not", outside=outside), ids + more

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

    def other_calls(self, resolution):
        return sum(call["resolution"] == resolution for item in self.part_items for call in self.calls.get(item, []))

    def split_fact(self):
        counts = self.call_split()
        said = "; ".join(f"{counts[kind]} {words}" for kind, words in RESOLUTIONS if counts[kind])
        reading = tpl.render("workspace.calls", count=sum(counts.values()), split=said, macros=self.other_calls("macro"), built=self.other_calls("constructor"))
        return self.fact("derived", "workspace.calls", tpl.DERIVED, "workspace.calls", reading, value=counts, rule="metrics.resolve_calls")

    def crates_through(self, process):
        """The workspace's crates that a process goes through, in the order it reaches them."""
        return list(dict.fromkeys(self.items[self.item_of(fn)]["crate"] for fn in process["parts"]))

    def may_be_more(self, process):
        open_calls = self.unresolved_calls([self.item_of(fn) for fn in process["parts"]])
        return f"; {open_calls} of their calls lead to nothing that rad2v resolved, so there may be more" if open_calls else ""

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
        self.sections_line()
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
        self.variants(kfacts)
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
            self.li(tpl.render("workspace.main", crate=self.label(process["crate"]), path=path, count=len(process["parts"]), more=self.may_be_more(process),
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
        linked = set()
        for fn in found:
            name, crate = self.name(self.item_of(fn)), self.crate_of(fn)
            for feature in [f for f in self.features if f["part"] == fn and f["group"] == "promises" and f["how"].startswith("`ensures")]:
                if not room:
                    break
                room -= 1
                text = feature["text"]
                links = self.theorem(self.clause_of(feature)) if self.clause_of(feature) else []
                first = [it for it in links if it[2] == "author" and it[1][0] == feature["basis"][0]]
                for said, ids, source in first:  # The author's words before the template's.
                    if feature["source"] != "author":
                        self.li(f"`{name}` of `{self.label(crate)}`: When it returns: {said}", ids + [fn], nodes=[fn, f"crate:{crate}"], source=source)
                if feature["source"] == "unfolded" and first and "λ" in text:
                    # The authors' sentence stands above, and what is left of the unfolded clause is still a formula (P8b, decision 8c).
                    unfolded = self.definitions[self.value_of(feature["basis"][1], "subject")]["name"]
                    self.p(f"`{name}` of `{self.label(crate)}`: {text}", feature["basis"] + [fn], nodes=[fn, f"crate:{crate}"], source=feature["source"], label=feature["id"])
                    self.current_doc[-1]["fold"] = f"The formula of `{unfolded}`, unfolded once"
                else:
                    self.li(f"`{name}` of `{self.label(crate)}`: {text}", feature["basis"] + [fn], nodes=[fn, f"crate:{crate}"], source=feature["source"], label=feature["id"])
                for said, ids, source in links:
                    if (said, ids, source) not in first and said not in linked:
                        linked.add(said)
                        self.li(said, ids, nodes=[fn], source=source)
            self.how_made(self.item_of(fn))
        if rest:
            self.li(tpl.render("workspace.no_promise", names=listed(f"{self.label(self.crate_of(it))}: {self.name(self.item_of(it))}" for it in rest)), rest, nodes=rest)

    def clause_of(self, feature):
        """The clause that a promise words: its first fact."""
        wanted = feature["basis"][0]
        item = self.item_of(feature["part"])
        for clause in self.clauses.get(self.rows[item]["contract_item"] or item, []):
            if self.clause_fact(clause) == wanted:
                return clause
        return None

    def how_made(self, item):
        """What a promising function is made of, and whether it may panic or never end: the theorem's other half."""
        name, fn, row = self.name(item), self.fid(item), self.rows[item]
        home, made = self.items[item]["crate"], self.made_of.get(item, [])
        calls = [cid for target in made for caller, _, cid in self.called_by.get(target, []) if caller == item]
        parts = ", ".join(f"`{self.name(it)}`" + ("" if self.items[it]["crate"] == home else f" of `{self.label(self.items[it]['crate'])}`") for it in made)
        self.li(tpl.render("workspace.runs", name=name, crate=self.label(home),
                           ends={"always": "ends on every run", "may": "may never end"}.get(row["ends"], "ends on the runs its contract names"),
                           panics={"never": "never panics", "may": "may panic"}.get(row["panics"], "panics only in the cases its contract names"),
                           made=tpl.render("workspace.runs.made", parts=parts) if made else ""),
                self.axis_facts(item)[:2] + calls, nodes=[fn] + [self.fid(it) for it in made])

    def sections_line(self):
        """The README's own section headings, in order, each with its line: where its authors say the rest."""
        if not self.readme:
            return
        found = meaning.readme_sections(self.workspace, self.readme["file"])
        if not found:
            return
        reading = tpl.render("workspace.sections", file=self.readme["file"], count=len(found))
        ident = self.fact("derived", "readme:sections", tpl.DERIVED, "workspace.sections", reading, rule="meaning.readme_sections",
                          value=[{"heading": it, "line": line, "end": end} for it, line, end, _ in found], source={"file": self.readme["file"], "line": found[0][1]})
        self.li(reading, [ident], nodes=["SYS"])
        for heading, line, end, text in found:
            self.fold(f"\"{heading}\" (`README.md:{line}`)")
            self.p(tpl.render("workspace.section", heading=heading, file=self.readme["file"], line=line, end=end), [ident], nodes=["SYS"])
            self.current_doc.append({"t": "code", "lang": "markdown", "text": text, "ids": [ident]})
            self.fold_end()

    def variants(self, kfacts):
        """Which of several crates the programs use, by the build file, and whether those crates state one contract."""
        for alias, chosen, choices, file, line in self.extraction.alias_choices(self.scope):
            users = [it for it in self.crate_order if chosen in self.uses[it] and it not in choices]
            reading = tpl.render("workspace.variant", users=("Crate " if len(users) == 1 else "Crates ") + listed(self.label(it) for it in users),
                                 s="s" if len(users) == 1 else "", alias=alias, place=f"{file}:{line}", count=len(choices),
                                 choices=listed(self.label(it) for it in choices), chosen=self.label(chosen))
            ident = self.fact("derived", f"variant:{alias}", tpl.DERIVED, "workspace.variant", reading, rule="extract.not_default",
                              value=[self.label(it) for it in choices], source={"file": file, "line": line})
            self.li(reading, [ident] + [kfacts[it] for it in choices if it in kfacts], nodes=[f"crate:{it}" for it in choices])
            self.same_contract(chosen, choices, kfacts)

    def contract_of(self, crate):
        """{public function: (its clauses, the definitions they use)}, in the order written."""
        out = {}
        for item in self.part_items:
            row = self.items[item]
            if row["crate"] == crate and row["visibility"] == "pub":
                clauses = self.clauses.get(self.rows[item]["contract_item"] or item, [])
                out[self.name(item).rpartition("::")[2]] = (
                    [(it["kind"], " ".join(it["text"].split())) for it in clauses],
                    sorted({key for it in clauses for key in self.clause_definitions.get(it["id"], []) if not self.definitions[key]["logic"]}), clauses)
        return out

    def same_contract(self, chosen, choices, kfacts):
        contracts = {it: self.contract_of(it) for it in choices}
        first, differences, ids = contracts[chosen], [], [kfacts[it] for it in choices if it in kfacts]
        for crate in choices:
            for name in sorted(set(first) | set(contracts[crate])):
                if first.get(name, ())[:2] != contracts[crate].get(name, ())[:2]:
                    differences.append(tpl.render("workspace.contract_differs", crate=self.label(crate), name=name, chosen=self.label(chosen)))
        clauses = [self.clause_fact(it) for crate in choices for _, _, own in contracts[crate].values() for it in own]
        used = list(dict.fromkeys(key for _, keys, _ in first.values() for key in keys))
        if differences:
            reading, ident = tpl.render("workspace.other_contract", count=len(choices), differences="; ".join(differences)), "workspace.other_contract"
        elif first and clauses:
            names = ", ".join(f"`{self.definitions[it]['name']}`" for it in used)
            reading, ident = tpl.render("workspace.same_contract", count=len(choices), functions=" and ".join(f"`{it}`" for it in first),
                                        have="has" if len(first) == 1 else "have", definitions=names), "workspace.same_contract"
        else:
            return
        fact = self.fact("derived", f"same-contract:{chosen}", tpl.DERIVED, ident, reading, rule="workspace_view.same_contract")
        self.li(reading, [fact] + clauses + [self.definition_fact(it) for it in used], nodes=[f"crate:{it}" for it in choices])

    def crate_of(self, fn):
        return self.items[self.item_of(fn)]["crate"]

    def crate_story(self, crate, processes, mine, shown):
        """The crate's processes, each part told as in a small project; parts of other crates are told in theirs."""
        for process in processes:
            entry = process["entry"]
            self.h(f"Process `{self.name(self.item_of(entry))}`", 4, node=f"process:{process['id']}", anchor=f"process-{process['id']}")
            for feature in [f for f in self.features if f["part"] == entry and f["group"] == "promises"]:
                text = feature['text']
                text = text if text[:1] in ('', '`', '"') else text[0].lower() + text[1:]
                self.li(f"`{self.name(self.item_of(entry))}` promises: {text}",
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
            outside, more = self.outside_words("its functions", set(mine))
            self.li(f"`{self.label(crate)}`: {state}{outside}", [cid] + more, nodes=[f"crate:{crate}"])
