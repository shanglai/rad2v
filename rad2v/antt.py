"""Declarations, imports and holes of an AnTT file. It reads layout, not AnTT's full grammar."""

import re

from .lexer import antt_names, antt_tokens

_MODIFIERS = {"pub", "abbrev", "unfoldable", "instance", "axiom", "ruleset", "mutual"}
TACTICS = frozenset(
    "omega grind grind_qf cc search simp rw hlevel grw first_of assumption".split()
)
_TRIVIAL = frozenset(["tt", "refl"])


def blank_comments(text):
    """The text with spaces in place of comments, so offsets and lines stay."""
    out, last = [], 0
    for _, _, start, stop in antt_tokens(text):
        if start > last:
            out.append(re.sub(r"[^\n]", " ", text[last:start]))
        out.append(text[start:stop])
        last = stop
    out.append(re.sub(r"[^\n]", " ", text[last:]))
    return "".join(out)


def _chunks(text):
    """Splits into (indent, offset, text) by layout. The body of an indented `mod` is split again."""
    lines, offset = [], 0
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped:
            lines.append((len(line) - len(line.lstrip()), offset, line))
        offset += len(line) + 1

    chunks, bases, opens = [], [0], False
    for indent, at, line in lines:
        first = line.lstrip()
        if opens and indent > bases[-1]:
            bases.append(indent)
        opens = False
        while indent < bases[-1]:
            bases.pop()
        continues = indent > bases[-1] or first[0] in "])}|⦄"
        if continues and chunks:
            chunks[-1][2].append(line)
        else:
            chunks.append([indent, at, [line]])
        head = chunks[-1]
        whole = "\n".join(head[2]).strip()
        words = whole.split()
        is_module = bool(words) and words[words[0] == "pub":][:1] in (["mod"], ["module"])
        if is_module and words[-1] == "where":
            opens = True
        elif whole in ("mutual", "abbrev mutual", "pub mutual"):
            opens = True
    return [(indent, at, "\n".join(parts)) for indent, at, parts in chunks]


_SIGNATURE = re.compile(r"(?P<levels>(?:\s*\{[^{}]*\})*)\s*:(?=\s)")


def _split_names(text):
    """`a, b as c, ◌+◌` as pairs of the exported name and the local one."""
    names = []
    for part in text.replace("\n", " ").split(","):
        words = part.split()
        if len(words) == 3 and words[1] == "as":
            names.append([words[0], words[2]])
        elif len(words) == 1:
            names.append([words[0], words[0]])
    return names


def parse_import(text):
    """One `from M use a, b` or `use M as m`, with an optional `pub`. None if it is neither."""
    modifiers = re.match(r"\s*((?:(?:unfoldable|pub)\s+)*)", text)
    is_public = "pub" in modifiers.group(1).split()
    text = text[modifiers.end():]
    found = re.match(r"\s*from\s+([^\s{]+)(.*?)\suse\s(.*)\Z", text, re.S)
    if found:
        module, arguments, names = found.groups()
        return {
            "form": "from", "module": module, "public": is_public,
            "arguments": " ".join(arguments.split()), "names": _split_names(names),
        }
    found = re.match(r"\s*use\s+([^\s{]+)(?:.*?\sas\s+(\S+))?\s*\Z", text, re.S)
    if found:
        module, local = found.groups()
        return {
            "form": "use", "module": module, "public": is_public, "arguments": "",
            "names": [[module, local or module.rsplit(".", 1)[-1]]],
        }
    return None


def record_fields(body):
    """A definition's right side as (field, term) pairs. One that is no record has the field ``."""
    equals = re.search(r"(?:^|\s)=(?=\s)", body)
    term = body[equals.end():].strip() if equals else body.strip()
    record = re.match(r"record\s*\{(.*)\}\s*\Z", term, re.S)
    if not record:
        return [("", term)]
    parts, depth, last, inner = [], 0, 0, record.group(1)
    for kind, token, start, stop in antt_tokens(inner):
        if kind == "mark" and token in "({⦃":
            depth += 1
        elif kind == "mark" and token in ")}⦄":
            depth -= 1
        elif kind == "mark" and token == ";" and depth == 0:
            parts.append(inner[last:start])
            last = stop
    parts.append(inner[last:])
    pairs = [it.split("=", 1) for it in parts if "=" in it]
    return [(name.strip(), value.strip()) for name, value in pairs]


def _proof_style(fields):
    """`tactics` if every field is only a tactic's call, `handwritten` if none is, or `mixed`."""
    by_tactic = 0
    for _, it in fields:
        core = re.sub(r"\A(?:λ[^.]*\.\s*)+", "", it).lstrip("( ")
        words = [name for name, _ in antt_names(core)]
        plain = not any(word in ("elim", "let", "record", "λ") for word in words)
        if words and plain and words[0] in TACTICS | _TRIVIAL:
            by_tactic += 1
    if by_tactic == len(fields):
        return "tactics"
    return "handwritten" if by_tactic == 0 else "mixed"


def holes(text):
    """Offsets of unfinished parts: `?`, `?name` and `{! .. !}`. `get_elem?` is a plain name."""
    found, previous = [], None
    for kind, token, start, _ in antt_tokens(text):
        if kind == "word" and token.startswith("?"):
            found.append(start)
        elif kind == "word" and token.startswith("!") and previous == ("{", start):
            found.append(start - 1)
        previous = (token, start + len(token))
    return found


def parse(text):
    """The file's imports, child modules and declarations, in order."""
    clean = blank_comments(text)
    imports, modules, declarations, known = [], [], [], {}
    opened = None
    for _, at, chunk in _chunks(clean):
        words = chunk.split()
        start = at + len(chunk) - len(chunk.lstrip())
        body = chunk.strip()
        bare = words[1:] if words[0] in ("pub", "unfoldable") else words
        bare = bare[1:] if bare and bare[0] == "pub" else bare
        if bare and bare[0] in ("from", "use"):
            parsed = parse_import(body)
            if parsed:
                parsed["start"] = start
                imports.append(parsed)
                continue
        if bare and bare[0] in ("mod", "module"):
            if len(bare) == 2:
                modules.append({"name": bare[1], "public": words[0] == "pub", "start": start})
            continue
        if words[0] in ("unfolding", "open", "infix", "infixl", "infixr", "mutual"):
            continue

        position, modifiers = 0, []
        while True:
            word = re.match(r"\s*(\S+)", body[position:])
            if not word or word.group(1) not in _MODIFIERS:
                break
            modifiers.append(word.group(1))
            position += word.end()
        rest = body[position:].lstrip()
        if not rest:
            continue
        kind = "def"
        keyword = re.match(r"(data|record)\s+(?=\S)", rest)
        if keyword and not re.match(r"record\s*\{", rest):
            kind, rest = keyword.group(1), rest[keyword.end():]
        elif "ruleset" in modifiers:
            kind = "ruleset"
        elif "axiom" in modifiers:
            kind = "axiom"
        name = re.match(r"(?:«[^»]*»|[^\s{}(),;:]+)", rest)
        if not name:
            continue
        name = name.group()
        after = rest[len(name):]
        signature = _SIGNATURE.match(after)
        if kind == "def" and not signature:
            # A clause of the definition above it.
            if name in known:
                known[name]["end"] = at + len(chunk)
                known[name]["body"] += "\n" + chunk
            elif opened is not None:
                declarations[opened]["end"] = at + len(chunk)
                declarations[opened]["body"] += "\n" + chunk
            continue
        record = {
            "name": name.strip("«»"), "kind": kind, "public": "pub" in modifiers,
            "modifiers": modifiers, "start": start, "end": at + len(chunk),
            "signature": " ".join((after[signature.end():] if signature else after).split()),
            "body": chunk if kind in ("data", "record", "ruleset") else "",
        }
        declarations.append(record)
        known[name] = record
        opened = len(declarations) - 1

    for it in declarations:
        it["references"] = sorted({n for n, _ in antt_names(it["signature"] + "\n" + it["body"])})
        fields = record_fields(it["body"]) if it["kind"] == "def" and it["body"] else []
        it["style"] = _proof_style(fields) if fields else ""
        it["fields"] = [name for name, _ in fields if name]
        it["holes"] = len(holes(it["signature"] + "\n" + it["body"]))
        # A definition's fields or constructors, so that a path into them can be told apart.
        if it["kind"] == "data":
            it["members"] = re.findall(r"^\s+(?:pub\s+)?([^\s:]+)\s*:", it["body"], re.M)
        else:
            it["members"] = []
    return {
        "imports": imports, "modules": modules, "declarations": declarations,
        "holes": holes(text),
    }
