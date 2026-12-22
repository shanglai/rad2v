"""The diagnostic catalog: the compiler's error messages, as patterns read from its own source.

    python -m rad2v catalog RATTLE [--out rad2v/diagnostics.json]
    python -m rad2v catalog RATTLE --measure     how many `error:` lines of the repo's .stderr files match

The compiler's `.rt` files (and, for the prover's findings, the Rust files of `antt`) are read as data
and never run. A small evaluator follows the expressions that build a message: `match` and `if`
arms, string literals, `format!` and its arguments, and calls to other functions that return text.
Each way through them gives one pattern: literal text with holes. Its code is the enum variant whose
arm wrote the text (`borrowck::Error::Lifetimes`), or `function@file` where no variant is involved.

A message whose words come from somewhere the evaluator can't follow gives a pattern that is one
hole; it matches nothing, and is listed under `free`. Nothing in the table is written by hand.
`rad2v ingest` uses the table, and only it, to say what kind of failure a build had.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import functools
import glob
import json
import os
import re
import sys

from .lexer import ScanError, Source

TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagnostics.json")
FORMAT = "rad2v-diagnostics/1"
PREFIX = "error: "
MOST_WAYS, DEEPEST = 1500, 12
# A file that builds no text, reports nothing and declares no error enum is left out, to save time.
RELEVANT = re.compile(r"->[^{;=]*\b(?:String|str)\b|\"error: |\bdiagnostic\(|\benum\s")
CLOSERS = {"(": ")", "[": "]", "{": "}"}
# Calls that give their receiver's or argument's text back, in Rust and Rattle alike.
SAME_TEXT = {"to_string", "to_owned", "into", "clone", "as_str", "as_ref", "borrow", "to_uppercase", "trim", "trim_end"}
WRAPPERS = {"from", "Some", "Ok", "Err", "new"}


class Group:
    def __init__(self, open_at, mark, inside, end):
        self.at, self.mark, self.inside, self.end = open_at, mark, inside, end


class Hole:
    """What stands in a message where the source has an expression."""

    def __init__(self, text, parameter=None):
        self.text, self.parameter, self.named = text, parameter, False

    @property
    def item(self):
        """Whether it is an item's name: `name.as_str()` is how the compiler shows a `Name`."""
        return self.named or bool(re.search(r"\bas_str\(\)$|\bname_of\(|^\w*name$", self.text))


def tree(source, start, end):
    """Tokens of `source[start:end]`, with each bracketed part as a `Group`."""
    def inside(position, closer):
        found = []
        while True:
            token = source.token(position)
            if token.kind == "end" or token.start >= end:
                return found, token.start
            if closer and token.text == closer:
                return found, token.end
            position = token.end
            if token.text in CLOSERS:
                nodes, position = inside(token.end, CLOSERS[token.text])
                found.append(Group(token.start, token.text, nodes, position))
            elif token.text not in (")", "]", "}"):
                found.append(token)
    return inside(start, None)[0]


def is_word(node, text=None):
    return not isinstance(node, Group) and (re.match(r"[A-Za-z_]", node.text) is not None if text is None else node.text == text)


def is_group(node, mark):
    return isinstance(node, Group) and node.mark == mark


def split(nodes, mark):
    parts, now = [], []
    for node in nodes:
        if not isinstance(node, Group) and node.text == mark:
            parts.append(now)
            now = []
        else:
            now.append(node)
    return parts + ([now] if now else [])


def unquote(text):
    """The value of a string literal's source text."""
    raw = re.match(r'[bc]?r(#*)"', text)
    if raw:
        return text[raw.end():len(text) - 1 - len(raw.group(1))]
    body = text[text.index('"') + 1:-1]
    body = re.sub(r"\\\r?\n\s*", "", body)
    table = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'"}
    return re.sub(r"\\(u\{([0-9a-fA-F]+)\}|x([0-9a-fA-F]{2})|.)",
                  lambda m: chr(int(m.group(2) or m.group(3), 16)) if m.group(2) or m.group(3) else table.get(m.group(1), m.group(1)), body)


class Function:
    def __init__(self, file, crate, name, params, returns, body, line, owner, types):
        self.file, self.crate, self.name, self.params, self.returns, self.body, self.line = file, crate, name, params, returns, body, line
        # The type of the `impl` it is in, and its parameters' types.
        self.owner, self.types = owner, types

    @property
    def words(self):
        """Whether it returns text."""
        return bool(re.search(r"\b(?:String|str)\b", self.returns))


class Reader:
    """Every function of a folder's sources, and the text constants."""

    def __init__(self, root, extension, crate_of):
        self.root, self.functions, self.by_name, self.constants, self.sources, self.enums = root, [], {}, {}, {}, {}
        self.crate_of = crate_of
        for path in sorted(glob.glob(os.path.join(root, "**", "*" + extension), recursive=True)):
            short = os.path.relpath(path, root).replace(os.sep, "/")
            if re.search(r"(?:^|/)(?:tests?|benches|test-[\w-]*)(?:/|\.|$)|_tests?\.", short):
                continue
            with open(path, encoding="utf-8") as file:
                text = file.read()
            if not RELEVANT.search(text):
                continue
            source = Source(text)
            self.sources[short] = source
            try:
                self.scan(short, tree(source, 0, len(text)))
            except ScanError:
                continue
        # The enums whose variants are kinds of error: those named `…Error`, and those that their variants hold.
        self.kinds = {key for key in self.enums if key[1].endswith("Error")}
        waiting = sorted(self.kinds)
        while waiting:
            enum = self.enums[waiting.pop()]
            for fields in enum["variants"].values():
                for declared in fields:
                    key = self.named_type(enum["file"], declared)
                    if key in self.enums and key not in self.kinds:
                        self.kinds.add(key)
                        waiting.append(key)
        for it in self.functions:
            if it.words:
                self.by_name.setdefault(it.name, []).append(it)

    def text(self, file, nodes):
        if not nodes:
            return ""
        source = self.sources[file]
        first, last = nodes[0], nodes[-1]
        start = first.at if isinstance(first, Group) else first.start
        return " ".join(source.text[start:last.end].split())

    def scan(self, file, nodes, owner=None):
        source, crate = self.sources[file], self.crate_of(file)
        at = 0
        while at < len(nodes):
            node = nodes[at]
            if is_word(node, "mod") and at + 2 < len(nodes) and is_group(nodes[at + 2], "{") and is_word(nodes[at + 1], "tests"):
                at += 3
                continue
            if is_word(node, "impl") or is_word(node, "trait"):
                body = next((i for i in range(at, len(nodes)) if is_group(nodes[i], "{")), None)
                if body is None:
                    return
                header = re.sub(r"<[^<>]*>|<[^<>]*<[^<>]*>[^<>]*>", "", self.text(file, nodes[at + 1:body]).split(" where ")[0])
                name = re.search(r"(\w+)\s*$", header.split(" for ")[-1].strip())
                self.scan(file, nodes[body].inside, name.group(1) if name else None)
                at = body + 1
                continue
            if is_word(node, "enum") and at + 1 < len(nodes) and is_word(nodes[at + 1]):
                body = next((i for i in range(at, len(nodes)) if is_group(nodes[i], "{")), None)
                if body is None:
                    return
                variants = self.enums.setdefault((crate, nodes[at + 1].text), {"file": file, "variants": {}})["variants"]
                for n, it in enumerate(nodes[body].inside):
                    if is_group(it, "(") and n and is_word(nodes[body].inside[n - 1]):
                        variants[nodes[body].inside[n - 1].text] = [self.text(file, part) for part in split(it.inside, ",")]
                at = body + 1
                continue
            if is_word(node, "const") and at + 1 < len(nodes) and is_word(nodes[at + 1]):
                stop = next((i for i in range(at, len(nodes)) if not isinstance(nodes[i], Group) and nodes[i].text == ";"), None)
                if stop and not isinstance(nodes[stop - 1], Group) and nodes[stop - 1].kind == "string":
                    self.constants[nodes[at + 1].text] = unquote(nodes[stop - 1].text)
            if is_word(node, "fn") and at + 1 < len(nodes) and is_word(nodes[at + 1]):
                name, stop, params, returns = nodes[at + 1], at + 2, None, []
                while stop < len(nodes) and not is_group(nodes[stop], "{") and not (not isinstance(nodes[stop], Group) and nodes[stop].text == ";"):
                    if is_group(nodes[stop], "(") and params is None:
                        params = nodes[stop]
                    elif params is not None:
                        # A contract's clauses follow the result, and hold no braces that open a body.
                        if is_word(nodes[stop]) and nodes[stop].text in ("requires", "ensures", "panics_only_if", "total_if", "always", "where"):
                            clause = stop + 1
                            while clause < len(nodes) and not is_group(nodes[clause], "{"):
                                clause += 1
                            stop = clause + 1 if nodes[stop].text != "where" else stop + 1
                            continue
                        returns.append(nodes[stop])
                    stop += 1
                if stop < len(nodes) and is_group(nodes[stop], "{") and params is not None:
                    names, types = [], {}
                    for part in split(params.inside, ","):
                        colon = next((i for i, it in enumerate(part) if not isinstance(it, Group) and it.text == ":"), len(part))
                        words = [it.text for it in part[:colon] if is_word(it) and it.text != "mut"]
                        names.append(words[-1] if words else "_")
                        types[names[-1]] = self.text(file, part[colon + 1:])
                    self.functions.append(Function(file, crate, name.text, names, self.text(file, returns), nodes[stop], source.line(name.start), owner, types))
                    self.scan(file, nodes[stop].inside, owner)
                    at = stop + 1
                    continue
            if isinstance(node, Group) and node.mark == "{":
                self.scan(file, node.inside, owner)
            at += 1

    def named_type(self, file, text, function=None):
        """(crate, type name) of a type as written in a file: `&limits::Limit` is ("limits", "Limit")."""
        path = re.findall(r"[A-Za-z_]\w*", re.sub(r"<.*", "", re.sub(r"^(?:&|'\w+|mut\b|\s|Box<)+", "", text or "")))
        if not path:
            return None
        crate = path[0] if len(path) > 1 else self.import_crate(function or file, path[0])
        return (self.crate_of(file) if crate in (None, "crate", "super", "self") else crate, path[-1])

    def import_crate(self, function, head):
        """The crate that a type or module name in a function, or in a file, comes from, by its `use` lines."""
        if isinstance(function, str):
            text = self.sources[function].text
            match = re.search(rf"\buse\s+([\w-]+)(?:::\w+)*::(?:\{{[^;]*\b{re.escape(head)}\b[^;]*\}}|{re.escape(head)})\s*;", text)
            return match.group(1) if match else None
        text = self.sources[function.file].text
        found = None
        for match in re.finditer(r"\buse\s+([\w-]+)((?:::\w+)*)::(\{[^;]*\}|\w+)\s*;", text):
            if re.search(rf"\b{re.escape(head)}\b(?!\s+as\b)", match.group(3)):
                found = match.group(1)
                # The nearest `use` before the function's end wins: some are inside its body.
                if match.start() > function.body.end:
                    break
                if function.body.at < match.start() < function.body.end:
                    return found
        return found


class Evaluator:
    """Ways to build a text: [(pieces, code)], pieces being strings and holes."""

    def __init__(self, reader, every=False):
        # `every`: any enum's variant is a code, as for the prover's findings.
        self.every = every
        self.reader, self.cut, self.known, self.active = reader, set(), {}, set()

    def crate(self, function, head):
        found = self.reader.import_crate(function, head)
        if found in (None, "crate", "super", "self"):
            return function.crate
        return found

    def variant(self, function, pattern):
        """`crate::Error::Variant` for the innermost variant that a pattern names, or None."""
        found = None

        def visit(nodes):
            nonlocal found
            path = []
            for node in nodes + [None]:
                if node is not None and is_word(node) and (not path or path[-1] == "::"):
                    path.append(node.text)
                elif node is not None and not isinstance(node, Group) and node.text == "::" and path:
                    path.append("::")
                else:
                    names = [it for it in path if it != "::"]
                    if len(names) > 1 and names[-1][:1].isupper() and names[-2][:1].isupper():
                        crate = names[-3] if len(names) > 2 and names[-3] not in ("crate", "super", "self") else self.crate(function, names[-2])
                        if self.every or (crate, names[-2]) in self.reader.kinds:
                            found = f"{crate}::{names[-2]}::{names[-1]}"
                    path = []
                    if isinstance(node, Group):
                        visit(node.inside)
        visit(pattern)
        return found

    def types_in(self, function, pattern):
        """{name: (crate, type)} for the names that a pattern `Enum::Variant(a, b)` binds, by the enum's declaration."""
        found = {}
        for n, node in enumerate(pattern):
            if is_group(node, "(") and n > 2 and is_word(pattern[n - 1]) and is_word(pattern[n - 3]):
                enum = self.reader.named_type(function.file, pattern[n - 3].text, function)
                if n > 4 and is_word(pattern[n - 5]) and pattern[n - 5].text not in ("crate", "super", "self"):
                    enum = (pattern[n - 5].text, pattern[n - 3].text)
                known = self.reader.enums.get(enum)
                fields = known["variants"].get(pattern[n - 1].text, []) if known else []
                for part, declared in zip(split(node.inside, ","), fields):
                    if len(part) == 1 and is_word(part[0]):
                        found[part[0].text] = self.reader.named_type(known["file"], declared)
        return found

    def arms(self, group):
        nodes, at = group.inside, 0
        while at < len(nodes):
            arrow = next((i for i in range(at, len(nodes)) if not isinstance(nodes[i], Group) and nodes[i].text == "=>"), None)
            if arrow is None:
                return
            pattern, stop = nodes[at:arrow], arrow + 1
            if stop < len(nodes) and is_group(nodes[stop], "{") and not (stop + 1 < len(nodes) and not isinstance(nodes[stop + 1], Group) and nodes[stop + 1].text == "."):
                stop += 1
            else:
                while stop < len(nodes) and not (not isinstance(nodes[stop], Group) and nodes[stop].text == ","):
                    stop += 1
            yield pattern, nodes[arrow + 1:stop]
            at = stop + (1 if stop < len(nodes) and not isinstance(nodes[stop], Group) and nodes[stop].text == "," else 0)

    def value(self, nodes, function, env, code, depth):
        """The ways of an expression, or None if it can't be followed."""
        while nodes and not isinstance(nodes[0], Group) and nodes[0].text in ("return", "&", "*", "mut"):
            nodes = nodes[1:]
        if not nodes or depth > DEEPEST:
            return None
        first, last = nodes[0], nodes[-1]
        if len(nodes) == 1:
            if isinstance(first, Group):
                return self.block(first, function, env, code, depth) if first.mark == "{" else self.value(first.inside, function, env, code, depth)
            if first.kind == "string":
                return [((unquote(first.text),), code)]
            if first.text in env:
                return env[first.text]
            if first.text in self.reader.constants:
                return [((self.reader.constants[first.text],), code)]
            return None
        if is_word(first, "match"):
            body = next((i for i, it in enumerate(nodes) if is_group(it, "{")), None)
            if body is None:
                return None
            found = []
            for pattern, result in self.arms(nodes[body]):
                own = self.variant(function, pattern) or code
                bound = {name: ways for name, ways in env.items() if not any(is_word(it, name) for it in flat(pattern))}
                bound["\0types"] = {**env.get("\0types", {}), **self.types_in(function, pattern)}
                found += self.value(result, function, bound, own, depth) or [((Hole(self.reader.text(function.file, result)),), own)]
            return found[:MOST_WAYS]
        if is_word(first, "if"):
            found, at = [], 0
            while at < len(nodes):
                body = next((i for i in range(at, len(nodes)) if is_group(nodes[i], "{")), None)
                if body is None:
                    break
                own = self.variant(function, nodes[at:body]) if any(is_word(it, "let") for it in nodes[at:body]) else None
                found += self.block(nodes[body], function, env, own or code, depth) or [((Hole("…"),), own or code)]
                at = body + 1
            return found or None
        if is_word(first, "format") and len(nodes) > 2 and nodes[1].text == "!" and isinstance(nodes[2], Group):
            return self.format(nodes[2], function, env, code, depth)
        if is_group(last, "("):
            before = nodes[:-1]
            if len(before) > 2 and is_word(before[-1]) and not isinstance(before[-2], Group) and before[-2].text == ".":
                receiver, name = before[:-2], before[-1].text
                if name in SAME_TEXT:
                    return self.value(receiver, function, env, code, depth)
                # The receiver's type, if its declaration is in sight, says whose method it is.
                known = env.get("\0types", {}).get(receiver[-1].text) if len(receiver) <= 2 and is_word(receiver[-1]) else None
                if known is None and len(receiver) == 1 and is_word(receiver[0]):
                    known = (function.crate, function.owner) if receiver[0].text == "self" else self.reader.named_type(function.file, function.types.get(receiver[0].text), function)
                if known is None:
                    return None
                return self.call(name, [None] + split(last.inside, ","), known, function, env, code, depth)
            if is_word(before[-1]):
                path = [it.text for it in before if is_word(it)]
                if path == ["String", "new"]:
                    return [(("",), code)]
                if path[-1] in WRAPPERS and last.inside:
                    return self.value(split(last.inside, ",")[0], function, env, code, depth)
                return self.call(path[-1], split(last.inside, ","), path[-2] if len(path) > 1 else None, function, env, code, depth)
        if is_word(last) and len(nodes) >= 3 and not isinstance(nodes[-2], Group) and nodes[-2].text == "::" and last.text in self.reader.constants:
            return [((self.reader.constants[last.text],), code)]
        return None

    def block(self, group, function, env, code, depth):
        """A block's value: its last expression, and what an `if` or a `match` before it returns."""
        env, found, tail = dict(env), [], None
        parts = split(group.inside, ";")
        ends_open = bool(group.inside) and not (not isinstance(group.inside[-1], Group) and group.inside[-1].text == ";")
        for n, part in enumerate(parts):
            # `if c { return e; } rest`: a statement that ends in a block needs no `;`.
            while part and is_word(part[0]) and part[0].text in ("if", "for", "while", "match", "use") or part and is_group(part[0], "{") and len(part) > 1:
                stop = next((i for i, it in enumerate(part) if is_group(it, "{")), None)
                if stop is None:
                    break
                while stop + 1 < len(part) and is_word(part[stop + 1], "else"):
                    stop = next((i for i in range(stop + 1, len(part)) if is_group(part[i], "{")), len(part) - 1)
                if stop == len(part) - 1:
                    break
                if is_word(part[0], "if") or is_word(part[0], "match"):
                    found += self.returned(part[:stop + 1], function, env, code, depth)
                part = part[stop + 1:]
            if not part:
                continue
            if is_word(part[0], "let"):
                equal = next((i for i, it in enumerate(part) if not isinstance(it, Group) and it.text == "="), None)
                names = [it.text for it in part[1:equal or 1] if is_word(it) and it.text != "mut"]
                ways = self.value(part[equal + 1:], function, env, code, depth) if equal else None
                if names:
                    env[names[0]] = ways or [((Hole(self.reader.text(function.file, part[equal + 1:]) if equal else names[0]),), code)]
            elif is_word(part[0], "return"):
                found += self.value(part, function, env, code, depth) or [((Hole("…"),), code)]
            elif n == len(parts) - 1 and ends_open:
                tail = self.value(part, function, env, code, depth)
                if found and not tail:
                    tail = [((Hole("…"),), code)]
        return (found + (tail or []))[:MOST_WAYS] or None

    def returned(self, nodes, function, env, code, depth):
        """The texts that an `if` or `match` statement returns early."""
        found = []
        if is_word(nodes[0], "match"):
            for pattern, result in self.arms(nodes[-1]) if is_group(nodes[-1], "{") else ():
                if result and is_word(result[0], "return"):
                    found += self.value(result, function, env, self.variant(function, pattern) or code, depth) or [((Hole("…"),), self.variant(function, pattern) or code)]
            return found
        own = self.variant(function, nodes) or code if any(is_word(it, "let") for it in nodes) else code
        for node in nodes:
            if is_group(node, "{"):
                for part in split(node.inside, ";"):
                    if part and is_word(part[0], "return"):
                        found += self.value(part, function, env, own, depth) or [((Hole("…"),), own)]
        return found

    def call(self, name, given, owner, function, env, code, depth):
        """The ways of a function that returns text, its parameters bound to what is given."""
        known = self.reader.by_name.get(name, [])
        if isinstance(owner, tuple):
            # A type that is re-exported is declared in another crate than the path says.
            typed = [it for it in known if it.owner == owner[1]]
            exact = [it for it in typed if it.crate == owner[0]]
            known, owner = exact or typed or known, None
            if exact or typed:
                owner = ""
        for test in (() if owner == "" else (lambda it: owner and (owner in re.split(r"[/.]", it.file) or owner == it.owner), lambda it: it.file == function.file,
                     lambda it: it.crate == function.crate)):
            near = [it for it in known if test(it)]
            if near:
                known = near
                break
        if len({it.crate for it in known}) > 1:
            return None
        found = []
        for target in known:
            bound = {}
            method = target.params[:1] == ["self"]
            values = given if method or given[:1] != [None] else given[1:]
            if method and given[:1] != [None]:
                values = given
            for parameter, nodes in zip(target.params, values):
                if nodes:
                    ways = self.value(nodes, function, env, None, depth + 1)
                    bound[parameter] = ways or [((Hole(self.reader.text(function.file, nodes)),), None)]
            for pieces, own in self.summary(target, depth):
                own = own or code or f"{target.name}@{target.file}"
                full = [()]
                for piece in pieces:
                    ways = bound.get(piece.parameter) if isinstance(piece, Hole) and piece.parameter else None
                    if ways and len(full) * len(ways) <= MOST_WAYS:
                        full = [a + b for a in full for b, _ in ways]
                    else:
                        full = [a + (piece,) for a in full]
                # A function that only passes a parameter's text on takes that text's code.
                passed = bound.get(pieces[0].parameter) if len(pieces) == 1 and isinstance(pieces[0], Hole) and pieces[0].parameter else None
                found += [(a, (ways_code or own)) for a, ways_code in zip(full, [c for _, c in passed] if passed else [None] * len(full))]
        return found[:MOST_WAYS] or None

    def summary(self, target, depth):
        """The ways of a function with its parameters left as holes; found once, and [] inside itself."""
        key = id(target)
        if key in self.known:
            return self.known[key]
        if key in self.active or depth > DEEPEST:
            return []
        self.active.add(key)
        bound = {name: [((Hole(name, name),), None)] for name in target.params if name not in ("self", "_")}
        found = self.block(target.body, target, bound, None, depth + 1) or []
        self.active.discard(key)
        self.known[key] = list({(tuple(it if isinstance(it, str) else (it.text, it.parameter) for it in pieces), code): (pieces, code) for pieces, code in found}.values())
        return self.known[key]

    def format(self, group, function, env, code, depth):
        """`format!`: its text, with the ways of each argument put in, or a hole."""
        parts = split(group.inside, ",")
        if not parts or len(parts[0]) != 1 or isinstance(parts[0][0], Group) or parts[0][0].kind != "string":
            return None
        named, placed = {}, []
        for part in parts[1:]:
            if len(part) > 2 and is_word(part[0]) and not isinstance(part[1], Group) and part[1].text == "=":
                named[part[0].text] = part[2:]
            else:
                placed.append(part)
        ways, count = [((), code)], 0
        text = unquote(parts[0][0].text).replace("{{", "\1").replace("}}", "\2")
        plain = re.sub(r"\{[^{}]*\}", "", text).removeprefix(PREFIX).strip()
        for literal, inner in re.findall(r"([^{}]+)|\{([^{}]*)\}", text):
            if literal:
                options = [((literal.replace("\1", "{").replace("\2", "}"),), None)]
            else:
                name = inner.split(":")[0].strip()
                if name == "":
                    nodes = placed[count] if count < len(placed) else None
                    count += 1
                elif name.isdigit():
                    nodes = placed[int(name)] if int(name) < len(placed) else None
                else:
                    nodes = named.get(name)
                if nodes is not None:
                    found, shown = self.value(nodes, function, env, None, depth + 1), self.reader.text(function.file, nodes)
                else:
                    found, shown = env.get(name), name
                options = found or [((Hole(shown),), None)]
            if len(ways) * len(options) > MOST_WAYS:
                self.cut.add(f"{function.name}@{function.file}")
                options = [((Hole("…"),), None)]
            # A format with words of its own is what the arm says; one without only passes text on.
            ways = [(a + b, code if plain and code else own if own and "@" not in own else c or own) for a, c in ways for b, own in options]
        return ways


def flat(nodes):
    for node in nodes:
        if isinstance(node, Group):
            yield from flat(node.inside)
        else:
            yield node


# From ways to patterns


def pattern_of(pieces):
    """[text | {"hole", "item"}], up to the first line's end, with neighbours joined."""
    out = []
    for piece in pieces:
        if isinstance(piece, Hole):
            if out and isinstance(out[-1], dict):
                continue
            out.append({"hole": piece.text[:60], "item": piece.item})
            continue
        line, _, rest = piece.partition("\n")
        if out and isinstance(out[-1], str):
            out[-1] += line
        elif line:
            out.append(line)
        if rest or "\n" in piece:
            break
    if out and isinstance(out[0], str) and out[0].startswith(PREFIX):
        out[0] = out[0][len(PREFIX):]
        out = [it for it in out if it != ""]
    if out and isinstance(out[-1], str):
        out[-1] = out[-1].rstrip()
    return out


def is_free(pattern):
    """Whether a pattern has too little text of its own to say anything: no word of three letters."""
    return not re.search(r"[A-Za-z]{3}", " ".join(it for it in pattern if isinstance(it, str)))


def expression(pattern):
    """The pattern as a regular expression over a whole first line. A hole between backticks holds none."""
    out = ""
    for n, piece in enumerate(pattern):
        if isinstance(piece, str):
            out += re.escape(piece)
        elif piece.get("rest"):
            out += r"(.*)"
        else:
            before = pattern[n - 1] if n else ""
            after = pattern[n + 1] if n + 1 < len(pattern) else ""
            quoted = isinstance(before, str) and before.endswith("`") and isinstance(after, str) and after.startswith("`")
            out += r"([^`]+)" if quoted else r"(.+?)"
    return out


def compiler_rows(root):
    """Every pattern of the compiler: from `error: …` texts, `error_about` and `diagnostic`'s messages."""
    folder = os.path.join(root, "compiler")
    reader = Reader(folder, ".rt", lambda file: crate_name(folder, file))
    evaluator = Evaluator(reader)
    rows = []

    def add(ways, function):
        for pieces, code in ways or []:
            rows.append((code or f"{function.name}@{function.file}", pattern_of(pieces), f"compiler/{function.file}", function.line))

    for function in reader.functions:
        if function.name == "error_about":
            add(evaluator.block(function.body, function, {}, None, 0), function)
        for ways in emissions(evaluator, function):
            add(ways, function)
        # An error's wording may be stored as text before it is shown (`Error::Types(message)`), so each
        # function that words the variants of an error enum counts, wherever its text goes next.
        if function.words and "=>" in reader.sources[function.file].text[function.body.at:function.body.end]:
            add([(pieces, code) for pieces, code in evaluator.summary(function, 0) if code and "@" not in code], function)
    return rows, sorted(evaluator.cut), described(reader)


@functools.lru_cache(maxsize=None)
def crate_name(folder, file):
    """The crate a file is in: the last folder above its `src/`."""
    parts = file.split("/")
    return parts[parts.index("src") - 1] if "src" in parts[1:] else parts[0]


def emissions(evaluator, function):
    """The ways of each expression in a function that starts with `error: `, or is the message given to
    `diagnostic`, with the variant of the arm it stands in."""
    reader = evaluator.reader

    def visit(nodes, env, code):
        for group in [it for it in nodes if isinstance(it, Group)]:
            pass
        at = 0
        while at < len(nodes):
            node = nodes[at]
            if is_word(node, "match"):
                body = next((i for i in range(at, len(nodes)) if is_group(nodes[i], "{")), None)
                if body is not None:
                    yield from visit(nodes[at + 1:body], env, code)
                    for pattern, result in evaluator.arms(nodes[body]):
                        inner = {**env, "\0types": {**env.get("\0types", {}), **evaluator.types_in(function, pattern)}}
                        yield from visit(result, inner, evaluator.variant(function, pattern) or code)
                    at = body + 1
                    continue
            if is_word(node, "let"):
                stop = next((i for i in range(at, len(nodes)) if not isinstance(nodes[i], Group) and nodes[i].text == ";"), len(nodes))
                equal = next((i for i in range(at, stop) if not isinstance(nodes[i], Group) and nodes[i].text == "="), None)
                names = [it.text for it in nodes[at + 1:equal or at + 1] if is_word(it) and it.text != "mut"]
                if equal and names and not (at and is_word(nodes[at - 1], "if")):
                    ways = evaluator.value(nodes[equal + 1:stop], function, env, code, 1)
                    if ways:
                        env = {**env, names[0]: ways}
            if is_word(node, "format") and at + 2 < len(nodes) and isinstance(nodes[at + 2], Group):
                inside = nodes[at + 2].inside
                if inside and not isinstance(inside[0], Group) and inside[0].kind == "string" and unquote(inside[0].text).startswith(PREFIX):
                    yield evaluator.format(nodes[at + 2], function, env, code, 0)
                    at += 3
                    continue
            if not isinstance(node, Group) and node.kind == "string" and '"' in node.text and unquote(node.text).startswith(PREFIX):
                yield [((unquote(node.text),), code)]
            if is_word(node, "diagnostic") and at + 1 < len(nodes) and is_group(nodes[at + 1], "(") and not (at and is_word(nodes[at - 1], "fn")):
                given = split(nodes[at + 1].inside, ",")
                if given:
                    yield evaluator.value(given[-1], function, env, code, 0) or [((Hole(reader.text(function.file, given[-1])),), code)]
                at += 2
                continue
            if is_group(node, "(") and at > 2 and is_word(nodes[at - 1]) and is_word(nodes[at - 3]):
                # A text put into a variant that holds a `String`, such as `Error::Types(format!(..))`, is shown later.
                known = reader.enums.get(reader.named_type(function.file, nodes[at - 3].text, function))
                fields = known["variants"].get(nodes[at - 1].text, []) if known else []
                for part, declared in zip(split(node.inside, ","), fields):
                    if declared == "String":
                        own = code or evaluator.variant(function, nodes[max(at - 5, 0):at])
                        ways = evaluator.value(part, function, env, own, 1)
                        if ways:
                            yield [(pieces, found if found and "@" not in found else own) for pieces, found in ways]
            if isinstance(node, Group):
                yield from visit(node.inside, env, code)
            at += 1

    yield from visit(function.body.inside, {}, None)


def prover_rows(root):
    """AnTT's findings (`antt/crates/**/*.rs`), which the compiler prints as they are.

    The elaborator words a finding with chains of calls such as `to.words("…").quoted(name).term(t)`,
    some under a condition. Each chain is one pattern, open at its end, since details may follow; its
    code is the finding's variant, or the type that words itself where there is no variant.
    """
    folder = os.path.join(root, "..", "antt", "crates")
    reader = Reader(folder, ".rs", lambda file: "antt")
    evaluator = Evaluator(reader, every=True)
    rows = []
    for function in reader.functions:
        if function.name != "word" or len(function.params) != 2:
            continue

        def visit(nodes, code):
            for pieces in chains(evaluator, function, nodes, function.params[1], code):
                rows.append((code, pattern_of(pieces), f"../antt/crates/{function.file}", function.line))
            at = 0
            while at < len(nodes):
                if is_word(nodes[at], "match"):
                    body = next((i for i in range(at, len(nodes)) if is_group(nodes[i], "{")), None)
                    if body is not None:
                        for pattern, result in evaluator.arms(nodes[body]):
                            inside = result[0].inside if len(result) == 1 and is_group(result[0], "{") else result
                            visit(inside, evaluator.variant(function, pattern) or code)
                        at = body + 1
                        continue
                if isinstance(nodes[at], Group):
                    visit(nodes[at].inside, code)
                at += 1

        visit(function.body.inside, f"antt::{function.owner}")
    return rows, described(reader)


def described(reader):
    """{code: what its variant's own `///` comment says}: the first sentence that stands alone."""
    found = {}
    for file, source in sorted(reader.sources.items()):
        starts = [(it.start(), it.group(1)) for it in re.finditer(r"\benum\s+(\w+)", source.text)]
        for it in re.finditer(r"((?:^[ \t]*///[^\n]*\n)+)(?:^[ \t]*#\[[^\n]*\n)*^[ \t]*([A-Z]\w*)\s*[=,({]", source.text, re.M):
            enum = next((name for at, name in reversed(starts) if at < it.start()), None)
            words = " ".join(re.sub(r"^[ \t]*///", "", line).strip() for line in it.group(1).splitlines())
            sentence = re.match(r"(.+?[.!?:])(?=\s+[A-Z`(]|\s*$)", words)
            text = (sentence.group(1) if sentence else words).strip().rstrip(":")
            if enum and text:
                found.setdefault(f"{reader.crate_of(file)}::{enum}::{it.group(2)}", text)
    return found


def chains(evaluator, function, nodes, to, code):
    """The runs of `to.words(..)…;` statements in one block, as pieces; `to.advice()` starts a new one."""
    reader, now = evaluator.reader, []
    for part in split(nodes, ";") + [[]]:
        # `if c { .. } to.words(..)`: what follows a block in the same statement starts after it.
        last = max((i for i, it in enumerate(part) if is_group(it, "{")), default=-1)
        if last >= 0:
            if now:
                yield now + [Hole("…")]
            now, part = [], part[last + 1:]
        if len(part) == 2 and is_word(part[0]) and is_group(part[1], "("):
            # A helper that writes one argument, such as `ticked(to, field)`: its own text isn't followed.
            given = split(part[1].inside, ",")
            if given and is_word(given[0][0], to) and len(given) == 2:
                now.append(field_hole(reader, function, given[1], code))
                continue
        if not part or not is_word(part[0], to):
            if now:
                yield now + [Hole("…")]
            now = []
            continue
        for n, node in enumerate(part):
            if not is_group(node, "(") or not is_word(part[n - 1]):
                continue
            name = part[n - 1].text
            if name == "advice":
                if now:
                    yield now + [Hole("…")]
                now = []
            elif name == "words" and len(node.inside) == 1 and not isinstance(node.inside[0], Group) and node.inside[0].kind == "string":
                now.append(unquote(node.inside[0].text))
            elif name == "words" and not now and evaluator.value(node.inside, function, {}, None, 1):
                # `to.words(match self { A => "…", B => "…" })`: each text opens a chain of its own.
                for pieces, _ in evaluator.value(node.inside, function, {}, None, 1):
                    yield list(pieces) + [Hole("…")]
                now.append(Hole("…"))
            elif node.inside:
                now.append(field_hole(reader, function, node.inside, code))


def field_hole(reader, function, nodes, code):
    """A hole for a finding's field; its declared type says whether it is a name (`record: NamedItem`)."""
    text = reader.text(function.file, nodes)
    hole = Hole(text)
    found = re.search(rf"\b{re.escape(code.split('::')[-1])}\b[^\n{{}}]*\{{([^}}]*)\}}", reader.sources[function.file].text)
    if found and re.search(rf"\b{re.escape(text.lstrip('&*'))}\s*:\s*NamedItem\b", found.group(1)):
        hole.named = True
    return hole


# The table


def pinned_commit(root):
    """The clone's commit, read from its files: a shallow fetch leaves no branch."""
    folder = os.path.join(root, "..", ".git")
    for name in ("shallow", "FETCH_HEAD", "HEAD"):
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as file:
                found = re.match(r"[0-9a-f]{40}", file.read())
        except OSError:
            continue
        if found:
            return found.group()
    return None


def make_table(root):
    # Two separate readings of the source, side by side.
    with ProcessPoolExecutor(2) as pool:
        first, second = pool.submit(compiler_rows, root), pool.submit(prover_rows, root)
        (compiler, cut, words), (prover, more) = first.result(), second.result()
    rows, free = {}, {}
    for source, found in (("compiler", compiler), ("prover", prover)):
        for code, pattern, file, line in found:
            if not pattern:
                continue
            if source == "prover" and not (isinstance(pattern[0], str) and len(re.findall(r"[A-Za-z]{2,}", pattern[0])) > 1):
                # A fragment that starts with a hole, or with one word, would fit too much.
                free.setdefault((code, file), {"code": code, "file": file, "line": line, "from": source})
                continue
            if is_free(pattern):
                free.setdefault((code, file), {"code": code, "file": file, "line": line, "from": source})
                continue
            if source == "prover" and isinstance(pattern[-1], dict):
                # A finding's advice and details follow, so the line's rest is open; it may be empty.
                pattern[-1] = {"hole": "…", "item": False, "rest": True} if pattern[-1]["hole"] == "…" else {**pattern[-1], "rest": True}
            key = (code, json.dumps([it if isinstance(it, str) else {"item": it["item"], "rest": it.get("rest", False)} for it in pattern], ensure_ascii=False))
            rows.setdefault(key, {"code": code, "pattern": pattern, "file": file, "line": line, "from": source})
    covered = {code for code, _ in rows}
    words = {code: text for code, text in {**more, **words}.items() if code in covered}
    listed = sorted((it for it in free.values() if it["code"] not in covered), key=lambda it: (it["code"], it["file"]))
    return {"format": FORMAT, "commit": pinned_commit(root), "patterns": [rows[key] for key in sorted(rows)], "free": listed, "cut": cut, "docs": words}


class Catalog:
    """The table, ready to match an error's first line."""

    def __init__(self, table=None):
        if table is None:
            with open(TABLE, encoding="utf-8") as file:
                table = json.load(file)
        self.commit, self.rows, self.docs = table["commit"], table["patterns"], table["docs"]
        self.compiled = [(re.compile(expression(it["pattern"])), it) for it in self.rows]
        # The longest literal of each pattern: a line without it can't match.
        self.keys = [max((it for it in row["pattern"] if isinstance(it, str)), key=len) for row in self.rows]

    def matches(self, message):
        """The patterns that a message (a first line, without `error: `) fits, those with most text first."""
        message = message.strip()
        found = []
        for (compiled, row), key in zip(self.compiled, self.keys):
            if key.strip() in message:
                match = compiled.fullmatch(message)
                if match:
                    found.append((row, match))
        weight = {id(row): sum(len(it) for it in row["pattern"] if isinstance(it, str)) for row, _ in found}
        return sorted(found, key=lambda it: (-weight[id(it[0])], it[0]["code"]))

    def codes(self, message):
        """The distinct codes whose text fits best: a pattern with less text that also fits is dropped."""
        found = self.matches(message)
        best = [it for it in found if text_size(it[0]) == text_size(found[0][0])] if found else []
        return list(dict.fromkeys(row["code"] for row, _ in best)), best

    def classify(self, message):
        """{"code", "names"} of an error's first line; `unclassified` when no pattern or several fit."""
        codes, best = self.codes(message)
        if len(codes) != 1:
            return {"code": "unclassified", "names": [], "candidates": codes}
        row, match = best[0]
        holes = [it for it in row["pattern"] if isinstance(it, dict)]
        names = [text.strip("`") for it, text in zip(holes, match.groups()) if it["item"]]
        return {"code": codes[0], "names": names, "candidates": codes}


def text_size(row):
    return sum(len(it) for it in row["pattern"] if isinstance(it, str))


def measure(root, table):
    """How many `error:` lines of the repo's `.stderr` files fit exactly one code, none or several."""
    catalog, counts, none, several = Catalog(table), {"one": 0, "none": 0, "several": 0}, {}, {}
    files = sorted(glob.glob(os.path.join(root, "**", "*.stderr"), recursive=True))
    lines, loose = 0, 0
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as file:
            for line in file.read().splitlines():
                if not line.startswith("error:"):
                    continue
                lines += 1
                message = line[len("error:"):].strip()
                codes, _ = catalog.codes(message)
                loose += len({row["code"] for row, _ in catalog.matches(message)}) > 1
                kind = "one" if len(codes) == 1 else "several" if codes else "none"
                counts[kind] += 1
                if kind == "none":
                    none[message] = none.get(message, 0) + 1
                if kind == "several":
                    several[(message, tuple(codes))] = several.get((message, tuple(codes)), 0) + 1
    return {"files": len(files), "lines": lines, **counts, "several_before_longest_text_wins": loose,
            "unmatched": sorted(none.items(), key=lambda it: (-it[1], it[0])),
            "ambiguous": sorted(([m, list(c), n] for (m, c), n in several.items()), key=lambda it: (-it[2], it[0]))}


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v catalog", description=__doc__.split("\n")[0])
    options.add_argument("rattle", metavar="RATTLE", help="Rattle's `rattle/` folder in the pinned clone; read as data")
    options.add_argument("--out", default=TABLE)
    options.add_argument("--measure", action="store_true", help="match the written table to the repo's .stderr files, and write nothing")
    given = options.parse_args(arguments)
    if given.measure:
        with open(given.out, encoding="utf-8") as file:
            table = json.load(file)
        print(json.dumps(measure(given.rattle, table), ensure_ascii=False, indent=1))
        return 0
    table = make_table(given.rattle)
    with open(given.out, "w", encoding="utf-8", newline="\n") as file:
        file.write('{"format": ' + json.dumps(table["format"]) + ', "commit": ' + json.dumps(table["commit"]) + ',\n"cut": ' + json.dumps(table["cut"]) + ',\n"patterns": [\n')
        file.write(",\n".join(json.dumps(it, ensure_ascii=False, sort_keys=True) for it in table["patterns"]))
        file.write('\n],\n"free": [\n' + ",\n".join(json.dumps(it, ensure_ascii=False, sort_keys=True) for it in table["free"]) + '\n],\n"docs": ' + json.dumps(table["docs"], ensure_ascii=False, sort_keys=True, indent=0) + "}\n")
    print(f"{given.out}: {len(table['patterns'])} patterns of {len({it['code'] for it in table['patterns']})} codes, {len(table['free'])} codes built freely, commit {table['commit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
