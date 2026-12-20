"""Tokens of Rattle source, and the extent of the AnTT text embedded in it.

The rules follow `compiler/syntax/src/scan.rt` and `compiler/syntax/src/antt_text.rt` of Rattle at
the pinned commit. Positions are character offsets; `Source.byte` converts them to byte offsets.
"""

import re
from bisect import bisect_left

_TOKEN = re.compile(
    r"""
    (?P<raw>(?:br|cr|r)(?P<hashes>\#*)")
  | (?P<string>[bc]?"(?:[^"\\]|\\.)*")
  | (?P<char>b?'(?:\\.[^']*|[^\\])')
  | (?P<life>'\w+)
  | (?P<num>[0-9][0-9_]*(?:\.(?![.\w])|(?:\.[0-9][0-9_]*)?(?:[eE][+-])?\w*))
  | (?P<word>(?:r\#)?[A-Za-z_]\w*)
  | (?P<punct><<=|>>=|\.\.=|<<|>>|<=|>=|==|!=|&&|\|\||::|->|=>|\.\.|[-+*/%&|^]=|.)
    """,
    re.X | re.S | re.A,
)
_TRIVIA = re.compile(r"(?:[ \t\n\f\r]+|//[^\n]*)+")
_BLOCK_EDGE = re.compile(r"/\*|\*/")

KEYWORDS = frozenset(
    "as break continue else ensures false fn if let loop mut pub requires return true use while "
    "abstract async await become box const do dyn enum extern final for gen ghost impl in macro "
    "match mod move override priv ref static struct trait try type typeof unsafe unsized virtual "
    "where yield".split()
)


class Token:
    __slots__ = ("kind", "text", "start", "end")

    def __init__(self, kind, text, start, end):
        self.kind, self.text, self.start, self.end = kind, text, start, end

    def __repr__(self):
        return f"{self.kind}:{self.text!r}@{self.start}"


class ScanError(Exception):
    def __init__(self, message, position):
        super().__init__(message)
        self.message, self.position = message, position


class Source:
    """A file's text. Tokens are made on demand, since AnTT text must never be lexed as Rattle."""

    def __init__(self, text):
        self.text = text
        self._tokens = {}
        self._wide = [m.start() for m in re.finditer(r"[^\x00-\x7f]", text)]
        self._extra = [0]
        for index in self._wide:
            self._extra.append(self._extra[-1] + len(text[index].encode("utf-8")) - 1)
        self._lines = [m.start() for m in re.finditer("\n", text)]

    def byte(self, position):
        return position + self._extra[bisect_left(self._wide, position)]

    def line(self, position):
        return bisect_left(self._lines, position) + 1

    def skip_trivia(self, position):
        text = self.text
        while True:
            found = _TRIVIA.match(text, position)
            if found:
                position = found.end()
            if not text.startswith("/*", position):
                return position
            position = self._block_end(position)

    def _block_end(self, position):
        depth, at = 0, position
        while True:
            edge = _BLOCK_EDGE.search(self.text, at)
            if not edge:
                raise ScanError("unclosed block comment", position)
            depth += 1 if edge.group() == "/*" else -1
            at = edge.end()
            if depth == 0:
                return at

    def token(self, position):
        """The token at or after `position`."""
        known = self._tokens.get(position)
        if known is None:
            known = self._tokens[position] = self._lex(self.skip_trivia(position))
        return known

    def _lex(self, start):
        if start >= len(self.text):
            return Token("end", "", start, start)
        found = _TOKEN.match(self.text, start)
        kind, end = found.lastgroup, found.end()
        if kind == "hashes" or found.group("raw"):
            closer = '"' + found.group("hashes")
            close = self.text.find(closer, end)
            if close < 0:
                raise ScanError("unclosed raw string", start)
            kind, end = "string", close + len(closer)
        return Token(kind, self.text[start:end], start, end)


# AnTT. A word runs until one of AnTT's delimiters, so `--` inside a word starts no comment.
_ANTT = re.compile(
    r"""
    (?P<space>[ \n\r\t]+)
  | (?P<line>--[^\n]*)
  | (?P<block>\{-)
  | (?P<string>"(?:\\[^\n]|[^"\\\n])*(?:"|(?=\n)|\Z))
  | (?P<byte>b'(?:[ -&(-\[\]-~]|\\[\\"'nrt0])'(?=[ \n(){}.;,@"«»⦃⦄]|\Z))
  | (?P<name>«[^»\n]*»?)
  | (?P<mark>[(){}.;,@⦃⦄])
  | (?P<word>[^ \n\r\t(){}.;,@"«⦃⦄]+)
    """,
    re.X,
)
_ANTT_BLOCK_EDGE = re.compile(r"\{-|-\}")


def antt_tokens(text, start=0, end=None):
    """Yields (kind, text, start, end) for AnTT text, with comments left out."""
    position, end = start, len(text) if end is None else end
    while position < end:
        found = _ANTT.match(text, position, end)
        if not found:
            position += 1
            continue
        kind, stop = found.lastgroup, found.end()
        if kind == "block":
            depth, stop = 0, position
            while True:
                edge = _ANTT_BLOCK_EDGE.search(text, stop, end)
                if not edge:
                    return
                depth += 1 if edge.group() == "{-" else -1
                stop = edge.end()
                if depth == 0:
                    break
        elif kind not in ("space", "line"):
            yield kind, found.group(), position, stop
        position = stop


def antt_end(text, start):
    """Where the `{ .. }` of AnTT text that opens at `start` ends."""
    depth = 0
    for kind, token, _, stop in antt_tokens(text, start):
        if kind == "mark":
            if token == "{":
                depth += 1
            elif token == "}":
                depth -= 1
                if depth == 0:
                    return stop
    raise ScanError("unclosed AnTT brace", start)


def antt_names(text, start=0, end=None):
    """Yields (dotted name, start) for each name, joining `a.b.c` but not the dot of `λ x. `."""
    parts, begun, last, dotted = [], 0, -1, False
    for kind, token, at, stop in antt_tokens(text, start, end):
        if kind == "mark" and token == "." and parts and at == last and not dotted:
            dotted, last = True, stop
            continue
        if kind in ("word", "name"):
            if dotted and at == last:
                parts.append(token)
            else:
                if parts:
                    yield ".".join(parts), begun
                parts, begun = [token], at
            last, dotted = stop, False
            continue
        if parts:
            yield ".".join(parts), begun
        parts, dotted, last = [], False, -1
    if parts:
        yield ".".join(parts), begun
