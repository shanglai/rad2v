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
CONTRADICTED = "read as contradicted by the claim check, which is on trial"
MARKS = {"not-established": NOT_ESTABLISHED, "contradicted": CONTRADICTED}
KIND_ORDER = "ACMDSFKRXVGQ"


def ids_text(ids):
    return f"[{', '.join(ids)}]" if ids else ""


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def marked(text, sentence, mark=NOT_ESTABLISHED):
    """`text` with a mark after `sentence`, whose citations `text` doesn't have."""
    bare = re.sub(r"\s*\[[A-Z]\d+(?:,\s*[A-Z]\d+)*\]", "", sentence).strip().rstrip(".!?")
    return text.replace(bare, f"{bare} ({mark})", 1) if bare in text else f"{text} ({mark})"


def slug(heading):
    """The anchor that GitHub gives a heading: lower case, without punctuation, spaces as hyphens."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).strip().replace(" ", "-")


def linked(text, unit, anchors):
    """The name of each definition that a unit words, where it stands alone as code, as a link to Definitions."""
    for name, ident, _ in unit.get("names", []):
        if ident in anchors:
            text = re.sub(rf"(?<![\[`])`{re.escape(name)}`(?!\])", lambda m: f"[{m.group()}](#{anchors[ident]})", text)
    return text


def as_html(text):
    """A fold's title: GitHub reads no Markdown inside `<summary>`, so code is written as a tag."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"`([^`]*)`", r"<code>\1</code>", text)


def folded_line(lead, summary, lines):
    """A fold on one line, for a table's cell, which can't hold more than one."""
    return f"{lead}<details><summary>{as_html(summary)}</summary>{' '.join(lines)}</details>"


def fold(summary, lines):
    """A fold on lines of its own. Markdown is read inside it because of the blank lines around what it holds."""
    return ["<details>", f"<summary>{as_html(summary)}</summary>", ""] + lines + ["", "</details>", ""]


def more_text(unit, anchors):
    """The longer material of a unit, folded, on the same line, so that it works inside a table's cell too."""
    if not unit.get("more"):
        return ""
    return f" <details><summary>More</summary>{' '.join(linked(it, unit, anchors) for it in unit['more'])}</details>"


class Renderer:
    def __init__(self, data, provider=None):
        self.data = data
        self.units = data["renderings"]["units"]
        self.anchors = {b["anchor"][4:]: slug(b["text"]) for b in data["renderings"]["documents"].get("definitions", [])
                        if b["t"] == "h" and (b.get("anchor") or "").startswith("def-")}
        self.provider = provider
        self.model = {}
        self.rejected = self.unsure = self.against = 0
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
            # The claim check's verdicts replace nothing: a sentence keeps its words, marked.
            for row in data["prose_checks"]:
                if row["provider"] == provider and row["verdict"] in MARKS and row["feature"] in self.model:
                    worded = self.model[row["feature"]]
                    self.model[row["feature"]] = {**worded, "text": marked(worded["text"], row["sentence"], MARKS[row["verdict"]])}
                    self.unsure += row["verdict"] == "not-established"
                    self.against += row["verdict"] == "contradicted"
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
        text = linked(text, unit, self.anchors)
        return f"{text} {ids_text(ids)}".rstrip() + more_text(unit, self.anchors)

    def only_items(self, blocks, at):
        """The lines of the list items between a fold at `at` and its end, when it holds nothing else."""
        lines = []
        for block in blocks[at + 1:]:
            if block["t"] == "end":
                return lines
            if block["t"] != "li":
                return None
            lines.append(self.line(block["u"]))
        return None

    def blocks(self, blocks):
        out, skip = [], 0
        for number, block in enumerate(blocks):
            kind = block["t"]
            if skip:
                skip -= 1
                continue
            if kind == "h":
                if out and out[-1] != "":
                    out.append("")
                out += ["#" * block["level"] + " " + block["text"], ""]
            elif kind == "fold" and (lines := self.only_items(blocks, number)):
                if out and out[-1] != "":
                    out.append("")
                out += fold(block["text"], ["- " + it for it in lines])
                skip = len(lines) + 1
            elif kind == "fold":
                if out and out[-1] != "":
                    out.append("")
                out += ["<details>", f"<summary>{as_html(block['text'])}</summary>", ""]
            elif kind == "end":
                if out and out[-1] != "":
                    out.append("")
                out += ["</details>", ""]
            elif kind == "li":
                if len(out) > 1 and out[-1] == "" and out[-2].startswith("- "):
                    out.pop()
                out.append("- " + self.line(block["u"]))
            elif kind == "p":
                if out and out[-1].startswith("- "):
                    out.append("")
                if block.get("fold"):
                    out += fold(block["fold"], [self.line(block["u"])])
                else:
                    out += [self.line(block["u"]), ""]
            elif kind == "code":
                if out and out[-1] != "":
                    out.append("")
                # A quoted README may hold fences of its own: ours is longer than any of them.
                fence = "`" * max(3, 1 + max((len(it) for it in re.findall(r"^\s*(`{3,})", block["text"], re.M)), default=0))
                out += [fence + block.get("lang", "antt"), block["text"], fence, ""]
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
                    for feature, own in unit.get("slots", []):
                        if feature in self.model:
                            cells = [it.replace(own, self.model[feature]["text"] + " (model-worded)") for it in cells]
                    cells = [linked(str(it), unit, self.anchors) for it in cells]
                    if unit.get("more"):
                        cells[1 if len(cells) > 1 else 0] += more_text(unit, self.anchors)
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
                    f"{len(self.model)} accepted, {self.rejected} rejected (shown as original text), {self.unsure} sentence(s) kept but marked \"{NOT_ESTABLISHED}\", "
                    f"and {self.against} kept but marked \"{CONTRADICTED}\". Every other line is "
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
                where = f"`{proof['file']}`" + (f" line {proof['line']}" if proof.get("line") else "") + f", sha256 `{(proof.get('sha256') or '')[:12]}`" + (", redacted copy" if proof.get("redacted") else "")
            out.append(f"| {fact['id']} | {fact['kind']} | `{fact['template']}` | {where} |")
        return "\n".join(out).rstrip() + "\n"


def render(data, provider=None):
    return Renderer(data, provider).render()


def fenced(lines):
    """For each line, whether it is a fence of a code block or inside one. A block ends at a fence as long as its first,
    so a quoted README may hold shorter ones."""
    found, open_ = [], ""
    for line in lines:
        mark = re.match(r"\s*(`{3,})", line)
        inside = bool(open_ or mark)
        if mark and not open_:
            open_ = mark.group(1)
        elif mark and len(mark.group(1)) >= len(open_) and not line.strip().strip("`"):
            open_ = ""
        found.append(inside)
    return found


def section_lines(text, number):
    """The lines of section `number` (1-5) of a rendered STORY.md, heading included."""
    lines = text.split("\n")
    code = fenced(lines)
    start = next(i for i, line in enumerate(lines) if line.startswith(f"## {number}.") and not code[i])
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ") and not code[i]), len(lines))
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]
