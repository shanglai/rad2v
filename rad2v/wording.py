"""Model wording, fenced in: a model words only what templates cannot, and two checks guard it.

What a model is asked for, in one call per story and provider: a reading of each clause body and
each definition of the project, and one short overview per entry point. Its input is the story's
own facts (clauses, definitions with their original text, the authors' comments, the axes and the
statuses), each with its id. Every sentence must end with the ids it words.

Then two deterministic guards, sentence by sentence:
1. the citation check (`rad2v.llm.check_citations`): it cites at least one id, and each id exists;
2. the contradiction lint (`rad2v.lint`).
A sentence that fails either is replaced by the template text of the facts it cites (or of the
fact it was asked about), and counted. The original text is always shown beside the reading.
"""

import json
import re

from . import lint, llm
from . import templates as tpl

SYSTEM = """You put the facts of a program written in Rattle into plain English for a developer who has never seen Rattle.

Rattle is a Rust-like language whose compiler proves code against contracts written in AnTT, a dependently typed logic. Notation: `A × B` is "A and B" (a pair of proofs); `A ⊎ B` is "A or B"; `≡` is equality; `λ x. e` is a function; `elim v [ C x ↦ e | ... ]` is a case split on v; `(x : T) × P` is "some x of type T with P"; `(x : T) → P` is "for every x of type T, P"; `Type 0` marks a proposition; `List ℕ` is a list of natural numbers (bytes, for IO); `x.old` / `x.new` are values before and after a call; `io.log` is the list of the program's system calls; `result` is the function's return value.
Clause kinds: `requires` (the caller proves it before the call), `ensures` (holds if the function returns), `requires io` (about system calls made before the call), `always io` (holds after each system call the function makes), `ensures io` (about the system calls once it returns), `panics_only_if { ⊥ }` (never panics), `total_if { ⊤ }` (it ends).

Rules:
- Word only the facts given. Do not add knowledge from outside them.
- Every sentence ends with the ids it words, in square brackets, such as [C3] or [C3, D2]. This holds in the overviews too: each overview sentence ends with the ids of the facts it sums up. A sentence without ids is thrown away.
- Do not say a function ends, terminates or completes unless its behavior is `total`.
- Do not say a function never panics or cannot fail unless the facts say it never panics.
- Do not say "proved" or "verified" unless its status is `verdict`.
- Say "file" only if the facts name a file; file descriptors 0 and 1 are standard input and output.
- Be literal and short: one or two sentences per reading.

Answer with one JSON object only: {"readings": {"<id>": "<sentences>", ...}, "overviews": {"<entry name>": "<sentences>", ...}}."""


def facts_prompt(story, data):
    """The facts part of the prompt: ids with their kind, original text and template reading."""
    facts = {it["id"]: it for it in data["facts"]}
    asked, lines = [], [f"Project: {data['title']}", ""]
    for process in data["processes"]:
        entry = next(it for it in data["functions"] if it["item"] == process["item"]) if any(
            it["item"] == process["item"] for it in data["functions"]) else None
        lines.append(f"Entry point `{process['name']}` ({process['entry_kind']}, crate {process['crate']}). Its steps:")
        for step in process["steps"]:
            ids = [it for it in step["facts"] if facts[it]["kind"] in ("contract", "comment", "status") or
                   facts[it]["template"].startswith(("behavior.", "io.", "claim."))]
            lines.append(f"  - step `{step['name']}` ({step['origin']}): facts {', '.join(ids)}")
        lines.append("")
    lines.append("Facts:")
    for it in sorted(data["facts"], key=lambda it: (it["id"][0], int(it["id"][1:]))):
        if it["kind"] == "derived" and not it["template"].startswith(("behavior.", "io.", "claim.")):
            continue
        if it["id"][0] in ("G", "K", "F"):
            continue
        original = f" | original: {it['original']}" if it.get("original") else ""
        lines.append(f"[{it['id']}] {it['kind']}: {it['reading']}{original}")
        if it["id"][0] == "C" or (it["id"][0] == "D" and not it.get("logic")):
            asked.append(it["id"])
    lines += ["", "Word these ids, one reading each: " + ", ".join(asked),
              "Then one overview per entry point, of at most 80 words: " + ", ".join(f"`{p['name']}`" for p in data["processes"])]
    return "\n".join(lines), asked


def parse_answer(text):
    """The JSON object in a model's answer, tolerating a code fence around it."""
    start = text.find("{")
    if start < 0:
        return {"readings": {}, "overviews": {}}
    try:
        # The first complete object: a model may add text, or a stray brace, after it.
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except ValueError:
        return {"readings": {}, "overviews": {}}
    return {"readings": value.get("readings") or {}, "overviews": value.get("overviews") or {}}


class Guard:
    """The two checks, with what each sentence is about."""

    def __init__(self, story, data):
        self.story, self.data = story, data
        self.facts = {it["id"]: it for it in data["facts"]}
        self.ids = set(self.facts)
        texts = []
        for it in data["facts"]:
            if it["kind"] == "contract" and not it.get("logic"):
                texts.append(it.get("original") or "")
        for path in sorted({story.items[it["item"]]["file"] for it in story.functions}):
            texts.append(story.workspace.read(path))
        self.project = {"names_files": lint.names_files(texts)}
        self.entries = [process["item"] for process in data["processes"]]

    def subject(self, item):
        story = self.story
        row = story.rows.get(item)
        if row is None:
            return None
        holder = row["contract_item"]
        clauses = story.clauses.get(holder or "", [])
        status_id = story.keys.get(f"status:{item}")
        status = self.facts[status_id]["value"] if status_id else "not-run"
        return {"name": story.name(item), "behavior": row["behavior"], "panics": row["panics"], "status": status,
                "has_io_clause": any(it["kind"] in ("requires io", "always io", "ensures io", "spec") for it in clauses),
                "io": row["io"]}

    def subjects(self, cited):
        items = []
        for ident in cited:
            fact = self.facts.get(ident)
            if fact and isinstance(fact.get("subject"), str) and fact["subject"] in self.story.rows:
                items.append(fact["subject"])
        if not items:
            # Definitions only: the functions whose clauses use them, else the entry points.
            definitions = {ident for ident in cited if ident.startswith("D")}
            for it in self.data["facts"]:
                if it["id"].startswith("C") and definitions & set(it.get("definitions") or []):
                    items.append(it["subject"])
        if not items:
            items = list(self.entries)
        found = [self.subject(it) for it in dict.fromkeys(items)]
        return [it for it in found if it]

    def sentence(self, text, fallback_ids):
        """(kept text, None) or (replacement, reason) for one sentence."""
        check = llm.check_citations(text, self.ids)
        row = check["rows"][0] if check["rows"] else {"cited": [], "has_citation": False, "unknown": []}
        if not row["has_citation"] or row["unknown"]:
            reason = ("citation", "no id cited" if not row["has_citation"] else f"unknown ids {row['unknown']}")
            return self.replacement(fallback_ids, "citation"), reason
        originals = [self.facts[it].get("original") for it in row["cited"] if it in self.facts]
        # The authors' comments on what is cited are facts too: `Own`'s says "no `File`".
        subjects = {self.facts[it].get("subject") for it in row["cited"] if it in self.facts}
        originals += [it.get("original") for it in self.data["facts"] if it["kind"] == "comment" and it.get("subject") in subjects]
        rejected = lint.check(text, self.subjects(row["cited"]), self.project, originals)
        if all(it.startswith("D") for it in row["cited"]):
            # A sentence about definitions alone says nothing about whether a function ends (steering, P3).
            rejected = [it for it in rejected if it[0] != "L1"]
        if rejected:
            rule, matched, why = rejected[0]
            return self.replacement(row["cited"] or fallback_ids, rule), (rule, f"\"{matched}\": {why}")
        return text, None

    def replacement(self, ids, rule):
        readings = [self.facts[it]["reading"] for it in ids if it in self.facts][:2]
        fallback = " ".join(readings) or "No template reading."
        return tpl.render("model.replaced", rule=rule, fallback=fallback) + f" [{', '.join(it for it in ids if it in self.facts)}]"

    def text(self, text, fallback_ids):
        """Each sentence checked; (new text, [(sentence, rule, why)])."""
        out, problems = [], []
        for sentence in llm.sentences(text):
            kept, reason = self.sentence(sentence, fallback_ids)
            out.append(kept)
            if reason:
                problems.append({"sentence": sentence, "rule": reason[0], "why": reason[1], "replacement": kept})
        return " ".join(out), problems


def model_story(story, data, provider, cache, budget):
    """(file name, markdown, report) of the model-worded story for one provider."""
    prompt, asked = facts_prompt(story, data)
    client = llm.Client(provider, cache or "out/llm_cache", budget, max_output=6000)
    text, usage, cached = client.ask(SYSTEM, prompt)
    answer = parse_answer(text)
    guard = Guard(story, data)
    readings, problems, sentences = {}, [], 0
    for ident in asked:
        given = answer["readings"].get(ident)
        if not given:
            continue
        kept, found = guard.text(given, [ident])
        readings[ident] = kept
        sentences += len(llm.sentences(given))
        problems += [{"id": ident, **it} for it in found]
    overviews = {}
    for process in data["processes"]:
        given = answer["overviews"].get(process["name"]) or answer["overviews"].get(f"`{process['name']}`")
        if given:
            kept, found = guard.text(given, [next(iter(it["fact"] for it in process["steps"]), "")])
            overviews[process["item"]] = kept
            sentences += len(llm.sentences(given))
            problems += [{"id": f"overview:{process['name']}", **it} for it in found]
    by_rule = {}
    for it in problems:
        by_rule[it["rule"]] = by_rule.get(it["rule"], 0) + 1
    model = client.model
    report = {
        "provider": provider, "model": model, "cached": cached, "usage": usage,
        "usd": round(client.cost(usage), 6), "asked": len(asked), "answered": len(readings),
        "overviews": len(overviews), "sentences": sentences, "replaced": len(problems), "replaced_by_rule": by_rule,
        "problems": problems, "raw_answer": text, "project_names_files": guard.project["names_files"],
    }
    lines = markdown(story, data, readings, overviews, report)
    return f"STORY.llm.{provider}.md", lines, report


def markdown(story, data, readings, overviews, report):
    """STORY.md's structure, with each model reading after the template sentence it words."""
    label = f"model-worded ({report['provider']}, `{report['model']}`)"
    out = [f"# The story of `{data['title']}`, with model wording", "",
           f"Written by rad2v {data['rad2v']} from the same facts as `STORY.md`. Lines marked **model-worded** come from "
           f"`{report['model']}` ({report['provider']}); every other line is a template's. A model decides nothing: each of its "
           f"sentences was checked for citations and by the contradiction lint, and {report['replaced']} of {report['sentences']} "
           f"were replaced by template text ({', '.join(f'{k}: {v}' for k, v in sorted(report['replaced_by_rule'].items())) or 'none'}). "
           "The original text is shown beside each reading in `STORY.md` and `index.html`.", ""]
    shown, pending = set(), None
    for section in data["sections"]:
        out += [f"## {section['title']}", ""]
        for line in section["lines"]:
            if line["type"] != "item" and out and out[-1].startswith("- "):
                out.append("")
            if pending and line["type"] != "code":
                out += [pending, ""]
                pending = None
            if line["type"] == "heading":
                out += ["#" * line["level"] + " " + line["text"], ""]
                entry = next((it for it in data["processes"] if line.get("anchor") == f"entry-{it['item']}"), None)
                if entry and entry["item"] in overviews:
                    out += [f"> **Overview, {label}:** {overviews[entry['item']]}", ""]
                continue
            if line["type"] == "code":
                out += [f"```{line['language']}", line["text"], "```", ""]
                if pending:
                    out += [pending, ""]
                    pending = None
                continue
            text = f"{line['text']} [{', '.join(line['ids'])}]"
            if line["type"] == "item":
                out.append(f"- {text}")
                continue
            out += [text, ""]
            first = line["ids"][0] if line["ids"] else None
            if first in readings and first not in shown and not line["text"].startswith(("The names it uses", "It uses")):
                shown.add(first)
                pending = f"> **{label}:** {readings[first]}"
    if pending:
        out += [pending, ""]
    return "\n".join(out).rstrip() + "\n"


def relint(story, data, markdown):
    """Violations left in a written model story: every sentence of every prose line, model's or
    template's, checked again by the citation check and the lint. A replaced sentence is skipped."""
    guard = Guard(story, data)
    found = []
    fenced = False
    for number, line in enumerate(markdown.splitlines(), 1):
        text = line.strip()
        if text.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not text or text.startswith("#") or text.startswith("|"):
            continue
        text = text.lstrip("> ").lstrip("- ").strip()
        for sentence in llm.sentences(text):
            if sentence.startswith("[The model's sentence was rejected"):
                continue
            check = llm.check_citations(sentence, guard.ids)
            row = check["rows"][0] if check["rows"] else None
            if not row or not row["has_citation"]:
                continue
            originals = [guard.facts[it].get("original") for it in row["cited"] if it in guard.facts]
            subjects = {guard.facts[it].get("subject") for it in row["cited"] if it in guard.facts}
            originals += [it.get("original") for it in data["facts"] if it["kind"] == "comment" and it.get("subject") in subjects]
            for rule, matched, why in lint.check(sentence, guard.subjects(row["cited"]), guard.project, originals):
                found.append({"line": number, "rule": rule, "matched": matched, "why": why, "sentence": sentence})
    return found


# P3: model wording of features, kept in the viz file's own `model` section.

FEATURE_SYSTEM = """You put contract clauses of a program written in Rattle into plain English for a developer who has never seen Rattle.

Rattle is a Rust-like language whose compiler proves code against contracts written in AnTT, a dependently typed logic. Notation: `A × B` is "A and B"; `A ⊎ B` is "A or B"; `≡` is equality; `λ x. e` is a function; `elim v [ C x ↦ e | ... ]` is a case split on v; `(x : T) × P` is "some x of type T with P"; `(x : T) → P` is "for every x of type T, P"; `x.old` / `x.new` / `x.now` are values before, after and during a call; `io.log` is the list of the program's system calls; `result` is the function's return value; `this-call` is the current call.

Rules:
- Word only the facts given. Do not add knowledge from outside them.
- One or two short, literal sentences per feature. Keep names and expressions from the clause in backticks.
- Every sentence ends with the ids it words, in square brackets, such as [C3] or [C3, D2]. A sentence without ids is thrown away.
- Do not say a function ends, terminates or completes, never panics, is proved or verified, does IO, or touches a file, unless a given fact says so.

Answer with one JSON object only: {"features": {"<feature id>": "<sentences>", ...}}."""

MOST_SENTENCES = 3
_CITED = re.compile(r"\s*\[[A-Za-z]+\d+(?:\s*[,;]\s*[A-Za-z]+\d+)*\]")


def features_prompt(pack, slots):
    """The prompt for the features no template and no author's comment words, with their facts."""
    facts = {f["id"]: f for f in pack.facts}
    parts = {pack.fid(item): pack.name(item) for item in pack.part_items}
    lines = [f"Project: {pack.title()}", "", "Features to word:"]
    shown = []
    for feature in slots:
        lines.append(f"- {feature['id']} ({feature['group']}, of `{parts.get(feature['part'], feature['part'])}`): "
                     f"{feature['how']}; facts {', '.join(feature['basis'])}")
        shown += [it for it in feature["basis"] if it not in shown]
    lines += ["", "Facts:"]
    for ident in shown:
        fact = facts.get(ident)
        if fact is None:
            continue
        original = f" | original: {' '.join((fact.get('original') or '').split())}" if fact.get("original") else ""
        lines.append(f"[{ident}] {fact['kind']}: {fact['reading']}{original}")
    lines += ["", "Word these features, one entry each: " + ", ".join(f["id"] for f in slots)]
    return "\n".join(lines)


def parse_features(text):
    start = text.find("{")
    if start < 0:
        return {}
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except ValueError:
        return {}
    found = value.get("features") if isinstance(value, dict) else None
    return {str(k): v for k, v in (found or {}).items() if isinstance(v, str)}


def model_features(pack, provider, cache, budget):
    """The viz file's `model` section for one provider: each model slot's text with its verdict.

    One call per project and provider, cached by the SHA-256 of model, system text and prompt. Each
    feature's text, three sentences at most, passes the citation check and the contradiction lint, or the feature is rejected and
    every rendering shows its original text instead (once, with no second try).
    """
    slots = [f for f in pack.features if f.get("model_slot")]
    client = llm.Client(provider, cache or "out/llm_cache", budget, max_output=4000)
    model_features.clients.append(client)
    section = {"provider": provider, "model": client.model, "asked": len(slots), "features": {},
               "usage": {}, "usd": 0.0, "cached": False}
    if not slots:
        return section
    prompt = features_prompt(pack, slots)
    try:
        text, usage, cached = client.ask(FEATURE_SYSTEM, prompt)
    except llm.CallFailed:
        # Recorded, then left out by `model_sections`; the deterministic file is still written.
        model_features.failed[provider] = client.failures
        raise
    answer = parse_features(text)
    data = {"facts": pack.facts, "processes": [{"item": it} for it in pack.entry_items()]}
    guard = Guard(pack, data)
    for feature in slots:
        given = answer.get(feature["id"])
        if not given:
            section["features"][feature["id"]] = {"verdict": "missing", "text": "", "ids": []}
            continue
        problems, cited = [], []
        said = llm.sentences(given)
        # One citation at the end of a feature's text covers all its sentences, three at most (owner, P7).
        last = llm.CITATION.findall(said[-1]) if said else []
        if len(said) > MOST_SENTENCES:
            problems.append({"sentence": given, "rule": "length", "why": f"{len(said)} sentences; a feature's text has {MOST_SENTENCES} at most"})
        for sentence in said:
            if last and not llm.CITATION.search(sentence):
                sentence += f" [{last[-1]}]"
            _, reason = guard.sentence(sentence, feature["basis"])
            check = llm.check_citations(sentence, guard.ids)
            cited += check["rows"][0]["cited"] if check["rows"] else []
            if reason:
                problems.append({"sentence": sentence, "rule": reason[0], "why": reason[1]})
        words = _CITED.sub("", given).strip()
        row = {"verdict": "rejected" if problems else "accepted", "text": words,
               "ids": [it for it in dict.fromkeys(cited) if it in guard.ids], "raw": given}
        if problems:
            row["problems"] = problems
        section["features"][feature["id"]] = row
    section.update(usage=usage, usd=round(client.cost(usage), 6), cached=cached)
    if client.failures:
        section["failures"] = client.failures
    return section


def lint_pack(data, provider=None):
    """Every sentence a rendering of the viz file shows, checked by the contradiction lint.

    It reads the viz file alone. Subjects come from the functions' axes and statuses, as in
    `Guard`; a sentence citing only definitions skips L1 (steering, P3). Returns the violations.
    """
    from . import markdown as md
    facts = {f["id"]: f for f in data["signals"]["facts"]}
    functions = {f["item"]: f for f in data["signals"]["functions"]}
    io_kinds = ("requires io", "always io", "ensures io", "spec")
    io_items = {f.get("subject") for f in facts.values() if f["kind"] == "contract" and f.get("clause_kind") in io_kinds}
    texts = [f.get("original") or "" for f in facts.values() if f["kind"] == "contract"]
    project = {"names_files": lint.names_files(texts)}
    by_id = {f["id"]: f["item"] for f in data["signals"]["functions"]}
    entries = [by_id[p["entry"]] for p in data["insights"]["tree"].get("processes", []) if p.get("entry") in by_id]

    def subject(item):
        f = functions.get(item)
        if f is None:
            return None
        return {"name": f["name"], "behavior": f["behavior"], "panics": f.get("panics"), "status": f.get("status") or "not-run",
                "has_io_clause": item in io_items, "io": f["io"]}

    def subjects(cited):
        items = [facts[it]["subject"] for it in cited if it in facts and facts[it].get("subject") in functions]
        if not items:
            definitions = {it for it in cited if it.startswith("D")}
            items = [f["subject"] for f in facts.values() if f["id"].startswith("C") and definitions & set(f.get("definitions") or [])]
        if not items:
            items = entries
        return [s for s in (subject(it) for it in dict.fromkeys(items)) if s]

    found = []
    text = md.render(data, provider)
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not stripped or stripped.startswith("#"):
            continue
        cells = [c for c in stripped.strip("|").split("|")] if stripped.startswith("|") else [stripped]
        if stripped.startswith("|") and set(stripped) <= set("|-: "):
            continue
        row_ids = []
        if stripped.startswith("|"):
            row_ids = [it for group in llm.CITATION.findall("[" + cells[-1].strip() + "]") for it in re.split(r"\s*[,;]\s*", group)]
        for cell in cells:
            for sentence in llm.sentences(cell.lstrip("> ").lstrip("- ")):
                cited = [it for group in llm.CITATION.findall(sentence) for it in re.split(r"\s*[,;]\s*", group)] or row_ids
                if not cited:
                    continue
                originals = [facts[it].get("original") for it in cited if it in facts]
                # A verbatim quote about Rattle itself says nothing of this project's functions, and an author's
                # quoted words are theirs, labelled so, not rad2v's wording or a model's.
                words = sentence
                for it in cited:
                    if it.startswith("A") and it in facts and re.search(r"author's (?:words|comment)", cell, re.I):
                        said = " ".join((facts[it].get("original") or "").split())
                        for piece in sorted([said, *llm.sentences(said)], key=len, reverse=True):
                            words = words.replace(f'"{piece}' if f'"{piece}' in words else f'{piece}"', "") if piece else words
                for it in cited:
                    if it.startswith("Q") and it in facts:
                        words = words.replace(facts[it]["original"], "")
                # "what the function `f` returns, by its contract" (template proof.note.twin) names f as the source of a
                # value. The sentence is about the functions whose clause it words.
                sources = set(re.findall(r"what the function `([^`]+)` returns(?:, read as `[^`]*`)?, by its contract", words))
                about = subjects(cited)
                about = [it for it in about if it["name"] not in sources] or about
                rejected = lint.check(words, about, project, originals)
                if all(it.startswith("D") for it in cited):
                    rejected = [r for r in rejected if r[0] != "L1"]
                for rule, matched, why in rejected:
                    found.append({"line": number, "rule": rule, "matched": matched, "why": why, "sentence": sentence})
    return found


model_features.clients = []


def estimate(pack, providers, budget):
    """USD per provider and step, before any call and with no request: about one token per 3 characters, 250 output
    tokens per feature, and for the claim check two calls per ten sentences with the same facts."""
    slots = [f for f in pack.features if f.get("model_slot")]
    if not slots:
        return []
    size = (len(FEATURE_SYSTEM) + len(features_prompt(pack, slots))) / 3
    rows = []
    for writer in providers:
        about = llm.prices(writer)
        rows.append({"provider": writer, "model": about["model"], "for": f"wording {len(slots)} feature(s)",
                     "usd": min(budget, (size * about["input"] + 250 * len(slots) * about["output"]) / 1e6)})
        from . import claims
        import os
        labeller = claims.labeller_for(writer, providers, os.environ)
        about = llm.prices(labeller, tier="fast")
        batches = -(-2 * len(slots) // claims.BATCH)
        rows.append({"provider": labeller, "model": about["model"], "for": f"checking {writer}'s sentences",
                     "usd": min(budget, 2 * batches * ((size + 1500) * about["input"] + 1500 * about["output"]) / 1e6)})
    return rows


def ledger():
    return "rad2v: LLM budget, USD (the budget limits the worst case)\n" + llm.ledger_table([it.ledger() for it in model_features.clients])


def model_sections(pack, providers, cache, budget):
    """`model_features` for each provider; a provider that fails (network, quota, budget) is left
    out and reported once on stderr, so the deterministic file is still written."""
    import sys
    found = {}
    model_features.failed, model_features.clients = {}, []
    for provider in providers:
        try:
            found[provider] = model_features(pack, provider, cache, budget)
        except (RuntimeError, OSError, ValueError, llm.Spent) as error:
            print(f"rad2v: {provider}: no model wording ({type(error).__name__}: {str(error)[:200]})", file=sys.stderr)
            failures = model_features.failed.get(provider)
            if failures:
                # The call failed after its retries: the section says so and words nothing.
                slots = [f["id"] for f in pack.features if f.get("model_slot")]
                found[provider] = {"provider": provider, "model": llm.PROVIDERS[provider]["model"], "asked": len(slots),
                                   "features": {it: {"verdict": "missing", "text": "", "ids": []} for it in slots},
                                   "usage": {}, "usd": 0.0, "cached": False, "failed": True, "failures": failures}
    return found or None


class PackView:
    """What `features_prompt` and the word lint read, from a viz file alone."""

    def __init__(self, data):
        self.data = data
        self.facts = [{**f, "reading": f["text"]} for f in data["signals"]["facts"]]
        self.by_id = {f["id"]: f for f in self.facts}
        self.functions = {f["item"]: f for f in data["signals"]["functions"]}
        self.part_items = list(self.functions)
        io_kinds = ("requires io", "always io", "ensures io", "spec")
        self.io_items = {f.get("subject") for f in self.facts if f.get("clause_kind") in io_kinds}
        self.project = {"names_files": lint.names_files([f.get("original") or "" for f in self.facts if f["kind"] == "contract"])}

    def title(self):
        return self.data["project"]["title"]

    def fid(self, item):
        return self.functions[item]["id"]

    def name(self, item):
        return self.functions[item]["name"]

    def lint(self, sentence, cited):
        """The word lint's rejections of a sentence, by the functions whose facts it cites."""
        subjects = []
        for item in dict.fromkeys(self.by_id[it].get("subject") for it in cited if it in self.by_id):
            f = self.functions.get(item)
            if f:
                subjects.append({"name": f["name"], "behavior": f["behavior"], "panics": f["panics"], "status": f.get("status") or "not-run",
                                 "has_io_clause": item in self.io_items, "io": f["io"]})
        return lint.check(sentence, subjects, self.project, [self.by_id[it].get("original") for it in cited if it in self.by_id])
