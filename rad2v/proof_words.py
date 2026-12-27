"""The Proof tab's words for a contract clause: each definition that the clause names, unfolded one level.

A clause's structure is worded by the content templates of `rad2v.antt_words`. Where that leaves the
name of a definition, this module says in its place, in this order:

1. `template`: the words of the definition's body, when a content template words it and nothing in it is
   left that only names another definition;
2. `author`: the author's comment on the definition, quoted and labelled (the compiler checked the
   definition, not the words);
3. `template`, one level further: the words of the body, each definition in it unfolded the same way;
   A predicate by cases, a record of statements and a predicate of a log's last call are worded too (P8a);
4. `original`: the text as it is, marked "no plain wording yet". This is a gap, counted and listed.

The name stays in the sentence, and links to Definitions. A definition that stands for a value inside a
relation (`result ≡ specs.sum self.now`) keeps its place in the code, and its words follow in brackets: the
author's comment, or which function returns it, by that function's contract, or what makes it true.
`Said.names` records how each name was worded: `[name, definition id or None, how]`.
"""

import re

from . import antt_words
from . import templates as tpl
from .lexer import antt_tokens

DEEPEST = 3
LONGEST_NOTE = 110  # A comment longer than this goes under the row, not into the sentence.
LONGEST_WORDS = 240  # The words of a definition longer than this go under the row too.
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
        self.open = []  # The definitions whose words are being written, outermost first.
        self.below = {}  # {what the sentence says of a definition whose words are under the row: (those words, their note)}
        self.item = None  # The function whose clause this is.

    def add(self, name, ident, how):
        if [name, ident, how] not in self.names:
            self.names.append([name, ident, how])


def strip(argument):
    return argument[1:-1].strip() if argument.startswith("(") and argument.endswith(")") else argument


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

    def twins(self):
        """{definition: (function, clause)} for each value that a function's contract says it returns: an `ensures` clause
        that is only `result ≡ F a b` (or `f result ≡ F a b`), where a and b are the function's own parameters."""
        if self._twins is None:
            self._twins = {}
            for item in self.part_items:
                own = [it.split(":")[0].split()[-1].lstrip("&") if it.strip() else "" for it in re.split(r",(?![^(<\[]*[)>\]])", self.items[item]["parameters"] or "")]
                own = {it for it in own if it} | {"self"}
                for clause in self.clauses.get(self.rows[item]["contract_item"] or item, []):
                    found = re.fullmatch(r"(?:([\w.-]+) )?result ≡ ([\w.-]+)((?: [\w-]+(?:\.now|\.old)?)+)", " ".join(clause["text"].split()))
                    given = [it.partition(".")[0] for it in found.group(3).split()] if found else []
                    if clause["kind"] != "ensures" or not found or len(set(given)) != len(given) or not set(given) <= own:
                        continue
                    for key in self.clause_definitions.get(clause["id"], []):
                        if self.definitions[key]["name"] == last_part(found.group(2)):
                            self._twins.setdefault(key, []).append((item, clause, found.group(1)))
        return self._twins

    _twins = None

    def twin_words(self, name, key, said):
        """What a definition stands for, when a function's contract says that it returns it."""
        found = self.twins().get(key, [])
        if not found:
            return None
        item, clause, through = next((it for it in found if it[0] == said.item), None) or self.returned_by(key, name)
        said.ids += [self.fid(item), self.clause_fact(clause)]
        if item == said.item:
            return tpl.render("proof.note.twin.self", name=name)
        words = self.comments_of(item)
        text = tpl.render("proof.note.twin", name=name, function=self.name(item), through=tpl.render("proof.note.twin.through", value=through) if through else "")
        if words and len(words[0]["text"]) <= LONGEST_NOTE:
            said.ids.append(self.comment_fact(words[0]))
            text += tpl.render("proof.note.twin.author", text=" ".join(words[0]["text"].split()))
        return text

    def theorem(self, clause):
        """[(sentence, ids, source)] that link a promise to what its values are: what its definition is applied to, which
        function returns each value it names, by that function's contract, and how that value is defined."""
        text = " ".join(clause["text"].split())
        names = {self.definitions[key]["name"]: key for key in self.clause_definitions.get(clause["id"], [])}
        cid, out, application = self.clause_fact(clause), [], antt_words.application(text)
        key = names.get(last_part(application[0])) if application else None
        comments = self.comments_of(key) if key else []
        if key and comments and not self.definitions[key]["logic"]:
            row = self.definitions[key]
            parameters = re.findall(r"[\w-]+", " ".join(re.findall(r"\(([^():]+):", " ".join(row["text"].split()).partition(" = ")[0])))
            parsed = antt_words.definition_body(row["text"], row["name"])
            parameters = parsed[0] if parsed else parameters
            said = tpl.render("proof.author", text=" ".join(comments[0]["text"].split()), name=row["name"], given="").rstrip(".") + "."
            if len(parameters) == len(application[1]):
                given = " and ".join(f"`{a}` is `{b}`" for a, b in zip(parameters, (strip(it) for it in application[1])) if a != b)
                said += " " + tpl.render("theorem.given", given=given) if given else ""
            out.append((said, [cid, self.definition_fact(key), self.comment_fact(comments[0])], "author"))
        told, waiting = set(), [names[last_part(it)] for it, _, _ in dotted_words(text) if last_part(it) in names]
        written = {last_part(it): it for it, _, _ in reversed(dotted_words(text))}
        for key in dict.fromkeys(waiting):
            found = self.twins().get(key, [])
            if not found or key in told or found[0][0] == clause["item"]:
                continue
            out += self.returns(key, written.get(self.definitions[key]["name"], self.definitions[key]["name"]), told)
        return out

    def returns(self, key, written, told):
        """Which function returns a value, and the value's definition by its one equation, with the names in it explained."""
        told.add(key)
        name, row = self.definitions[key]["name"], self.definitions[key]
        item, clause, through = self.returned_by(key, name)
        words = self.comments_of(item)
        ids = [self.definition_fact(key), self.fid(item), self.clause_fact(clause)] + ([self.comment_fact(words[0])] if words else [])
        through = tpl.render("proof.note.twin.through", value=through) if through else ""
        comment = f" (\"{' '.join(words[0]['text'].split())}\", author's words)" if words else ""
        sentence = tpl.render("theorem.returns", name=written, function=self.name(item), through=through, comment=comment)
        parsed = antt_words.definition_body(row["text"], row["name"])
        if parsed and len(parsed[1]) <= LONGEST_NOTE:
            uses, explained = {it["key"] for it in row["uses"]}, []
            for other in dict.fromkeys(it[0] for it in dotted_words(parsed[1])):
                target = next((it for it in uses if it in self.definitions and self.definitions[it]["name"] == last_part(other)), None)
                if not target or target == key:
                    continue
                comments = self.comments_of(target)
                if comments:
                    explained.append(f"`{other}` is \"{' '.join(comments[0]['text'].split())}\" (author's words)")
                    ids += [self.definition_fact(target), self.comment_fact(comments[0])]
                elif self.twins().get(target):
                    inner, own, way = self.returned_by(target, last_part(other))
                    way = tpl.render("proof.note.twin.through", value=way) if way else ""
                    explained.append(f"`{other}` is what the function `{self.name(inner)}` returns{way}, by its contract")
                    ids += [self.definition_fact(target), self.fid(inner), self.clause_fact(own)]
            sentence += " " + tpl.render("theorem.defined", value=" ".join([name] + list(parsed[0])), body=parsed[1],
                                         comments=", where " + ", and ".join(explained) if explained else "")
        return [(sentence, list(dict.fromkeys(ids)), "author" if words else "template")]

    def returned_by(self, key, name):
        """(function, clause, reading): the function of the definition's own name and crate first, since another one may
        return the same value."""
        file = self.definitions[key]["file"]
        return min(self.twins()[key], key=lambda it: (self.name(it[0]).split("::")[-1] != name, not file.startswith(self.items[it[0]]["crate"] + "/"), it[0]))

    def truth_words(self, name, key, said):
        """What makes a truth value true, from its definition's one equation."""
        row = self.definitions[key]
        parsed = antt_words.definition_body(row["text"], row["name"])
        worded = antt_words.word(parsed[1]) if parsed and antt_words.is_statement(row["text"], row["name"]) else None
        if not worded:
            return None
        said.templates += [it for it in worded[1] if it not in said.templates]
        return tpl.render("proof.note.truth", application=" ".join([name] + list(parsed[0])), words=worded[0])

    def note_on(self, name, key, said):
        """The bracket after a value that a definition computes, or None when its words go under the row."""
        ident = self.definition_fact(key)
        said.ids.append(ident)
        comments = self.comments_of(key)
        text = None if comments else self.twin_words(name, key, said) or self.truth_words(name, key, said)
        if text:
            said.add(name, ident, "template")
            if len(text) <= LONGEST_NOTE:
                return text
            note = text[0].upper() + text[1:] + "."
            if note not in said.notes:
                said.notes.append(note)
            return None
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
        inner = dict(names)
        inner.update({last_part(it["name"]): it["key"] for it in row["uses"] if it["key"] in self.definitions})
        comments = self.comments_of(key)
        if key in said.open:
            return antt_words.TEMPLATES["body.holds"][0].format(text=text)  # Within its own words: they say it already.
        if depth >= DEEPEST and not comments:
            # Too deep for the sentence: the name stays, and its definition's words go under the row.
            self.note_argument(name, key, names, said, depth)
            if [name, ident, "template"] in said.names:
                return antt_words.TEMPLATES["body.holds"][0].format(text=text)
            return tpl.render("proof.no_words", text=text)
        said.open.append(key)
        before = len(said.notes)
        words = self.body_words(row, arguments, inner, said, depth, bool(comments))
        said.open.pop()
        if words:
            said.add(name, ident, "template")
            if words in said.below:
                # The body only names another definition, whose words are under the row: they are this one's words.
                words, note = said.below[words]
                said.notes[before:] = [it for it in said.notes[before:] if it != note]
            elif len(words) <= LONGEST_WORDS:
                return tpl.render("proof.unfolded", words=words, name=name)
            note = tpl.render("proof.note.long", text=text, words=words)
            if note not in said.notes:
                said.notes.append(note)
            sentence = tpl.render("proof.unfolded.below", text=text)
            said.below[sentence] = (words, note)
            return sentence
        if comments:
            said.add(name, ident, "author")
            said.ids.append(self.comment_fact(comments[0]))
            given = self.given(parsed, arguments)
            for other, other_key in Unfolder(text, self, names, None, depth).named(text)[1:]:
                self.note_argument(last_part(other), other_key, names, said, depth)
            return tpl.render("proof.author", text=" ".join(comments[0]["text"].split()), name=name, given=given)
        said.add(name, ident, "original")
        return tpl.render("proof.no_words", text=text)

    def body_words(self, row, arguments, inner, said, depth, commented):
        """The words of a definition's body applied to its arguments, or None. A body is worded whole or not at all: a
        part with no words, or a record's field that isn't a statement, leaves the definition as its original text."""
        if not antt_words.is_statement(row["text"], row["name"]):
            return None
        record = antt_words.record_fields(row["text"], row["name"])
        if record:
            if len(record[0]) != len(arguments):
                return None
            fields = [(field, antt_words.substitute(body, record[0], arguments)) for field, body in record[1]]
            if any(body is None or not self.says_something(body, inner) for _, body in fields):
                return None
        else:
            found = antt_words.equations(row["text"], row["name"])
            if not found:
                return None
            if len(found) > 1:
                body = antt_words.by_cases(found, arguments) if len(found[0][0]) == len(arguments) else None
            else:
                parsed = antt_words.definition_body(row["text"], row["name"])
                missing = len(arguments) - len(parsed[0]) if parsed else -1
                if missing > 0 and antt_words.application(parsed[1]):
                    # `F = G a`: F of x is G a of x.
                    parsed = (parsed[0], parsed[1] + " " + " ".join(arguments[len(parsed[0]):]))
                    arguments = arguments[:len(parsed[0])]
                body = antt_words.substitute(parsed[1], parsed[0], arguments) if parsed and len(parsed[0]) == len(arguments) else None
            if not body:
                return None
            fields = [(None, body)]
        trials = [Unfolder(body, self, inner, None, depth + 1) for _, body in fields]
        if not all(it.words() for it in trials):
            return None
        if any(it.bare for it in trials) and commented:
            return None  # The author's comment says more than a body that only names other definitions.
        only_name = not record and trials[0].used == ["body.holds"]
        if only_name and not self.says_something(fields[0][1], inner):
            return None
        kept = (list(said.ids), list(said.names), list(said.notes), list(said.templates))
        words = []
        for field, body in fields:
            full = Unfolder(body, self, inner, said, depth + 1)
            sentence = full.words() + "".join(f" ({it})" for it in full.brackets)
            said.templates += [it for it in full.used if it not in said.templates]
            words.append(f"(`{field}`) {sentence}" if field else sentence)
        if only_name and NO_WORDS in words[0]:
            said.ids, said.names, said.notes, said.templates = kept
            return None
        if record:
            said.templates.append("body.record")
            return antt_words.TEMPLATES["body.record"][0].format(fields="; ".join(words))
        return words[0]

    def says_something(self, body, names):
        """Whether a body is a statement: it has a structure to word, or applies a definition that gives a statement."""
        if antt_words.word(body):
            return True
        application = antt_words.application(body)
        key = names.get(last_part(application[0])) if application else None
        return bool(key) and antt_words.is_statement(self.definitions[key]["text"], self.definitions[key]["name"])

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
        inner = {last_part(it["name"]): it["key"] for it in row["uses"] if it["key"] in self.definitions}
        parsed = antt_words.record_fields(row["text"], row["name"]) or antt_words.definition_body(row["text"], row["name"])
        if parsed and not self.comments_of(key):
            said.open.append(key)
            words = self.body_words(row, list(parsed[0]), inner, said, DEEPEST - 1, False)
            said.open.pop()
            if words:
                said.add(name, ident, "template")
                said.notes.append(tpl.render("proof.note.words", name=" ".join([name] + list(parsed[0])), words=words))
                return
        bracket = self.note_on(name, key, said)
        if bracket:
            said.notes.append(bracket[0].upper() + bracket[1:] + ".")

    def said_by(self, clause, lead):
        """(sentence, Said) of a clause: its lead, then its words."""
        said = Said()
        said.item = clause["item"]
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
