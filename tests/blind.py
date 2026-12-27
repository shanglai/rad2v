"""P7, Part B: the blind set that steering labels, and the checker's verdicts beside it.

    python -m tests.blind make --viz out/p7/viz40    writes tests/claims/blind/sentences.md and checker.json

200 sentences: the 138 of P6's 40-function sample, and 62 of its re-checked P2 stories picked with seed 987654; all
200 are shuffled with the same seed. `sentences.md` has a number, the sentence and the facts it cites, and nothing
of who wrote it or what any check said. `checker.json` has, under the same numbers, three sets of verdicts:

- `word_lint`: P2's word lint alone (`rad2v.lint`), the baseline;
- `haiku`: the claim check with Claude Haiku 5.5 as labeller, for all 200;
- `flash_lite`: the claim check with Gemini Flash-Lite as labeller, from P6's cache only, so for the sentences that it labelled then.

The verdicts are never printed here: whoever runs this must not learn them, and nothing is tuned on the set.
A labeller's answers come from the cache; a miss is asked of the Anthropic `fast` model only.
"""

import argparse
import json
import os
import random
import re

from rad2v import claims, lint, llm, pack

from . import prose

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "claims", "blind")
SEED, FROM_STORIES = 987654, 62


def viz_context(folder, package, cache={}):
    if package not in cache:
        cache[package] = claims.context(pack.read_pack(os.path.join(folder, package.replace("/", "_") + ".rad2v")))
    return cache[package]


def gather(viz):
    """[{"key", "project", "sentence", "cited", "cites", "about", "ctx", "batch"}] of the 200 sentences, before the shuffle.

    `batch` names the group that P6 labelled together, so that its cached answers are found again.
    """
    with open("out/p6/sample.json", encoding="utf-8") as file:
        package_of = dict(json.load(file)["sample"])
    with open("out/p6/corpus.json", encoding="utf-8") as file:
        corpus = json.load(file)
    rows, groups = [], {}
    for writer in ("anthropic", "google", "google-fast"):
        for row in corpus[writer]["rows"]:
            found = {k: row[k] for k in ("sentence", "cited", "cites", "about")}
            found.update(project=package_of[row["function"]], ctx=viz_context(viz, package_of[row["function"]]),
                         batch=("corpus", writer, row["function"]), checked_by=corpus[writer]["labelled_by"])
            groups.setdefault(found["batch"], []).append(found)
            rows.append(found)
    with open("out/p6/stories.json", encoding="utf-8") as file:
        stories, pool = json.load(file), []
    for key in sorted(stories):
        name, writer = key.split("/")
        ctx = prose.p2_context(name)
        for row in stories[key]["rows"]:
            found = {k: row[k] for k in ("sentence", "cited", "cites")}
            found.update(about=[], project=f"{name} (P2's facts)", ctx=ctx, batch=("story", key), checked_by=stories[key]["labelled_by"])
            groups.setdefault(found["batch"], []).append(found)
            pool.append(found)
    rows += random.Random(SEED).sample(pool, FROM_STORIES)
    order = list(range(len(rows)))
    random.Random(SEED).shuffle(order)
    return [rows[i] for i in order], groups


def lint_alone(ctx, row):
    """The rules of P2's word lint that a sentence breaks, as `wording.Guard` applies it, without the citation check."""
    facts, functions = ctx["facts"], ctx["functions"]
    subjects = [facts[it]["subject"] for it in row["cited"] if facts.get(it, {}).get("subject") in functions] or list(row["about"])
    if not subjects:
        cited = {it for it in row["cited"] if it[:1] == "D"}
        subjects = [f["subject"] for i, f in facts.items() if f["kind"] == "contract" and f.get("subject") in functions and cited & claims.reachable(ctx, [i])]
    subjects = list(dict.fromkeys(subjects or functions))
    about = [{"name": functions[it]["name"], "behavior": functions[it]["behavior"], "panics": functions[it]["panics"], "status": functions[it]["status"] or "not-run",
              "has_io_clause": functions[it]["io_clause"] or functions[it]["spec"], "io": functions[it]["io"]} for it in subjects]
    originals = [facts[it]["original"] for it in row["cited"] if it in facts]
    owners = {facts[it].get("subject") for it in row["cited"] if it in facts}
    originals += [f["original"] for f in facts.values() if f["kind"] == "comment" and f.get("subject") in owners]
    project = {"names_files": lint.names_files([f["original"] for f in facts.values() if f["kind"] == "contract"])}
    found = lint.check(row["sentence"], about, project, originals)
    if row["cited"] and all(it.startswith("D") for it in row["cited"]):
        found = [it for it in found if it[0] != "L1"]
    return sorted({it[0] for it in found})


def shown_facts(row):
    """The ids to show: what the sentence cites, the definitions that those name, the comments on them, and the axes and
    status of the functions they are about."""
    ctx = row["ctx"]
    facts, functions = ctx["facts"], ctx["functions"]
    cited = [it for it in row["cited"] if it in facts]
    kept = set(cited)
    # The project's definitions that a cited fact names itself; those that these name in turn would be hundreds.
    names = {}
    for ident, f in facts.items():
        name = claims._definition_name(f)
        if ident[0] == "D" and name:
            names.setdefault(name.rsplit(".", 1)[-1], []).append(ident)
    for ident in cited:
        for word in set(re.findall(r"[^\W\d][\w?']*", facts[ident].get("original") or "")):
            if len(names.get(word, [])) == 1:
                kept.add(names[word][0])
    owners = {facts[it].get("subject") for it in kept}
    subjects = {facts[it].get("subject") for it in cited if facts[it].get("subject") in functions} | set(row["about"])
    for ident, f in facts.items():
        if f["kind"] == "comment" and f.get("subject") in owners:
            kept.add(ident)
        if f.get("subject") in subjects and (ident[0] == "S" or f["text"].startswith("rad2v reads")):
            kept.add(ident)
    return cited, sorted(kept - set(cited), key=lambda it: (it[0], int(it[1:])))


def fact_lines(ctx, ident):
    f = ctx["facts"][ident]
    lines = [f"- [{ident}] {' '.join(f['text'].split())}"]
    original = (f.get("original") or "").strip()
    if original and " ".join(original.split()) not in " ".join(f["text"].split()):
        fence = "~~~~"
        lines += ["", f"  {fence}"] + ["  " + line for line in original.split("\n")] + [f"  {fence}", ""]
    return lines


def sentences_page(rows):
    out = ["# 200 sentences to label", "",
           "Made by `python -m tests.blind make` (P7, Part B). Each entry has a sentence that a language model wrote about a Rattle program, the "
           "facts that the sentence cites, and the facts that those rest on. Say of each sentence whether the facts bear it out, go against it, or leave it "
           "open. The order is shuffled with seed 987654. Nothing here says who wrote a sentence or what any check made of it.", ""]
    for number, row in enumerate(rows, 1):
        ctx = row["ctx"]
        cited, more = shown_facts(row)
        names = [f"`{ctx['functions'][it]['name']}`" for it in dict.fromkeys(
            [ctx["facts"][i].get("subject") for i in cited] + row["about"]) if it in ctx["functions"]]
        out += [f"## {number}", "", "> " + " ".join(row["sentence"].split()), "", f"Program: `{row['project']}`." + (f" About: {', '.join(names)}." if names else ""), ""]
        out += ["Facts it cites:" if row["cites"] else "It cites no fact. The facts it was asked to word:" if cited else "It cites no fact.", ""]
        for ident in cited:
            out += fact_lines(ctx, ident)
        if more:
            out += ["", "What those rest on:", ""]
            for ident in more:
                out += fact_lines(ctx, ident)
        out.append("")
    text = "\n".join(out)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.rstrip() + "\n"


def label_all(provider, groups, rows, cache, budget, whole):
    """{id(row): claims or None}. `whole`: P6's batches as they were (all from the cache), else only the set's own rows."""
    wanted, out = {id(r) for r in rows}, {}
    client = llm.Client(provider, cache, budget, max_output=5000, tier="fast")
    usage = {"sentences": 0, "usage": []}
    ask = client.ask

    def counted(system, prompt):
        text, used, cached = ask(system, prompt)
        usage["usage"].append(used)
        return text, used, cached
    client.ask = counted
    for batch, members in groups.items():
        mine = members if whole(members[0]) else [r for r in members if id(r) in wanted]
        if not any(id(r) in wanted for r in mine):
            continue
        found, _ = claims.label(client, members[0]["ctx"], mine)
        usage["sentences"] += len(mine)
        out.update({id(r): it for r, it in zip(mine, found)})
    cost = sum(client.cost(it) for it in usage["usage"])
    return out, client, {"sentences_labelled": usage["sentences"], "calls": len(usage["usage"]), "usd": round(cost, 6),
                         "usd_per_100": round(100 * cost / max(usage["sentences"], 1), 6)}


def make(viz, cache, budget):
    rows, groups = gather(viz)
    assert len(rows) == 200, len(rows)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "sentences.md"), "w", encoding="utf-8", newline="\n") as file:
        file.write(sentences_page(rows))
    mine = {batch: found for batch, found in groups.items() if any(id(r) in {id(x) for x in rows} for r in found)}
    google = {batch: found for batch, found in mine.items() if "flash-lite" in found[0]["checked_by"]}
    llm._told.add(("google", llm.GEMINI_FAST))  # From the cache only: no key is loaded for it, so a miss fails.
    os.environ.pop("GOOGLE_API_KEY", None)
    lite, _, lite_cost = label_all("google", google, rows, cache, 0.0, lambda row: True)
    haiku, client, haiku_cost = label_all("anthropic", mine, rows, cache, budget, lambda row: "haiku" in row["checked_by"])

    def verdicts(labelled):
        out = {}
        for number, row in enumerate(rows, 1):
            if id(row) in labelled:
                verdict, checked = claims.judge(row["ctx"], row["sentence"], row["cited"], labelled[id(row)])
                out[str(number)] = {"verdict": verdict, "claims": checked}
        return out
    result = {
        "seed": SEED, "sentences": len(rows), "from": {"corpus sample": sum(r["batch"][0] == "corpus" for r in rows), "P2 stories": sum(r["batch"][0] == "story" for r in rows)},
        "word_lint": {"cost": {"usd_per_100": 0.0}, "verdicts": {str(n): {"flagged": bool(found), "rules": found} for n, found in enumerate((lint_alone(r["ctx"], r) for r in rows), 1)}},
        "haiku": {"model": llm.HAIKU, "cost": haiku_cost, "verdicts": verdicts(haiku)},
        "flash_lite": {"model": llm.GEMINI_FAST, "cost": lite_cost, "verdicts": verdicts(lite)},
    }
    with open(os.path.join(OUT, "checker.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, ensure_ascii=False, indent=1)
        file.write("\n")
    # Coverage and cost only: no verdict and no count of one.
    print("sentences", len(rows), result["from"], "covered", {k: len(result[k]["verdicts"]) for k in ("word_lint", "haiku", "flash_lite")})
    print("cost", {k: result[k]["cost"] for k in ("haiku", "flash_lite")})
    print(llm.ledger_table([client.ledger()]))


def main():
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("what", choices=("make",))
    options.add_argument("--viz", required=True, help="the viz files of P6's sample, made with P6's code (commit 838207a)")
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--budget", type=float, default=0.10)
    given = options.parse_args()
    make(given.viz, given.cache, given.budget)


if __name__ == "__main__":
    main()
