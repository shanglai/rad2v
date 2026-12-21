"""The gates of phase P0, run over a clone of Rattle that is outside this repository.

    python -m tests.gates g1|g2|g3|g4 RATTLE [--out FILE]

RATTLE is the clone's `rattle` folder. G1 counts with its own scanner, not the extractor's.
"""

import argparse
import bisect
import collections
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

from rad2v import extract, store
from rad2v.parser import FileParser, Scope
from rad2v.workspace import Workspace

from .replay import Replay, Unsupported

CORPUS = ("tests/programs", "tests/first_programs", "examples")
SEED = 987654


# G1


_HIDDEN = re.compile(
    r"//[^\n]*|b?c?r(#*)\".*?\"\1|b?c?\"(?:\\.|[^\"\\])*\"|b?'(?:\\[^\n]{1,10}?|[^\\'\n])'", re.S,
)
_FN = re.compile(r"(?<![-\w])fn\s+(\$?[A-Za-z_]\w*)\s*[<(]")
_WORDS = "requires|ensures|always|canceled|panics_only_if|spec|total_if"
_CLAUSE = re.compile(rf"(?<![\w.$-])({_WORDS})(\s*\*)?(?:\s+([A-Za-z_]\w*))?\s*\{{")
_CODE = re.compile(r"(?<![\w.$-])for\s+\"[\w-]+(?:\+\w+)*\"\s*\{")
# Not `ghost { from .. use .. }`, which is an import.
_GHOST = re.compile(r"(?<![\w.$-])ghost\s+(?=(\w+)\s*[:=])")


def hide(text, keep_strings=False):
    """Blanks comments and literals, and keeps every offset."""
    parts, at = [], 0
    while at < len(text):
        block = text.find("/*", at)
        found = _HIDDEN.search(text, at)
        if block >= 0 and (not found or block < found.start()):
            depth, end = 1, block + 2
            while depth and end < len(text):
                depth += {"/*": 1, "*/": -1}.get(text[end:end + 2], 0)
                end += 2 if text[end:end + 2] in ("/*", "*/") else 1
            span = (block, end)
        elif found:
            span = found.span()
        else:
            break
        parts.append(text[at:span[0]])
        hidden = text[span[0]:span[1]]
        is_comment = hidden.startswith(("//", "/*"))
        parts.append(hidden if keep_strings and not is_comment else re.sub(r"[^\n]", " ", hidden))
        at = span[1]
    return "".join(parts) + text[at:]


def offsets(text):
    """A function from a character's offset to its byte's."""
    wide = [(it.start(), len(it.group().encode("utf-8")) - 1) for it in re.finditer(r"[^\x00-\x7f]", text)]
    places, sums = [it[0] for it in wide], [0]
    for _, more in wide:
        sums.append(sums[-1] + more)
    return lambda at: at + sums[bisect.bisect_left(places, at)]


def project_only(facts):
    """The project's rows: Rattle's library, read as a dependency, isn't the corpus."""
    return {table: [it for it in rows if it.get("origin", "project") == "project"] for table, rows in facts.items()}


def g1(root, _):
    folders = [os.path.join(root, it) for it in CORPUS]
    facts = project_only(extract.extract(folders, jobs=4))
    workspace = Workspace(root)
    items, clauses = collections.defaultdict(list), {}
    by_id = {it["id"]: it for it in facts["items"]}
    for it in facts["items"]:
        items[it["file"], it["name"]].append(it)
    for it in facts["clauses"]:
        clauses[by_id[it["item"]]["file"], it["start"]] = it["kind"]
    ghosts = {(it["file"], it["start"]) for it in facts["ghosts"]}
    done = {it["path"] for it in facts["files"]}

    files = [path for it in CORPUS for path in workspace.files(it, (".rt", ".rs"))]
    counts, misses = collections.Counter(), []
    kinds = collections.Counter()
    for path in files:
        is_rt = path.endswith(".rt")
        counts["files .rt" if is_rt else "files .rs"] += 1
        if path not in done:
            counts["files not extracted"] += 1
            misses.append(("file", path, 0, "not extracted"))
            continue
        text = workspace.read(path)
        clean, byte = hide(text), offsets(text)
        for it in _FN.finditer(clean):
            at = byte(it.start())
            counts["fn"] += 1
            counts["fn in .rt"] += is_rt
            found = any(
                item["start"] <= at < item["header_end"] and item["kind"].endswith("fn")
                for item in items[path, it.group(1)]
            )
            counts["fn captured"] += found
            counts["fn in .rt captured"] += found and is_rt
            if not found:
                misses.append(("fn", path, text.count("\n", 0, it.start()) + 1, it.group(1)))
        expected = [(it.start(), it) for it in _CLAUSE.finditer(clean)]
        for start, it in expected:
            # `io` and `rows` are part of the kind. Any other word is the clause's name.
            kind = it.group(1) + ("*" if it.group(2) else "")
            if it.group(3) in ("io", "rows"):
                kind += " " + it.group(3)
            check(path, text, byte(start), start, kind, clauses, counts, kinds, misses)
        for it in _CODE.finditer(hide(text, keep_strings=True)):
            if clean[it.start():it.start() + 3] == "for":
                check(path, text, byte(it.start()), it.start(), "for", clauses, counts, kinds, misses)
        for it in _GHOST.finditer(clean):
            counts["ghost"] += 1
            if (path, byte(it.end())) in ghosts or (path, byte(it.start())) in clauses:
                counts["ghost captured"] += 1
            else:
                line = text.count("\n", 0, it.start()) + 1
                misses.append(("ghost", path, line, text.splitlines()[line - 1].strip()[:80]))
    independent = counts["clause"]
    extra = len([1 for kind in clauses.values() if kind != "ghost"]) - counts["clause captured"]
    return {
        "counts": dict(counts), "clause kinds": dict(kinds), "misses": misses,
        "diagnostics": len(facts["diagnostics"]), "clauses only the extractor has": extra,
        "fn rate": counts["fn captured"] / counts["fn"],
        "clause rate": counts["clause captured"] / independent,
    }


def check(path, text, at, start, kind, clauses, counts, kinds, misses):
    counts["clause"] += 1
    kinds[kind] += 1
    found = clauses.get((path, at))
    if found == kind:
        counts["clause captured"] += 1
        return
    line = text.count("\n", 0, start) + 1
    misses.append(("clause", path, line, f"{kind}, extracted as {found}"))


# G2


def g2(root, _):
    """Two full runs in fresh processes with different hash seeds, and different numbers of workers."""
    with tempfile.TemporaryDirectory() as folder:
        runs = []
        for seed, jobs in (("1", "1"), ("2", "3")):
            out = os.path.join(folder, f"run{seed}")
            command = [sys.executable, "-m", "rad2v.extract", "--out", out, "--jobs", jobs]
            runs.append((out, subprocess.Popen(
                command + [os.path.join(root, it) for it in CORPUS],
                env={**os.environ, "PYTHONHASHSEED": seed}, stdout=subprocess.DEVNULL,
            )))
        hashes = []
        for out, process in runs:
            if process.wait():
                raise SystemExit("an extraction failed")
            with open(f"{out}.json", "rb") as file:
                text = file.read()
            hashes.append({
                "json sha256": hashlib.sha256(text).hexdigest(), "json bytes": len(text),
                "sqlite content sha256": store.sqlite_hash(f"{out}.sqlite"),
                "sqlite bytes": os.path.getsize(f"{out}.sqlite"),
            })
    return {"runs": hashes, "same": hashes[0] == hashes[1]}


# G3


def g3(root, _):
    """The sample to check by hand: each function's source, beside what was extracted."""
    folders = [os.path.join(root, it) for it in CORPUS]
    facts = project_only(extract.extract(folders, jobs=4))
    rows = {it["item"]: it for it in facts["functions"]}
    items = sorted(
        (it for it in facts["items"] if it["id"] in rows and it["crate"][:6] != "loose:"),
        key=lambda it: it["id"],
    )
    chance, sample = random.Random(SEED), []
    for prefix in ("tests/programs/cat", "tests/programs/vec", "tests/programs/separate/a"):
        inside = [it for it in items if it["crate"] == prefix or it["crate"].startswith(prefix + "/")]
        sample.append(chance.choice(inside))
    rest = [it for it in items if it not in sample]
    sample += chance.sample(rest, 17)
    found, workspace = [], Workspace(root)
    for it in sample:
        text = workspace.read(it["file"]).encode("utf-8")[it["start"]:it["end"]].decode("utf-8")
        row = rows[it["id"]]
        found.append({
            "id": it["id"], "file": it["file"], "line": it["line"], "source": text[:900],
            "clauses": [[c["kind"], c["name"], c["text"]] for c in facts["clauses"] if c["item"] == it["id"]],
            "answers": [
                [a["kind"], a["name"], a["file"], a["line"], a["style"]]
                for a in facts["proof_answers"] if a["item"] == it["id"]
            ],
            **{name: row[name] for name in (
                "claim", "behavior", "deductions", "covered_by", "contract_source", "panics", "ends", "io", "functional",
            )},
        })
    return {"sample": found}


# G4


def g4_variants(root):
    workspace, found = Workspace(root), []
    base = "tests/programs"

    def place(path):
        for folder in (base, "library", "tests/library"):
            if workspace.is_file(f"{folder}/{path}"):
                return f"{folder}/{path}"
        raise Unsupported(f"no file {path}")

    for script in workspace.files(base, ("variants.sh",)):
        replay = Replay(script[len(base) + 1:], workspace.read(script), lambda path: workspace.read(place(path)))
        for it in replay.run():
            if it.problem is None:
                it.edits = {place(path): text for path, text in it.edits.items()}
            found.append(it)
    return found


def package_group(path):
    parts = path.split("/")
    return "/".join(parts[:3]) if parts[0] == "tests" else "/".join(parts[:2])


def states(facts):
    """What the static tier says: its review prompts, each function's status, and what each item claims."""
    facts = project_only(facts)
    prompts = collections.Counter(
        (it["rule"], it["category"], it["crate"], it["subject"]) for it in facts["review_prompts"]
    )
    prompts.update(("parse", "syntax", it["file"], it["message"]) for it in facts["diagnostics"])
    shown = ("claim", "behavior", "deductions", "panics", "ends", "io", "has_contract", "functional")
    rows = {it["item"]: tuple(str(it[name]) for name in shown) for it in facts["functions"]}
    claims = {it["id"]: [tuple(it["marks"])] for it in facts["items"]}
    for it in facts["clauses"]:
        claims[it["item"]].append((it["kind"], it["name"], " ".join(it["text"].split())))
    for it in facts["ghosts"]:
        # Not by its id, which counts the file's ghosts, so that a new one would move the rest.
        key = "ghost|" + "|".join([it["file"], it["owner"], it["name"], it["part"]])
        claims.setdefault(key, []).append(it["text"])
    crates = {it["id"]: it["settings"] for it in facts["crates"]}
    return prompts, rows, claims, crates


def touched(edits, old, new):
    """Which parts of a program an edit changes, from its files and from what its items claim."""
    (_, _, claims, crates), (_, _, new_claims, new_crates) = old, new
    found = set()
    for path in edits:
        part = re.search(r"/(proofs|specs|lemmas)/", path)
        if part:
            found.add("proof" if part.group(1) == "proofs" else "spec")
        elif not path.endswith((".rt", ".rs")):
            found.add("build")
    if any(path.endswith((".rt", ".rs")) for path in edits):
        kept = set(claims) & set(new_claims)
        more = set()
        if crates != new_crates or any(claims[it] != new_claims[it] for it in kept):
            more.add("contract")
        if {it for it in new_claims if not it.startswith("ghost|")} - set(claims):
            more.add("new item")
        found |= more or {"body"}
    return sorted(found)


def _study(task):
    root, folders, variants = task
    workspace = Workspace(root)
    full = [workspace.full(it) for it in folders]
    old = states(extract.Extraction(workspace, full).run())
    prompts, rows = old[:2]
    results = []
    for index, edits in variants:
        new = states(extract.Extraction(workspace.edited(edits), full, jobs=0).run())
        new_prompts, new_rows = new[:2]
        paths = {it.split("|")[0] + "|" + it.split("|")[-1] for it in rows}
        flags = [
            {
                "rule": rule, "category": category, "subject": subject,
                "on": "code that the edit adds" if f"{crate}|{subject}" in new_rows
                and f"{crate}|{subject}" not in paths else "code that was there",
            }
            for rule, category, crate, subject in sorted((new_prompts - prompts).elements())
        ]
        changed = sum(new_rows.get(name) != row for name, row in rows.items() if name in new_rows)
        added, gone = len(set(new_rows) - set(rows)), len(set(rows) - set(new_rows))
        results.append((index, flags, changed, added, gone, touched(edits, old, new)))
    return results


def g4(root, _):
    variants = g4_variants(root)
    groups = collections.defaultdict(list)
    for index, it in enumerate(variants):
        if it.problem is None:
            groups[tuple(sorted({package_group(path) for path in it.edits}))].append((index, it.edits))
    # `library/core` takes far longer than a program, so its variants are split among the workers.
    tasks = []
    for key, part in groups.items():
        size = 4 if any(it.startswith("library/") for it in key) else 40
        tasks += [(root, key, part[at:at + size]) for at in range(0, len(part), size)]
    tasks.sort(key=lambda it: not it[1][0].startswith("library/"))
    rows, totals = [], collections.defaultdict(collections.Counter)
    studied, kinds = {}, {}
    with ProcessPoolExecutor(4) as pool:
        for result in pool.map(_study, tasks):
            for index, *found in result:
                studied[index] = found
    for index, it in enumerate(variants):
        total = totals[it.expected]
        total["all"] += 1
        row = {"script": it.script, "program": it.program, "title": it.title, "expected": it.expected}
        if it.problem:
            total["not replayed"] += 1
            row["not replayed"] = it.problem
        else:
            flags, changed, added, gone, parts = studied[index]
            outcome = "flagged" if flags else "status moved" if changed or gone else "silent"
            total[outcome] += 1
            kind = " + ".join(parts)
            kinds.setdefault(kind, collections.defaultdict(collections.Counter))[it.expected][outcome] += 1
            for flag in flags:
                total[f"review prompts: {flag['category']}, on {flag['on']}"] += 1
            row.update(flags=flags, changed=changed, added=added, gone=gone, touched=parts)
        rows.append(row)
    kinds = {kind: {name: dict(it) for name, it in found.items()} for kind, found in kinds.items()}
    return {"by what the edit changes": kinds, "variants": {name: dict(it) for name, it in totals.items()}, "errors": errors(root), "rows": rows}


def errors(root):
    """How many of the inputs that have to be rejected the parser alone rejects."""
    workspace, total, reasons, flagged = Workspace(root), collections.Counter(), collections.Counter(), []
    for path in workspace.files("tests/errors", (".rt",)):
        expected = path[:-3] + ".stderr"
        if not workspace.is_file(expected):
            total["no .stderr of its name"] += 1
            continue
        total["inputs"] += 1
        parser = FileParser(workspace.read(path), Scope([], []))
        parser.run()
        first = re.search(r"^error[^:]*: (.*)$", workspace.read(expected), re.M)
        reason = re.sub(r"`[^`]*`", "`_`", first.group(1)) if first else "another form"
        reasons[reason] += 1
        if parser.diagnostics:
            total["rejected by the parser"] += 1
            flagged.append([path, reason, parser.diagnostics[0]["message"]])
    return {"totals": dict(total), "flagged": flagged, "first errors": reasons.most_common(25)}


def main():
    options = argparse.ArgumentParser(prog="tests.gates", description=__doc__.split("\n")[0])
    options.add_argument("gate", choices=("g1", "g2", "g3", "g4"))
    options.add_argument("rattle")
    options.add_argument("--out")
    given = options.parse_args()
    start = time.time()
    result = {"g1": g1, "g2": g2, "g3": g3, "g4": g4}[given.gate](os.path.abspath(given.rattle), given)
    text = json.dumps(result, indent=1, ensure_ascii=False, sort_keys=True)
    if given.out:
        with open(given.out, "w", encoding="utf-8", newline="\n") as file:
            file.write(text + "\n")
        result = {name: it for name, it in result.items() if name not in ("rows", "sample", "misses")}
        text = json.dumps(result, indent=1, ensure_ascii=False, sort_keys=True)
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    print(f"{given.gate}: {time.time() - start:.0f} s", file=sys.stderr)


if __name__ == "__main__":
    main()
