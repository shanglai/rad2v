"""How much of a story a reader meets before opening any fold: `python -m tests.words [FOLDER]`.

For each project, the visible and all words of the top-down story (section 1) and of the Proof section (section 3),
and the story's lines that show: those outside every fold that aren't blank, a fold's own line included.
"""

import os
import re
import sys

from rad2v import markdown, pack

from .examples import EXAMPLES, STORIES

TOPDOWN, PROOF = 1, 3


def words(text):
    """Words without ids, link targets, tags and table marks."""
    text = re.sub(r"</?(?:details|summary|code|br)>", " ", text)
    text = re.sub(r"\]\(#[^)]*\)", "]", re.sub(r"\[([A-Z]\d+(, )?)+\]", "", text))
    text = re.sub(r"[|#-]+", " ", re.sub(r"\| [A-Z]\d+(, [A-Z]\d+)* \|$", "|", text, flags=re.M))
    return len(re.findall(r"\S*\w\S*", text))


def before_folds(lines):
    """The lines that show before any fold is opened. Of a fold, its summary shows."""
    shown, depth = [], 0
    for line, code in zip(lines, markdown.fenced(lines)):
        if code:  # Quoted text is not the story's own markup.
            shown += [line] * (depth == 0)
            continue
        inline = re.sub(r"<details>(<summary>.*?</summary>).*?</details>", r"\1", line)
        if line.strip() == "<details>":
            depth += 1
        elif line.strip() == "</details>":
            depth -= 1
        elif depth == 0 or depth == 1 and line.startswith("<summary>"):
            shown.append(inline)
    return shown


def shown_lines(lines):
    return sum(bool(line.strip()) for line in before_folds(lines))


def measure(data):
    text, row = markdown.render(data), {}
    for name, number in (("story", TOPDOWN), ("proof", PROOF)):
        lines = markdown.section_lines(text, number)
        row[name] = {"visible": words("\n".join(before_folds(lines))), "all": words("\n".join(lines)), "lines": shown_lines(lines)}
    return row


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else STORIES
    print("| Project | Story, visible words | Story, all words | Story, lines shown | Proof, visible words | Proof, all words |\n|---|---|---|---|---|---|")
    for name, (_, _, file, _, _) in EXAMPLES.items():
        row = measure(pack.read_pack(os.path.join(folder, name, file)))
        story, proof = row["story"], row["proof"]
        print(f"| `{name}` | {story['visible']:,} | {story['all']:,} | {story['lines']} | {proof['visible']:,} | {proof['all']:,} |")


if __name__ == "__main__":
    main()
