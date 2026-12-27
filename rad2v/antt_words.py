"""Content templates: the structure of an AnTT body in words, its operands verbatim as code.

A body is split at its top-level connectives, in this order (loosest first), and each part is
worded by one template, recursively; an operand that has no connective at its top (an
application such as `specs.Copying calls`, or arithmetic such as `start + LANES`) is shown as
code, never paraphrased:

| Shape | Template id | Words |
|---|---|---|
| `elim result [ Ok _ ↦ A \\| Err _ ↦ B ]` | `body.elim.result` | on success, A; on failure, B |
| `elim v [ P ↦ A \\| Q ↦ B ]` | `body.elim` | depending on `v`: when `P`, A; when `Q`, B |
| `(x : T) → B` | `body.forall` | for every `x` of `T`, B |
| `A → B` | `body.implies` | if A, then B |
| `A ⊎ B` | `body.or` | either A, or B |
| `(x : T) × B` | `body.exists` | for some `x` of `T`, B |
| `A × B` | `body.and` | A, and B (`body.both`, "both A and B", as one side of `⊎`) |
| `A ≡ B` | `body.eq` | `A` is `B` (`result ≡ B`: the result is `B`) |
| `A < B`, `A ≤ B`, `A > B`, `A ≥ B`, `A ≠ B` | `body.lt` … | `A` is less than / at most / greater than / at least / not `B` |
| `⊤`, `⊥` | `body.true`, `body.false` | true, false |

A body that is only an application (`specs.Own specs.Copying io.log`) has no structure to word,
so no content template applies to it (it is not counted as worded). A body with a `λ` at its top,
a `record`, or anything unreadable is refused whole. `word(text)` returns `(sentence, [template
ids])` or `None`.
"""

import re

from .lexer import antt_tokens

RELATIONS = {"≡": "body.eq", "<": "body.lt", "≤": "body.le", ">": "body.gt", "≥": "body.ge", "≠": "body.ne"}
# Heads of a type: `List ℕ → Option A` is a type of functions, and says nothing that could hold.
TYPES = ("List", "Option", "ℕ", "Bool", "Type", "String")
RELATION_WORDS = {"body.lt": "is less than", "body.le": "is at most", "body.gt": "is greater than",
                  "body.ge": "is at least", "body.ne": "is not"}
_OPEN = {"(": ")", "[": "]", "{": "}", "⦃": "⦄"}

# Each content template with an example: (body, expected words). The tests render every one.
TEMPLATES = {
    "body.elim.result": ("on success, {ok}; on failure, {err}",
                         ("elim result [ Ok _ ↦ specs.IsDone io.new | Err _ ↦ specs.HasFailed io.new ]",
                          "on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds")),
    "body.elim": ("depending on `{value}`: {cases}",
                  ("elim call.result [ pos _ ↦ true | negsuc _ ↦ false ]",
                   "depending on `call.result`: when `pos _`, `true` holds; when `negsuc _`, `false` holds")),
    "body.forall": ("for every `{name}` of `{type}`, {body}",
                    ("(count : ℕ) → result ≡ Ok count → count ≤ length buffer.old",
                     "for every `count` of `ℕ`, if the result is `Ok count`, then `count` is at most `length buffer.old`")),
    "body.implies": ("if {left}, then {right}",
                     ("result ≡ true → AreBalls branches.now", "if the result is `true`, then `AreBalls branches.now` holds")),
    "body.or": ("either {left}, or {right}",
                ("((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)",
                 "either both `status` is `0` and `IsDone calls` holds, or both `status` is `1` and `HasFailed calls` holds")),
    "body.exists": ("for some `{name}` of `{type}`, {body}",
                    ("(waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)",
                     "for some `waiting` of `List ℕ`, `Lags calls waiting` holds, and `length waiting` is at most `4096`")),
    "body.both": ("both {left} and {right}",
                  ("((a ≡ 0) × P a) ⊎ Q a", "either both `a` is `0` and `P a` holds, or `Q a` holds")),
    "body.and": ("{left}, and {right}",
                 ("(from ≤ to) × (to ≤ length input.now)", "`from` is at most `to`, and `to` is at most `length input.now`")),
    "body.eq": ("`{left}` is `{right}`", ("row.new ≡ specs.replicate (length row.old) y", "`row.new` is `specs.replicate (length row.old) y`")),
    "body.eq.result": ("the result is `{right}`", ("result ≡ end + run", "the result is `end + run`")),
    "body.lt": ("`{left}` is less than `{right}`", ("0 < size", "`0` is less than `size`")),
    "body.le": ("`{left}` is at most `{right}`", ("length result ≤ 24", "`length result` is at most `24`")),
    "body.gt": ("`{left}` is greater than `{right}`", ("count > 0", "`count` is greater than `0`")),
    "body.ge": ("`{left}` is at least `{right}`", ("count ≥ 1", "`count` is at least `1`")),
    "body.ne": ("`{left}` is not `{right}`", ("a ≠ b", "`a` is not `b`")),
    "body.true": ("true", ("⊤", "true")),
    "body.false": ("false", ("⊥", "false")),
    "body.holds": ("`{text}` holds", None),  # an operand inside a worded structure, never a whole body
}


class Refused(Exception):
    pass


def tokens(text):
    return [(kind, token, start, end) for kind, token, start, end in antt_tokens(text)]


def top_level(found, index_of):
    """Indexes of tokens at bracket depth 0."""
    depth, out = 0, []
    for index, (kind, token, _, _) in enumerate(found):
        if token in _OPEN:
            depth += 1
        elif token in _OPEN.values():
            depth -= 1
        elif depth == 0:
            out.append(index)
    return out


def span(text, found, first, last):
    """The source text of tokens first..last, verbatim and squeezed."""
    if first > last:
        raise Refused("empty part")
    return " ".join(text[found[first][2]:found[last][3]].split())


def strip_parens(text, found, first, last):
    while first < last and found[first][1] == "(" and found[last][1] == ")":
        depth = 0
        for index in range(first, last + 1):
            token = found[index][1]
            if token in _OPEN:
                depth += 1
            elif token in _OPEN.values():
                depth -= 1
            if depth == 0 and index < last:
                return first, last
        first, last = first + 1, last - 1
    return first, last


class Worder:
    def __init__(self, text):
        self.text = text
        self.found = tokens(text)
        self.used = []

    def use(self, ident):
        if ident not in self.used:
            self.used.append(ident)

    def at_top(self, first, last, wanted):
        depth = 0
        for index in range(first, last + 1):
            token = self.found[index][1]
            if token in _OPEN:
                depth += 1
            elif token in _OPEN.values():
                depth -= 1
            elif depth == 0 and token == "λ":
                return  # A `λ` reaches to the end: what follows is its body, not this level's.
            elif depth == 0 and token in wanted:
                yield index

    def binder(self, first, last):
        """(name, type) when tokens first..last are `( x : T )`, else None."""
        if self.found[first][1] != "(" or self.found[last][1] != ")":
            return None
        inner = list(self.at_top(first + 1, last - 1, (":",)))
        if len(inner) != 1 or inner[0] != first + 2 or self.found[first + 1][0] != "word":
            return None
        return self.found[first + 1][1], span(self.text, self.found, first + 3, last - 1)

    def word(self, first, last, top=False, both=False):
        first, last = strip_parens(self.text, self.found, first, last)
        head = self.found[first][1]
        if head in ("λ", "record", "let", "if", "do"):
            raise Refused(f"`{head}` at the top")
        if head in TYPES:
            raise Refused("a type, not a statement")
        if head == "elim":
            return self.elim(first, last)
        arrows = list(self.at_top(first, last, ("→",)))
        if arrows:
            split = arrows[0]
            bound = self.binder(first, split - 1)
            if not bound and head == "(" and self.found[split - 1][1] == ")" and any(self.at_top(first + 1, first + 2, (":",))):
                raise Refused("several binders before one arrow")
            right = self.word(split + 1, last)
            if bound:
                self.use("body.forall")
                return TEMPLATES["body.forall"][0].format(name=bound[0], type=bound[1], body=right)
            self.use("body.implies")
            return TEMPLATES["body.implies"][0].format(left=self.word(first, split - 1), right=right)
        ors = list(self.at_top(first, last, ("⊎",)))
        if ors:
            parts = self.parts(first, last, ors)
            self.use("body.or")
            words = [self.word(a, b, both=True) for a, b in parts]
            return "either " + ", or ".join(words)
        ands = list(self.at_top(first, last, ("×",)))
        if ands:
            parts = self.parts(first, last, ands)
            if self.binder(*parts[0]):
                return self.and_words(parts)
            if both and len(parts) == 2:
                self.use("body.both")
                return "both " + " and ".join(self.word(a, b) for a, b in parts)
            self.use("body.and")
            return self.and_words(parts)
        relations = list(self.at_top(first, last, tuple(RELATIONS)))
        if len(relations) == 1:
            at = relations[0]
            ident = RELATIONS[self.found[at][1]]
            left = self.operand(span(self.text, self.found, first, at - 1))
            right = self.operand(span(self.text, self.found, at + 1, last))
            if ident == "body.eq" and left == "result":
                ident = "body.eq.result"
            self.use(ident)
            return TEMPLATES[ident][0].format(left=left, right=right)
        if len(relations) > 1:
            raise Refused("several relations at one level")
        if first == last and head in ("⊤", "⊥"):
            ident = "body.true" if head == "⊤" else "body.false"
            self.use(ident)
            return TEMPLATES[ident][0]
        return self.holds(span(self.text, self.found, first, last), top)

    def operand(self, text):
        """The text of one side of a relation, shown as code; `rad2v.proof_words` notes the names in it."""
        return text

    def holds(self, text, top):
        """The words of an operand with no structure of its own."""
        if top:
            raise Refused("an application has no structure to word")
        self.use("body.holds")
        return TEMPLATES["body.holds"][0].format(text=text)

    def and_words(self, parts):
        """The parts of a `×`, in order; a part `(x : T)` binds a name for all that follow it."""
        words = []
        for index, part in enumerate(parts):
            bound = self.binder(*part)
            if bound and index + 1 < len(parts):
                self.use("body.exists")
                words.append(TEMPLATES["body.exists"][0].format(name=bound[0], type=bound[1], body=self.and_words(parts[index + 1:])))
                break
            words.append(self.word(*part))
        return ", and ".join(words)

    def parts(self, first, last, splits):
        out, begin = [], first
        for split in splits:
            out.append((begin, split - 1))
            begin = split + 1
        out.append((begin, last))
        return out

    def elim(self, first, last):
        opener = next((i for i in range(first + 1, last + 1) if self.found[i][1] == "["), None)
        if opener is None or self.found[last][1] != "]":
            raise Refused("an `elim` without its arms")
        value = span(self.text, self.found, first + 1, opener - 1)
        bars = list(self.at_top(opener + 1, last - 1, ("|",)))
        arms = []
        begin = opener + 1
        for split in bars + [last]:
            maps = list(self.at_top(begin, split - 1, ("↦",)))
            if len(maps) != 1:
                raise Refused("an arm without `↦`")
            pattern = span(self.text, self.found, begin, maps[0] - 1)
            arms.append((pattern, self.word(maps[0] + 1, split - 1)))
            begin = split + 1
        heads = [pattern.split()[0] for pattern, _ in arms]
        if value == "result" and sorted(heads) == ["Err", "Ok"] and all(p.split()[1:] == ["_"] for p, _ in arms):
            words = dict((pattern.split()[0], text) for pattern, text in arms)
            self.use("body.elim.result")
            return TEMPLATES["body.elim.result"][0].format(ok=words["Ok"], err=words["Err"])
        self.use("body.elim")
        cases = "; ".join(f"when `{pattern}`, {text}" for pattern, text in arms)
        return TEMPLATES["body.elim"][0].format(value=value, cases=cases)


def word(text):
    """(words, template ids) for an AnTT body, or None when no content template applies."""
    text = " ".join((text or "").split())
    if not text:
        return None
    worder = Worder(text)
    if not worder.found:
        return None
    try:
        words = worder.word(0, len(worder.found) - 1, top=True)
    except (Refused, IndexError, KeyError, ValueError):
        return None
    return words, worder.used


def definition_body(text, name):
    """(parameters, body) of an AnTT definition `name p1 p2 = body`, or None."""
    lines = (text or "").split("\n")
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(name + " ") and " = " in stripped + " " or stripped.startswith(name + " =") or stripped == name + " =":
            head, _, rest = " ".join([stripped] + [it.strip() for it in lines[index + 1:]]).partition(" = ")
            words = head.split()
            if words[0] != name or any(not w.isidentifier() for w in words[1:]):
                return None
            return words[1:], rest.strip()
    return None


def substitute(body, parameters, arguments):
    """The body with each parameter (a whole word) replaced by its argument's text, in parentheses
    unless the argument is one word. None when the counts differ."""
    if len(parameters) != len(arguments):
        return None
    mapping = dict(zip(parameters, arguments))
    out, last = [], 0
    for kind, token, start, end in antt_tokens(body):
        if kind == "word" and token in mapping:
            value = mapping[token]
            value = value if len(value.split()) == 1 or value.startswith("(") and value.endswith(")") else f"({value})"
            out.append(body[last:start] + value)
            last = end
    out.append(body[last:])
    return "".join(out)


def is_statement(text, name):
    """Whether a definition gives a statement (`… → Type 0`) or a truth value (`… → Bool`), which its
    body's words can say; a number, a list or a type of functions isn't one."""
    joined = " ".join((text or "").split())
    found = re.match(rf"(?:abbrev|unfoldable)?\s*(?:pub )?{re.escape(name)}\b[^:]*:(.*?) {re.escape(name)}\b", joined)
    result = found.group(1).split("→")[-1].strip() if found else ""
    return bool(re.match(r"Type\b|Bool$", result))


def application(text):
    """(head, [arguments]) of a body that is one application `f a (b c) d`, or None."""
    found = tokens(text)
    if not found:
        return None
    parts, depth, begin = [], 0, None
    index = 0
    items = []
    while index < len(found):
        kind, token, start, end = found[index]
        if token in _OPEN:
            depth_start = start
            depth = 1
            index += 1
            while index < len(found) and depth:
                if found[index][1] in _OPEN:
                    depth += 1
                elif found[index][1] in _OPEN.values():
                    depth -= 1
                index += 1
            items.append(text[depth_start:found[index - 1][3]])
            continue
        if kind == "mark" and token == "." and items and found[index - 1][3] == start:
            # A dotted name: join with the next word.
            nxt = found[index + 1] if index + 1 < len(found) else None
            if nxt and nxt[2] == end:
                items[-1] = items[-1] + "." + nxt[1]
                index += 2
                continue
        if kind not in ("word", "name", "string") or token in ("λ", "elim", "×", "⊎", "→", "≡", "<", "≤", "↦", "|"):
            return None
        items.append(token)
        index += 1
    if len(items) < 2:
        return None
    return items[0], items[1:]
