"""P6, Part A: 40 corpus functions whose wording falls to a model, worded by each provider and checked.

    python -m tests.prose_corpus sample     the candidates and the seeded sample (out/p6/sample.json)
    python -m tests.prose_corpus build      viz data of each sampled function's crate (out/p6/viz/)
    python -m tests.prose corpus            word, label, compare (keys from the environment)

Deterministic but for the model: the sample uses seed 987654, over the functions sorted by id.
"""

import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from rad2v import claims, llm, pack, wording
from rad2v.extract import Extraction
from rad2v.workspace import Workspace, find_rattle, find_workspace

RATTLE = os.path.join("..", "rattle-src", "rattle")
EVIDENCE = os.path.join("..", "rattle-evidence", "p1-2026-12-21", "evidence", "corpus")
ROOTS = ("tests/programs", "tests/first_programs", "examples")
OUT = os.path.join("out", "p6")
SEED, SIZE = 987654, 40


def candidates(folder):
    """[(function item, its crate's package)] with a clause that no template or author's comment words."""
    project = os.path.join(RATTLE, folder)
    workspace = Workspace(find_workspace(project), find_rattle(find_workspace(project)))
    extraction = Extraction(workspace, [project], jobs=1)
    story = pack.Pack(extraction, extraction.run(), None, project)
    found = []
    for it in story.functions:
        item = it["item"]
        clauses = story.clauses.get(story.rows[item]["contract_item"] or "", [])
        if story.items[item]["kind"] in pack.FUNCTION_KINDS and any(story.clause_words(c)[4] for c in clauses):
            found.append((item, story.crates[story.items[item]["crate"]]["package"]))
    return found


def sample():
    with ProcessPoolExecutor(3) as pool:
        found = sorted({tuple(it) for rows in pool.map(candidates, ROOTS) for it in rows})
    picked = sorted(random.Random(SEED).sample(found, SIZE))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "sample.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump({"seed": SEED, "candidates": len(found), "sample": picked}, file, ensure_ascii=False, indent=1)
    print(len(found), "candidates;", len(picked), "sampled from", len({p for _, p in picked}), "packages")


def viz_path(package):
    return os.path.join(OUT, "viz", package.replace("/", "_") + ".rad2v")


def build_one(package):
    built = pack.build(os.path.join(RATTLE, package), EVIDENCE, jobs=1)
    pack.write_pack(built.to_pack(), viz_path(package))
    return package


def build():
    with open(os.path.join(OUT, "sample.json"), encoding="utf-8") as file:
        packages = sorted({p for _, p in json.load(file)["sample"]})
    with ProcessPoolExecutor(4) as pool:
        for package in pool.map(build_one, [p for p in packages if not os.path.exists(viz_path(p))]):
            print("built", package, flush=True)


def slots():
    """[(function, viz data, its features that fall to a model)], in the sample's order."""
    with open(os.path.join(OUT, "sample.json"), encoding="utf-8") as file:
        picked = json.load(file)["sample"]
    out, read = [], {}
    for item, package in picked:
        if package not in read:
            read[package] = pack.read_pack(viz_path(package))
        data = read[package]
        fn = next(f for f in data["signals"]["functions"] if f["item"] == item)
        out.append((fn, data, [f for f in data["insights"]["features"] if f.get("model_slot") and f["part"] == fn["id"]]))
    return out


def run(cache, budget, out):
    rows = slots()
    print(len(rows), "functions,", sum(len(s) for _, _, s in rows), "features fall to a model")

    def word(job):
        writer, (fn, data, features) = job
        view = wording.PackView(data)
        prompt = wording.features_prompt(view, features)
        try:
            text, _, _ = writers[writer].ask(wording.FEATURE_SYSTEM, prompt)
        except (llm.CallFailed, llm.Spent) as error:
            return writer, [], 0, {"function": fn["item"], "features": len(features), "stage": "wording", "error": str(error)[:160]}
        answer = wording.parse_features(text)
        ctx = claims.context(data)
        found = []
        for feature in features:
            for sentence in llm.sentences(answer.get(feature["id"], "")):
                cited = claims.cited_ids(sentence)
                found.append({"sentence": sentence, "cited": cited or feature["basis"], "cites": bool(cited), "about": [fn["id"]],
                              "function": fn["item"], "clause": feature["how"], "word_lint": [r[0] for r in view.lint(sentence, cited)]})
        try:
            labelled, dropped = claims.label(checkers[writer], ctx, found) if found else ([], 0)
        except (llm.CallFailed, llm.Spent) as error:
            return writer, [], 0, {"function": fn["item"], "features": len(features), "stage": "labelling", "error": str(error)[:160]}
        for row, it in zip(found, labelled):
            row["verdict"], row["claims"] = claims.judge(ctx, row["sentence"], row["cited"], it)
            row["facts"] = {i: ctx["facts"][i].get("original") or ctx["facts"][i]["text"] for i in row["cited"] if i in ctx["facts"]}
        return writer, found, dropped, None

    names = ("anthropic", "google", "google-fast")
    # `google-fast`: the Google writer on its fast tier. The key's free tier gives 3.8 Flash 20 requests a day,
    # fewer than the sample has functions, so the sample's Google wording is Flash-Lite's.
    writers = {name: llm.Client(name.split("-")[0], cache, budget, max_output=4000, tier="fast" if name.endswith("-fast") else "standard") for name in names}
    checkers = {name: llm.Client(claims.labeller_for(name.split("-")[0], ("anthropic", "google"), os.environ), cache, budget, max_output=5000, tier="fast") for name in names}
    estimate = {name: sum(len(wording.features_prompt(wording.PackView(d), s)) + len(wording.FEATURE_SYSTEM) for _, d, s in rows) / 3 * writers[name].about["input"] / 1e6
                + sum(len(s) for _, _, s in rows) * 250 * writers[name].about["output"] / 1e6 for name in names}
    print("estimate of the wording, USD:", {k: round(v, 4) for k, v in estimate.items()})
    result = {name: {"model": writers[name].model, "labelled_by": checkers[name].model, "rows": [], "dropped": 0, "failed": []} for name in names}
    with ThreadPoolExecutor(3) as pool:
        for writer, found, dropped, failed in pool.map(word, [(name, row) for name in names for row in rows]):
            result[writer]["rows"] += found
            result[writer]["dropped"] += dropped
            result[writer]["failed"] += [failed] if failed else []
    for name in names:
        found = result[name]["rows"]
        result[name]["counts"] = {kind: sum(r["verdict"] == kind for r in found) for kind in claims.WORST}
        flagged = [r for r in found if r["verdict"] != claims.SUPPORTED]
        result[name]["quoted"] = random.Random(SEED).sample(range(len(flagged)), min(10, len(flagged)))
        print(name, len(found), "sentences", result[name]["counts"], "functions the provider refused", len(result[name]["failed"]), "dropped", result[name]["dropped"], "without ids", sum(not r["cites"] for r in found),
              "word lint", sum(bool(r["word_lint"]) for r in found))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "corpus.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, ensure_ascii=False, indent=1)
    print(llm.ledger_table([c.ledger() for c in list(writers.values()) + list(checkers.values())]))


if __name__ == "__main__":
    {"sample": sample, "build": build}[sys.argv[1]]()
