"""The functions that Rattle's library writes by `macro_rules!`: each item-level macro call of a library file
is expanded, and its text is read like any other file's (P8a, Part D).

Only text is moved: a matched variable's text goes where the rule's body names it, and `$( .. ) sep *` is
repeated once per match. Each piece of the result remembers the file and the place it was written, so a function
that a macro writes has the file and line of its `fn` in the macro's body. A call that this reader can't
match is left out, and its functions stay unknown.
"""

import re
from bisect import bisect_right

from .lexer import ScanError, Source

DEEPEST = 5  # Macros that call macros, such as `each_unsigned!(arithmetic)`.
_OPEN = {"(": ")", "[": "]", "{": "}"}
_BODY = re.compile(r"//[^\n]*|/\*.*?\*/|\"(?:[^\"\\]|\\.)*\"|'(?:\\.|[^'\\\n])'|\$\(|\$(\w+)|[()\[\]{}]", re.S)


class Unread(Exception):
    """A rule or a call that this reader doesn't follow."""


class Text:
    """A text in pieces, each from one place of one file."""

    def __init__(self, pieces=()):
        self.pieces = [it for it in pieces if it[0]]  # (text, source, offset)
        self.text = "".join(it[0] for it in self.pieces)
        self.starts, at = [], 0
        for text, _, _ in self.pieces:
            self.starts.append(at)
            at += len(text)

    def cut(self, start, end):
        out = []
        for (text, source, offset), at in zip(self.pieces, self.starts):
            a, b = max(start, at), min(end, at + len(text))
            if a < b:
                out.append((text[a - at:b - at], source, offset + a - at))
        return Text(out)

    def place(self, position):
        """(source, offset) that the character at `position` comes from."""
        index = max(0, bisect_right(self.starts, position) - 1)
        text, source, offset = self.pieces[index]
        return source, offset + min(position - self.starts[index], len(text))


def join(parts):
    return Text([piece for part in parts for piece in part.pieces])


class Rules:
    """One `macro_rules!`: its arms, as (pattern text, body `Text`)."""

    def __init__(self, whole):
        self.arms, source = [], Source(whole.text)
        token = source.token(0)
        while token.kind != "end":
            ends = []
            for _ in range(2):
                if token.text not in _OPEN:
                    raise Unread("a rule without brackets")
                end = closing(source, token)
                ends.append((token.end, end.start))
                token = source.token(end.end)
                if len(ends) == 1:
                    if token.text != "=>":
                        raise Unread("a rule without `=>`")
                    token = source.token(token.end)
            self.arms.append((whole.text[ends[0][0]:ends[0][1]], whole.cut(*ends[1])))
            if token.text == ";":
                token = source.token(token.end)

    def expand(self, given):
        for pattern, body in self.arms:
            nodes = read_pattern(tokens(pattern), 0, None)[0]
            found = tokens(given.text)
            result = match(nodes, found, 0, given)
            if result and result[0] == len(found):
                return write(body, result[1])
        raise Unread("no rule matches")


def tokens(text):
    source, out = Source(text), []
    token = source.token(0)
    while token.kind != "end":
        out.append(token)
        token = source.token(token.end)
    return out


def closing(source, opener):
    depth, token = 0, opener
    while token.kind != "end":
        if token.kind == "punct":
            depth += (token.text in _OPEN) - (token.text in _OPEN.values())
            if depth == 0:
                return token
        token = source.token(token.end)
    raise Unread("an unclosed bracket")


def group(found, at):
    """The index past the token tree at `at`."""
    if found[at].text not in _OPEN or found[at].kind != "punct":
        return at + 1
    depth = 0
    for index in range(at, len(found)):
        if found[index].kind == "punct":
            depth += (found[index].text in _OPEN) - (found[index].text in _OPEN.values())
            if depth == 0:
                return index + 1
    raise Unread("an unclosed bracket")


def read_pattern(found, at, closer):
    nodes = []
    while at < len(found):
        token = found[at]
        if token.text == closer:
            return nodes, at
        if token.text == "$" and found[at + 1].text == "(":
            inner, end = read_pattern(found, at + 2, ")")
            at, separator = end + 1, None
            if found[at].text not in ("*", "+", "?"):
                separator, at = found[at].text, at + 1
            if found[at].text not in ("*", "+", "?"):
                raise Unread("a repetition without its sign")
            nodes.append(("many", inner, separator, found[at].text))
            at += 1
        elif token.text == "$":
            if at + 3 >= len(found) + 0 and found[at + 2].text != ":":
                raise Unread("a variable without its kind")
            nodes.append(("var", found[at + 1].text, found[at + 3].text))
            at += 4
        elif token.text in _OPEN and token.kind == "punct":
            inner, end = read_pattern(found, at + 1, _OPEN[token.text])
            nodes += [("token", token.text)] + inner + [("token", _OPEN[token.text])]
            at = end + 1
        else:
            nodes.append(("token", token.text))
            at += 1
    if closer:
        raise Unread("an unclosed pattern")
    return nodes, at


def fragment(kind, found, at, stop):
    """The index past what a variable of this kind takes, or None."""
    if at >= len(found):
        return at if kind == "vis" else None
    token = found[at]
    if kind == "ident":
        return at + 1 if token.kind == "word" else None
    if kind == "lifetime":
        return at + 1 if token.kind == "life" else None
    if kind == "literal":
        at += token.text == "-"
        return at + 1 if at < len(found) and (found[at].kind in ("num", "string", "char") or found[at].text in ("true", "false")) else None
    if kind == "tt":
        return None if token.text in _OPEN.values() else group(found, at)
    if kind == "block":
        return group(found, at) if token.text == "{" else None
    if kind == "vis":
        if token.text != "pub":
            return at
        return group(found, at + 1) if at + 1 < len(found) and found[at + 1].text == "(" else at + 1
    if kind not in ("ty", "path", "expr", "pat", "meta"):
        raise Unread(f"a `{kind}` variable")
    begun, angles = at, 0
    while at < len(found):
        text = found[at].text
        if text in _OPEN.values() or not angles and (text in stop or text in (",", ";", "=>")):
            break
        if kind in ("ty", "path"):
            angles += {"<": 1, ">": -1, ">>": -2}.get(text, 0)
        at = group(found, at)
    return at if at > begun else None


def match(nodes, found, at, given):
    """(index, variables) after the nodes, or None. A variable's value is a `Text`, or a list of variables per round."""
    names = {}
    for number, node in enumerate(nodes):
        if node[0] == "token":
            if at >= len(found) or found[at].text != node[1]:
                return None
            at += 1
        elif node[0] == "var":
            stop = {nodes[number + 1][1]} if number + 1 < len(nodes) and nodes[number + 1][0] == "token" else set()
            end = fragment(node[2], found, at, stop)
            if end is None:
                return None
            names[node[1]] = given.cut(found[at].start, found[end - 1].end) if end > at else Text()
            at = end
        else:
            rounds = []
            while at < len(found):
                start = at
                if rounds and node[2]:
                    if found[at].text != node[2]:
                        break
                    start += 1
                result = match(node[1], found, start, given)
                if not result or result[0] == start:
                    break
                at = result[0]
                rounds.append(result[1])
                if node[3] == "?":
                    break
            if node[3] == "+" and not rounds:
                return None
            for name in variables(node[1]):
                names[name] = [it[name] for it in rounds]
    return at, names


def variables(nodes):
    return [name for node in nodes for name in ([node[1]] if node[0] == "var" else variables(node[1]) if node[0] == "many" else [])]


def write(body, names):
    """The body with its variables' texts in place."""
    out, last, text, at = [], 0, body.text, 0
    while True:
        found = _BODY.search(text, at)
        if not found:
            break
        at = found.end()
        if found.group() == "$(":
            end = past(text, found.end() - 1)
            sign = re.compile(r"\s*([^\s*+?]*)\s*([*+?])").match(text, end)
            if not sign:
                raise Unread("a repetition without its sign")
            inner = body.cut(found.end(), end - 1)
            used = [it for it in set(re.findall(r"\$(\w+)", inner.text)) if isinstance(names.get(it), list)]
            if not used or len({len(names[it]) for it in used}) != 1:
                raise Unread("a repetition of nothing, or of two lengths")
            out.append(body.cut(last, found.start()))
            for number in range(len(names[used[0]])):
                if number and sign.group(1):
                    out.append(body.cut(sign.start(1), sign.end(1)))
                out.append(write(inner, {**names, **{it: names[it][number] for it in used}}))
            last = at = sign.end()
        elif found.group(1):
            value = names.get(found.group(1))
            if value is None:
                if found.group(1) == "crate":
                    out += [body.cut(last, found.start()), body.cut(found.start() + 1, found.end())]
                    last = found.end()
                continue  # An inner macro's own variable.
            if isinstance(value, list):
                raise Unread("a repeated variable outside its repetition")
            out += [body.cut(last, found.start()), value]
            last = found.end()
    out.append(body.cut(last, len(text)))
    return join(out)


def past(text, opener):
    depth, at = 0, opener
    while True:
        found = re.compile(r"//[^\n]*|\"(?:[^\"\\]|\\.)*\"|'(?:\\.|[^'\\\n])'|[()\[\]{}]").search(text, at)
        if not found:
            raise Unread("an unclosed repetition")
        at = found.end()
        if found.group() in "([{":
            depth += 1
        elif found.group() in ")]}":
            depth -= 1
            if depth == 0:
                return at


class Expander:
    """The item-level macro calls of one crate's files."""

    def __init__(self, files, parse):
        self.parse, self.rules, self.unread = parse, {}, []
        for file in files:
            self.define(file["parser"], self.whole(file), file["path"])

    @staticmethod
    def whole(file):
        text = file["parser"].text
        return Text([(text, (file["path"], file["parser"].source), 0)])

    def define(self, parser, text, path):
        for it in parser.macro_rules:
            self.rules.setdefault(it["name"], []).append((path, text.cut(it["start"], it["end"])))

    def expansions(self, file):
        """[(parser, Text)] for each item-level macro call of a file, and for the calls that those write."""
        return self.follow(file["parser"], self.whole(file), [file["path"]], 0)

    def follow(self, parser, text, paths, depth):
        out = []
        for call in parser.macro_calls:
            known = self.rules.get(call["name"], [])
            # The file that calls first, then the one whose rule wrote this call.
            known = next((near for near in ([it for it in known if it[0] == path] for path in paths) if near), known)
            if len(known) != 1 or depth == DEEPEST:
                self.unread.append((paths[0], call["name"], "no one definition in its crate"))
                continue
            try:
                written = Rules(known[0][1]).expand(text.cut(call["start"], call["end"]))
                inner = self.parse(written.text, call["scope"])
            except (Unread, ScanError, IndexError) as error:
                self.unread.append((paths[0], call["name"], str(error)))
                continue
            out.append((inner, written))
            self.define(inner, written, paths[0])
            out += self.follow(inner, written, paths + [known[0][0]], depth + 1)
        return out
