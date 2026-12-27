"""Gate K5 on a written story folder: every sentence ends in ids that resolve, every function
appears, and every status shows its evidence line.

    python -m tests.story_check examples/stories/cat [more folders]

It reads only `STORY.md`, the `.rad2v` viz file and any `STORY.llm.*.md` in each folder, and prints one JSON
object per folder. It exits 1 when any folder has a problem.
"""

import glob
import json
import os
import re
import sys

IDS = re.compile(r"\[((?:[A-Z]\d+)(?:,\s*[A-Z]\d+)*)\][.!?]?\s*$")


def sentence_lines(markdown):
    """(line number, text) of each line that must end in ids: prose and list items after the
    title block, outside code fences, headings, the fact index and quoted model notes."""
    lines, fenced, started, index = [], False, False, False
    for number, line in enumerate(markdown.splitlines(), 1):
        text = line.strip()
        if text.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not text:
            continue
        # Longer material folded at the end of a line belongs to the line's sentence and has its ids; a fold that is
        # the whole line ("Evidence:", "- And:") holds sentences of its own.
        whole = re.fullmatch(r"(?:- And|Evidence): <details><summary>[^<]*</summary>(.*)</details>", text)
        text = whole.group(1) if whole else re.sub(r"\s*<details><summary>More</summary>.*</details>$", "", text)
        if text.startswith("## "):
            started = True
            index = "fact index" in text.lower()
            continue
        if not started or index or text.startswith("#") or text.startswith("|"):
            continue
        if re.fullmatch(r"</?details>|<summary>.*</summary>", text):
            continue  # What folds the evidence.
        if re.fullmatch(r"\*\*[^*]+\*\*", text):
            continue  # A table's caption.
        if text.startswith(">"):
            text = text.lstrip("> ").strip()
            if not text:
                continue
        lines.append((number, text))
    return lines


def check_markdown(markdown, ids):
    missing, unresolved, total = [], [], 0
    for number, text in sentence_lines(markdown):
        total += 1
        found = IDS.search(text)
        if not found:
            missing.append(number)
            continue
        bad = [it.strip() for it in found.group(1).split(",") if it.strip() not in ids]
        if bad:
            unresolved.append((number, bad))
    return {"lines": total, "without_ids": missing, "unresolved": unresolved}


def load_pack(folder):
    """The folder's viz file (`*.rad2v`), read with rad2v's own reader."""
    from rad2v import pack
    found = sorted(glob.glob(os.path.join(folder, "*.rad2v")))
    if len(found) != 1:
        raise FileNotFoundError(f"{folder}: expected one .rad2v file, found {len(found)}")
    return pack.read_pack(found[0])


def check(folder):
    data = load_pack(folder)
    facts = {it["id"]: it for it in data["signals"]["facts"]}
    ids = set(facts)
    result = {"folder": folder.replace("\\", "/")}
    path = os.path.join(folder, "STORY.md")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            story = handle.read()
    else:  # Over 1 MB, so not committed: what the viz file gives.
        from rad2v import markdown
        story = markdown.render(data)
    result["STORY.md"] = check_markdown(story, ids)
    for path in sorted(glob.glob(os.path.join(folder, "STORY.llm.*.md"))):
        with open(path, encoding="utf-8") as handle:
            result[os.path.basename(path)] = check_markdown(handle.read(), ids)
    # Every unit (sentence or table row) and every feature cites ids that resolve.
    units = data["renderings"]["units"]
    result["units"] = {"count": len(units),
                       "without_ids": sorted(k for k, u in units.items() if not u["ids"]),
                       "unresolved": sorted(k for k, u in units.items() if any(it not in ids for it in u["ids"]))}
    features = data["insights"]["features"]
    result["features"] = {"count": len(features),
                          "without_ids": [f["id"] for f in features if not f["basis"]],
                          "unresolved": [f["id"] for f in features if any(it not in ids for it in f["basis"])]}
    # Every function appears: its function fact is cited by a unit.
    cited = {it for u in units.values() for it in u["ids"]}
    functions = data["signals"]["functions"]
    absent = [it["item"] for it in functions if it["id"] not in cited]
    result["functions"] = {"count": len(functions), "absent": absent}
    # Every status shows its evidence line, or the reason there is none.
    statuses = [it for it in data["signals"]["facts"] if it["kind"] == "status"]
    bare = [it["id"] for it in statuses if not (it.get("evidence") or "").strip()]
    shown = [it["id"] for it in statuses if it["id"] in cited]
    result["statuses"] = {"count": len(statuses), "without_evidence": bare, "cited": len(shown)}
    problems = [name for name, part in result.items() if isinstance(part, dict) and (
        part.get("without_ids") or part.get("unresolved") or part.get("absent") or part.get("without_evidence"))]
    result["ok"] = not problems and len(shown) == len(statuses)
    return result


def main(folders):
    ok = True
    for folder in folders:
        result = check(folder)
        ok = ok and result["ok"]
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
