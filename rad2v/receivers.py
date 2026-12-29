"""The type of what a method is called on, where the source itself says it (P8a, Part D).

A type is known only from what is written: a parameter, a `let` with a type or with a value whose type is known, a
field of a struct, a cast, a literal with its suffix, and what a function of one known type returns. Everything else,
such as a literal with no suffix, a branch's value or a closure's parameter, is unknown (None), and so is
all that is built on it. A name bound by any pattern that this reader doesn't follow hides the older name.

Types are tuples: ("name", crate, "Vec", (types..)), ("ref", type), ("mut", type), ("slice", type), ("array", type),
("tuple", (types..)), ("range", type). A crate is None for a built-in type.

`method` then finds the one function that such a call means, in the order that Rattle's compiler looks. More than one, or a trait's provided method that could come first, leaves the call ambiguous.
"""

import re

from .control import ARITHMETIC
from .lexer import KEYWORDS, ScanError, antt_end
from .parser import FileParser, Scope, ends_value

INTEGERS = frozenset("u8 u16 u32 u64 u128 usize i8 i16 i32 i64 i128 isize".split())
FLOATS = frozenset(["f32", "f64"])
PRIMITIVES = INTEGERS | FLOATS | {"bool", "char", "str"}
_OPEN = {"(": ")", "[": "]", "{": "}"}
_COMPARE = frozenset(["||", "&&", "==", "!=", "<", ">", "<=", ">="])
_LEVELS = (("|",), ("^",), ("&",), ("<<", ">>"), ("+", "-"), ("*", "/", "%"))
MOST_STEPS = 6
UNKNOWN = ("unknown",)  # A bound name whose type isn't known.


def primitive(name):
    return ("name", None, name, ())


def bare(found):
    while found and found[0] in ("ref", "mut"):
        found = found[1]
    return found


class Receivers:
    def __init__(self, metrics):
        self.metrics, self.extraction = metrics, metrics.extraction
        self.parsed, self.fields, self.values, self.subjects = metrics.extraction.parsed_items, {}, {}, {}
        self.by_name = {}
        for (_, name), found in metrics.methods.items():
            self.by_name.setdefault(name, []).extend(found)
        self.impls = {}  # {trait's name: the headers of its impls}
        for it in self.extraction.facts["items"]:
            if it["kind"] == "impl" and it["trait"]:
                self.impls.setdefault(last(it["trait"]), []).append(it)

    # Types as written

    def read(self, tokens, item, generics=(), subject=None):
        """The type that these tokens write, in `item`'s module; a generic parameter is ("param", name)."""
        found, at = self._read(tokens, 0, item, generics, subject)
        return found if at == len(tokens) else None

    def _read(self, tokens, at, item, generics, subject):
        if at >= len(tokens):
            return None, at
        text = tokens[at].text
        if text in ("&", "&&"):
            at, kind = at + 1, "ref"
            while at < len(tokens) and (tokens[at].kind == "life" or tokens[at].text == "mut"):
                kind = "mut" if tokens[at].text == "mut" else kind
                at += 1
            inner, at = self._read(tokens, at, item, generics, subject)
            inner = (kind, inner) if inner else None
            return ("ref", inner) if text == "&&" and inner else inner, at
        if text == "[":
            end = past(tokens, at)
            parts = split(tokens, at + 1, end - 1, ";")
            inner = self.read(tokens[parts[0][0]:parts[0][1]], item, generics, subject)
            return ("array" if len(parts) == 2 else "slice", inner), end
        if text == "(":
            end = past(tokens, at)
            parts = [it for it in split(tokens, at + 1, end - 1, ",") if it[0] < it[1]]
            kinds = [self.read(tokens[a:b], item, generics, subject) for a, b in parts]
            if len(kinds) == 1 and tokens[end - 2].text != ",":
                return kinds[0], end
            return ("tuple", tuple(kinds)), end
        if tokens[at].kind != "word" or text in ("dyn", "impl", "fn", "unsafe", "extern", "for", "const"):
            return None, len(tokens)
        path, arguments = [text], []
        at += 1
        while at < len(tokens):
            if tokens[at].text == "::" and at + 1 < len(tokens) and tokens[at + 1].kind == "word":
                path.append(tokens[at + 1].text)
                at += 2
            elif tokens[at].text == "<" or tokens[at].text == "::" and at + 1 < len(tokens) and tokens[at + 1].text == "<":
                at += tokens[at].text == "::"
                end = angles(tokens, at)
                if end is None:
                    return None, len(tokens)
                for a, b in split(tokens, at + 1, end - 1, ","):
                    if a < b and tokens[a].kind != "life":
                        arguments.append(self.read(tokens[a:b], item, generics, subject))
                at = end
            else:
                break
        return self.named(path, tuple(arguments), item, generics, subject), at

    def named(self, path, arguments, item, generics, subject):
        name = path[-1]
        if len(path) == 1:
            if name == "Self":
                return subject
            if name in generics:
                return ("param", name)
            if name in PRIMITIVES:
                return primitive(name)
        elif path[0] == "Self" or path[0] in generics:
            return None
        crates = [it for it in self.metrics.crates_of_type(item, path, name) if name in self.metrics.type_names.get(it, ()) or name in self.extraction.aliases.get(it, {})]
        kinds = self.extraction.structs.get((crates[0], name), []) + self.extraction.enums.get((crates[0], name), []) if len(crates) == 1 else []
        if len(crates) != 1 or len(kinds) > 1:
            return None  # Two types of one name.
        alias = self.extraction.aliases.get(crates[0], {}).get(name)
        if alias:
            if len(alias) != 1 or arguments or not alias[0].lstrip().startswith("="):
                return None
            home = {**item, "crate": crates[0]}
            text = alias[0].lstrip()[1:]
            return None if re.search(rf"\b{name}\b", text) else self.read(lexed(text), home)
        if name in ("RefSlice", "MutSlice") and crates[0] in self.metrics.library and arguments:
            return ("ref" if name == "RefSlice" else "mut", ("slice", arguments[-1]))  # What `&[T]` and `&mut [T]` are.
        return ("name", crates[0], name, arguments)

    def subject(self, item):
        """(type, generic names) of the impl that a method is in."""
        found = self.subjects.get(item["id"])
        if found is None:
            container = (self.parsed.get(item["id"]) or (None, {}))[1].get("container") or {}
            generics = names_of(container.get("generics", ""))
            text = container.get("subject", "")
            found = self.subjects[item["id"]] = (self.read(lexed(text), item, generics) if text else None, generics)
        return found

    def unify(self, pattern, given, bound):
        """Whether an impl's type covers a given one. What isn't known inside the given type fits anything."""
        if pattern is None:
            return False
        if pattern[0] == "param":
            if given and given[0] == "slice":
                return False  # `[T]` isn't a type in Rattle, so no parameter stands for it.
            if bound.get(pattern[1]) is None:
                bound[pattern[1]] = given
            return True
        if given is None:
            return True
        if pattern[0] != given[0]:
            return False
        if pattern[0] == "name":
            return pattern[1:3] == given[1:3] and all(self.unify(a, b, bound) for a, b in zip(pattern[3], given[3]))
        if pattern[0] == "tuple":
            return len(pattern[1]) == len(given[1]) and all(self.unify(a, b, bound) for a, b in zip(pattern[1], given[1]))
        return self.unify(pattern[1], given[1], bound)

    def fill(self, found, bound):
        if found is None:
            return None
        if found[0] == "param":
            return bound.get(found[1])
        if found[0] == "name":
            return found[:3] + (tuple(self.fill(it, bound) for it in found[3]),)
        if found[0] == "tuple":
            return ("tuple", tuple(self.fill(it, bound) for it in found[1]))
        inner = self.fill(found[1], bound)
        return (found[0], inner) if inner or found[0] not in ("ref", "mut") else None

    # Methods

    @staticmethod
    def takes_self(item):
        """"value", "ref", "mut", "other" (`self: Box<Self>`) or None for how a function takes `self`."""
        first = item["parameters"].strip().lstrip("(").strip()
        found = re.match(r"&\s*(?:'\w+\s+)?(mut\s+)?self\b(?!\s*:)", first)
        if found:
            return "mut" if found.group(1) else "ref"
        found = re.match(r"(?:mut\s+)?self\b\s*(:?)", first)
        return None if not found else "other" if found.group(1) else "value"

    def for_dialect(self, item):
        """Whether a function is the library's second version, with checks or without laws, that only the Rust
        dialect sees: `is_checked_version` in the compiler's `resolve/src/definitions.rt`."""
        if item["crate"] not in self.metrics.library:
            return False
        container = (self.parsed.get(item["id"]) or (None, {}))[1].get("container") or {}
        return (item["module"] + "::").startswith("lang::rust::") or any("rust_" in it and it.startswith("lang") for it in container.get("attributes", ()))

    def named_so(self, caller, name):
        crates = set(self.metrics.below[caller["crate"]]) | self.metrics.library
        others = self.extraction.not_default()
        return [it for it in self.by_name.get(name, []) if it["crate"] in crates and it["crate"] not in others
                and (caller["dialect"] == "rust" or not self.for_dialect(it))]

    def may_be(self, impl, given):
        """Whether an impl may be for a type. One whose own type isn't read is, if its last word names the type."""
        subject = self.subject(impl)[0]
        if subject is None:
            return given[0] == "name" and last(impl["subject"]) == given[2]
        return self.unify(subject, given, {})

    def probe(self, near, subject, takes):
        """(functions, bound) that take `self` in one of these ways on this type: its own before its traits'; or None."""
        own, theirs = [], []
        for it in near:
            if it["container_kind"] == "impl" and self.takes_self(it) in takes:
                bound = {}
                if self.unify(self.subject(it)[0], subject, bound):
                    (theirs if it["trait"] else own).append((it, bound))
        if own:
            # In the Rust dialect, a second version hides the first of the same type.
            own = [it for it in own if self.for_dialect(it[0])] or own
            return [it for it, _ in own], own[0][1]
        if any(bare(self.subject(it)[0])[0] == "param" for it, _ in theirs):
            return [], {}  # `impl<I: Iterator> Iterator for &mut I`: whether the type meets the bound isn't read.
        done = {last(it["trait"]) for it, _ in theirs}
        provided = [it for it in near if it["container_kind"] == "trait" and it["has_body"] and it["container"] not in done and self.takes_self(it) in takes
                    and any(self.may_be(have, subject) for have in self.impls.get(it["container"], []))]
        if provided:
            return [], {}  # A trait's provided method may come here: the type may have the trait.
        return ([it for it, _ in theirs], theirs[0][1]) if theirs else None

    def method(self, caller, given, name):
        """(functions, bound): what `given.name(..)` may mean, one function when it is sure. The order is the one of
        the compiler's `typeck/src/checker/methods/search.rt`: a reference's target by that reference, then each
        type by value, then borrowed, then the slice that an array or a `Vec` lends, shared before unique."""
        near = [it for it in self.named_so(caller, name) if self.takes_self(it)]
        for it in near:
            if self.takes_self(it) == "other" and it["container_kind"] == "impl" and self.unify(self.subject(it)[0], bare(given), {}):
                return [], {}
        step = given
        for _ in range(MOST_STEPS):
            if step is None or step[0] in ("param", "range", "unknown"):
                return [], {}
            if step[0] in ("ref", "mut") and step[1][0] == "slice":
                for lent in dict.fromkeys([step, ("ref", step[1])]):
                    for takes in (("value",), ("ref",), ("mut",)):
                        found = self.probe(near, lent, takes)
                        if found:
                            return found
                return [], {}
            if step[0] in ("ref", "mut"):
                found = self.probe(near, step[1], ("ref",) if step[0] == "ref" else ("mut", "ref")) or self.probe(near, step, ("value",))
                if found:
                    return found
                step = step[1]
                continue
            for takes in (("value",), ("ref",), ("mut",)):
                found = self.probe(near, step, takes)
                if found:
                    return found
            if step[0] == "array":
                step = ("mut", ("slice", step[1]))
                return self.probe(near, ("ref", step[1]), ("value",)) or self.probe(near, step, ("value",)) or ([], {})
            elif step[0] == "slice":  # A place of a slice, as `a[1..]` is, lends itself.
                return self.probe(near, ("ref", step), ("value",)) or self.probe(near, ("mut", step), ("value",)) or ([], {})
            elif step[0] == "name" and step[2] == "Vec" and step[1] in self.metrics.library:
                # `DerefSlice` and `DerefSliceMut` of `Vec`: one of the two slices has the method, or it is unsure.
                inner = ("slice", step[3][0] if step[3] else None)
                found = [it for it in (self.probe(near, (kind, inner), ("value",)) for kind in ("ref", "mut")) if it]
                return found[0] if len(found) == 1 else ([], {})
            return [], {}
        return [], {}

    def function(self, caller, given, name):
        """The functions `name` of a built-in type's own impls, as `u64::from_le_bytes` names one."""
        return [it for it in self.named_so(caller, name)
                if it["container_kind"] == "impl" and not it["trait"] and self.unify(self.subject(it)[0], given, {})], {}

    def returned(self, item, bound, arguments=(), via_self=None):
        """What a function returns, with what is known of its impl's and its own generic parameters."""
        parser, parsed = self.parsed.get(item["id"], (None, None))
        if not parsed or not item["result"] or "async" in item["modifiers"]:
            return ("tuple", ()) if parsed and not item["result"] else None
        subject, outer = self.subject(item) if item["container_kind"] == "impl" else (None, ())
        generics = tuple(outer) + tuple(names_of(item["generics"]))
        bound = dict(bound)
        parameters = [it for it in split_text(item["parameters"]) if not re.match(r"(?:&\s*(?:'\w+\s+)?)?(?:mut\s+)?self\b", it)]
        if len(parameters) == len(arguments):
            for text, given in zip(parameters, arguments):
                written = self.read(lexed(text.partition(":")[2]), item, generics, subject)
                if written and given:
                    self.unify(written, given, bound)
        return self.fill(self.read(lexed(re.sub(r"^\s*->", "", item["result"])), item, generics, subject), bound)

    # Fields and values

    def field(self, given, name):
        given = bare(given)
        if not given:
            return None
        if given[0] == "tuple":
            return given[1][int(name)] if name.isdigit() and int(name) < len(given[1]) else None
        if given[0] != "name" or given[1] is None:
            return None
        key = given[1:3]
        if key not in self.fields:
            self.fields[key] = self.read_fields(*key)
        generics, fields = self.fields[key]
        return self.fill(fields.get(name), dict(zip(generics, given[3])))

    def read_fields(self, crate, name):
        rows = [it for it in self.extraction.structs.get((crate, name), [])]
        if len(rows) != 1:
            return (), {}
        row = rows[0]
        parser, it = self.parsed[row["id"]]
        generics = names_of(parser.text[parser.text.index(name, it["start"]) + len(name):it["header_end"]])
        opener, fields = parser.at(it["header_end"]), {}
        if opener.text not in ("{", "("):
            return generics, {}
        try:
            tokens, at = [], opener.end
            while True:
                token = parser.at(at)
                if token.text == "ghost":
                    at = parser.ghost_text(token, Scope([], []), "field", "")
                    continue
                if token.kind == "end":
                    return generics, {}
                tokens.append(token)
                if token.text == _OPEN[opener.text] and past([opener] + tokens, 0) == len(tokens) + 1:
                    break
                at = token.end
        except (ScanError, IndexError):
            return generics, {}
        for number, (a, b) in enumerate(split(tokens, 0, len(tokens) - 1, ",")):
            while a < b and tokens[a].text == "#":
                a = past(tokens, a + 1)
            if a < b and tokens[a].text == "pub":
                a = past(tokens, a + 1) if a + 1 < b and tokens[a + 1].text == "(" and opener.text == "{" else a + 1
            if opener.text == "{" and a + 1 < b and tokens[a + 1].text == ":":
                fields[tokens[a].text] = self.read(tokens[a + 2:b], row, generics)
            elif opener.text == "(" and a < b:
                fields[str(number)] = self.read(tokens[a:b], row, generics)
        return generics, fields

    def value(self, caller, path):
        """The type that a `const` or `static` declares."""
        module = caller["module"].split("::") if caller["module"] else []
        uses = self.extraction.uses.get((caller["crate"], tuple(module)), {})
        full = list(uses[path[0]]) + path[1:] if path[0] in uses else module + path
        if full and full[0] == "crate":
            full = full[1:]
        rows = self.extraction.constants.get((caller["crate"], "-".join(full)), [])
        if len(rows) != 1:
            return None
        parser, it = self.parsed[rows[0]["id"]]
        text = parser.text[it["start"]:it["header_end"]]
        return self.read(lexed(re.sub(r"^.*?\b" + re.escape(rows[0]["name"]) + r"\s*:", "", text, count=1, flags=re.S)), rows[0])

    # Bodies

    def operands(self, item):
        """{offset of an arithmetic operator: the type of what is directly before it, or None}, as in `of`."""
        parser, it = self.parsed.get(item["id"], (None, None))
        if not parser or not it["has_body"]:
            return {}
        walk = Walk(self, item, parser, it)
        walk.operators = {}
        try:
            walk.run()
        except (ScanError, IndexError, RecursionError):
            pass
        return {parser.source.byte(at): given for at, given in walk.operators.items()}

    def of(self, item):
        """{offset of the method's name: its receiver's type} for the calls in a function's own body."""
        parser, it = self.parsed.get(item["id"], (None, None))
        if not parser or not it["has_body"]:
            return {}
        walk = Walk(self, item, parser, it)
        try:
            walk.run()
        except (ScanError, IndexError, RecursionError):
            pass  # What was typed before stays: each type stands on the text before it.
        return {parser.source.byte(at): given for at, given in walk.found.items() if given}


class Walk:
    """One function's body, from its first token to its last, with the types of the names in scope."""

    operators = None  # A dict, when the operands' types are asked for.

    def __init__(self, types, item, parser, it):
        self.types, self.item, self.it = types, item, it
        self.parser = FileParser(parser.text, Scope([], []))  # Its own, since passing over an inner item records it.
        self.subject, outer = types.subject(item) if item["container_kind"] == "impl" else (None, ())
        self.generics = tuple(outer) + tuple(names_of(item["generics"]))
        self.scopes, self.tokens, self.found, self.waiting = [{}], [], {}, []
        for text in split_text(item["parameters"]):
            own = re.match(r"(&\s*(?:'\w+\s+)?(?:mut\s+)?|mut\s+)?self\b(?!\s*:)", text)
            if own and self.subject:
                how = own.group(1) or ""
                self.bind("self", ("mut" if "mut" in how else "ref", self.subject) if how.startswith("&") else self.subject)
                continue
            tokens = lexed(text)
            colon = next((i for i, token in enumerate(tokens) if token.text == ":"), len(tokens))
            self.pattern(tokens[:colon], types.read(tokens[colon + 1:], item, self.generics, self.subject))

    def bind(self, name, found):
        self.scopes[-1][name] = found or UNKNOWN

    def pattern(self, tokens, given):
        """Binds a pattern's names: the types of `x`, `(a, b)`, `&x` and `Some(x)`; each other name is unknown."""
        tokens = [it for it in tokens if it.text not in ("mut", "ref")] if not any(it.text == "ref" for it in tokens) else tokens
        if len(tokens) == 1 and tokens[0].kind == "word":
            self.bind(tokens[0].text, given)
            return
        if tokens and tokens[0].text == "&" and given and given[0] in ("ref", "mut"):
            self.pattern(tokens[1:], given[1])
            return
        if tokens and tokens[0].text == "(" and given and given[0] == "tuple" and past(tokens, 0) == len(tokens):
            parts = [it for it in split(tokens, 1, len(tokens) - 1, ",") if it[0] < it[1]]
            if len(parts) == len(given[1]) and not any(tokens[a].text == ".." for a, _ in parts):
                for (a, b), inner in zip(parts, given[1]):
                    self.pattern(tokens[a:b], inner)
                return
        if len(tokens) > 3 and tokens[0].text in ("Some", "Ok", "Err") and tokens[1].text == "(" and past(tokens, 1) == len(tokens):
            wanted = {"Some": ("Option", 0), "Ok": ("Result", 0), "Err": ("Result", 1)}[tokens[0].text]
            inner = given[3][wanted[1]] if given and given[0] == "name" and given[2] == wanted[0] and len(given[3]) > wanted[1] else None
            self.pattern(tokens[2:-1], inner)
            return
        for token in tokens:
            if token.kind == "word" and token.text not in KEYWORDS:
                self.bind(token.text, None)

    def look(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return None if scope[name] == UNKNOWN else scope[name], True
        return None, False

    def run(self):
        parser, opener = self.parser, None
        opener = parser.at(self.it["header_end"])
        while opener.text != "{":
            if opener.kind == "end" or opener.start > self.it["end"]:
                return
            _, at = parser.clauses(opener.start)
            following = parser.at(at)
            opener = following if following.start != opener.start else parser.after(opener)
        position, previous, depth = opener.end, None, 0
        self.lets = []  # (depth, pattern's tokens, type's tokens, index of the value's first token)
        while True:
            token = parser.at(position)
            if token.kind == "end":
                return
            text, starts = token.text, previous is None or previous.text in ("{", "}", ";")
            if token.kind == "punct":
                if text == "#" and parser.after(token).text == "[":
                    _, position = parser.attributes(position)
                    if parser.at_item(parser.at(position)):
                        position = parser.item(position, Scope([], []))
                    previous = None
                    continue
                if text in ("|", "||") and not ends_value(previous):
                    end = parser.closure(token, Scope([], []))
                    if end:
                        self.tokens.append(token)
                        position, previous = end, None
                        self.tokens.append(parser.at(end - 1))
                        continue
                    if text == "|":
                        names, at = [], parser.after(token)
                        while at.text != "|" and at.kind != "end":
                            names.append(at)
                            at = parser.after(at)
                        for name in names:
                            if name.kind == "word" and name.text not in KEYWORDS:
                                self.bind(name.text, None)
                        self.tokens += [token] + names + [at]
                        previous, position = None, at.end
                        continue
                if self.operators is not None and text.rstrip("=") in ARITHMETIC and ends_value(previous):
                    try:
                        self.operators[token.start] = bare(self.typed(self.start_of(len(self.tokens)), len(self.tokens)))
                    except IndexError:
                        pass
                if text in _OPEN:
                    depth += 1
                    if text == "{":
                        self.scopes.append({})
                        for _, names, given in [it for it in self.waiting if it[0] == token.start]:
                            self.pattern(names, given)
                        self.waiting = [it for it in self.waiting if it[0] != token.start]
                elif text in _OPEN.values():
                    if depth == 0:
                        return
                    depth -= 1
                    if text == "}":
                        self.scopes.pop()
                elif text == "=>":
                    begun = len(self.tokens)
                    while begun and not (self.tokens[begun - 1].text in ("{", "}", ",") and self.level(begun - 1)):
                        begun -= 1
                    self.pattern([it for it in self.tokens[begun:]], None)
                elif text == ";" and self.lets and self.lets[-1][0] == depth:
                    _, names, kind, first = self.lets.pop()
                    end = next((it for it in range(first + 1, len(self.tokens)) if self.tokens[it].text == "else" and self.level(it) and self.tokens[first].text != "if"), len(self.tokens))
                    given = self.types.read(kind, self.item, self.generics, self.subject) if kind else self.typed(first, end)
                    self.pattern(names, given)
                elif text == ".":
                    name = parser.after(token)
                    after = parser.after(name)
                    if name.kind == "word" and (after.text == "(" or after.text == "::"):
                        self.found[name.start] = self.typed(self.start_of(len(self.tokens)), len(self.tokens))
                self.tokens.append(token)
                previous, position = token, token.end
                continue
            if token.kind == "word":
                second = parser.after(token)
                if starts and parser.at_item(token) or text == "fn" and second.kind == "word":
                    position, previous = parser.item(position, Scope([], [])), None
                    continue
                if text == "prove" and second.text == "!":
                    position, previous = antt_end(parser.text, parser.after(second).start), None
                    continue
                if text == "for" and second.text != "<" or text == "let":
                    position = self.binding(token, depth, previous)
                    previous = self.tokens[-1]
                    continue
            self.tokens.append(token)
            previous, position = token, token.end

    def level(self, index):
        """Whether nothing is open between the token at `index` and the end."""
        depth = 0
        for token in reversed(self.tokens[index + 1:]):
            if token.kind == "punct":
                depth += (token.text in _OPEN.values()) - (token.text in _OPEN)
                if depth < 0:
                    return False
        return depth == 0

    def binding(self, token, depth, previous):
        """After `let` or `for`: reads the pattern, and what it is bound to when that comes."""
        parser, names, kind = self.parser, [], []
        self.tokens.append(token)
        end, at, into, inner = "in" if token.text == "for" else "=", parser.after(token), names, 0
        while at.kind != "end" and not (inner <= 0 and at.text in (end, ";")):
            if inner == 0 and at.text == ":" and into is names and token.text == "let":
                into, at = kind, parser.after(at)
                continue
            inner += (at.text in _OPEN or into is kind and at.text == "<") - (at.text in _OPEN.values() or into is kind and at.text == ">") - 2 * (into is kind and at.text == ">>")
            into.append(at)
            at = parser.after(at)
        if at.text == ";":  # `let x: T;`
            self.pattern(names, self.types.read(kind, self.item, self.generics, self.subject) if kind else None)
            self.tokens.append(at)
            return at.end
        self.tokens.append(at)
        if token.text == "let" and not (previous and previous.text in ("if", "while", "&&", "||", "(")):
            self.lets.append((depth, names, kind, len(self.tokens)))
            return at.end
        # `if let P = E {` and `for P in E {`: bound inside the block, with a type for a range of known integers.
        given, inner, scan, found, whole = None, 0, parser.after(at), [], True
        while scan.kind != "end" and not (inner == 0 and scan.text == "{"):
            inner += (scan.text in _OPEN) - (scan.text in _OPEN.values())
            whole = whole and not (inner == 0 and scan.text == "&&")
            if whole:
                found.append(scan)
            scan = parser.after(scan)
        try:
            given = self.typed(0, len(found), found)
        except IndexError:
            given = None
        if token.text == "for":
            given = given[1] if given and given[0] == "range" else None
        self.waiting.append((scan.start, names, given))
        return at.end

    # Expressions

    def start_of(self, dot):
        """The index of the first token of what comes before the `.` at `dot`."""
        at = dot - 1
        while at >= 0:
            token = self.tokens[at]
            if token.text in (")", "]"):
                depth = 0
                while at >= 0:
                    text = self.tokens[at].text if self.tokens[at].kind == "punct" else ""
                    depth += (text in _OPEN.values()) - (text in _OPEN)
                    if depth == 0:
                        break
                    at -= 1
                before = self.tokens[at - 1] if at else None
                if before is None or not (before.kind == "word" and (before.text not in KEYWORDS or before.text == "self") or before.text in (")", "]", "?", ">", "!")):
                    return at
                if before.text == "!" and not (at > 1 and self.tokens[at - 2].kind == "word"):
                    return at
                at -= 2 if before.text == "!" else 1
                continue
            if token.text == "?":
                at -= 1
                continue
            if token.text == ">":
                depth = 0
                while at >= 0:
                    depth += {">": 1, ">>": 2, "<": -1}.get(self.tokens[at].text, 0)
                    if depth <= 0:
                        break
                    at -= 1
                if at < 1 or self.tokens[at - 1].text != "::":
                    raise IndexError("an operator before a method")
                at -= 2
                continue
            if token.kind not in ("word", "num", "string", "char"):
                raise IndexError("no receiver")
            before = self.tokens[at - 1] if at else None
            if before is not None and before.text in (".", "::") and before.kind == "punct":
                at -= 2
                continue
            return at
        raise IndexError("no receiver")

    def typed(self, a, b, tokens=None):
        """The type of the expression in tokens a..b, or None."""
        tokens = tokens or self.tokens
        if a >= b:
            return None
        first = tokens[a]
        if first.text in ("if", "match", "loop", "while", "for", "unsafe", "return", "break", "move", "async", "|", "||", "{", "let", "continue", "const"):
            return None
        found, depth, previous, index = [], 0, None, a
        while index < b:
            token = tokens[index]
            if token.kind == "punct" and token.text in _OPEN:
                index = past(tokens, index)
                previous = tokens[index - 1]
                continue
            if token.text == "::" and index + 1 < b and tokens[index + 1].text == "<":
                index = angles(tokens, index + 1) or b
                previous = None if index >= b else tokens[index - 1]
                if previous is not None and previous.text in (">", ">>"):
                    previous = tokens[a] if tokens[a].kind == "word" else previous
                continue
            if token.text in ("..", "..=") and token.kind == "punct" or token.text == "as" or token.kind == "punct" and ends_value(previous):
                found.append((index, token.text))
            previous = token
            index += 1
        if any(text in ("=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", "=>", ",", ";") for _, text in found):
            return None
        ranges = [it for it, text in found if text in ("..", "..=")]
        if ranges:
            ends = [self.typed(a, ranges[0], tokens), self.typed(ranges[0] + 1, b, tokens)]
            return ("range", next((it for it in ends if it), None))
        if any(text in _COMPARE for _, text in found):
            # After `as u32 <`, the sign may open a type's arguments: only a plain cast is read.
            return primitive("bool")
        for level in _LEVELS:
            at = [it for it, text in found if text in level]
            if at:
                parts = list(zip([a] + [it + 1 for it in at], at + [b]))
                kinds = [bare(self.typed(x, y, tokens)) for x, y in (parts[:1] if level[0] == "<<" else parts)]
                known = [it for it in kinds if it]
                fits = known and all(it[0] == "name" and it[2] in INTEGERS | FLOATS | {"bool"} and it == known[0] for it in known)
                return known[0] if fits else None
        cast = [it for it, text in found if text == "as"]
        if cast:
            return self.types.read(tokens[cast[-1] + 1:b], self.item, self.generics, self.subject)
        if first.kind == "punct" and first.text in ("-", "!"):
            inner = bare(self.typed(a + 1, b, tokens))
            return inner if inner and inner[0] == "name" and inner[2] in INTEGERS | FLOATS | {"bool"} else None
        if first.text == "*" and first.kind == "punct":
            inner = self.typed(a + 1, b, tokens)
            return inner[1] if inner and inner[0] in ("ref", "mut") else None
        if first.text in ("&", "&&") and first.kind == "punct":
            unique = a + 1 < b and tokens[a + 1].text == "mut"
            inner = self.typed(a + 1 + unique, b, tokens)
            inner = ("mut" if unique else "ref", inner) if inner else None
            return ("ref", inner) if inner and first.text == "&&" else inner
        return self.chain(a, b, tokens)

    def arguments(self, a, b, tokens):
        return [self.typed(x, y, tokens) for x, y in split(tokens, a, b, ",") if x < y]

    def chain(self, a, b, tokens):
        found, at = self.first(a, b, tokens)
        while at < b and found:
            text = tokens[at].text
            if text == "?":
                found = found[3][0] if found[0] == "name" and found[2] in ("Option", "Result") and found[3] else None
                at += 1
            elif text == "[":
                end = past(tokens, at)
                index, whole = self.typed(at + 1, end - 1, tokens), bare(found)
                inner = whole[1] if whole and whole[0] in ("slice", "array") else whole[3][0] if whole and whole[0] == "name" and whole[2] == "Vec" and whole[3] else None
                alone = end - at == 3 and tokens[at + 1].kind == "num"
                if index and index[0] == "range":
                    found = ("slice", inner)
                else:
                    found = inner if alone or index and bare(index)[0] == "name" and bare(index)[2] in INTEGERS else None
                at = end
            elif text == "." and at + 1 < b:
                name = tokens[at + 1]
                at += 2
                if name.kind == "num":
                    for part in name.text.split("."):
                        found = self.types.field(found, part) if found else None
                    continue
                if at < b and tokens[at].text == "::":
                    return None  # A type written at the call.
                if at < b and tokens[at].text == "(":
                    end = past(tokens, at)
                    items, bound = self.types.method(self.item, found, name.text)
                    if name.text == "clone" and len(items) != 1:
                        return None
                    found = self.types.returned(items[0], bound, self.arguments(at + 1, end - 1, tokens)) if len(items) == 1 else None
                    at = end
                else:
                    found = self.types.field(found, name.text)
            else:
                return None
        return found if at >= b else None

    def first(self, a, b, tokens):
        """(type, index past it) of an expression's first part."""
        token = tokens[a]
        if token.kind == "punct":
            if token.text not in ("(", "["):
                return None, b
            end = past(tokens, a)
            if token.text == "(":
                parts = [it for it in split(tokens, a + 1, end - 1, ",") if it[0] < it[1]]
                if len(parts) == 1 and tokens[end - 2].text != ",":
                    return self.typed(*parts[0], tokens), end
                return ("tuple", tuple(self.typed(x, y, tokens) for x, y in parts)), end
            many = split(tokens, a + 1, end - 1, ";")
            inner = [self.typed(*many[0], tokens)] if len(many) == 2 else self.arguments(a + 1, end - 1, tokens)
            return ("array", next((it for it in inner if it), None)), end
        if token.kind == "num":
            suffix = re.search(r"[iu](?:8|16|32|64|128|size)$|f(?:32|64)$", token.text)
            hexadecimal = token.text.startswith("0x") and suffix and suffix.group().startswith("f")
            return primitive(suffix.group()) if suffix and not hexadecimal else None, a + 1
        if token.kind == "string":
            return ("ref", ("array", primitive("u8")) if token.text.startswith("b") else primitive("str")) if not token.text.startswith("c") else None, a + 1
        if token.kind == "char":
            return primitive("u8" if token.text.startswith("b") else "char"), a + 1
        if token.kind != "word":
            return None, b
        path, at, written = [token.text], a + 1, False
        while at + 1 < b and tokens[at].text == "::":
            if tokens[at + 1].text == "<":
                end = angles(tokens, at + 1)
                if end is None:
                    return None, b
                written, at = True, end
            else:
                path.append(tokens[at + 1].text)
                at += 2
        following = tokens[at].text if at < b else ""
        if following == "!":
            end = past(tokens, at + 1)
            if path == ["vec"]:
                many = split(tokens, at + 2, end - 1, ";")
                inner = [self.typed(*many[0], tokens)] if len(many) == 2 else self.arguments(at + 2, end - 1, tokens)
                return self.types.named(["Vec"], (next((it for it in inner if it), None),), self.item, (), None), end
            return None, b
        if following == "(":
            end = past(tokens, at)
            return self.called(path, written, self.arguments(at + 1, end - 1, tokens)), end
        if following == "{":
            return (self.types.named(path, (), self.item, self.generics, self.subject) if path[-1][:1].isupper() else None), past(tokens, at)
        if len(path) == 1:
            found, known = self.look(path[0])
            if known:
                return found, at
            if path[0] in ("true", "false"):
                return primitive("bool"), at
        elif len(path) == 2 and path[0] in INTEGERS and path[1] in ("MAX", "MIN"):
            return primitive(path[0]), at
        if path[-1].isupper() or re.fullmatch(r"[A-Z][A-Z0-9_]*", path[-1]):
            return self.types.value(self.item, path), at
        if len(path) == 2 and path[0][:1].isupper():  # `Error::TooSmall`
            found = self.types.named(path[:1], (), self.item, self.generics, self.subject)
            return found if found and found[0] == "name" and (found[1], found[2]) in self.types.extraction.enums else None, at
        return None, at

    def called(self, path, written, arguments):
        types, name = self.types, path[-1]
        if name[:1].isupper():
            if path == ["Some"]:
                return types.named(["Option"], (arguments[0] if arguments else None,), self.item, (), None)
            if path in (["Ok"], ["Err"]):
                inner = arguments[0] if arguments else None
                return types.named(["Result"], (inner, None) if name == "Ok" else (None, inner), self.item, (), None)
            if len(path) == 1:
                return types.named(path, (), self.item, self.generics, self.subject)
            found = types.named(path[:-1], (), self.item, self.generics, self.subject)
            return found if found and found[0] == "name" and (found[1], found[2]) in types.extraction.enums else None
        if len(path) == 1 and self.look(name)[1]:
            return None  # A closure or a function in a variable.
        if len(path) == 2 and path[0] in PRIMITIVES:
            items, bound = types.function(self.item, primitive(path[0]), name)
        else:
            items = types.metrics.callees(self.item, "path", "::".join(path))
            bound = {}
        if len(items) != 1 or written:
            return None
        return types.returned(items[0], bound, arguments)


# Token lists

def lexed(text):
    parser, out = FileParser(text, Scope([], [])), []
    try:
        token = parser.at(0)
        while token.kind != "end":
            out.append(token)
            token = parser.after(token)
    except ScanError:
        return []
    return out


def past(tokens, at):
    """The index past the group that opens at `at`."""
    depth = 0
    for index in range(at, len(tokens)):
        if tokens[index].kind == "punct":
            depth += (tokens[index].text in _OPEN) - (tokens[index].text in _OPEN.values())
            if depth == 0:
                return index + 1
    raise IndexError("an unclosed bracket")


def angles(tokens, at):
    depth = 0
    for index in range(at, len(tokens)):
        depth += {"<": 1, "<<": 2, ">": -1, ">>": -2}.get(tokens[index].text, 0)
        if depth <= 0:
            return index + 1 if depth == 0 else None
    return None


def split(tokens, a, b, separator):
    """[(start, end)] of tokens a..b cut at a separator outside brackets and `<..>` after a word."""
    parts, begun, depth = [], a, 0
    for index in range(a, b):
        token = tokens[index]
        if token.kind != "punct":
            continue
        if depth == 0 and token.text == separator and not open_angle(tokens, begun, index):
            parts.append((begun, index))
            begun = index + 1
        depth += (token.text in _OPEN) - (token.text in _OPEN.values())
    parts.append((begun, b))
    return parts


def open_angle(tokens, a, b):
    """Whether a `<` that opens a type's arguments (`Vec<`, `::<`) is still open between a and b."""
    depth = 0
    for index in range(a, b):
        text = tokens[index].text
        if text == "<" and index > a and (tokens[index - 1].text == "::" or tokens[index - 1].text[:1].isupper()):
            depth += 1
        elif depth and text in (">", ">>"):
            depth -= len(text)
    return depth > 0


def split_text(text):
    text = text.strip()
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]
    tokens = lexed(text)
    return [text[tokens[a].start:tokens[b - 1].end] for a, b in split(tokens, 0, len(tokens), ",") if a < b]


def names_of(generics):
    """The names of a `<T: A, const N: usize, 'a>` list, but for its lifetimes."""
    generics = re.sub(r"#\s*\[[^\]]*\]", "", generics)
    generics = generics.strip()
    found = re.match(r"<(.*)>", generics, re.S)
    out = []
    for part in split_text("(" + found.group(1) + ")") if found else []:
        name = re.match(r"(?:const\s+)?([A-Za-z_]\w*)", part)
        if name:
            out.append(name.group(1))
    return tuple(out)


def last(text):
    words = re.findall(r"[A-Za-z_]\w*", re.sub(r"<.*", "", text, flags=re.S))
    return words[-1] if words else ""
