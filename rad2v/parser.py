"""Items, contract clauses and calls of one Rattle file.

A tolerant scanner, not a parser of the whole language. It follows the order of parts in
`compiler/syntax/src/parser/{items,signatures}.rt`: attributes, visibility, modifiers, the header,
clauses, then a body. The braces of a clause hold AnTT text, which is kept as it is.
"""

import re

from .lexer import KEYWORDS, ScanError, Source, antt_end

CLAUSE_WORDS = ("always", "canceled", "panics_only_if", "spec", "total_if")
MARKS = ("total", "never_panics", "unconfined", "partial")
ITEM_WORDS = frozenset(
    "fn struct enum trait impl type static mod use extern ghost pub final".split()
)
_OPENERS, _CLOSERS = {"(": ")", "[": "]", "{": "}"}, {")", "]", "}"}
_ANGLES = {"<": 1, "<<": 2, ">": -1, ">>": -2, ">=": -1, ">>=": -2}
_VALUE_KEYWORDS = frozenset(["self", "true", "false", "await"])


def impl_name(trait, subject, alias, levels):
    """An impl's name by its header's words, as `resolve/src/collect/impl_name.rt` makes it."""
    words = ([trait, "for"] if trait else []) + [subject] + (["as", alias] if alias else [])
    text = re.sub(r"//[^\n]*", " ", " ".join(words))
    for level in levels:
        text = re.sub(rf"(?<=[<,])\s*{re.escape(level)}\s*(?=[,>])", "", text)
    return "-".join(["impl"] + re.findall(r"[A-Za-z0-9][A-Za-z0-9_]*", text))


class Scope:
    """Where an item is: its module's path, the names of what encloses it, and its settings."""

    __slots__ = ("module", "path", "container", "owners", "macro", "dialect", "cfg_test")

    def __init__(
        self, module, path, container=None, owners=(), macro="", dialect="rattle", cfg_test=False
    ):
        self.module, self.path, self.container = module, path, container
        self.owners, self.macro, self.dialect, self.cfg_test = owners, macro, dialect, cfg_test

    def inner(self, **changes):
        parts = {name: getattr(self, name) for name in self.__slots__}
        parts.update(changes)
        return Scope(**parts)


class FileParser:
    def __init__(self, text, scope):
        self.source, self.text = Source(text), text
        self.root = scope
        self.items, self.modules, self.ghosts, self.diagnostics = [], [], [], []
        self.inner_attributes, self.uses, self.imports = [], [], []
        # Item-level macro calls, `macro_rules!` definitions and `type` names, for `rad2v.macros` and `rad2v.receivers`.
        self.macro_calls, self.macro_rules, self.aliases = [], [], []
        self._joined = set()

    # Tokens

    def at(self, position):
        return self.source.token(position)

    def after(self, token):
        return self.source.token(token.end)

    def fail(self, message, position):
        raise ScanError(message, position)

    def expect(self, position, text):
        token = self.at(position)
        if token.text != text:
            self.fail(f"expected `{text}`, found `{token.text}`", token.start)
        return token.end

    def group_end(self, position):
        """Past the bracket that closes the one at `position`."""
        stack, token = [], self.at(position)
        while True:
            if token.kind == "end":
                self.fail("unclosed bracket", position)
            if token.kind == "punct":
                if token.text in _OPENERS:
                    stack.append(_OPENERS[token.text])
                elif token.text in _CLOSERS:
                    if not stack or token.text != stack.pop():
                        self.fail("mismatched bracket", token.start)
                    if not stack:
                        return token.end
            token = self.after(token)

    def angles_end(self, position):
        """Past the `>` that closes the `<` at `position`. A `>>` may close an outer one too."""
        depth, token = 0, self.at(position)
        while True:
            if token.kind == "end" or token.text == ";" or token.text in _CLOSERS:
                self.fail("unclosed `<`", position)
            if token.text in _OPENERS:
                token = self.at(self.group_end(token.start))
                continue
            if token.kind == "punct" and token.text in _ANGLES:
                change = _ANGLES[token.text]
                if depth + change <= 0:
                    return token.start + depth
                depth += change
            token = self.after(token)

    # Clauses

    def at_clause(self, token):
        if token.kind != "word":
            return False
        if token.text in ("requires", "ensures", "ghost"):
            return True
        if token.text == "for":
            return self.after(token).kind == "string"
        if token.text in CLAUSE_WORDS:
            second = self.after(token)
            return second.text == "{" or (second.kind == "word" and second.text not in KEYWORDS)
        return False

    def clauses(self, position):
        found = []
        while True:
            first = self.at(position)
            if not self.at_clause(first):
                return found, position
            starred, name, kind = False, None, first.text
            token = self.after(first)
            if kind == "ghost":
                name = token.text
                token = self.at(self.expect(token.end, ":"))
            elif kind == "for":
                name = token.text.strip('"')
                token = self.after(token)
            else:
                if token.text == "*":
                    starred, token = True, self.after(token)
                if token.kind == "word":
                    name, token = token.text, self.after(token)
            if token.text != "{":
                self.fail("expected a clause's `{`", token.start)
            end = antt_end(self.text, token.start)
            if name == "io" and kind != "ghost":
                kind, name = f"{kind} io", None
            elif kind == "spec" and name in ("rows", "defaults"):
                kind, name = f"spec {name}", None
            found.append({
                "kind": kind + ("*" if starred else ""),
                "name": name,
                "text": self.text[token.start + 1:end - 1].strip(),
                "start": first.start,
                "end": end,
            })
            position = end

    def header_end(self, position, stops):
        """Skips a type, bounds or a `where`, up to a clause or one of `stops` outside brackets."""
        while True:
            token = self.at(position)
            if token.kind == "end" or token.text in stops or self.at_clause(token):
                return position
            if token.text in _CLOSERS:
                return position
            if token.text in _OPENERS:
                position = self.group_end(token.start)
            elif token.text in ("<", "<<"):
                position = self.angles_end(token.start)
            elif token.text == ">=" and self.after(token).text == "{":
                # A level's bound, as in `where l >= { m + 1 }`.
                position = self.group_end(self.after(token).start)
            else:
                position = token.end

    # Attributes

    def attributes(self, position):
        found = []
        while True:
            token = self.at(position)
            second = self.after(token) if token.text == "#" else None
            if not second or second.text != "[":
                return found, position
            end = self.group_end(second.start)
            found.append({
                "text": self.text[second.start + 1:end - 1].strip(), "start": token.start,
            })
            position = end

    # Items

    def run(self):
        try:
            self.item_list(0, self.root, "")
        except ScanError as error:
            self.note(error)
        return self

    def note(self, error):
        self.diagnostics.append({"message": error.message, "start": error.position})

    def item_list(self, position, scope, closer):
        while True:
            token = self.at(position)
            if token.kind == "end":
                if closer:
                    self.fail(f"expected `{closer}`", token.start)
                return position
            if token.text == closer:
                return token.end
            if token.text == "#" and self.after(token).text == "!":
                bracket = self.after(self.after(token))
                end = self.group_end(bracket.start)
                self.inner_attributes.append({
                    "module": scope.module,
                    "text": self.text[bracket.start + 1:end - 1].strip(),
                    "start": token.start,
                })
                position = end
                continue
            try:
                position = self.item(position, scope)
            except ScanError as error:
                # Go on after this item's `;` or block, as the compiler's recovery does.
                self.note(error)
                position = self.recover(position)

    def recover(self, position):
        token = self.at(position)
        while token.kind != "end":
            if token.text == ";" or token.text == "}":
                return token.end
            if token.text == "{":
                try:
                    return self.group_end(token.start)
                except ScanError:
                    return token.end
            token = self.after(token)
        return token.end

    def at_item(self, token):
        if token.kind != "word":
            return False
        second = self.after(token)
        if token.text == "fn":
            return second.kind == "word"
        if token.text == "const":
            return second.text not in ("{", "|", "||", "move")
        if token.text == "static":
            return second.kind == "word" and second.text != "move"
        if token.text == "unsafe":
            return second.text in ("fn", "impl", "trait", "extern")
        if token.text == "async":
            return second.text in ("fn", "unsafe")
        if token.text in ("asm", "safe"):
            return second.text in ("fn", "static")
        if token.text == "macro_rules":
            return second.text == "!"
        return token.text in ITEM_WORDS

    def item(self, position, scope):
        start = self.at(position).start
        attributes, position = self.attributes(position)
        token = self.at(position)
        visibility, modifiers = "", []
        if token.text == "pub":
            visibility, token = "pub", self.after(token)
            if token.text == "(" and self.after(token).text in ("crate", "self", "super", "in"):
                end = self.group_end(token.start)
                visibility = "pub" + " ".join(self.text[token.start:end].split())
                token = self.at(end)
        while token.text in ("final", "const", "async", "unsafe", "asm", "safe"):
            follows = self.after(token).text
            if token.text == "const" and follows not in ("async", "unsafe", "extern", "fn"):
                break
            modifiers.append(token.text)
            token = self.after(token)
        about = {
            "start": start, "attributes": attributes, "visibility": visibility,
            "modifiers": modifiers,
        }
        word = token.text
        if word == "extern":
            second = self.after(token)
            if second.kind == "string":
                about["abi"] = second.text.strip('"')
                third = self.after(second)
                if third.text == "{":
                    name = f"extern {second.text}"
                    return self.container("extern", third.start, about, scope, name)
                token, word = third, third.text
        if word == "fn":
            return self.function(token.end, about, scope)
        if word in ("struct", "enum"):
            return self.type_item(word, token.end, about, scope)
        if word == "trait":
            return self.trait_item(token.end, about, scope)
        if word == "impl":
            return self.impl_item(token.end, about, scope)
        if word == "mod":
            return self.module_item(token.end, about, scope)
        if word == "ghost":
            return self.ghost_item(token, scope)
        if word in ("const", "static"):
            return self.value_item(word, token.end, about, scope)
        if word == "use":
            end = self.until_semicolon(token.end)
            self.uses.append({
                "module": scope.module, "text": " ".join(self.text[token.end:end - 1].split()),
                "start": start, "visibility": visibility,
            })
            return end
        if word in ("type", "extern"):
            end = self.until_semicolon(token.end)
            if word == "type" and not scope.container:
                self.aliases.append({"name": self.after(token).text, "text": self.text[self.after(token).end:end - 1]})
            return end
        if word == "macro_rules" and self.after(token).text == "!":
            name = self.after(self.after(token))
            opener = self.after(name)
            end = self.group_end(opener.start)
            self.add("macro", name.text, about, scope, end, name.end)
            self.macro_rules.append({"name": name.text, "start": opener.end, "end": end - 1})
            self.macro_items(opener.end, end - 1, scope.inner(macro="rules"))
            return self.past_semicolon(end, opener.text)
        if token.kind == "word" or token.text == "::":
            return self.macro_item(token, scope)
        return self.fail(f"expected an item, found `{token.text}`", token.start)

    def past_semicolon(self, position, opener):
        token = self.at(position)
        return token.end if opener != "{" and token.text == ";" else position

    def until_semicolon(self, position):
        while True:
            token = self.at(position)
            if token.kind == "end" or token.text in _CLOSERS:
                self.fail("expected `;`", token.start)
            if token.text == ";":
                return token.end
            position = self.group_end(token.start) if token.text in _OPENERS else token.end

    def macro_item(self, token, scope):
        name = []
        while token.kind == "word" or token.text == "::":
            name.append(token.text)
            token = self.after(token)
        if token.text != "!":
            self.fail(f"expected an item, found `{''.join(name) or token.text}`", token.start)
        opener = self.after(token)
        if opener.text not in _OPENERS:
            self.fail("expected a macro's arguments", opener.start)
        end = self.group_end(opener.start)
        self.macro_calls.append({"name": "".join(name).split("::")[-1], "start": opener.end, "end": end - 1, "scope": scope})
        self.macro_items(opener.end, end - 1, scope.inner(macro="call"))
        return self.past_semicolon(end, opener.text)

    def macro_items(self, position, end, scope):
        """Functions written in a macro's rules or arguments. The rest there is left alone."""
        lead = None
        while True:
            token = self.at(position)
            if token.kind == "end" or token.start >= end:
                return
            second = self.after(token)
            if token.text == "#" and second.text == "[":
                lead = token.start if lead is None else lead
                position = self.group_end(second.start)
                continue
            if token.text in ("pub", "const", "async", "unsafe", "asm", "safe", "final"):
                lead = token.start if lead is None else lead
                position = token.end
                continue
            position = token.end
            if token.text == "fn" and (second.kind == "word" or second.text == "$"):
                begun = token.start if lead is None else lead
                try:
                    attributes, at = self.attributes(begun)
                    words = self.text[at:token.start].split()
                    position = self.function(token.end, {
                        "start": begun, "attributes": attributes,
                        "visibility": "pub" if "pub" in words else "",
                        "modifiers": [it for it in words if it != "pub"],
                    }, scope)
                except ScanError as error:
                    self.note(error)
            lead = None

    def add(self, kind, name, about, scope, end, header_end, **more):
        item = {
            "kind": kind, "name": name, "path": scope.path + [name], "module": scope.module,
            "start": about["start"], "end": end, "header_end": header_end,
            "visibility": about["visibility"], "modifiers": about["modifiers"],
            "attributes": [it["text"] for it in about["attributes"]],
            "container": scope.container, "in_macro": scope.macro, "dialect": scope.dialect,
            "abi": about.get("abi"), "clauses": [], "callees": [], "loops": [], "proves": 0,
            "closures": 0, "has_body": False, "cfg_test": scope.cfg_test, "owner": None,
            "parameters": "", "result": "", "generics": "", "where": "",
        }
        item.update(more)
        self.items.append(item)
        return item

    def function(self, position, about, scope):
        token = self.at(position)
        name = token.text
        if name == "$":
            token = self.after(token)
            name = "$" + token.text
        position, generics = token.end, ""
        token = self.at(position)
        if token.text == "<":
            position = self.angles_end(token.start)
            generics = self.text[token.start:position]
        opener = self.at(position)
        if opener.text != "(":
            self.fail("expected a parameter list", opener.start)
        position = self.group_end(opener.start)
        parameters = self.text[opener.start + 1:position - 1].strip()
        token, result, where = self.at(position), "", ""
        if token.text == "->":
            position = self.header_end(token.end, ("{", ";", "where"))
            result = self.text[token.end:position].strip()
            token = self.at(position)
        if token.text == "where":
            position = self.header_end(token.end, ("{", ";"))
            where = self.text[token.end:position].strip()
        elif token.text == "logic" and self.after(token).kind == "word":
            position = self.header_end(token.end, ("{", ";"))
            where = self.text[token.start:position].strip()
        header_end = position
        clauses, position = self.clauses(position)
        kind = "fn"
        if "asm" in about["modifiers"]:
            kind = "asm fn"
        elif "async" in about["modifiers"]:
            kind = "async fn"
        item = self.add(
            kind, name, about, scope, position, header_end, clauses=clauses, generics=generics,
            parameters=parameters, result=result, where=where,
            owner=scope.owners[-1]["path"] if scope.owners else None,
        )
        token = self.at(position)
        if token.text == ";":
            item["end"] = token.end
            return token.end
        if token.text != "{":
            self.fail("expected a body or `;`", token.start)
        item["has_body"] = True
        inner = scope.inner(path=item["path"], container=None, owners=(item,))
        item["end"] = self.body(token.end, inner)
        return item["end"]

    def type_item(self, word, position, about, scope):
        name = self.at(position)
        position = self.header_end(name.end, ("{", "(", ";"))
        token = self.at(position)
        if token.text in ("{", "("):
            position = self.fields(token, scope, name.text)
        if word == "struct" and token.text != "{":
            position = self.until_semicolon(position)
        self.add(word, name.text, about, scope, position, token.start)
        return position

    def fields(self, opener, scope, owner):
        """Skips a type's body, and keeps its `ghost` fields, which state invariants."""
        depth, position = 1, opener.end
        while depth:
            token = self.at(position)
            if token.kind == "end":
                self.fail("unclosed bracket", opener.start)
            if token.text == "ghost":
                position = self.ghost_text(token, scope, "field", owner)
                continue
            depth += (token.text in _OPENERS) - (token.text in _CLOSERS)
            position = token.end
        return position

    def ghost_text(self, token, scope, form, owner):
        name = self.after(token)
        position = name.end
        for mark in (":", "="):
            token = self.at(position)
            if token.text == mark:
                brace = self.after(token)
                if brace.text != "{":
                    self.fail("expected AnTT text", brace.start)
                end = antt_end(self.text, brace.start)
                part = "type" if mark == ":" else "value"
                self.add_ghost(form, owner, name.text, scope, part, brace.start, name.start, end)
                position = end
        return position

    def add_ghost(self, form, owner, name, scope, part, brace, start, end):
        self.ghosts.append({
            "form": form, "owner": owner, "name": name, "module": scope.module, "part": part,
            "text": self.text[brace + 1:end - 1].strip(), "start": start, "end": end,
        })

    def ghost_item(self, token, scope):
        second = self.after(token)
        if second.text == "{":
            end = antt_end(self.text, second.start)
            self.imports.append({
                "module": scope.module, "container": scope.path,
                "text": self.text[second.start + 1:end - 1].strip(), "start": token.start,
            })
            return self.expect(end, ";")
        position = self.ghost_text(token, scope, "member", "-".join(scope.path))
        return self.expect(position, ";")

    def value_item(self, word, position, about, scope):
        token = self.at(position)
        if token.text == "mut":
            token = self.after(token)
        name = token.text
        equals = self.header_end(token.end, (";", "="))
        item = self.add(word, name, about, scope, equals, equals)
        token = self.at(equals)
        if token.text == "=":
            inner = scope.inner(path=item["path"], container=None, owners=(item,))
            item["end"] = self.body(token.end, inner, closer=";")
        else:
            item["end"] = self.expect(equals, ";")
        return item["end"]

    def module_item(self, position, about, scope):
        name = self.at(position)
        token = self.after(name)
        module = scope.module + [name.text]
        texts = [it["text"] for it in about["attributes"]]
        paths = [re.match(r'path\s*=\s*"(.*)"', it) for it in texts]
        is_test = scope.cfg_test or any(re.match(r"cfg\s*\(\s*test\s*\)", it) for it in texts)
        self.modules.append({
            "path": module, "start": about["start"], "visibility": about["visibility"],
            "inline": token.text == "{", "attributes": texts, "cfg_test": is_test,
            "file": next((it.group(1) for it in paths if it), None), "macro": scope.macro,
        })
        if token.text == ";":
            return token.end
        if token.text != "{":
            self.fail("expected a module's body", token.start)
        dialect = inner_dialect(self, token.end) or scope.dialect
        path = scope.path + [name.text]
        inner = scope.inner(module=module, path=path, dialect=dialect, cfg_test=is_test)
        return self.item_list(token.end, inner, "}")

    def container(self, kind, position, about, scope, name, **more):
        """An `impl`, `trait` or `extern` block, whose brace opens at `position`."""
        described = {"kind": kind, "name": name, "trait": "", "subject": "", "attributes": [it["text"] for it in about["attributes"]], **more}
        if kind == "extern":
            described["abi"] = about.get("abi")
            inner = scope.inner(container=described)
            return self.item_list(self.expect(position, "{"), inner, "}")
        item = self.add(
            kind, name, about, scope, position, position, container=described,
            generics=more.get("generics", ""),
        )
        inner = scope.inner(path=item["path"], container=described)
        item["end"] = self.item_list(self.expect(position, "{"), inner, "}")
        return item["end"]

    def trait_item(self, position, about, scope):
        name = self.at(position)
        position = self.header_end(name.end, ("{",))
        return self.container("trait", position, about, scope, name.text)

    def impl_item(self, position, about, scope):
        token, generics, levels = self.at(position), "", []
        if token.text == "<":
            position = self.angles_end(token.start)
            generics = self.text[token.start:position]
            levels = re.findall(r"\blevel\s+(\w+)", generics)
        token = self.at(position)
        if token.text in ("!", "?"):
            position = token.end
        begun = self.at(position).start
        if self.at(begun).text == "for":  # The type `for<'a> fn(&'a T)`.
            end = self.header_end(self.at(begun).end, ("{", "where", "for", "as"))
        else:
            end = self.header_end(begun, ("{", "where", "for", "as"))
        subject, trait, alias = self.text[begun:end].strip(), "", ""
        token = self.at(end)
        if token.text == "for":
            trait, first = subject, self.after(token)
            begun = first.start
            skipped = first.end if first.text == "for" else begun
            end = self.header_end(skipped, ("{", "where", "as"))
            subject = self.text[begun:end].strip()
            token = self.at(end)
        if token.text == "as":
            alias = self.after(token).text
            end = self.after(token).end
        end = self.header_end(end, ("{",))
        return self.container(
            "impl", end, about, scope, impl_name(trait, subject, alias, levels),
            trait=" ".join(trait.split()), subject=" ".join(subject.split()), generics=generics,
        )

    # Bodies

    def body(self, position, scope, closer="}"):
        """Walks code for calls, loops, closures and inner items, and returns where it ends."""
        stack, previous, owners = [closer], None, scope.owners
        while True:
            token = self.at(position)
            if token.kind == "end":
                self.fail(f"expected `{stack[-1]}`", token.start)
            text, second = token.text, None
            if token.kind == "punct":
                if text == stack[-1]:
                    stack.pop()
                    if not stack:
                        return token.end
                elif text in _OPENERS:
                    stack.append(_OPENERS[text])
                elif text in _CLOSERS:
                    self.fail(f"expected `{stack[-1]}`, found `{text}`", token.start)
                elif text in ("|", "||") and not ends_value(previous):
                    for owner in owners:
                        owner["closures"] += 1
                    end = self.closure(token, scope)
                    if end:
                        position, previous = end, None
                        continue
                elif text == "#" and self.after(token).text == "[":
                    _, after = self.attributes(position)
                    if self.at_item(self.at(after)):
                        after = self.item(position, scope)
                    position, previous = after, None
                    continue
                previous, position = token, token.end
                continue
            if token.kind != "word":
                previous, position = token, token.end
                continue

            second = self.after(token)
            starts = previous is None or previous.text in ("{", "}", ";")
            if starts and self.at_item(token) or text == "fn" and second.kind == "word":
                position, previous = self.item(position, scope), None
                continue
            if text == "prove" and second.text == "!" and self.after(second).text == "{":
                brace = self.after(second).start
                end = antt_end(self.text, brace)
                for owner in owners:
                    owner["proves"] += 1
                path = "-".join(scope.path)
                self.add_ghost("prove", path, "", scope, "value", brace, token.start, end)
                position, previous = end, None
                continue
            if text == "async":
                after = self.after(second) if second.text == "move" else second
                if self.at_clause(after):
                    position = self.clause_block("async block", token, after.start, scope)
                    previous = None
                    continue
            if text in ("while", "loop", "for") and second.text != "<":
                for owner in owners:
                    owner["loops"].append({"kind": text, "start": token.start})
            is_name = text not in KEYWORDS or text in _VALUE_KEYWORDS
            if is_name and token.start not in self._joined:
                self.call(token, previous, owners)
            previous, position = token, token.end

    def call(self, token, previous, owners):
        """Records `path::to::name(`, `.name(` or `name!(` that starts at `token`."""
        names, at = [token.text], self.after(token)
        while at.text == "::":
            part = self.after(at)
            if part.text == "<":
                at = self.at(self.angles_end(part.start))
            elif part.kind == "word":
                names.append(part.text)
                self._joined.add(part.start)
                at = self.after(part)
            else:
                break
        before = previous.text if previous is not None else ""
        if at.text == "(":
            kind = "path"
            if before == ".":
                kind = "method"
            elif names[-1][:1].isupper():
                kind = "constructor"
        elif at.text == "!" and self.after(at).text in _OPENERS:
            kind = "macro"
        else:
            return
        # After `<T as Trait>` the type isn't kept.
        name = ("<..>::" if before == "::" else "") + "::".join(names)
        opening = at.start if kind != "macro" else None
        for owner in owners:
            owner["callees"].append({"kind": kind, "name": name, "start": token.start, "open": opening})

    def closure(self, bar, scope):
        """Past a closure with clauses, or None for any other closure or pattern."""
        position = bar.end
        while bar.text == "|":
            token = self.at(position)
            if token.text == "|":
                position = token.end
                break
            if token.kind == "end" or token.text in _CLOSERS or token.text in (";", "=>", "||"):
                return None
            position = self.group_end(token.start) if token.text in _OPENERS else token.end
        token = self.at(position)
        if token.text == "->":
            token = self.at(self.header_end(token.end, ("{",)))
        if not self.at_clause(token):
            return None
        return self.clause_block("closure", bar, token.start, scope)

    def clause_block(self, kind, first, position, scope):
        clauses, end = self.clauses(position)
        owner = scope.owners[0] if scope.owners else None
        name = f"closure-{owner['closures'] if owner else 0}"
        if kind == "async block":
            name = f"async-block-at-{self.source.byte(first.start)}"
        about = {"start": first.start, "attributes": [], "visibility": "", "modifiers": []}
        item = self.add(
            kind, name, about, scope, end, position, clauses=clauses, has_body=True,
            owner=owner["path"] if owner else None,
        )
        # Its calls are its owner's too, since the owner is what reaches them.
        inner = scope.inner(owners=scope.owners + (item,))
        item["end"] = self.body(self.expect(end, "{"), inner)
        return item["end"]


def inner_dialect(parser, position):
    """What `#![dialect(..)]` says among the inner attributes at `position`."""
    token, found = parser.at(position), None
    while token.text == "#" and parser.after(token).text == "!":
        bracket = parser.after(parser.after(token))
        end = parser.group_end(bracket.start)
        text = parser.text[bracket.start + 1:end - 1].strip()
        match = re.match(r"dialect\s*\(\s*(\w+)\s*\)", text)
        found = match.group(1).lower() if match else found
        token = parser.at(end)
    return found


def ends_value(token):
    """Whether `|` after this token is an operator. After a block it starts a statement's closure."""
    if token is None:
        return False
    if token.kind == "punct":
        return token.text in (")", "]", "?")
    return token.kind != "word" or token.text not in KEYWORDS or token.text in _VALUE_KEYWORDS
