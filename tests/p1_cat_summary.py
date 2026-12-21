"""C5: the standalone `cat`'s process skeleton with proof statuses, and two model summaries that cite it.

    python -m tests.p1_cat_summary RATTLE_REPO FACTS.json STATUS.json [--out out/p1/cat_summary.md]

The skeleton comes from `rad2v.explain` and is the same for the same facts. Each summary is at most
120 words; every sentence has to cite skeleton ids (F steps, C clauses, P proof statuses), which
`rad2v.llm.check_citations` checks. Keys come from the environment only. Temperature 0, cached.
"""

import argparse
import json
import os
import re
import sys

from rad2v import explain, llm
from tests.llm_probe import SYSTEM_HEAD

ASK = (
    "Below is the process skeleton of a small Rattle program, as rad2v extracted it: each step of `main` "
    "with an id F1, F2, ..., each contract clause with an id C1, C2, ..., and each proof status with an "
    "id P1, P2, .... Every line is a fact.\n\n"
    "Write a summary for a developer who did not write the program: what it does, what its contracts "
    "promise, and which steps are proved. At most 120 words, plain sentences, no headings or lists. End "
    "every sentence with the ids of the facts that it words, in square brackets, such as [F1] or [C3, P2]. "
    "Cite only the ids below. Only the status `verdict` means proved; a step with no proof status has none, "
    "say so rather than guess. Don't judge whether the code is good or bad.\n\n"
)
LIMIT = 120


def words(text):
    return len(re.sub(r"\[[^\]]*\]", " ", text).split())


def main():
    options = argparse.ArgumentParser()
    options.add_argument("repository")
    options.add_argument("facts")
    options.add_argument("status")
    options.add_argument("--out", default="out/p1/cat_summary.md", help="the skeleton and summaries section of reports/P1-standalone-cat.md")
    options.add_argument("--json", default="out/p1/cat_summary.json")
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--budget", type=float, default=0.10, help="USD for each provider")
    given = options.parse_args()
    facts, status = explain.load(given.facts), explain.load(given.status)
    process, lines = explain.skeleton(facts, status, "main", ".")
    skeleton = "\n".join(f"[{ident}] {text}" for ident, text in lines)
    ids = [ident for ident, _ in lines]
    skills = "".join(
        open(os.path.join(given.repository, "skills", name, "SKILL.md"), encoding="utf-8").read() + "\n\n"
        for name in ("rattle", "antt"))
    system, prompt = SYSTEM_HEAD + skills, ASK + skeleton
    summaries = {}
    for name in llm.PROVIDERS:
        client = llm.Client(name, given.cache, given.budget)
        try:
            text, usage, cached = client.ask(system, prompt)
            summaries[name] = {"model": client.model, "text": text.strip(), "usage": usage, "cached": cached,
                               "usd": round(client.cost(usage), 6), "words": words(text),
                               "check": llm.check_citations(text, ids)}
        except (llm.Spent, RuntimeError) as error:
            summaries[name] = {"model": client.model, "skipped": str(error)}
        print(name, "ok" if "text" in summaries[name] else summaries[name]["skipped"][:200], file=sys.stderr)
    with open(given.json, "w", encoding="utf-8", newline="\n") as file:
        json.dump({"process": process["id"], "skeleton": lines, "prompt": prompt, "summaries": summaries},
                  file, ensure_ascii=False, indent=1)
    out = ["## Skeleton (deterministic: `python -m rad2v explain --facts out/standalone_cat.json "
           "--status out/p1/status_standalone_cat.json --crate .`)", "",
           f"Process of `{process['id']}`: {process['steps']} steps, {process['external_calls']} calls outside "
           f"what was read, {process['ambiguous_calls']} ambiguous.", "", "```", skeleton, "```", "",
           "## Summaries by language models (they word the facts above; they decide no status)", ""]
    for name, it in summaries.items():
        out += [f"**{name}** (`{it['model']}`):", ""]
        if "skipped" in it:
            out += [f"Skipped: {it['skipped']}", ""]
            continue
        out += ["> " + line if line else ">" for line in it["text"].splitlines()]
        check = it["check"]
        unknown = sorted({u for row in check["rows"] for u in row["unknown"]})
        out += ["", f"Check: {it['words']} words (limit {LIMIT}: {'within' if it['words'] <= LIMIT else 'OVER'}); "
                f"{check['with_citation']} of {check['sentences']} sentences cite an id; {check['existing']} of "
                f"{check['citations']} cited ids exist" + (f"; unknown ids {unknown}" if unknown else "")
                + f". Tokens {it['usage']}; {it['usd']:.6f} USD" + (" (read from the cache; the first call cost that)" if it["cached"] else "") + ".", ""]
    with open(given.out, "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(out))
    print(json.dumps({name: {k: v for k, v in it.items() if k in ("words", "usd", "cached")} | (
        {"cited": f"{it['check']['with_citation']}/{it['check']['sentences']}",
         "exist": f"{it['check']['existing']}/{it['check']['citations']}"} if "check" in it else {})
        for name, it in summaries.items()}, indent=1))


if __name__ == "__main__":
    main()
