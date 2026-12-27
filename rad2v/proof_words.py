"""The Proof tab's words for a contract clause: each definition that the clause names, unfolded one level.

A clause's structure is worded by the content templates of `rad2v.antt_words`. Where that leaves the
name of a definition, this module says in its place, in this order:

1. `template`: the words of the definition's body, when a content template words it and nothing in it is
   left that only names another definition;
2. `author`: the author's comment on the definition, quoted and labelled (the compiler checked the
   definition, not the words);
3. `template`, one level further: the words of the body, each definition in it unfolded the same way;
4. `original`: the text as it is, marked "no plain wording yet". This is a gap, counted and listed.

The name stays in the sentence, and links to Definitions. A definition that stands for a value inside a
relation (`result ≡ specs.sum self.now`) keeps its place in the code, and its words follow in brackets.
`Said.names` records how each name was worded: `[name, definition id or None, how]`.
"""

from . import antt_words
from . import templates as tpl
from .lexer import antt_tokens

DEEPEST = 3
LONGEST_NOTE = 110  # A comment longer than this goes under the row, not into the sentence.
NO_WORDS = "no plain wording yet"
# `Own Claim io.log` says that Claim holds of the calls after each step: the clause's lead says it.
CLAIM_OF_LOG = "Own"


def last_part(name):
    return name.split(".")[-1]


def dotted_words(text):
    """The names in a text, `specs.Behind` as one: [(name, start, end)]."""
    found = []
    for kind, token, start, end in antt_tokens(text):
        if kind == "word" and found and text[found[-1][2]:start] == ".":
            found[-1] = (found[-1][0] + "." + token, found[-1][1], end)
        elif kind == "word":
            found.append((token, start, end))
    return found


class Said:
    """What the words of one clause used: templates, fact ids, names, notes and whether a part has no words."""

    def __init__(self):
        self.templates, self.ids, self.names, self.notes = [], [], [], []

    def add(self, name, ident, how):
        if [name, ident, how] not in self.names:
            self.names.append([name, ident, how])


class Unfolder(antt_words.Worder):
    def __init__(self, text, view, names, said, depth):
        super().__init__(" ".join(text.split()))
        self.view, self.names, self.said, self.depth = view, names, said, depth
        self.bare = []  # Operands that only name a definition, seen when `said` is None (a trial).
        self.brackets = []

    def words(self):
        try:
            return self.word(0, len(self.found) - 1, top=self.depth == 0)
        except (antt_words.Refused, IndexError, KeyError, ValueError):
            return None

    def named(self, text):
        return [(name, self.names[last_part(name)]) for name, _, _ in dotted_words(text) if last_part(name) in self.names]

    def operand(self, text):
        if "λ" in text:
            self.bare.append(text)
        if self.said:
            for name, key in self.named(text):
                if self.view.definitions[key]["logic"]:
                    continue
                bracket = self.view.note_on(last_part(name), key, self.said)
                if bracket and bracket not in self.brackets:
                    self.brackets.append(bracket)
        return text

    def holds(self, text, top):
        found = dotted_words(text)
        head = found[0][0] if found and found[0][1] == 0 else ""
        key = self.names.get(last_part(head))
        if head and last_part(head) == CLAIM_OF_LOG and text.endswith("io.log"):
            # The claim is the first definition named after `Own`.
            inner = next(((name, self.names[last_part(name)], start) for name, start, _ in found[1:] if last_part(name) in self.names), None)
            if inner:
                rest = text[inner[2]:-len("io.log")].strip()
                rest = rest[:-1] if rest.count(")") > rest.count("(") else rest
                return self.definition(inner[0], inner[1], rest)
        if key and not self.view.definitions[key]["logic"]:
            return self.definition(head, key, text)
        self.bare.append(text)
        if self.said is None:
            return super().holds(text, False)
        if top:
            # A clause that is only an application of a name that rad2v found no definition for.
            self.said.add(last_part(head) or text, None, "original")
            return f"`{text}` ({NO_WORDS})"
        self.operand(text)
        return super().holds(text, False)

    def definition(self, name, key, text):
        if self.said is None:
            self.bare.append(text)
            return super().holds(text, False)
        return self.view.unfolded(last_part(name), key, text, self.names, self.said, self.depth)


class ProofWords:
    """Mixed into `Pack`: `said_by(clause)` is a clause in the Proof tab's words."""

    def note_on(self, name, key, said):
        """The bracket after a value that a definition computes, or None when its words go under the row."""
        ident = self.definition_fact(key)
        said.ids.append(ident)
        comments = self.comments_of(key)
        if not comments:
            said.add(name, ident, "original")
            return tpl.render("proof.note.none", name=name)
        said.add(name, ident, "author")
        said.ids.append(self.comment_fact(comments[0]))
        text = tpl.render("proof.note.author", name=name, text=" ".join(comments[0]["text"].split()))
        if len(comments[0]["text"]) <= LONGEST_NOTE:
            return text
        said.notes.append(text[0].upper() + text[1:] + ".")
        return None

    def unfolded(self, name, key, text, names, said, depth):
        """The words that stand for `text`, an application of the definition `key`."""
        row, ident = self.definitions[key], self.definition_fact(key)
        said.ids.append(ident)
        application = antt_words.application(text)
        arguments = application[1] if application else []
        parsed = antt_words.definition_body(row["text"], row["name"])
        body = None
        if parsed and len(parsed[0]) == len(arguments):
            body = antt_words.substitute(parsed[1], parsed[0], arguments)
        inner = dict(names)
        inner.update({last_part(it["name"]): it["key"] for it in row["uses"] if it["key"] in self.definitions})
        trial = Unfolder(body, self, inner, None, depth + 1) if body else None
        structured = trial and trial.words() if antt_words.is_statement(row["text"], row["name"]) else None
        comments = self.comments_of(key)
        if structured and (not trial.bare or not comments) and depth < DEEPEST and trial.used != ["body.holds"]:
            full = Unfolder(body, self, inner, said, depth + 1)
            words = full.words()
            said.templates += full.used
            said.add(name, ident, "template")
            return tpl.render("proof.unfolded", words=words + "".join(f" ({it})" for it in full.brackets), name=name)
        if comments:
            said.add(name, ident, "author")
            said.ids.append(self.comment_fact(comments[0]))
            given = self.given(parsed, arguments)
            for other, other_key in Unfolder(text, self, names, None, depth).named(text)[1:]:
                self.note_argument(last_part(other), other_key, names, said, depth)
            return tpl.render("proof.author", text=" ".join(comments[0]["text"].split()), name=name, given=given)
        said.add(name, ident, "original")
        return tpl.render("proof.no_words", text=text)

    @staticmethod
    def given(parsed, arguments):
        """The arguments of a definition, by its parameters' names, but for those that are the calls themselves."""
        if not parsed or len(parsed[0]) != len(arguments):
            return ""
        shown = [f"`{a}` = `{b}`" for a, b in zip(parsed[0], arguments) if "io." not in b and a != b]
        return ", with " + ", ".join(shown) if shown else ""

    def note_argument(self, name, key, names, said, depth):
        """A definition that another one is applied to: its words go under the row."""
        row = self.definitions[key]
        if row["logic"] or any(it[0] == name for it in said.names):
            return
        ident = self.definition_fact(key)
        said.ids.append(ident)
        parsed = antt_words.definition_body(row["text"], row["name"])
        inner = {last_part(it["name"]): it["key"] for it in row["uses"] if it["key"] in self.definitions}
        if parsed and antt_words.is_statement(row["text"], row["name"]):
            trial = Unfolder(parsed[1], self, inner, None, 1)
            if trial.words() and trial.used != ["body.holds"] and not trial.bare:
                full = Unfolder(parsed[1], self, inner, said, 1)
                words = full.words()
                said.templates += full.used
                said.add(name, ident, "template")
                said.notes.append(tpl.render("proof.note.words", name=name, words=words + "".join(f" ({it})" for it in full.brackets)))
                return
        bracket = self.note_on(name, key, said)
        if bracket:
            said.notes.append(bracket[0].upper() + bracket[1:] + ".")

    def said_by(self, clause, lead):
        """(sentence, Said) of a clause: its lead, then its words."""
        said = Said()
        names = {}
        for key in self.clause_definitions.get(clause["id"], []):
            names.setdefault(self.definitions[key]["name"], key)
        said.ids.append(self.clause_fact(clause))
        text = " ".join(clause["text"].split())
        unfolder = Unfolder(text, self, names, said, 0)
        words = unfolder.words()
        if words is None:
            for name, key in unfolder.named(text) or [(text, None)]:
                if key is None or not self.definitions[key]["logic"]:
                    said.add(last_part(name), self.definition_fact(key) if key else None, "original")
            words = f"`{text}` ({NO_WORDS})"
        said.templates += [it for it in unfolder.used if it not in said.templates]
        return f"{lead}{words}{''.join(f' ({it})' for it in unfolder.brackets)}.", said
