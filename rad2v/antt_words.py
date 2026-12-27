"""Content templates: the structure of an AnTT body in words, its operands verbatim as code.

A body is split at its top-level connectives, in this order (loosest first), and each part is
worded by one template, recursively; an operand that has no connective at its top (an
application such as `specs.Copying calls`, or arithmetic such as `start + LANES`) is shown as
code, never paraphrased:

| Shape | Template id | Words |
|---|---|---|
| `elim result [ Ok _ ↦ A \\| Err _ ↦ B ]` | `body.elim.result` | on success, A; on failure, B |
| `elim v [ P ↦ A \\| Q ↦ B ]` | `body.elim` | depending on `v`: when `P`, A; when `Q`, B |
| `elim result [ Ok n ↦ A \\| Err E.X ↦ B ]` | `body.elim.cases` | on success with `n`, A; on `E.X`, B |
| `let x = E in B` | `body.let` | with `x` standing for `E`, B |
| `¬ A` | `body.not` | it is not so that A |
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
a `record` value, or anything unreadable is refused whole. `word(text)` returns `(sentence, [template
ids])` or `None`.
"""

import re

from .lexer import antt_tokens

RELATIONS = {"≡": "body.eq", "<": "body.lt", "≤": "body.le", ">": "body.gt", "≥": "body.ge", "≠": "body.ne", "≢": "body.ne", "∈": "body.in",
             "==": "body.equals"}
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
    "body.elim.cases": ("{cases}",
                        ("elim result [ | Ok n ↦ n ≤ length out.new | Err Error.Invalid ↦ twin.decode stream.now ≡ None | Err e ↦ e ≡ Error.TooSmall ]",
                         "on success with `n`, `n` is at most `length out.new`; on `Error.Invalid`, `twin.decode stream.now` is `None`; "
                         "on failure with `e`, `e` is `Error.TooSmall`")),
    "body.let": ("with `{name}` standing for `{value}`, {body}",
                 ("let n = length queue.old in length queue.new ≡ n + 1", "with `n` standing for `length queue.old`, `length queue.new` is `n + 1`")),
    "body.not": ("it is not so that {body}", ("¬ specs.HasFailed io.new", "it is not so that `specs.HasFailed io.new` holds")),
    "body.unit": ("nothing is asked", ("(index ≡ 0) → Unit {0}", "if `index` is `0`, then nothing is asked")),
    "body.record": ("all of these hold: {fields}", None),  # built by `rad2v.proof_words` from a record's fields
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
    "body.in": ("`{left}` is in `{right}`", ("1 ∈ launch.descriptors", "`1` is in `launch.descriptors`")),
    "body.equals": ("`{left}` equals `{right}`", ("used ls 15 == 2 ^ 15", "`used ls 15` equals `2 ^ 15`")),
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
        """(names, type) when tokens first..last are `( x : T )` or `( x y : T )`, else None. `names` is written
        `x`, or `x` and `y`, without the outer code marks."""
        if self.found[first][1] != "(" or self.found[last][1] != ")":
            return None
        inner = list(self.at_top(first + 1, last - 1, (":",)))
        if len(inner) != 1 or inner[0] < first + 2 or any(self.found[i][0] != "word" for i in range(first + 1, inner[0])):
            return None
        return "`, `".join(self.found[i][1] for i in range(first + 1, inner[0])), span(self.text, self.found, inner[0] + 1, last - 1)

    def groups(self, first, last):
        """The binders of `(x : T) (y : U)`, when tokens first..last are nothing else, or None."""
        found, begin, depth = [], first, 0
        for index in range(first, last + 1):
            token = self.found[index][1]
            depth += (token in _OPEN) - (token in _OPEN.values())
            if depth == 0:
                bound = self.binder(begin, index) if token == ")" else None
                if not bound:
                    return None
                found.append(bound)
                begin = index + 1
        return found if depth == 0 else None

    def let(self, first, last):
        """`let x = E in B`: the first `in` at this level closes the first `let`."""
        depth, equals, at = 0, None, None
        for index in range(first + 1, last + 1):
            token = self.found[index][1]
            depth += (token in _OPEN) - (token in _OPEN.values())
            if depth == 0 and token == "let":
                raise Refused("a `let` inside a `let`'s value")
            if depth == 0 and token == "=" and equals is None:
                equals = index
            if depth == 0 and token == "in":
                at = index
                break
        if equals is None or at is None:
            raise Refused("a `let` that rad2v can't read")
        name, value = span(self.text, self.found, first + 1, equals - 1), span(self.text, self.found, equals + 1, at - 1)
        body = self.word(at + 1, last)
        self.use("body.let")
        return TEMPLATES["body.let"][0].format(name=name.split(" : ")[0], value=value, body=body)

    def word(self, first, last, top=False, both=False):
        first, last = strip_parens(self.text, self.found, first, last)
        head = self.found[first][1]
        if head == "let":
            return self.let(first, last)
        if head in ("λ", "record", "if", "do"):
            raise Refused(f"`{head}` at the top")
        if head in TYPES:
            raise Refused("a type, not a statement")
        if head == "elim":
            return self.elim(first, last)
        arrows = list(self.at_top(first, last, ("→",)))
        if arrows:
            split = arrows[0]
            bound = self.groups(first, split - 1)
            right = self.word(split + 1, last)
            if bound:
                self.use("body.forall")
                return "for every " + ", every ".join(self.bound(*it) for it in bound) + ", " + right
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
        if any(self.at_top(first, last, ("||", "&&"))):
            return self.truth(first, last)
        relations = list(self.at_top(first, last, tuple(RELATIONS)))
        if head == "¬":
            if relations:
                raise Refused("a `¬` before a relation")
            body = self.word(first + 1, last)
            self.use("body.not")
            return TEMPLATES["body.not"][0].format(body=body)
        if head == "Unit" and (first == last or self.found[first + 1][1] == "{"):
            self.use("body.unit")
            return TEMPLATES["body.unit"][0]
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

    def truth(self, first, last):
        """`a || b || c` or `a && b`, of truth values; the two are never mixed at one level."""
        ors, ands = list(self.at_top(first, last, ("||",))), list(self.at_top(first, last, ("&&",)))
        if ors and ands:
            raise Refused("`||` and `&&` at one level")
        words = [self.word(a, b, both=True) for a, b in self.parts(first, last, ors or ands)]
        self.use("body.or" if ors else "body.and")
        return "either " + ", or ".join(words) if ors else ", and ".join(words)

    def operand(self, text):
        """The text of one side of a relation, shown as code; `rad2v.proof_words` notes the names in it."""
        return text

    def holds(self, text, top):
        """The words of an operand with no structure of its own."""
        if top:
            raise Refused("an application has no structure to word")
        self.use("body.holds")
        return TEMPLATES["body.holds"][0].format(text=text)

    @staticmethod
    def bound(names, kind):
        """A bound name and its type; a type left to the compiler (`_`) isn't shown."""
        return f"`{names}`" + ("" if kind == "_" else f" of `{kind}`")

    def and_words(self, parts):
        """The parts of a `×`, in order; a part `(x : T)` binds a name for all that follow it."""
        words = []
        for index, part in enumerate(parts):
            bound = self.binder(*part)
            if bound and index + 1 < len(parts):
                self.use("body.exists")
                words.append(f"for some {self.bound(*bound)}, {self.and_words(parts[index + 1:])}")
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
        if bars and bars[0] == begin:
            begin, bars = begin + 1, bars[1:]  # The first arm may start with its bar.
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
        cases = [(case_words(pattern), text) for pattern, text in arms]
        if value == "result" and all(case for case, _ in cases):
            self.use("body.elim.cases")
            return "; ".join(f"{case}, {text}" for case, text in cases)
        self.use("body.elim")
        cases = "; ".join(f"when `{pattern}`, {text}" for pattern, text in arms)
        return TEMPLATES["body.elim"][0].format(value=value, cases=cases)


def case_words(pattern):
    """`Ok n`, `Err e` or `Err Error.Invalid` as a case of a result, or None for any other pattern."""
    head, _, rest = pattern.partition(" ")
    if head not in ("Ok", "Err") or not rest:
        return None
    if head == "Err" and re.fullmatch(r"[\w-]+(\.[\w-]+)+", rest):
        return f"on `{rest}`"
    side = "on success" if head == "Ok" else "on failure"
    return side if rest == "_" else f"{side} with `{rest}`"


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


def uncommented(text):
    return "\n".join(re.sub(r"(^|\s)--.*$", "", line) for line in (text or "").split("\n"))


def equations(text, name):
    """[([argument patterns], body)] of a definition written as equations, `name p1 (some x) = body`; [] when unread."""
    found = []
    for line in uncommented(text).split("\n"):
        stripped = line.strip()
        if re.match(rf"{re.escape(name)}(?=\s)", stripped) and not re.match(rf"{re.escape(name)}\s*({{[^}}]*}}\s*)?:", stripped):
            found.append([stripped])
        elif found:
            found[-1].append(stripped)
    out = []
    for lines in found:
        head, equals, body = " ".join(it for it in lines if it).partition(" = ")
        patterns = application(head)
        if not equals or not body.strip() or (patterns is None and head.strip() != name):
            return []
        out.append(([it for it in (patterns[1] if patterns else []) if not it.startswith("{")], body.strip()))
    return out if len({len(it[0]) for it in out}) == 1 else []


def definition_body(text, name):
    """(parameters, body) of an AnTT definition of one equation `name p1 p2 = body`, or None."""
    found = equations(text, name)
    if len(found) != 1 or any(not it.replace("-", "_").isidentifier() for it in found[0][0]):
        return None
    return found[0]


def record_fields(text, name):
    """(parameters, [(field, its statement)]) of `pub record Name (a b : T) : Type 0 where pub f : S ...`, or None."""
    lines = uncommented(text).split("\n")
    head, where, _ = " ".join(" ".join(lines).split()).partition(" where ")
    if not where or not re.match(rf"(?:pub )?record {re.escape(name)}\b", head) or not re.search(r": Type \S+$", head):
        return None
    parameters = [it for group in re.findall(r"\(([^():]+):", head) for it in group.split()]
    fields, seen = [], False
    for line in lines:
        if not seen:
            seen = bool(re.search(r"\bwhere\s*$", line))
            continue
        found = re.match(r"\s*(?:pub )?([\w-]+) :\s*(.*)$", line)
        if found and len(line) - len(line.lstrip()) == (fields[0][2] if fields else len(line) - len(line.lstrip())):
            fields.append([found.group(1), found.group(2), len(line) - len(line.lstrip())])
        elif line.strip() and fields:
            fields[-1][1] += " " + line.strip()
        elif line.strip():
            return None
    return (parameters, [(field, body.strip()) for field, body, _ in fields]) if fields else None


def words_in(text):
    return {token for kind, token, _, _ in antt_tokens(text) if kind == "word"}


def bound_names(body):
    """Names that a body binds itself: before a `:` in brackets, after a `λ`, and between `let` and `=`."""
    found, tokens_, index = set(), [it[1] for it in antt_tokens(body)], 0
    for index, token in enumerate(tokens_):
        ends = {"(": ":", "{": ":", "λ": ".", "let": "="}.get(token)
        if ends:
            for other in range(index + 1, len(tokens_)):
                if tokens_[other] == ends:
                    found.update(tokens_[index + 1:other])
                    break
                if token in ("(", "{") and not re.match(r"[\w-]+$", tokens_[other]):
                    break
    return found


def substitute(body, parameters, arguments):
    """The body with each parameter (a whole word) replaced by its argument's text, in parentheses
    unless the argument is one word. None when the counts differ, or when the body binds a name that an
    argument uses: the words would then mean something else. An argument `(λ x. S)` that the body applies
    to one name is replaced by S of that name."""
    if len(parameters) != len(arguments):
        return None
    bound = bound_names(body)
    if any(words_in(it) & bound for it in arguments if not it.lstrip("(").startswith("λ")) or bound & set(parameters):
        return None
    mapping = dict(zip(parameters, arguments))
    out, last, found = [], 0, list(antt_tokens(body))
    for index, (kind, token, start, end) in enumerate(found):
        if start < last or kind != "word" or token not in mapping or (index and found[index - 1][1] == "." and found[index - 1][3] == start):
            continue
        value = mapping[token]
        after = argument_after(body, found, index)
        before = found[index - 1][1] if index else "("
        if value.lstrip("(").startswith("λ"):
            inside = value[1:-1].strip() if value.startswith("(") else value
            function = re.match(r"λ (\w+)\. (.*)$", inside)
            if not function or not after or (words_in(after[0]) & bound_names(function.group(2))):
                return None
            statement = substitute(function.group(2), [function.group(1)], [after[0]]) if after[0] != function.group(1) else function.group(2)
            if not statement or (words_in(function.group(2)) - {function.group(1)}) & bound:
                return None
            out.append(body[last:start] + f"({statement})")
            last = after[1]
            continue
        if value.startswith("(") and after and before in ("(", "×", "→", "⊎", "¬", ",", "↦"):
            value = value[1:-1].strip()  # `P x` with P = `(F a)` is `F a x`.
        elif len(value.split()) > 1 and not (value.startswith("(") and value.endswith(")")):
            value = f"({value})"
        out.append(body[last:start] + value)
        last = end
    out.append(body[last:])
    return "".join(out)


def argument_after(body, found, index):
    """(text, end) of the argument that follows a token, one word (with its fields) or one group in brackets, or None."""
    at = index + 1
    if at >= len(found) or found[at][2] == found[index][3]:
        return None
    if found[at][1] == "(":
        depth = 0
        for other in range(at, len(found)):
            depth += (found[other][1] in _OPEN) - (found[other][1] in _OPEN.values())
            if depth == 0:
                return body[found[at][2]:found[other][3]], found[other][3]
        return None
    if found[at][0] != "word" or not re.match(r"\w", found[at][1]) or found[at][1] in ("λ", "elim", "in", "let"):
        return None
    while at + 2 < len(found) and found[at + 1][1] == "." and found[at + 1][2] == found[at][3] and found[at + 2][2] == found[at + 1][3]:
        at += 2
    return body[found[index + 1][2]:found[at][3]], found[at][3]


def by_cases(found, arguments):
    """The equations of a definition applied to arguments, as one `elim`, when they differ in one argument only."""
    varied = [i for i in range(len(arguments)) if len({patterns[i] for patterns, _ in found}) > 1 or not re.fullmatch(r"[\w-]+", found[0][0][i])]
    if len(varied) != 1 or any(len(patterns) != len(arguments) for patterns, _ in found):
        return None
    at, arms = varied[0], []
    others = [i for i in range(len(arguments)) if i != at]
    for patterns, body in found:
        pattern = patterns[at][1:-1].strip() if patterns[at].startswith("(") else patterns[at]
        if words_in(pattern) & set().union(*(words_in(arguments[i]) for i in others)):
            return None  # The pattern would bind a name that an argument uses.
        named = [i for i in others if patterns[i] != "_"]
        body = substitute(body, [patterns[i] for i in named], [arguments[i] for i in named])
        if body is None:
            return None
        arms.append(f"{pattern} ↦ {body}")
    value = arguments[at]
    return f"elim {value} [ {' | '.join(arms)} ]"


def is_statement(text, name):
    """Whether a definition gives a statement (`… → Type 0`) or a truth value (`… → Bool`), which its
    body's words can say; a number, a list or a type of functions isn't one."""
    joined = " ".join(uncommented(text).split())
    if re.match(rf"(?:pub )?record {re.escape(name)}\b.*? : Type \S+ where ", joined):
        return True
    found = re.match(rf"(?:abbrev|unfoldable)?\s*(?:pub )?{re.escape(name)}\b[^:]*:(.*?) {re.escape(name)}\b", joined)
    result = found.group(1).split(" unfolding ")[0].split("→")[-1].strip() if found else ""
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
        if token == "λ" and items:
            items.append(text[start:].strip())  # A `λ` as the last argument reaches to the end.
            break
        if kind not in ("word", "name", "string") or token in ("λ", "elim", "×", "⊎", "→", "≡", "<", "≤", "↦", "|"):
            return None
        items.append(token)
        index += 1
    if len(items) < 2:
        return None
    return items[0], items[1:]
