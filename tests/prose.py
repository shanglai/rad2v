"""Part A of P6: the claim labels, measured.

    python -m tests.prose contexts                 rebuild tests/claims/contexts.json from git history
    python -m tests.prose score --providers anthropic,google [--record]    precision and recall on the test set
    python -m tests.prose stories --out out/p6     re-check every sentence of P2's model stories
    python -m tests.prose corpus --rattle ..\\rattle-src\\rattle --evidence ... --out out/p6   the 40-function sample

Keys come from the environment only (see `rad2v/llm.py`); answers are cached in `out/llm_cache`.
`--record` writes each provider's claims to `tests/claims/labels.<provider>.json`, which the unit test
replays, so the comparison is tested without a call.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from rad2v import claims, llm, wording

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.join(HERE, "claims", "set.json")
CONTEXTS = os.path.join(HERE, "claims", "contexts.json")
P2 = "fbd38ef"
P2_WRITERS = {"anthropic": "anthropic", "google": "google"}


def git_json(path):
    return json.loads(subprocess.run(["git", "show", f"{P2}:{path}"], cwd=os.path.dirname(HERE), capture_output=True, check=True).stdout)


def p2_context(name):
    """The context of a P2 story: its `story.json` had facts and axes, not a viz file's functions."""
    story = git_json(f"examples/stories/{name}/story.json")
    keys = {f["key"]: f for f in story["facts"]}
    items = {f["key"].split(":", 1)[1]: f for f in story["facts"] if f["key"].startswith("behavior:")}
    by_item, functions = {}, {}
    names = {f["item"]: f["name"] for f in story["functions"]}
    for n, (item, f) in enumerate(items.items(), 1):
        by_item[item] = f"F{n}"
        status = keys.get(f"status:{item}", {}).get("value")
        functions[f"F{n}"] = {"name": names.get(item, item.split("|")[-1]), "behavior": f["value"], "panics": f["panics"],
                              "io": keys[f"io:{item}"]["value"], "status": status, "opaque": False,
                              "calls": sorted({g["name"] for g in story["facts"] if g["template"].startswith("call.") and g.get("subject") == item and g.get("name")}) or None}
    # P2 numbered its function facts F too; they say only where a function is, so they are left out.
    facts = {f["id"]: claims._fact(f, f["reading"], by_item) for f in story["facts"] if f["id"][0] != "F"}
    return claims._finish(facts, functions)


def p1_context():
    """P1 probe, entry 1: `examples/zlib/sized|main`, one clause, claim `safe`."""
    facts = {
        "C1": {"kind": "contract", "text": "After each system call that it makes, this holds: `⊤`.", "original": "⊤", "subject": "F1", "clause_kind": "always io"},
        "R1": {"kind": "derived", "text": "rad2v reads `main`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).",
               "original": "", "subject": "F1"},
    }
    return claims._finish(facts, {"F1": {"name": "main", "behavior": "may-panic-may-not-end", "panics": "may", "io": "confined",
                                         "status": "verdict", "calls": None, "opaque": False}})


def all_contexts():
    return {"p1-sized": p1_context(), **{name: p2_context(name) for name in ("cat", "vec", "zlib-compress")}}


def write_contexts():
    with open(SET, encoding="utf-8") as file:
        rows = json.load(file)
    out = {}
    for name, ctx in all_contexts().items():
        cited = [it for row in rows if row["context"] == name for it in claims.cited_ids(row["sentence"])]
        out[name] = claims.trimmed(ctx, cited)
    with open(CONTEXTS, "w", encoding="utf-8", newline="\n") as file:
        json.dump(out, file, ensure_ascii=False, indent=1, sort_keys=True)
        file.write("\n")


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def judged(rows, contexts, labelled):
    out = []
    for row, found in zip(rows, labelled):
        verdict, checked = claims.judge(contexts[row["context"]], row["sentence"], claims.cited_ids(row["sentence"]), found)
        out.append({**row, "found": verdict, "claims": checked})
    return out


def score(results):
    """Precision and recall of the verdict. A sentence is `flagged` when it isn't `supported`."""
    flagged = [r for r in results if r["found"] != claims.SUPPORTED]
    wrong = [r for r in results if r["verdict"] != claims.SUPPORTED]
    hit = [r for r in wrong if r["found"] != claims.SUPPORTED]
    out = {"sentences": len(results), "wrong": len(wrong), "right": len(results) - len(wrong), "flagged": len(flagged), "caught": len(hit),
           "precision": round(len(hit) / max(len(flagged), 1), 3), "recall": round(len(hit) / max(len(wrong), 1), 3),
           "same_verdict": sum(r["found"] == r["verdict"] for r in results)}
    for kind in claims.WORST:
        said, true = [r for r in results if r["found"] == kind], [r for r in results if r["verdict"] == kind]
        both = sum(r["verdict"] == kind for r in said)
        out[kind] = {"expected": len(true), "found": len(said), "both": both}
    want = [(i, it) for i, r in enumerate(results) for it in set(r["labels"])]
    got = [(i, it) for i, r in enumerate(results) for it in {c["label"] for c in r["claims"]}]
    shared = len(set(want) & set(got))
    out["labels"] = {"precision": round(shared / max(len(got), 1), 3), "recall": round(shared / max(len(want), 1), 3)}
    out["missed"] = [r["id"] for r in wrong if r["found"] == claims.SUPPORTED]
    out["false_alarms"] = [r["id"] for r in results if r["verdict"] == claims.SUPPORTED and r["found"] != claims.SUPPORTED]
    return out


def run_set(provider, cache, budget):
    rows, contexts = load(SET), load(CONTEXTS)
    client = llm.Client(provider, cache, budget, max_output=5000, tier="fast")
    labelled, dropped = [None] * len(rows), 0
    for name in contexts:
        where = [i for i, r in enumerate(rows) if r["context"] == name]
        found, lost = claims.label(client, contexts[name], [{"sentence": rows[i]["sentence"], "cited": claims.cited_ids(rows[i]["sentence"])} for i in where])
        dropped += lost
        for i, it in zip(where, found):
            labelled[i] = it
    return labelled, dropped, client


def p2_sentences(name, writer):
    """Every sentence the model wrote for a P2 story, with the ids it cites (or was asked about)."""
    report = git_json(f"examples/stories/{name}/STORY.llm.{writer}.json")
    answer = wording.parse_answer(report["raw_answer"])
    rows = []
    for ident, text in list(answer["readings"].items()) + [(f"overview:{k}", v) for k, v in answer["overviews"].items()]:
        found = llm.sentences(text)
        cited = [claims.cited_ids(s) for s in found]
        for n, sentence in enumerate(found):
            ids = cited[n] or next((c for c in cited[n:] if c), [] if ident.startswith("overview") else [ident])
            rows.append({"of": ident, "sentence": sentence, "cited": ids, "cites": bool(cited[n])})
    lint = {it["sentence"]: it["rule"] for it in report["problems"]}
    for row in rows:
        row["lint"] = lint.get(row["sentence"])
    return rows, report


def counts(rows):
    return {kind: sum(r["verdict"] == kind for r in rows) for kind in claims.WORST}


def stories(cache, budget, out):
    """N2: P2's committed stories, each writer's sentences labelled by the other family."""
    jobs = [(name, writer) for name in ("cat", "vec", "zlib-compress") for writer in ("anthropic", "google")]

    def one(job):
        name, writer = job
        ctx = p2_context(name)
        rows, report = p2_sentences(name, writer)
        client = llm.Client(claims.labeller_for(writer, ["anthropic", "google"], os.environ), cache, budget, max_output=5000, tier="fast")
        labelled, dropped = claims.label(client, ctx, rows)
        for row, it in zip(rows, labelled):
            row["verdict"], row["claims"] = claims.judge(ctx, row["sentence"], row["cited"], it)
        return f"{name}/{writer}", {"writer": report["model"], "labelled_by": client.model, "dropped": dropped,
                                    "counts": counts(rows), "word_lint": report["replaced_by_rule"], "rows": rows}, client.ledger()

    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(one, jobs))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "stories.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump({key: row for key, row, _ in done}, file, ensure_ascii=False, indent=1)
    for key, row, _ in done:
        print(f"{key}: {len(row['rows'])} sentences, {row['counts']}, word lint {row['word_lint']}, dropped claims {row['dropped']}")
    print(llm.ledger_table([ledger for _, _, ledger in done]))


def main():
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("what", choices=("contexts", "score", "stories", "corpus"))
    options.add_argument("--providers", default="anthropic,google")
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--budget", type=float, default=0.15)
    options.add_argument("--out", default="out/p6")
    options.add_argument("--record", action="store_true")
    options.add_argument("--verbose", action="store_true")
    given = options.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if given.what == "contexts":
        write_contexts()
    elif given.what == "score":
        ledgers = []
        for provider in given.providers.split(","):
            labelled, dropped, client = run_set(provider, given.cache, given.budget)
            results = judged(load(SET), load(CONTEXTS), labelled)
            print("\n" + provider, client.model, "dropped claims", dropped, json.dumps(score(results)))
            for r in results:
                if given.verbose and (r["found"] != r["verdict"]):
                    print(f"  {r['id']}: expected {r['verdict']}, found {r['found']}: {r['sentence']}")
                    for c in r["claims"]:
                        print(f"      {c['label']} {c['subject']} {c['verdict']}: {c['why']}")
            if given.record:
                with open(os.path.join(HERE, "claims", f"labels.{provider}.json"), "w", encoding="utf-8", newline="\n") as file:
                    json.dump({"model": client.model, "claims": {r["id"]: it for r, it in zip(load(SET), labelled)}}, file, ensure_ascii=False, indent=1)
                    file.write("\n")
            ledgers.append(client.ledger())
        print(llm.ledger_table(ledgers))
    elif given.what == "stories":
        stories(given.cache, given.budget, given.out)
    else:
        from tests import prose_corpus
        prose_corpus.run(given.cache, given.budget, given.out)


if __name__ == "__main__":
    main()
