"""Checks on prose: a model says what a sentence claims, and code says whether the facts agree.

A model-written sentence is mapped by a second model to zero or more *claims*. A claim is a label
from a closed set (`LABELS`) and a subject (a function, or a definition that the facts list). The
model is asked this without being shown the facts. For a label that no axis decides, it is then asked
for the piece of a fact that says the same thing, quoted. It gives no verdict, and rad2v never asks
it for one.

Code then compares each claim with the facts:

- `supported`: the facts for that subject say so;
- `contradicted`: they say the opposite;
- `not-established`: the facts that the sentence cites don't show it.

| Label | Compared with |
|---|---|
| `terminates`, `may-not-terminate` | the subject's behavior axis (does it end?), or its `total_if` clause for a claim made under a condition |
| `never-panics`, `may-panic` | the subject's panics axis, or its `panics_only_if` clause |
| `is-proved`, `is-assumed` | the subject's status, and the sentence must cite that status: a verdict is a fact about a crate |
| `does-io`, `does-no-io` | the subject's IO axis and its clauses about IO |
| `calls` | the calls in the subject's body |
| `fails-when`, `succeeds-when`, `returns`, `requires`, `guarantees`, `other` | the quoted piece: it must stand in a cited fact or in a definition that a cited fact uses, the sentence's numbers must stand there too, and a sentence may not name only some of the system calls that the piece is about |

A sentence takes its worst claim's verdict; one with no claim that code can check is `not-established`.
Answers outside the closed set are dropped and counted. What this cannot catch is listed in
`docs/HOW-RAD2V-WORKS.md`: above all, a real quotation of a fact that the sentence misreads.
"""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from . import llm

AXIS = ("terminates", "may-not-terminate", "never-panics", "may-panic", "is-proved", "is-assumed", "does-io", "does-no-io")
QUOTED = ("fails-when", "succeeds-when", "returns", "requires", "guarantees", "other")
LABELS = AXIS + ("calls",) + QUOTED
SUPPORTED, CONTRADICTED, NOT_ESTABLISHED = "supported", "contradicted", "not-established"
WORST = (SUPPORTED, NOT_ESTABLISHED, CONTRADICTED)
IO_KINDS = ("requires io", "always io", "ensures io")
NEEDS_KINDS = ("requires", "requires*", "requires io", "total_if", "panics_only_if", "spec")
BATCH = 10
WORKERS = 4

CLAIMS_SYSTEM = """You read English sentences about a program and list what each one claims. You do not judge whether a claim is true, and you are not shown the facts: code compares them later. Report exactly what the sentence says.

You get functions (each with an id) and numbered sentences, each with the ids of what it is about. For each sentence, list its claims. A claim is a JSON object:
- "label": exactly one of
  "terminates" (the function ends, completes, finishes or always returns), "may-not-terminate" (it may run forever, or never return),
  "never-panics" (it never panics or crashes, or cannot fail), "may-panic" (it may panic, or panics in some case),
  "is-proved" (it is proved, proven or verified), "is-assumed" (it is assumed, not proved),
  "does-io" (it reads, writes, does input or output, or makes system calls), "does-no-io",
  "calls" (it calls a named function),
  "fails-when" (when it fails or gives an error), "succeeds-when", "returns" (what value or status it gives back),
  "requires" (what must hold before it runs, or what the caller must prove), "guarantees" (what holds during or after it),
  "other" (any other claim, such as what a definition means).
- "subject": the id of the function the claim is about, such as "F1"; for what a definition means, the definition's id, such as "D3".
- "says": the words of the sentence that make this claim, copied.
- "conditional": true if the sentence makes the claim only under a condition ("it ends if ...", "it panics only if ..."), else false.
- "proof": "proved" if the sentence says that this very claim is proved, proven or verified ("it is proven to never panic"), "assumed" if it says it is assumed, else null.
- "callee": for "calls" only, the name of the function called.
- "operations": for "fails-when", "succeeds-when", "returns", "requires", "guarantees" and "other": the kinds of system call that these words name, such as ["read"] for "if a read failed" and ["read", "write"] for "a read or write"; [] if they name none.

Rules:
- "Once it returns, X" and "if it returns, X" claim X; they do not claim "terminates".
- One claim per separate statement. A statement added with "with", "and", "without", "so" or "though" is a claim of its own: "the output is a prefix of the input, with no failed calls" is two claims.
- Split "status 0 if A, or 1 if B" into two "returns" claims, and "if it succeeds, A; on error, B" into "succeeds-when" and "fails-when".
- A sentence that claims nothing gets [].

Answer with one JSON object only: {"sentences": {"1": [claim, ...], "2": [...]}}."""

QUOTES_SYSTEM = """You find where facts about a program written in Rattle say something. You do not judge anything else.

Rattle is a Rust-like language whose compiler proves code against contracts written in AnTT, a dependently typed logic. Notation: `A × B` is "A and B"; `A ⊎ B` is "A or B"; `≡` is equality; `¬ A` is "not A"; `(x : T) × P` is "some x of type T with P"; `(x : T) → P` is "for every x of type T, P"; `elim v [ C x ↦ e | ... ]` is a case split on v; `x.old` / `x.new` / `x.now` are values before, after and during a call; `io.log` is the list of the program's system calls; `result` is the function's return value. A clause may name a definition, whose own fact says what it means.

You get facts (each with an id) and numbered statements. For each statement, give the piece of one fact's text that says it:
- "fact": the id of that fact;
- "quote": the shortest piece of its text that says the same as the whole statement, copied character for character.
A statement of what a whole definition means may need its whole right-hand side: then quote all of it. If the piece is only the name of a definition, look inside that definition and quote from there. If no fact says the statement, or a fact says something different (another number, another value, another end of a list, fewer or more cases), give null for both.

Answer with one JSON object only: {"statements": {"1": {"fact": "D3", "quote": "..."}, "2": {"fact": null, "quote": null}}}."""


# The facts a sentence is compared with


def context(data):
    """What claims are compared with, from a viz file: facts by id, and functions by id.

    It is small and plain, so a test can freeze one as JSON.
    """
    by_item = {f["item"]: f["id"] for f in data["signals"]["functions"]}
    facts = {}
    for f in data["signals"]["facts"]:
        facts[f["id"]] = _fact(f, f["text"], by_item)
    functions = {}
    for f in data["signals"]["functions"]:
        skeleton = (data["signals"].get("control") or {}).get(f["id"])
        functions[f["id"]] = {
            "name": f["name"], "behavior": f["behavior"], "panics": f["panics"], "io": f["io"], "status": f.get("status"),
            "calls": sorted({c["callee"] for c in skeleton["calls"] if c.get("callee")}) if skeleton else None,
            "opaque": bool(skeleton and skeleton.get("opaque")),
        }
    return _finish(facts, functions)


def _fact(f, text, by_item):
    row = {"kind": f["kind"], "text": text, "original": f.get("original") or ""}
    subject = f.get("subject")
    if isinstance(subject, str):
        row["subject"] = by_item.get(subject, subject)
    for key in ("clause_kind", "clause_name", "name", "grain", "value"):
        if isinstance(f.get(key), str) and f[key]:
            row[key] = f[key]
    return row


def _finish(facts, functions):
    """The clauses that decide a conditional claim, and which functions have a clause about IO."""
    for ident, f in functions.items():
        kinds = {it.get("clause_kind") for it in facts.values() if it.get("subject") == ident}
        f["io_clause"], f["spec"] = bool(kinds & set(IO_KINDS)), "spec" in kinds
        f["total_if"], f["panics_only_if"] = "total_if" in kinds, "panics_only_if" in kinds
    return {"facts": facts, "functions": functions}


def trimmed(ctx, cited, functions=()):
    """The part of a context that a labeller needs for some sentences: the facts they cite, what
    those use, the functions they are about, and every clause and status of those functions."""
    facts = ctx["facts"]
    subjects = set(functions)
    for ident in cited:
        subject = facts.get(ident, {}).get("subject")
        if subject in ctx["functions"]:
            subjects.add(subject)
    kept = reachable(ctx, cited)
    for ident, f in facts.items():
        if f.get("subject") in subjects and (ident[0] in "CS" or f["text"].startswith("rad2v reads")):
            kept |= reachable(ctx, [ident])
    if not subjects:
        subjects = {f["subject"] for f in facts.values() if f.get("subject") in ctx["functions"] and f["kind"] == "contract"}
        subjects = set(sorted(subjects, key=lambda it: int(it[1:]))[:8])
    return {"facts": {i: facts[i] for i in facts if i in kept}, "functions": {i: ctx["functions"][i] for i in ctx["functions"] if i in subjects}}


def _definition_name(fact):
    subject = fact.get("subject") or ""
    return subject.rsplit("#", 1)[-1] if "#" in subject else None


def reachable(ctx, cited):
    """The cited facts, and the definitions that their texts use, and so on."""
    facts = ctx["facts"]
    names = {}
    for ident, f in facts.items():
        name = _definition_name(f)
        if name and ident[0] == "D":
            names.setdefault(name.rsplit(".", 1)[-1], []).append(ident)
    found, queue = set(), [it for it in cited if it in facts]
    while queue:
        ident = queue.pop()
        if ident in found:
            continue
        found.add(ident)
        words = set(re.findall(r"[^\W\d][\w?']*", facts[ident].get("original") or ""))
        queue += [it for word in sorted(words) for it in names.get(word, []) if it not in found]
    return found


# The labeller, in two steps: what does the sentence claim (asked without the facts, so that they
# can't colour the answer), then where a fact says it.


def claims_prompt(ctx, rows):
    """`rows`: [{"sentence", "cited"}]; the prompt that asks what each sentence claims."""
    facts, functions = ctx["facts"], ctx["functions"]
    lines = ["Functions:"]
    lines += [f"[{ident}] `{f['name']}`" for ident, f in functions.items()]
    lines += ["", "Sentences:"]
    for n, row in enumerate(rows, 1):
        about = [facts[it]["subject"] for it in row["cited"] if facts.get(it, {}).get("subject") in functions]
        about += [it for it in row["cited"] if it[:1] == "D" and it in facts] + row.get("about", [])
        lines.append(f"{n}. (about {', '.join(dict.fromkeys(about)) or 'the program'}) {' '.join(llm.CITATION.sub('', row['sentence']).split())}")
    return "\n".join(lines)


def quotes_prompt(ctx, statements):
    """`statements`: [(claim, sentence)]; the prompt that asks where the facts say each one."""
    facts, functions = ctx["facts"], ctx["functions"]
    lines = ["Facts:"]
    for ident in sorted(facts, key=lambda it: (it[0], int(it[1:]))):
        f = facts[ident]
        original = f" | text: {' '.join(f['original'].split())}" if f.get("original") else ""
        lines.append(f"[{ident}] {f['text']}{original}")
    lines += ["", "Statements:"]
    for n, (claim, sentence) in enumerate(statements, 1):
        name = functions.get(claim["subject"], {}).get("name") or claim["subject"]
        lines.append(f"{n}. Of `{name}`: \"{claim.get('says') or sentence}\" (in the sentence: {' '.join(llm.CITATION.sub('', sentence).split())})")
    return "\n".join(lines)


def _answer(text, key):
    try:
        value, _ = json.JSONDecoder().raw_decode(text[max(text.find("{"), 0):])
        return value[key] if isinstance(value[key], dict) else {}
    except (ValueError, KeyError, TypeError):
        return {}


def parse(text, count):
    """[claims or None] for each sentence, and how many claims were dropped as outside the set."""
    found, out, dropped = _answer(text, "sentences"), [], 0
    for n in range(1, count + 1):
        claims = found.get(str(n))
        if not isinstance(claims, list):
            out.append(None)
            continue
        rows = [_claim(it) for it in claims]
        dropped += rows.count(None)
        kept = [it for it in rows if it is not None]
        # "It is proven to never panic" claims two things: that it never panics, and that this is proved.
        for claim, row in zip(claims, rows):
            also = {"proved": "is-proved", "assumed": "is-assumed"}.get(str(claim.get("proof")) if row else None)
            if also and not any(it["label"] == also and it["subject"] == row["subject"] for it in kept):
                kept.append({**row, "label": also, "conditional": False})
        out.append(kept)
    return out, dropped


def _claim(claim):
    if not isinstance(claim, dict) or claim.get("label") not in LABELS or not isinstance(claim.get("subject"), str):
        return None
    row = {"label": claim["label"], "subject": claim["subject"].strip("[]` "), "conditional": claim.get("conditional") is True}
    for key in ("says", "callee"):
        if isinstance(claim.get(key), str) and claim[key].strip():
            row[key] = claim[key].strip()
    operations = claim.get("operations")
    if isinstance(operations, list) and operations and all(isinstance(it, str) for it in operations):
        row["operations"] = operations
    return row


def label(client, ctx, rows):
    """Each row's claims, by two calls per `BATCH` rows; None where the model gave no usable answer.

    Batches run side by side (`WORKERS`); the cache and the order of the answers don't depend on it.
    """
    def one(start):
        batch = rows[start:start + BATCH]
        part = trimmed(ctx, [it for row in batch for it in row["cited"]], [it for row in batch for it in row.get("about", [])])
        text, _, _ = client.ask(CLAIMS_SYSTEM, claims_prompt(part, batch))
        found, lost = parse(text, len(batch))
        statements = [(claim, row["sentence"]) for row, claims in zip(batch, found) for claim in claims or [] if claim["label"] in QUOTED]
        if statements:
            text, _, _ = client.ask(QUOTES_SYSTEM, quotes_prompt(part, statements))
            answers = _answer(text, "statements")
            for n, (claim, _) in enumerate(statements, 1):
                given = answers.get(str(n))
                for key in ("fact", "quote"):
                    if isinstance(given, dict) and isinstance(given.get(key), str) and given[key].strip():
                        claim[key] = given[key].strip()
        return found, lost

    with ThreadPoolExecutor(WORKERS) as pool:
        done = list(pool.map(one, range(0, len(rows), BATCH)))
    return [it for found, _ in done for it in found], sum(lost for _, lost in done)


# The comparison, which is code


def _squeezed(text):
    return re.sub(r"[\s`]+", "", text or "")


def _numbers(text):
    text = re.sub(r"(?<=\d)[,_](?=\d{3}\b)", "", text)
    return set(re.findall(r"(?<![\w.#])\d+(?:\.\d+)?(?![\w])", text))


def _ends(function):
    return {"total": "always", "may-panic": "always"}.get(function["behavior"], "may")


def compare(ctx, sentence, cited, claim):
    """(verdict, why) of one claim. `cited` are the ids that the sentence cites."""
    facts, functions = ctx["facts"], ctx["functions"]
    kind, subject = claim["label"], claim["subject"]
    function = functions.get(subject)
    if function is None:
        owner = facts.get(subject, {}).get("subject")
        if subject[:1] != "D" and owner in functions:
            subject, function = owner, functions[owner]
    if function is None and subject not in facts:
        return NOT_ESTABLISHED, f"`{subject}` is no function or fact here"
    if kind in AXIS and function is None:
        # "The property holds" about a definition is no claim about a run.
        return NOT_ESTABLISHED, f"{subject} is a definition; no axis is about it"
    named = contract_name(ctx, cited, claim)
    if named:
        return NOT_ESTABLISHED, f"`{named}` is a name in the cited contract, not something that `{function['name'] if function else subject}` calls or does"
    if kind in AXIS:
        return _axis(function, subject, kind, claim["conditional"], cited, facts)
    if kind == "calls":
        return _calls(function, claim)
    return _quoted(ctx, sentence, cited, claim, function)


# Words that make a claim about IO, whatever name stands beside them.
IO_WORDS = re.compile(r"\b(?:inputs?|outputs?|files?|stdin|stdout|stderr|system calls?|syscalls?|io|i/o|prints?|network|sockets?|console|bytes?)\b", re.I)


def contract_name(ctx, cited, claim):
    """The name that a claim of a call or of IO takes for one, when it is only a name of the contract: a clause's own
    name (`for` clause `x86-64-v3`, the call site `twice`) or a definition's (`specs.copy`). "Uses `specs.copy`" in a
    sentence about a clause says what the clause names, not what the function's body calls; None when it isn't so."""
    if claim["label"] not in ("calls", "does-io"):
        return None
    clauses = [ctx["facts"][it] for it in cited if it in ctx["facts"] and ctx["facts"][it]["kind"] == "contract"]
    names, labels = set(), set()
    for f in clauses:
        names |= set(re.findall(r"[^\W\d][\w?']*(?:\.[^\W\d][\w?']*)*", f.get("original") or ""))
        labels |= {f.get("clause_kind")} | set(re.findall(r"named `([^`]+)`", f["text"])) | ({f["clause_name"]} if f.get("clause_name") else set())
    if claim["label"] == "calls":
        wanted = claim.get("callee", "").strip("` ")
        return wanted if wanted and (wanted in names or wanted in labels) else None
    said = claim.get("says") or ""
    quoted = re.findall(r"`([^`]+)`", said)
    if not quoted or IO_WORDS.search(re.sub(r"`[^`]*`", " ", said)):
        return None
    heads = [re.split(r"[\s(]", it.strip())[0] for it in quoted]
    return quoted[0] if all(it in names or whole in labels for it, whole in zip(heads, quoted)) else None


def _axis(function, subject, kind, conditional, cited, facts):
    name = f"`{function['name']}`"
    if kind in ("terminates", "may-not-terminate"):
        ends = _ends(function)
        if ends == "always":
            return (SUPPORTED, f"{name} ends: behavior `{function['behavior']}`") if kind == "terminates" else \
                (CONTRADICTED, f"{name} ends: behavior `{function['behavior']}`")
        if kind == "may-not-terminate":
            return SUPPORTED, f"{name} may run forever: behavior `{function['behavior']}`"
        if conditional and function["total_if"]:
            return SUPPORTED, f"{name} has a `total_if` clause"
        if conditional:
            return NOT_ESTABLISHED, f"{name} has no `total_if` clause"
        return CONTRADICTED, f"{name} may run forever: behavior `{function['behavior']}`"
    if kind in ("never-panics", "may-panic"):
        panics = function["panics"]
        if panics == "never":
            return (SUPPORTED, f"{name} never panics") if kind == "never-panics" else (CONTRADICTED, f"{name} never panics")
        if kind == "may-panic":
            return SUPPORTED, f"{name} may panic (`{panics}`)"
        if conditional and function["panics_only_if"]:
            return SUPPORTED, f"{name} has a `panics_only_if` clause"
        return CONTRADICTED, f"{name} may panic (`{panics}`)"
    if kind in ("is-proved", "is-assumed"):
        status = function["status"] or "not-run"
        if kind == "is-assumed":
            return (SUPPORTED if status == "assumed" else CONTRADICTED if status == "verdict" else NOT_ESTABLISHED), f"status of {name} is `{status}`"
        if status in ("unanswered-goal", "tactic-failed", "build-failed", "assumed"):
            return CONTRADICTED, f"status of {name} is `{status}`"
        if status != "verdict":
            return NOT_ESTABLISHED, f"status of {name} is `{status}`"
        if any(facts.get(it, {}).get("kind") == "status" for it in cited):
            return SUPPORTED, f"status of {name} is `verdict`, and the sentence cites a status"
        return NOT_ESTABLISHED, f"{name}'s `verdict` is a fact about its crate, and the sentence cites no status"
    does = function["io"] == "unconfined" or function["io_clause"]
    if function["spec"] and not does:
        return NOT_ESTABLISHED, f"{name} has a `spec` clause, which may speak of IO; rad2v doesn't read it"
    if kind == "does-io":
        return (SUPPORTED, f"{name} is unconfined or has a clause about IO") if does else (CONTRADICTED, f"{name} is confined and has no clause about IO")
    return (CONTRADICTED, f"{name} is unconfined or has a clause about IO") if does else (SUPPORTED, f"{name} is confined and has no clause about IO")


def _calls(function, claim):
    if function is None or function["calls"] is None:
        return NOT_ESTABLISHED, "rad2v has no control skeleton for it"
    wanted = re.sub(r"\(.*", "", claim.get("callee", "")).strip("` ")
    last = re.split(r"::|\.", wanted)[-1]
    if last and any(re.split(r"::|\.", it)[-1].strip("`<>") == last for it in function["calls"]):
        return SUPPORTED, f"`{function['name']}` calls `{wanted}`"
    if not last or function.get("opaque"):
        return NOT_ESTABLISHED, "part of the body is opaque to rad2v"
    return CONTRADICTED, f"no call to `{wanted}` in `{function['name']}`"


def _quoted(ctx, sentence, cited, claim, function):
    facts = ctx["facts"]
    quote = _squeezed(claim.get("quote"))
    if not re.search(r"\w", quote):
        return NOT_ESTABLISHED, "no fact was found that says it"
    near = reachable(ctx, cited)

    def holds(ident):
        f = facts[ident]
        return quote in _squeezed(f.get("original")) or quote in _squeezed(f["text"])

    holders = [it for it in facts if it in near and holds(it)]
    if not holders:
        where = [it for it in facts if holds(it)]
        return NOT_ESTABLISHED, (f"`{claim['quote']}` is in {where[0]}, which the cited facts don't use" if where
                                 else f"`{claim['quote']}` is in no fact")
    if claim["label"] == "requires" and function is not None:
        kinds = {facts[it].get("clause_kind") for it in cited if it in facts and facts[it].get("clause_kind")}
        if kinds and not kinds & set(NEEDS_KINDS):
            return NOT_ESTABLISHED, "the cited clauses are promises, not needs"
    texts = " ".join(f"{facts[it].get('original') or ''} {facts[it]['text']}" for it in sorted(near))
    prose = llm.CITATION.sub("", re.sub(r"`[^`]*`", " ", sentence))
    missing = sorted(_numbers(prose) - _numbers(texts))
    if missing:
        return NOT_ESTABLISHED, f"the number {', '.join(missing)} is in no cited fact"
    # The system calls that the quoted piece is about: the strings in it and in what it uses.
    if claim.get("operations"):
        named = operations_of(ctx, claim["quote"])
        said = {it.lower().rstrip("s") for it in claim["operations"]}
        # `read` covers `readv`: one name starts with the other.
        left = {it for it in named if not any(it.startswith(word) for word in said)}
        if left and left != named:
            return NOT_ESTABLISHED, f"the sentence names only {', '.join(sorted(named - left))}; the fact is also about {', '.join(sorted(left))}"
    return SUPPORTED, f"{holders[0]} says `{claim['quote']}`"


def operations_of(ctx, quote):
    """The system calls a quoted piece is about: the strings in it, else in the definitions it names,
    else in those that these name, and so on; the first level that has any."""
    names = {}
    for ident, f in ctx["facts"].items():
        name = _definition_name(f)
        if name and ident[0] == "D":
            names.setdefault(name.rsplit(".", 1)[-1], []).append(f.get("original") or "")
    texts, seen = [quote], set()
    while texts:
        found = {it for text in texts for it in re.findall(r'"(\w+)"', text)}
        if found:
            return found
        words = {word for text in texts for word in re.findall(r"[^\W\d][\w?']*", text)} - seen
        seen |= words
        texts = [text for word in sorted(words) for text in names.get(word, [])]
    return set()


def judge(ctx, sentence, cited, claims):
    """The sentence's verdict, with one row per claim: its label, subject, verdict and why."""
    rows = []
    for claim in claims or []:
        verdict, why = compare(ctx, sentence, cited, claim)
        row = {"label": claim["label"], "subject": claim["subject"], "verdict": verdict, "why": why}
        for key in ("says", "quote", "fact", "callee"):
            if claim.get(key):
                row[key] = claim[key]
        rows.append(row)
    verdict = max((it["verdict"] for it in rows), key=WORST.index, default=NOT_ESTABLISHED)
    return verdict, rows


def cited_ids(sentence):
    return [it for group in llm.CITATION.findall(sentence) for it in re.split(r"\s*[,;]\s*", group)]


# The build step


def labeller_for(writer, asked, environment):
    """The provider that labels a writer's sentences: one of another family when its key is present
    (first among those asked for), else the writer's own."""
    others = [it for it in list(asked) + ["anthropic", "google"] if llm.FAMILY[it] != llm.FAMILY[writer]]
    for provider in others:
        if environment.get(llm.KEYS[provider]):
            return provider
    return writer


def check_sections(data, sections, cache, budget, environment, clients=None):
    """The viz file's `prose_checks`: one row for each sentence of each accepted model wording.

    The check is on trial (P7): no verdict of it replaces a word. A sentence that is contradicted or not
    established keeps its text, and every rendering marks it and counts it.
    """
    ctx = context(data)
    features = {f["id"]: f for f in data["insights"]["features"]}
    out = []
    for writer, section in sorted(sections.items()):
        rows = []
        for ident, worded in section["features"].items():
            if worded["verdict"] != "accepted":
                continue
            part = features[ident]["part"]
            for sentence in llm.sentences(worded.get("raw") or worded["text"]):
                rows.append({"feature": ident, "sentence": sentence, "cited": cited_ids(sentence) or worded["ids"],
                             "about": [part] if part in ctx["functions"] else []})
        if not rows:
            continue
        labeller = labeller_for(writer, sections, environment)
        client = llm.Client(labeller, cache or "out/llm_cache", budget, max_output=5000, tier="fast")
        if clients is not None:
            clients.append(client)
        try:
            found, _ = label(client, ctx, rows)
        except (RuntimeError, OSError, ValueError, llm.Spent) as error:
            # No labels, so nothing is established: the words stay, marked, and the file is still written.
            print(f"rad2v: {labeller}: the claims of {writer}'s sentences were not labelled ({type(error).__name__}: {str(error)[:200]})", file=sys.stderr)
            found = [None] * len(rows)
        for row, claims in zip(rows, found):
            verdict, checked = judge(ctx, row["sentence"], row["cited"], claims)
            out.append({"provider": writer, "feature": row["feature"], "sentence": row["sentence"], "ids": row["cited"],
                        "verdict": verdict, "claims": checked, "labelled_by": client.model})
    for section in sections.values():
        for worded in section["features"].values():
            worded.pop("raw", None)
    return out
