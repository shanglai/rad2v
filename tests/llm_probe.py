"""P1's LLM probe: plain-language readings of 10 contracts, one cited clause per sentence.

    python -m tests.llm_probe RATTLE_REPO FACTS.json --out reports/P1-llm-probe.md

RATTLE_REPO is the folder that holds `rattle/` and `skills/`. Keys come from the environment only.
The sample uses seed 987654. Readings are not graded here; only their citations are checked.
"""

import argparse
import collections
import json
import os
import random
import sys

from rad2v import llm

SEED = 987654
SYSTEM_HEAD = (
    "You explain contracts of Rattle programs to developers who did not write them. Rattle is a "
    "Rust dialect whose contracts are written in AnTT. The two references below describe both.\n\n"
)
ASK = (
    "Below is one function of a Rattle crate: its signature, each contract clause with an id in "
    "square brackets, and the definitions of the `specs` names that the clauses use.\n\n"
    "Write a short plain-language reading of what this contract promises, in 2 to 6 sentences. "
    "End every sentence with the id of the clause that it words, in square brackets, such as [C1]. "
    "Cite only the ids given below. Don't say whether the code meets its contract: you can't see "
    "the code or its proofs. Plain sentences only, no headings or lists.\n\n"
)


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def sample(facts):
    """10 contracts: at least 2 with an `io` clause and 2 that use `specs`, then by claim kind."""
    items = {it["id"]: it for it in facts["items"]}
    clauses = collections.defaultdict(list)
    for it in facts["clauses"]:
        clauses[it["item"]].append(it)
    uses_specs = {it["owner"].rsplit("/", 1)[0] for it in facts["spec_references"]
                  if it["owner_kind"] == "clause" and it["via"] == "specs"}
    rows = sorted(
        (it for it in facts["functions"] if it["origin"] == "project" and it["contract_source"] == "own"
         and not items[it["item"]]["crate"].startswith("loose:")),
        key=lambda it: it["item"],
    )
    chance, chosen = random.Random(SEED), []

    def pick(pool, count):
        pool = [it for it in pool if it not in chosen]
        chosen.extend(chance.sample(pool, min(count, len(pool))))

    pick([it for it in rows if any(c["kind"] in ("requires io", "always io", "ensures io") for c in clauses[it["item"]])], 2)
    pick([it for it in rows if it["item"] in uses_specs], 2)
    claims = sorted({it["claim"] for it in rows})
    while len(chosen) < 10:
        for claim in claims:
            if len(chosen) < 10:
                pick([it for it in rows if it["claim"] == claim], 1)
    return [(row, items[row["item"]], sorted(clauses[row["item"]], key=lambda it: it["position"])) for row in chosen]


def definition_text(root, file, line, limit=30):
    """The declaration that starts at `line`: up to the next blank line, at most `limit` lines."""
    with open(os.path.join(root, file), encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    found = []
    for text in lines[line - 1:line - 1 + limit]:
        if found and not text.strip():
            break
        found.append(text)
    return "\n".join(found)


def prompt_for(facts, root, item, clauses):
    ids = {}
    marks = " ".join(f"#[{it}]" for it in item["marks"])
    signature = f"{marks} fn {item['name']}{item['generics']}({item['parameters']})"
    if item["result"]:
        signature += f" -> {item['result']}"
    parts = [f"Crate: {item['crate']}\nSignature: {signature.strip()}\n\nClauses:"]
    for number, clause in enumerate(clauses, 1):
        short = f"C{number}"
        ids[short] = clause["id"]
        name = f" {clause['name']}" if clause["name"] else ""
        parts.append(f"[{short}] {clause['kind']}{name} {{ {' '.join(clause['text'].split())} }}")
    seen, definitions = set(), []
    for ref in facts["spec_references"]:
        if ref["owner"] in ids.values() and ref["status"] == "resolved":
            key = (ref["definition_file"], ref["definition_line"])
            if key not in seen:
                seen.add(key)
                definitions.append(definition_text(root, *key))
    if definitions:
        parts.append("\nDefinitions of `specs` names used above:\n" + "\n\n".join(definitions))
    return ASK + "\n".join(parts), ids


def main():
    options = argparse.ArgumentParser()
    options.add_argument("repository")
    options.add_argument("facts")
    options.add_argument("--out", default="reports/P1-llm-probe.md")
    options.add_argument("--json", default="out/llm_probe.json")
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--budget", type=float, default=0.45, help="USD for each provider")
    given = options.parse_args()
    root = os.path.join(given.repository, "rattle")
    skills = "".join(
        open(os.path.join(given.repository, "skills", name, "SKILL.md"), encoding="utf-8").read() + "\n\n"
        for name in ("rattle", "antt")
    )
    system = SYSTEM_HEAD + skills
    facts = load(given.facts)
    chosen = sample(facts)
    results = []
    clients = {name: llm.Client(name, given.cache, given.budget) for name in llm.PROVIDERS}
    for row, item, clauses in chosen:
        prompt, ids = prompt_for(facts, root, item, clauses)
        entry = {"item": item["id"], "claim": row["claim"], "behavior": row["behavior"], "ids": ids,
                 "prompt": prompt, "readings": {}}
        for name, client in clients.items():
            try:
                text, usage, cached = client.ask(system, prompt)
                entry["readings"][name] = {"text": text, "usage": usage, "cached": cached,
                                           "check": llm.check_citations(text, ids)}
            except (llm.Spent, RuntimeError) as error:
                entry["readings"][name] = {"skipped": str(error)}
            print(name, item["id"], "ok" if "text" in entry["readings"][name] else entry["readings"][name]["skipped"][:200], file=sys.stderr)
        results.append(entry)
    totals = {}
    for name, client in clients.items():
        checks = [it["readings"][name]["check"] for it in results if "check" in it["readings"][name]]
        sentences = sum(it["sentences"] for it in checks)
        cited = sum(it["with_citation"] for it in checks)
        citations = sum(it["citations"] for it in checks)
        existing = sum(it["existing"] for it in checks)
        totals[name] = {
            "model": client.model, "calls": client.calls, "cached": client.cached,
            "tokens": client.tokens, "usd": round(client.spent, 6), "readings": len(checks),
            "sentences": sentences, "sentences with a citation": cited,
            "citation rate": cited / sentences if sentences else None,
            "citations": citations, "citations that exist": existing,
            "existing rate": existing / citations if citations else None,
        }
    os.makedirs(os.path.dirname(given.json), exist_ok=True)
    with open(given.json, "w", encoding="utf-8", newline="\n") as file:
        json.dump({"totals": totals, "results": results}, file, ensure_ascii=False, indent=1)
    write_report(given.out, totals, results)
    print(json.dumps(totals, indent=1))


def write_report(path, totals, results):
    lines = [
        "# P1 LLM probe: contract readings with cited clauses",
        "",
        "Ten contracts sampled with seed 987654 (at least two with `io` clauses and two that use `specs.*` "
        "names, then by claim kind). Each provider got the same prompt: the signature, the clauses with "
        "short ids, the `specs` definitions they use, and Rattle's `skills/rattle/SKILL.md` and "
        "`skills/antt/SKILL.md` as context. Temperature 0. The readings are **not graded** here; only "
        "their citations are checked, by `rad2v/llm.py` (`check_citations`).",
        "",
        "| Provider | Model | Calls | Input tokens | Cache write | Cache read | Output tokens | USD | Sentences cited | Cited ids that exist |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, it in totals.items():
        tokens = it["tokens"]
        rate = f"{it['sentences with a citation']} / {it['sentences']}" if it["sentences"] else "n/a"
        exist = f"{it['citations that exist']} / {it['citations']}" if it["citations"] else "n/a"
        lines.append(f"| {name} | `{it['model']}` | {it['calls']} (+{it['cached']} cached) | {tokens['input']} | "
                     f"{tokens['cache_write']} | {tokens['cache_read']} | {tokens['output']} | {it['usd']:.4f} | {rate} | {exist} |")
    for number, entry in enumerate(results, 1):
        lines += ["", f"## {number}. `{entry['item']}`", "",
                  f"Claim `{entry['claim']}`, behavior `{entry['behavior']}`.", "", "Prompt (facts part):", "", "```",
                  entry["prompt"].split("\n\n", 2)[-1], "```"]
        for name, reading in entry["readings"].items():
            lines += ["", f"**{name}**:", ""]
            if "skipped" in reading:
                lines.append(f"Skipped: {reading['skipped']}")
                continue
            lines += ["> " + line if line else ">" for line in reading["text"].strip().splitlines()]
            check = reading["check"]
            missing = [it["sentence"] for it in check["rows"] if not it["has_citation"]]
            unknown = sorted({u for it in check["rows"] for u in it["unknown"]})
            lines += ["", f"Check: {check['with_citation']} of {check['sentences']} sentences cite an id; "
                      f"{check['existing']} of {check['citations']} cited ids exist."
                      + (f" Uncited: {missing}." if missing else "") + (f" Unknown ids: {unknown}." if unknown else "")]
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
