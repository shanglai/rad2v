"""`STORY.md` from a viz file alone: the top-down story, the parts, proof, where to look, how to read.

With a provider, `STORY.llm.<provider>.md`: the same documents, where each feature that no
template and no author's comment words (a "model slot") shows the model's text instead of the
original, labelled model-worded; a rejected text falls back to the original, and the header says
how many did, once.
"""

import re

SECTIONS = [
    ("topdown", "1. The story, top-down"),
    ("parts", "2. Parts"),
    ("proof", "3. Proof, in plain English"),
    ("look", "4. Where to look"),
    ("howto", "5. How to read this"),
    ("definitions", "Appendix A. Definitions"),
]
NOT_ESTABLISHED = "not established by the facts it cites"
KIND_ORDER = "ACMDSFKRXVGQ"


def ids_text(ids):
    return f"[{', '.join(ids)}]" if ids else ""


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def marked(text, sentence):
    """`text` with a mark after `sentence`, whose citations `text` doesn't have."""
    bare = re.sub(r"\s*\[[A-Z]\d+(?:,\s*[A-Z]\d+)*\]", "", sentence).strip().rstrip(".!?")
    return text.replace(bare, f"{bare} ({NOT_ESTABLISHED})", 1) if bare in text else f"{text} ({NOT_ESTABLISHED})"


class Renderer:
    def __init__(self, data, provider=None):
        self.data = data
        self.units = data["renderings"]["units"]
        self.provider = provider
        self.model = {}
        self.rejected = self.unsure = 0
        if provider:
            section = (data.get("model") or {}).get(provider)
            if section is None:
                raise ValueError(f"the viz file has no model wording from {provider}")
            for ident, row in section["features"].items():
                if row["verdict"] == "accepted":
                    self.model[ident] = row
                else:
                    self.rejected += 1
            self.section = section
            # The claim check's sentences that their cited facts don't establish: their words stay, marked.
            for row in data["prose_checks"]:
                if row["provider"] == provider and row["verdict"] == "not-established" and row["feature"] in self.model:
                    worded = self.model[row["feature"]]
                    self.model[row["feature"]] = {**worded, "text": marked(worded["text"], row["sentence"])}
                    self.unsure += 1
        self.features = {f["id"]: f for f in data["insights"]["features"]}

    def text_of(self, unit):
        text = unit.get("text", "")
        label = unit.get("label")
        if label and label in self.model:
            feature = self.features[label]
            row = self.model[label]
            text = text.replace(feature["text"].rstrip("."), row["text"].rstrip(".") + " (model-worded)", 1) if feature["text"].rstrip(".") in text else \
                f"{text} Model-worded: {row['text']}"
        return text

    def line(self, ident):
        unit = self.units[ident]
        text = self.text_of(unit)
        ids = unit["ids"]
        if self.provider and unit.get("label") in self.model:
            ids = list(dict.fromkeys(ids + self.model[unit["label"]]["ids"]))
        return f"{text} {ids_text(ids)}".rstrip()

    def blocks(self, blocks):
        out = []
        for block in blocks:
            kind = block["t"]
            if kind == "h":
                if out and out[-1] != "":
                    out.append("")
                out += ["#" * block["level"] + " " + block["text"], ""]
            elif kind == "li":
                out.append("- " + self.line(block["u"]))
            elif kind == "p":
                if out and out[-1].startswith("- "):
                    out.append("")
                if block.get("fold"):
                    # Folded where the reader's Markdown can fold; the text is one line either way.
                    out += ["<details>", f"<summary>{block['fold']}</summary>", "", self.line(block["u"]), "", "</details>", ""]
                else:
                    out += [self.line(block["u"]), ""]
            elif kind == "code":
                if out and out[-1] != "":
                    out.append("")
                out += ["```antt", block["text"], "```", ""]
            elif kind == "table":
                if out and out[-1] != "":
                    out.append("")
                columns = list(block["cols"])
                with_ids = "Basis" not in columns
                if with_ids:
                    columns.append("Ids")
                if block.get("caption"):
                    out += [f"**{block['caption']}**", ""]
                out.append("| " + " | ".join(columns) + " |")
                out.append("|" + "---|" * len(columns))
                for ident in block["rows"]:
                    unit = self.units[ident]
                    cells = list(unit["cells"])
                    label = unit.get("label")
                    if label and label in self.model:
                        # The cell that holds the feature's own words; the original clause stays beside it.
                        own = self.features[label]["text"].rstrip(".")
                        at = next((n for n, it in enumerate(cells) if it.rstrip(".").startswith(own)), None)
                        if at is not None:
                            cells[at] = self.model[label]["text"] + " (model-worded)"
                    if with_ids:
                        cells.append(", ".join(unit["ids"]))
                    out.append("| " + " | ".join(cell(it) for it in cells) + " |")
                out.append("")
        while out and out[-1] == "":
            out.pop()
        return out

    def render(self):
        data = self.data
        title = data["project"]["title"]
        crates = ", ".join(f"`{it}`" for it in data["project"]["crates"])
        out = [f"# The story of `{title}`", ""]
        if self.provider:
            section = self.section
            out += [f"Rendered by rad2v {data['generator']['version']} from the viz file, with feature texts worded by "
                    f"`{section['model']}` ({self.provider}) where no template and no author's comment words them: "
                    f"{len(self.model)} accepted, {self.rejected} rejected (shown as original text), {self.unsure} sentence(s) kept but marked \"{NOT_ESTABLISHED}\". Every other line is "
                    "the same as `STORY.md`. Model-worded lines are labelled.", ""]
        else:
            out += [f"Rendered by rad2v {data['generator']['version']} from the viz file (`{data['format']}`), from facts alone: "
                    f"no language model was used. Crates: {crates}. Every line ends with the ids of the facts it words; the "
                    "fact index at the end lists them. Quoted comments, README lines and definitions are the project authors' "
                    "own text, under the license their files state.", ""]
        documents = data["renderings"]["documents"]
        for key, heading in SECTIONS:
            blocks = documents.get(key) or []
            if not blocks:
                continue
            out += [f"## {heading}", ""]
            out += self.blocks(blocks)
            out.append("")
        out += ["## Appendix B. Fact index", "", "| Id | Kind | Template | Source or evidence |", "|---|---|---|---|"]
        files = data["files"]
        for fact in data["signals"]["facts"]:
            where = ""
            if fact.get("at"):
                path, line = files[fact["at"][0]]["path"], fact["at"][1]
                where = f"`{path}:{line}`" if line else f"`{path}`"
            if fact.get("proof"):
                proof = fact["proof"]
                where = f"`{proof['file']}`" + (f" line {proof['line']}" if proof.get("line") else "") + f", sha256 `{(proof.get('sha256') or '')[:12]}`"
            out.append(f"| {fact['id']} | {fact['kind']} | `{fact['template']}` | {where} |")
        return "\n".join(out).rstrip() + "\n"


def render(data, provider=None):
    return Renderer(data, provider).render()


def section_lines(text, number):
    """The lines of section `number` (1-5) of a rendered STORY.md, heading included."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith(f"## {number}."))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]
