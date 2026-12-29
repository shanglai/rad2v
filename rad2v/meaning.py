"""What a contract's words mean, and what the authors say: definitions and comments.

Two kinds of fact, kept apart because they carry different weight:

- A **definition** is part of the contract. For each `specs.*` name that a clause uses, rad2v
  attaches the definition's original text and unfolds the names that it uses, to depth 3. A cycle
  or the depth limit cuts the unfolding, and the cut is marked. Names from AnTT's own logic
  libraries (`std`, `native`, the x86 model) are listed with their place but not unfolded.
- A **comment** is the author's own description, never checked by anything: `//!` and `///` in
  `.rt` files, the `--` lines directly above a definition in `.antt` files (or at a file's head),
  and the project's README. License lines (`Copyright`, `SPDX-License-Identifier`) are skipped.

Everything here is read from files, with no model, and gives the same output for the same input.
"""

import os
import re

from .workspace import inside

MAX_DEPTH = 3
LICENSE = re.compile(r"^(Copyright\b|SPDX-License-Identifier:|Modified by\b|See NOTICE\b)")
README_PARAGRAPHS = 12


# Comments


def _license(text):
    return bool(LICENSE.match(text.strip()))


def _blocks(lines, prefix):
    """Runs of consecutive lines that start with `prefix` (after indentation), as
    (first line number, last line number, [text]). Line numbers are 1-based."""
    found, current = [], None
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith(prefix) and not (prefix == "//" and stripped.startswith(("///", "//!"))):
            text = stripped[len(prefix):]
            text = text[1:] if text.startswith(" ") else text
            if current and current[1] == number - 1:
                current[1] = number
                current[2].append(text)
            else:
                current = [number, number, [text]]
                found.append(current)
        else:
            current = None
    return [(a, b, texts) for a, b, texts in found]


def _join(texts):
    """Comment lines as one text: lines joined by spaces, a blank comment line kept as a break."""
    paragraphs, current = [], []
    for it in texts:
        if it.strip():
            current.append(it.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n".join(paragraphs)


_MEMBER = re.compile(r"(?:pub(?:\s*\([^)]*\))?\s+)?(?:ghost\s+)?([A-Za-z_]\w*)\s*(:(?!:)|[,({=}]|$)")


def member_of(types, first, line):
    """(the type around line `first`, its field or variant written on `line`), or None. `types`: (first line, last line, item)."""
    around = [it for it in types if it[0] < first < it[1]]
    found = _MEMBER.match(line.strip())
    if not around or not found:
        return None
    kind = around[-1][2]["kind"]
    if found.group(2) != ":" and (kind == "struct" or not found.group(1)[:1].isupper()):
        return None  # A field without a name, or no declaration at all.
    return around[-1][2], found.group(1)


def rt_comments(workspace, path, items):
    """`//!` blocks (about the file's module) and `///` blocks (about the item, field or variant below them)."""
    lines = workspace.read(path).split("\n")
    found = []
    for first, last, texts in _blocks(lines, "//!"):
        texts = [it for it in texts if not _license(it)]
        if any(it.strip() for it in texts):
            found.append({"form": "//!", "scope": "module", "target": path, "file": path, "line": first,
                          "end_line": last, "text": _join(texts)})
    ordered = sorted((it for it in items if it["file"] == path), key=lambda it: (it["line"], -it["end"]))
    raw = workspace.read(path).encode("utf-8")
    types = [(it["line"], raw.count(b"\n", 0, it["end"]) + 1, it) for it in ordered if it["kind"] in ("struct", "enum")]
    for first, last, texts in _blocks(lines, "///"):
        # The declaration's line: the first line after the block that is no attribute and no blank.
        at = last + 1
        while at <= len(lines) and (not lines[at - 1].strip() or lines[at - 1].strip().startswith("#[")):
            at += 1
        # rad2v's item line is its first attribute or doc line, so the item starts inside
        # [first, at]: the last one that does is the one below the comment.
        candidates = [it for it in ordered if first <= it["line"] <= at]
        target = candidates[-1]["id"] if candidates else None
        comment = {"form": "///", "scope": "item" if target else "unattached", "target": target or path,
                   "file": path, "line": first, "end_line": last, "text": _join(texts)}
        member = member_of(types, first, lines[at - 1]) if not target and at <= len(lines) else None
        if member:
            comment.update(scope="member", target=f"{member[0]['id']}.{member[1]}", type=member[0]["id"], member=member[1])
        if candidates and candidates[-1]["kind"] != "fn":
            # A comment on an `impl` or a trait is about the functions inside it too.
            outer = candidates[-1]
            comment["covers"] = [it["id"] for it in ordered if it["kind"] == "fn" and it["id"] != outer["id"]
                                 and outer["line"] <= it["line"] <= workspace.line(path, outer["end"])]
        found.append(comment)
    return found


def antt_comments(workspace, path):
    """`--` lines directly above a declaration (no blank line between), or at the file's head."""
    text = workspace.read(path)
    lines = text.split("\n")
    parsed = workspace.parsed(path)
    starts = {}
    for it in parsed["declarations"]:
        starts.setdefault(workspace.line(path, it["start"]), it["name"])
    first_code = min([workspace.line(path, it["start"]) for it in parsed["declarations"] + parsed["imports"]]
                     or [len(lines) + 1])
    found = []
    for first, last, texts in _blocks(lines, "--"):
        if lines[first - 1].strip().startswith("---"):
            continue
        texts = [it for it in texts if not _license(it)]
        if not any(it.strip() for it in texts):
            continue
        below = last + 1
        if below in starts:
            found.append({"form": "--", "scope": "definition", "target": f"{path}#{starts[below]}",
                          "file": path, "line": first, "end_line": last, "text": _join(texts)})
        elif last < first_code:
            found.append({"form": "--", "scope": "file", "target": path, "file": path, "line": first,
                          "end_line": last, "text": _join(texts)})
    return found


def readme(workspace, folder, words):
    """The project's README: in its folder, or the closest folder above it below the workspace's
    root. Its first paragraph, and each paragraph that names one of `words` in backticks or as a
    folder, up to README_PARAGRAPHS. Code blocks are skipped. None if there is none.
    """
    at = workspace.relative(folder)
    while True:
        path = inside("" if at == "." else at, "README.md")
        if workspace.is_file(path):
            break
        if at in ("", "."):
            return None
        at = os.path.dirname(at)
    return readme_file(workspace, path, words)


def readme_here(workspace, folder, words):
    """The README in the project's own folder only (P3: a README above it needs `--readme`)."""
    at = workspace.relative(folder)
    path = inside("" if at == "." else at, "README.md")
    return readme_file(workspace, path, words) if workspace.is_file(path) else None


def readme_file(workspace, path, words):
    """Paragraphs of one README, chosen as `readme` describes."""
    lines = workspace.read(path).split("\n")
    paragraphs, current, fenced = [], None, False
    for number, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            fenced = not fenced
            current = None
            continue
        if fenced or not line.strip() or line.startswith("#"):
            current = None
            continue
        if current is None:
            current = [number, []]
            paragraphs.append(current)
        current[1].append(line.strip())
    pattern = re.compile("|".join(rf"`{re.escape(it)}`|\b{re.escape(it)}/" for it in words)) if words else None
    chosen = []
    for index, (number, texts) in enumerate(paragraphs):
        body = " ".join(texts)
        if index == 0 or (pattern and pattern.search(body)):
            chosen.append({"form": "README", "scope": "project", "target": path, "file": path, "line": number,
                           "end_line": number + len(texts) - 1, "text": first_sentences(body)})
    return {"file": path, "paragraphs": chosen[:README_PARAGRAPHS], "left_out": max(0, len(chosen) - README_PARAGRAPHS)}


def readme_sections(workspace, path):
    """[(heading, first line, last line, text)] of a README's own sections, in order: every heading but the title, outside
    code blocks, each with all that stands before the next one, as written."""
    lines = workspace.read(path).split("\n")
    starts = section_headings(lines)
    found = []
    for (heading, line), (_, following) in zip(starts, starts[1:] + [("", len(lines) + 1)]):
        end = following - 1
        while end > line and not lines[end - 1].strip():
            end -= 1
        found.append((heading, line, end, "\n".join(it.rstrip("\r") for it in lines[line - 1:end])))
    return found


def section_headings(lines):
    """[(heading, line)] of every heading but the title."""
    found, fenced = [], False
    for number, line in enumerate(lines, 1):
        if line.strip().startswith(("```", "~~~")):
            fenced = not fenced
        heading = None if fenced else re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if heading and (len(heading.group(1)) > 1 or found):
            found.append((heading.group(2), number))
    return found


def first_sentences(text, limit=320):
    """A paragraph's first sentence, and the next while they fit in `limit`; `…` marks a cut. The
    rest of the paragraph stays in the README, at the line the fact names."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`\[])", text)
    kept = parts[0]
    for part in parts[1:]:
        if len(kept) + 1 + len(part) > limit:
            break
        kept += " " + part
    return kept if kept == text else kept + " …"


# Definitions


def declaration_text(workspace, path, name):
    """The original text of a declaration, with its later equations, and its line."""
    for it in workspace.parsed(path)["declarations"]:
        if it["name"] == name:
            text = workspace.read(path)[it["start"]:it["end"]]
            return "\n".join(line.rstrip() for line in text.rstrip().split("\n")), workspace.line(path, it["start"])
    return None, None


def is_logic(workspace, path):
    """Whether a file is in one of AnTT's own logic libraries, not in a crate's `specs/`."""
    for library in ("std", "native", "X86", "X86User"):
        folder = workspace.logic_folder(library)
        if folder and path.startswith(folder.rstrip("/") + "/"):
            return True
    return "/specs/" not in "/" + path and "/lemmas/" not in "/" + path


class Definitions:
    """Unfolds definitions from the names that clauses use. Each definition is kept once, by
    (file, name); `uses` lists the names that it uses and where each one leads.
    """

    def __init__(self, workspace, names):
        self.workspace, self.names = workspace, names
        self.found = {}

    def key(self, path, name):
        return f"{path}#{name}"

    def add(self, path, name):
        key = self.key(path, name)
        if key in self.found:
            return self.found[key]
        text, line = declaration_text(self.workspace, path, name)
        row = {"key": key, "file": path, "name": name, "line": line, "text": text, "uses": [],
               "logic": is_logic(self.workspace, path)}
        self.found[key] = row
        if text is None or row["logic"]:
            return row
        declared = next(it for it in self.workspace.parsed(path)["declarations"] if it["name"] == name)
        for reference in declared["references"]:
            if reference == name or reference.split(".")[0] == name:
                continue
            target = self.names.dotted(path, reference, private=True)
            if target["status"] != "resolved" or (target["file"], target["name"]) == (path, name):
                continue
            row["uses"].append({"name": reference, "key": self.key(target["file"], target["name"]),
                                "file": target["file"], "definition": target["name"]})
        return row

    def unfold(self, roots):
        """The definitions that `roots` (keys) reach within MAX_DEPTH, breadth first, each once, as
        (key, depth, cut): `cut` is `depth` when its uses are not unfolded for the limit, `cycle` when
        one of its uses leads back to a definition on its own path, else ``.
        """
        order, seen = [], {}
        waiting = [(key, 0, (key,)) for key in roots]
        while waiting:
            key, depth, path = waiting.pop(0)
            if key in seen:
                continue
            row = self.found[key]
            seen[key] = True
            cut = ""
            uses = [it for it in row["uses"]]
            if uses and depth >= MAX_DEPTH and not row["logic"]:
                cut = "depth"
            elif any(it["key"] in path for it in uses):
                cut = "cycle"
            order.append((key, depth, cut))
            if depth >= MAX_DEPTH:
                continue
            for it in uses:
                if it["key"] in path:
                    continue
                child = it["file"], it["definition"]
                self.add(*child)
                waiting.append((it["key"], depth + 1, path + (it["key"],)))
        return order


def clause_definitions(extraction, crate_ids):
    """{clause id: [definition key]} for the `specs.*` (and imported) names that clauses use,
    and the Definitions object that holds them. Only references that rad2v resolved are kept.
    """
    facts = extraction.facts
    by_crate = {it["id"]: it for it in extraction.crates}
    found, objects = {}, {}
    for it in sorted(facts["spec_references"], key=lambda it: (it["owner"], it["name"])):
        if it["owner_kind"] != "clause" or it["crate"] not in crate_ids or it["status"] != "resolved":
            continue
        if it["crate"] not in objects:
            objects[it["crate"]] = Definitions(extraction.workspace, extraction.names_for(by_crate[it["crate"]]))
        definitions = objects[it["crate"]]
        row = definitions.add(it["definition_file"], it["definition_name"])
        keys = found.setdefault(it["owner"], [])
        if row["key"] not in keys:
            keys.append(row["key"])
    return found, objects
