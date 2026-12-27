"""The shapes of the corpus's contract clauses, and how many the templates word: `python -m tests.shapes CORPUS.json`.

`CORPUS.json` is the extraction of all of Rattle's examples (`python -m rad2v extract`, see `docs/HOW-RAD2V-WORKS.md`).
Without it, only the second table prints: the names that each committed story's Proof section words, and those it leaves
as their original text.
"""

import collections
import json
import os
import sys

from rad2v import antt_words, pack

from .examples import EXAMPLES, STORIES


def shape(text):
    """(whether it is worded, its shape: the outermost connective, or why it was refused)."""
    worder = antt_words.Worder(" ".join(text.split()))
    if not worder.found:
        return False, "empty"
    try:
        worder.word(0, len(worder.found) - 1, top=True)
        return True, worder.used[-1] if worder.used else "body.holds"
    except antt_words.Refused as error:
        head = antt_words.application(worder.text)
        return False, f"{error}" + (f": `{head[0].split('.')[-1]}`" if head and "application" in str(error) else "")


def corpus(path):
    with open(path, encoding="utf-8") as handle:
        clauses = [it for it in json.load(handle)["clauses"] if it["origin"] == "project"]
    counts = collections.Counter(shape(it["text"]) for it in clauses)
    worded = sum(n for (ok, _), n in counts.items() if ok)
    return len(clauses), worded, counts


def names(name):
    """(worded, original): the definitions that a story's Proof section names, by whether each has words."""
    units = pack.read_pack(os.path.join(STORIES, name, EXAMPLES[name][2]))["renderings"]["units"]
    found = {}
    for unit in units.values():
        for word, ident, how in unit.get("names", []):
            found.setdefault((word, ident), set()).add(how)
    original = sum("original" in how for how in found.values())
    return len(found) - original, original


def main():
    if len(sys.argv) > 1:
        total, worded, counts = corpus(sys.argv[1])
        print(f"{worded} of {total} clause bodies worded ({worded / total:.1%})\n\n| Shape | Worded | Clauses |\n|---|---|---|")
        for (ok, what), n in counts.most_common(45):
            print(f"| {what} | {'yes' if ok else 'no'} | {n} |")
        print()
    print("| Project | Names worded | Left original |\n|---|---|---|")
    for name in EXAMPLES:
        print("| `{}` | {} | {} |".format(name, *names(name)))


if __name__ == "__main__":
    main()
