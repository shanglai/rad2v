"""The control skeleton of a function body: steps, guards, ends, loops, values and data flow.

A tolerant parser of Rattle bodies (Rust-like; `docs/GUIDE.md` and `docs/REFERENCE.md` of Rattle at
the pinned commit), on the tokens of `rad2v.lexer`. It is not a full parser of the language: a
statement it cannot read soundly is kept as an `opaque` step with its source text, and the walk goes
on after that statement's `;`. Nothing is guessed.

What it reads:
- statements: `let` (with `else`), expression statements, assignments, inner items (kept as text),
  `prove! { .. }` (AnTT, kept as text);
- control: `if` / `else`, `if let`, `match` (scrutinee, each arm's pattern and guard), `loop`,
  `while`, `while let`, `for`, labels, `return`, `break`, `continue`, `?`, the tail expression;
- calls: paths, methods, macros, with their argument texts, `.await`, and how their result is used.

What it derives, per function (`analyse`):
- each call's guard: the loops, branches, arms, short-circuits and closures that enclose it, and
  an `if` without `else` whose branch always leaves (the code after it runs only when the condition
  is false);
- each way the function ends: `return`, `?`, the tail value (per arm or branch), a panicking macro; and for each, the
  ends before it that its guard doesn't rule out (`earlier`), with the short condition that does, if there is one (`passed`);
- for each loop, its exits: its condition, `break`, `return`, `?`;
- values: integer, string and array literals, and constants of the crate resolved to a literal;
- each place outside a closure where an operator may panic, in the dialect whose operators do (`risks`): an index, and
  arithmetic, with what the text says of its numbers (integer, float or neither). `rad2v.pack` decides what is said of them;
- simple data flow: for each `let` and assignment, what produced the value, and where the variable
  is next used. No alias analysis, no flow between functions, no flow through fields or references.

Closures: their bodies are walked, and their calls carry the guard "when the closure is called";
their `return` and `?` end the closure, not the function. Macros: not expanded; a call to a macro
is a call step with its arguments as text, and `panic!`, `unreachable!`, `todo!` and
`unimplemented!` end the function by panicking.
"""

import re

from .lexer import ScanError, Source, antt_end

# Roles that say what happens to the whole value of an expression; its parts get a role of their own.
WHOLE = ("statement", "init", "value", "returned", "scrutinee", "assigned")
PANICS = ("panic", "unreachable", "todo", "unimplemented")
SPAWNS = ("spawn", "spawn_local", "spawn_blocking")
_OPEN = {"(": ")", "[": "]", "{": "}"}
_CLOSE = {")", "]", "}"}
_BINARY = {
    "*": 12, "/": 12, "%": 12, "+": 11, "-": 11, "<<": 10, ">>": 10, "&": 9, "^": 8, "|": 7,
    "==": 6, "!=": 6, "<": 6, ">": 6, "<=": 6, ">=": 6, "&&": 5, "||": 4,
}
ARITHMETIC = {"+", "-", "*", "/", "%", "<<", ">>"}
_ASSIGN = {"=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>="}
_ITEM_START = {"fn", "struct", "enum", "use", "impl", "trait", "mod", "static", "type", "extern", "macro_rules"}


class Opaque(Exception):
    def __init__(self, message, position):
        super().__init__(message)
        self.position = position


def squeeze(text):
    return " ".join(text.split())


class BodyParser:
    """Expressions and statements of one body, as nested dicts with character spans."""

    def __init__(self, text):
        self.src = Source(text)
        self.text = text
        self.pos = 0

    # Tokens

    def peek(self, at=None):
        return self.src.token(self.pos if at is None else at)

    def peek2(self):
        return self.src.token(self.peek().end)

    def bump(self):
        token = self.peek()
        self.pos = token.end
        return token

    def eat(self, text):
        if self.peek().text == text:
            return self.bump()
        return None

    def expect(self, text):
        token = self.peek()
        if token.text != text:
            raise Opaque(f"expected `{text}`, found `{token.text}`", token.start)
        return self.bump()

    def group_end(self, position):
        stack, token = [], self.src.token(position)
        while True:
            if token.kind == "end":
                raise Opaque("unclosed bracket", position)
            if token.kind == "punct":
                if token.text in _OPEN:
                    stack.append(_OPEN[token.text])
                elif token.text in _CLOSE:
                    if not stack or stack.pop() != token.text:
                        raise Opaque("mismatched bracket", token.start)
                    if not stack:
                        return token.end
            token = self.src.token(token.end)

    def angles_end(self, position):
        """Past the `>` that closes the `<` at position."""
        depth, token = 0, self.src.token(position)
        while True:
            if token.kind == "end" or token.text in (";", "{") or token.text in _CLOSE:
                raise Opaque("unclosed `<`", position)
            if token.text in ("(", "["):
                token = self.src.token(self.group_end(token.start))
                continue
            change = {"<": 1, "<<": 2, ">": -1, ">>": -2, ">=": -1, ">>=": -2, "->": 0}.get(token.text, 0)
            if depth + change <= 0 and change < 0:
                return token.start + depth
            depth += change
            token = self.src.token(token.end)

    # Bodies

    def block(self):
        """`{ stmts; tail }` at the current `{`."""
        start = self.expect("{").start
        statements, tail = [], None
        while True:
            token = self.peek()
            if token.text == "}":
                closing = self.bump()
                break
            if token.kind == "end":
                raise Opaque("unclosed block", start)
            if token.text == ";":
                self.bump()
                continue
            begun = self.pos
            try:
                statement, is_tail = self.statement()
            except (Opaque, ScanError) as error:
                end = self.skip_statement(begun)
                where = getattr(error, "position", begun)
                statement, is_tail = {"k": "opaque", "s": self.peek(begun).start, "e": end,
                                      "why": str(error), "at": where}, False
                self.pos = end
            if is_tail:
                tail = statement
            else:
                statements.append(statement)
        return {"k": "block", "s": start, "e": closing.end, "stmts": statements, "tail": tail}

    def skip_statement(self, position):
        """Past the `;` that ends the statement at `position`, or before the block's `}`."""
        token = self.src.token(position)
        while True:
            if token.kind == "end":
                return token.start
            if token.text == ";":
                return token.end
            if token.text == "}":
                return token.start
            if token.text in _OPEN:
                try:
                    end = self.group_end(token.start)
                except Opaque:
                    return token.end
                after = self.src.token(end)
                if token.text == "{" and after.text not in (".", "?", ";", ")", ",", "else") and after.kind != "punct" or after.text == "}":
                    # A block that ends a statement, as `if .. { .. }`.
                    return end
                token = after
                continue
            token = self.src.token(token.end)

    def statement(self):
        """(statement, is_tail)."""
        token = self.peek()
        start = token.start
        while token.text == "#" and self.peek2().text in ("[", "!"):
            bracket = self.peek2() if self.peek2().text == "[" else self.src.token(self.peek2().end)
            self.pos = self.group_end(bracket.start)
            token = self.peek()
        if token.text == "let":
            return self.let_statement(), False
        if token.kind == "word" and (token.text in _ITEM_START or token.text == "const" and self.peek2().kind == "word"
                                     and self.peek2().text not in ("fn",) and self.src.token(self.peek2().end).text == ":"
                                     or token.text in ("pub", "unsafe", "async", "const") and self.peek2().text in ("fn", "impl", "trait")):
            if not (token.text in ("unsafe", "async") and self.peek2().text in ("{", "move")):
                end = self.item_end(self.pos)
                self.pos = end
                return {"k": "item", "s": start, "e": end}, False
        if token.text == "prove" and self.peek2().text == "!":
            brace = self.src.token(self.peek2().end)
            if brace.text == "{":
                end = antt_end(self.text, brace.start)
                self.pos = end
                self.eat(";")
                return {"k": "prove", "s": start, "e": end}, False
        expression = self.expression(statement=True)
        if self.peek().text == ";":
            self.bump()
            return {"k": "expr", "s": start, "e": expression["e"], "x": expression, "semi": True}, False
        if self.peek().text == "}":
            return expression, True
        if is_block_like(expression):
            return {"k": "expr", "s": start, "e": expression["e"], "x": expression, "semi": False}, False
        raise Opaque(f"expected `;` or `}}`, found `{self.peek().text}`", self.peek().start)

    def item_end(self, position):
        token = self.src.token(position)
        while True:
            if token.kind == "end":
                raise Opaque("unclosed item", position)
            if token.text == ";":
                return token.end
            if token.text == "{":
                return self.group_end(token.start)
            if token.text in ("(", "["):
                token = self.src.token(self.group_end(token.start))
                continue
            token = self.src.token(token.end)

    def let_statement(self):
        start = self.expect("let").start
        pattern_start = self.peek().start
        pattern_end = self.scan_until(("=", ";", ":"), self.pos)
        pattern = squeeze(self.text[pattern_start:pattern_end])
        self.pos = pattern_end
        annotation = None
        if self.peek().text == ":":
            self.bump()
            type_start = self.peek().start
            type_end = self.scan_until(("=", ";"), self.pos)
            annotation = squeeze(self.text[type_start:type_end])
            self.pos = type_end
        init, otherwise = None, None
        if self.eat("="):
            init = self.expression(no_struct=False)
            if self.peek().text == "else":
                self.bump()
                otherwise = self.block()
        end = self.expect(";").end
        return {"k": "let", "s": start, "e": end, "pat": pattern, "ty": annotation, "init": init, "else": otherwise}

    def scan_until(self, stops, position):
        """The start of the first token in `stops` at bracket depth 0 (angles count in types)."""
        token = self.src.token(position)
        while True:
            if token.kind == "end" or token.text in _CLOSE:
                raise Opaque(f"expected one of {stops}", position)
            if token.text in stops:
                return token.start
            if token.text in _OPEN:
                token = self.src.token(self.group_end(token.start))
                continue
            if token.text == "<" and ":" in stops:
                token = self.src.token(self.angles_end(token.start))
                continue
            token = self.src.token(token.end)

    # Expressions

    def expression(self, no_struct=False, statement=False):
        return self.assignment(no_struct, statement)

    def assignment(self, no_struct, statement):
        left = self.range_expr(no_struct, statement)
        token = self.peek()
        if token.text in _ASSIGN and not (statement and is_block_like(left) and token.text != "="):
            self.bump()
            value = self.assignment(no_struct, False)
            return {"k": "assign", "s": left["s"], "e": value["e"], "op": token.text, "at": token.start, "target": left, "value": value}
        return left

    def range_expr(self, no_struct, statement):
        token = self.peek()
        if token.text in ("..", "..="):
            self.bump()
            if self.starts_expression(no_struct):
                right = self.binary(0, no_struct, False)
                return {"k": "range", "s": token.start, "e": right["e"], "l": None, "r": right}
            return {"k": "range", "s": token.start, "e": token.end, "l": None, "r": None}
        left = self.binary(0, no_struct, statement)
        token = self.peek()
        if token.text in ("..", "..="):
            self.bump()
            if self.starts_expression(no_struct):
                right = self.binary(0, no_struct, False)
                return {"k": "range", "s": left["s"], "e": right["e"], "l": left, "r": right}
            return {"k": "range", "s": left["s"], "e": token.end, "l": left, "r": None}
        return left

    def starts_expression(self, no_struct):
        token = self.peek()
        if token.kind == "end" or token.text in _CLOSE or token.text in (";", ",", "=>", "=") or token.text in _ASSIGN:
            return False
        if token.text == "{" and no_struct:
            return False
        return True

    def binary(self, minimum, no_struct, statement):
        left = self.unary(no_struct)
        # A statement that is a block-like expression ends there: `if a {} *x = 1` is two statements.
        if statement and is_block_like(left):
            return left
        while True:
            token = self.peek()
            if token.text == "as":
                self.bump()
                end = self.type_end(self.pos)
                self.pos = end
                left = {"k": "cast", "s": left["s"], "e": end, "x": left, "ty": squeeze(self.text[token.end:end])}
                continue
            precedence = _BINARY.get(token.text)
            if precedence is None or precedence <= minimum:
                return left
            self.bump()
            right = self.binary(precedence, no_struct, False)
            left = {"k": "binary", "s": left["s"], "e": right["e"], "op": token.text, "at": token.start, "l": left, "r": right}

    def type_end(self, position):
        token = self.src.token(position)
        while True:
            if token.text in ("&", "*", "mut", "const", "dyn", "::") or token.kind == "life":
                token = self.src.token(token.end)
                continue
            if token.text in ("(", "["):
                return self.group_end(token.start) if self.src.token(self.group_end(token.start)).text != "::" else self.type_end(self.group_end(token.start))
            if token.kind == "word":
                after = self.src.token(token.end)
                if after.text == "<":
                    end = self.angles_end(after.start)
                    after = self.src.token(end)
                    if after.text == "::":
                        token = self.src.token(after.end)
                        continue
                    return end
                if after.text == "::":
                    token = self.src.token(after.end)
                    continue
                return token.end
            return token.start

    def unary(self, no_struct):
        token = self.peek()
        if token.text in ("-", "!", "*"):
            self.bump()
            inner = self.unary(no_struct)
            return {"k": "unary", "s": token.start, "e": inner["e"], "op": token.text, "x": inner}
        if token.text in ("&", "&&"):
            self.bump()
            mutable = bool(self.eat("mut"))
            if not mutable and self.peek().text in ("raw", "pin") and self.peek2().text in ("mut", "const"):
                self.bump()
                self.bump()
            inner = self.unary(no_struct)
            return {"k": "ref", "s": token.start, "e": inner["e"], "mut": mutable, "x": inner}
        return self.postfix(self.primary(no_struct), no_struct)

    def postfix(self, value, no_struct):
        while True:
            token = self.peek()
            if is_block_like(value) and token.text in ("(", "["):
                return value
            if token.text == "?":
                self.bump()
                value = {"k": "try", "s": value["s"], "e": token.end, "x": value}
            elif token.text == "(":
                args, end = self.arguments()
                value = {"k": "call", "s": value["s"], "e": end, "f": value, "args": args}
            elif token.text == "[":
                self.bump()
                index = self.expression()
                end = self.expect("]").end
                value = {"k": "index", "s": value["s"], "e": end, "x": value, "i": index}
            elif token.text == ".":
                self.bump()
                name = self.bump()
                if name.text == "await":
                    value = {"k": "await", "s": value["s"], "e": name.end, "x": value}
                    continue
                if name.kind == "num":
                    # `x.0.1` lexes as one number.
                    for part in name.text.split("."):
                        value = {"k": "field", "s": value["s"], "e": name.end, "x": value, "name": part}
                    continue
                if name.kind != "word":
                    raise Opaque(f"unexpected `{name.text}` after `.`", name.start)
                turbofish = ""
                if self.peek().text == "::" and self.peek2().text == "<":
                    self.bump()
                    angle = self.peek()
                    end = self.angles_end(angle.start)
                    turbofish = self.text[angle.start:end]
                    self.pos = end
                if self.peek().text == "(":
                    args, end = self.arguments()
                    value = {"k": "mcall", "s": value["s"], "e": end, "recv": value, "name": name.text,
                             "name_at": name.start, "args": args, "turbofish": turbofish}
                else:
                    value = {"k": "field", "s": value["s"], "e": name.end, "x": value, "name": name.text}
            else:
                return value

    def arguments(self):
        self.expect("(")
        args = []
        while self.peek().text != ")":
            args.append(self.expression())
            if not self.eat(","):
                break
        end = self.expect(")").end
        return args, end

    def label(self):
        token = self.peek()
        if token.kind == "life" and self.peek2().text == ":":
            self.bump()
            self.bump()
            return token.text
        return None

    def primary(self, no_struct):
        token = self.peek()
        start = token.start
        if token.kind in ("num", "string", "char"):
            self.bump()
            return {"k": "lit", "s": start, "e": token.end, "lit": token.kind}
        if token.text in ("true", "false"):
            self.bump()
            return {"k": "lit", "s": start, "e": token.end, "lit": "bool"}
        label = self.label()
        token = self.peek()
        if token.text == "loop":
            self.bump()
            body = self.block()
            return {"k": "loop", "s": start, "e": body["e"], "label": label, "body": body}
        if token.text == "while":
            self.bump()
            condition = self.condition()
            body = self.block()
            return {"k": "while", "s": start, "e": body["e"], "label": label, "cond": condition, "body": body}
        if token.text == "for":
            self.bump()
            pattern_start = self.peek().start
            pattern_end = self.scan_until(("in",), self.pos)
            self.pos = pattern_end
            self.expect("in")
            iterator = self.expression(no_struct=True)
            body = self.block()
            return {"k": "for", "s": start, "e": body["e"], "label": label,
                    "pat": squeeze(self.text[pattern_start:pattern_end]), "iter": iterator, "body": body}
        if label and token.text == "{":
            body = self.block()
            body["label"] = label
            return body
        if label:
            raise Opaque("label before something that is not a loop or block", start)
        if token.text == "if":
            return self.if_expr()
        if token.text == "match":
            self.bump()
            scrutinee = self.expression(no_struct=True)
            self.expect("{")
            arms = []
            while self.peek().text != "}":
                while self.peek().text == "#" and self.peek2().text == "[":
                    self.pos = self.group_end(self.peek2().start)
                arm_start = self.peek().start
                pattern_end = self.scan_until(("=>", "if"), self.pos)
                pattern = squeeze(self.text[arm_start:pattern_end])
                self.pos = pattern_end
                guard = None
                if self.eat("if"):
                    guard = self.expression(no_struct=False)
                self.expect("=>")
                body = self.block() if self.peek().text == "{" else self.expression()
                if body["k"] == "block" and self.peek().text in (".", "?"):
                    body = self.postfix(body, False)
                arms.append({"s": arm_start, "e": body["e"], "pat": pattern, "guard": guard, "body": body})
                if not self.eat(",") and self.peek().text != "}" and not is_block_like(body):
                    raise Opaque("expected `,` after a match arm", self.peek().start)
            end = self.expect("}").end
            return {"k": "match", "s": start, "e": end, "x": scrutinee, "arms": arms}
        if token.text == "{":
            return self.block()
        if token.text == "unsafe" and self.peek2().text == "{":
            self.bump()
            body = self.block()
            body["unsafe"] = True
            body["s"] = start
            return body
        if token.text == "async":
            self.bump()
            self.eat("move")
            clauses = self.skip_clauses()
            body = self.block()
            return {"k": "async", "s": start, "e": body["e"], "body": body, "clauses": clauses}
        if token.text == "const" and self.peek2().text == "{":
            self.bump()
            body = self.block()
            body["s"] = start
            return body
        if token.text == "return":
            self.bump()
            value = self.expression() if self.starts_expression(False) else None
            return {"k": "return", "s": start, "e": value["e"] if value else token.end, "x": value}
        if token.text == "break":
            self.bump()
            target = None
            if self.peek().kind == "life":
                target = self.bump().text
            value = self.expression() if self.starts_expression(no_struct) else None
            end = value["e"] if value else self.src.token(start).end if target is None else self.text.find(target, start) + len(target)
            return {"k": "break", "s": start, "e": end, "label": target, "x": value}
        if token.text == "continue":
            self.bump()
            target = self.bump().text if self.peek().kind == "life" else None
            end = token.end if target is None else self.text.find(target, start) + len(target)
            return {"k": "continue", "s": start, "e": end, "label": target}
        if token.text in ("|", "||") or token.text == "move" and self.peek2().text in ("|", "||") or \
                token.text == "async" and self.peek2().text in ("|", "||", "move"):
            return self.closure()
        if token.text == "(":
            self.bump()
            items, trailing = [], False
            while self.peek().text != ")":
                items.append(self.expression())
                trailing = bool(self.eat(","))
                if not trailing:
                    break
            end = self.expect(")").end
            if len(items) == 1 and not trailing:
                return {"k": "paren", "s": start, "e": end, "x": items[0]}
            return {"k": "tuple", "s": start, "e": end, "items": items}
        if token.text == "[":
            self.bump()
            items = []
            if self.peek().text != "]":
                first = self.expression()
                if self.eat(";"):
                    count = self.expression()
                    end = self.expect("]").end
                    return {"k": "repeat", "s": start, "e": end, "x": first, "n": count}
                items.append(first)
                while self.eat(","):
                    if self.peek().text == "]":
                        break
                    items.append(self.expression())
            end = self.expect("]").end
            return {"k": "array", "s": start, "e": end, "items": items}
        if token.kind == "word" or token.text in ("::", "<"):
            return self.path_expr(no_struct)
        raise Opaque(f"unexpected `{token.text}`", start)

    def skip_clauses(self):
        """Clauses of a closure or `async` block: AnTT text, kept as source."""
        found = []
        while True:
            token = self.peek()
            if token.kind != "word" or token.text not in ("requires", "ensures", "always", "panics_only_if", "total_if", "canceled", "spec"):
                return found
            position = token.end
            brace = self.src.token(position)
            while brace.text != "{":
                if brace.kind == "end":
                    raise Opaque("a clause without `{`", token.start)
                brace = self.src.token(brace.end)
            end = antt_end(self.text, brace.start)
            found.append(squeeze(self.text[token.start:end]))
            self.pos = end

    def closure(self):
        start = self.peek().start
        self.eat("async")
        self.eat("move")
        token = self.bump()
        if token.text == "|":
            depth = 0
            while True:
                inner = self.peek()
                if inner.kind == "end":
                    raise Opaque("unclosed closure parameters", start)
                if inner.text in _OPEN:
                    self.pos = self.group_end(inner.start)
                    continue
                if inner.text == "<":
                    depth += 1
                elif inner.text == ">" and depth:
                    depth -= 1
                self.bump()
                if inner.text == "|" and depth == 0:
                    break
            params = squeeze(self.text[token.end:inner.start])
        else:
            params = ""
        if self.eat("->"):
            self.pos = self.type_end(self.pos)
        clauses = self.skip_clauses()
        body = self.expression()
        return {"k": "closure", "s": start, "e": body["e"], "params": params, "body": body, "clauses": clauses}

    def condition(self):
        """An `if` or `while` condition, with `let PAT = EXPR` parts."""
        return self.let_chain()

    def let_chain(self):
        """`a || b && let P = v && c`: `||` binds looser than `&&`; each operand is tighter than `&&`."""
        left = self.and_chain()
        while self.peek().text == "||":
            self.bump()
            right = self.and_chain()
            left = {"k": "binary", "s": left["s"], "e": right["e"], "op": "||", "l": left, "r": right}
        return left

    def and_chain(self):
        left = self.condition_operand()
        while self.peek().text == "&&":
            self.bump()
            right = self.condition_operand()
            left = {"k": "binary", "s": left["s"], "e": right["e"], "op": "&&", "l": left, "r": right}
        return left

    def condition_operand(self):
        token = self.peek()
        if token.text != "let":
            return self.binary(5, True, False)
        self.bump()
        pattern_start = self.peek().start
        pattern_end = self.scan_until(("=",), self.pos)
        self.pos = pattern_end
        self.expect("=")
        value = self.binary(5, True, False)
        return {"k": "letcond", "s": token.start, "e": value["e"], "pat": squeeze(self.text[pattern_start:pattern_end]), "x": value}

    def if_expr(self):
        start = self.expect("if").start
        condition = self.condition()
        then = self.block()
        otherwise = None
        if self.eat("else"):
            otherwise = self.if_expr() if self.peek().text == "if" else self.block()
        end = (otherwise or then)["e"]
        return {"k": "if", "s": start, "e": end, "cond": condition, "then": then, "else": otherwise}

    def path_expr(self, no_struct):
        start = self.peek().start
        if self.peek().text == "<":
            # `<T as Trait>::f`
            self.pos = self.angles_end(self.peek().start)
        names, end = [], start
        while True:
            token = self.peek()
            if token.text == "::":
                self.bump()
                if self.peek().text == "<":
                    self.pos = end = self.angles_end(self.peek().start)
                continue
            if token.kind != "word":
                break
            if not names:
                first = token.start
            names.append(token.text)
            end = self.bump().end
            if self.peek().text != "::":
                break
        if not names:
            raise Opaque("expected a path", start)
        if self.peek().text == "!" and self.peek2().text in _OPEN:
            self.bump()
            opener = self.peek()
            if names[-1] == "prove" and opener.text == "{":
                close = antt_end(self.text, opener.start)
            else:
                close = self.group_end(opener.start)
            self.pos = close
            return {"k": "macro", "s": start, "e": close, "name": "::".join(names), "args_s": opener.end, "args_e": close - 1}
        if self.peek().text == "{" and not no_struct and (names[-1][:1].isupper() or len(names) > 1 and names[-1][:1].isupper()):
            close = self.group_end(self.peek().start)
            fields = self.struct_fields(self.peek().end, close - 1)
            self.pos = close
            return {"k": "struct", "s": start, "e": close, "name": "::".join(names), "fields": fields}
        return {"k": "path", "s": start, "e": end, "names": names, "at": first}

    def struct_fields(self, start, end):
        """The field values of a struct literal, parsed as expressions where they are."""
        saved, found = self.pos, []
        self.pos = start
        try:
            while self.peek().start < end:
                if self.peek().text == "..":
                    self.bump()
                    found.append(("..", self.expression()))
                elif self.peek().kind == "word" and self.peek2().text == ":":
                    name = self.bump().text
                    self.bump()
                    found.append((name, self.expression()))
                elif self.peek().kind in ("word", "num"):
                    token = self.bump()
                    found.append((token.text, {"k": "path", "s": token.start, "e": token.end, "names": [token.text]}))
                else:
                    raise Opaque("unreadable struct field", self.peek().start)
                if not self.eat(","):
                    break
        finally:
            self.pos = saved
        return found


def is_block_like(node):
    return node["k"] in ("if", "match", "loop", "while", "for", "block", "async") or (
        node["k"] == "macro" and False)


def parse_body(text, start, end):
    """The block whose `{` is at character `start` (and ends at `end`) as a tree, or an opaque node."""
    parser = BodyParser(text)
    parser.pos = start
    try:
        return parser.block()
    except (Opaque, ScanError) as error:
        return {"k": "opaque", "s": start, "e": end, "why": str(error), "at": getattr(error, "position", start)}


# Analysis

class Skeleton:
    """Steps, calls, ends, loops, values and data flow of one function, from its body tree."""

    def __init__(self, text, body, source, consts=None, parameters="", calls_at=None):
        self.text, self.body, self.source = text, body, source
        self.consts = consts or {}
        self.calls_at = calls_at or {}
        self.steps, self.calls, self.ends, self.loops, self.bindings, self.values = [], [], [], [], [], []
        self.opaque, self.closures = [], 0
        self.risks, self.numbers = [], {}  # `numbers`: binding id -> "integer" or "float", where the text says so
        self.counter = {"s": 0, "c": 0, "e": 0, "l": 0, "b": 0, "v": 0}
        self.scope = {}  # variable name -> binding id
        for name in parameter_names(parameters):
            ident = self.bind(name, {"kind": "parameter"}, None, None)
            kind = re.search(rf"(?<!\w){re.escape(name)}\s*:\s*(?:&\s*(?:'\w+\s+)?(?:mut\s+)?)?(\w+)\s*(?:,|$)", parameters)
            self.numbers[ident] = number_named(kind.group(1)) if kind else None

    # Helpers

    def new_id(self, prefix):
        self.counter[prefix] += 1
        return f"{prefix}{self.counter[prefix]}"

    def code(self, node):
        if node is None:
            return ""
        return squeeze(self.text[node["s"]:node["e"]])

    def line(self, position):
        return self.source.line(position)

    def span(self, node):
        return [self.source.byte(node["s"]), self.source.byte(node["e"])]

    # The walk

    def run(self):
        if self.body["k"] == "opaque":
            step = self.add_step("opaque", self.body, None, why=self.body["why"])
            self.opaque.append(step["id"])
            return self
        self.root = self.block_steps(self.body, guard=[], tail=True, parent=None)
        self.link_loops()
        for end in self.ends:
            end["earlier"], end["passed"] = earlier_ends(end, self.ends)
        # `at` tells two expressions of one step apart, for the lines above; the skeleton doesn't keep it.
        for guards in [it["guard"] for it in self.calls + self.ends + self.loops] + [end["passed"]["over"] for end in self.ends if end["passed"]]:
            for it in guards:
                it.pop("at", None)
        return self

    def add_step(self, kind, node, parent, **fields):
        step = {"id": self.new_id("s"), "kind": kind, "text": self.code(node), "line": self.line(node["s"]),
                "span": self.span(node), "parent": parent, "calls": [], "children": []}
        step.update(fields)
        self.steps.append(step)
        if parent is not None:
            self.step(parent)["children"].append(step["id"])
        return step

    def step(self, ident):
        return next(it for it in self.steps if it["id"] == ident)

    def block_steps(self, block, guard, tail, parent, role=None):
        """Steps for a block's statements and tail. Returns whether the block always leaves."""
        guard = list(guard)
        leaves = False
        for statement in block["stmts"]:
            if leaves:
                break
            kind = statement["k"]
            if kind == "opaque":
                step = self.add_step("opaque", statement, parent, why=statement["why"])
                self.opaque.append(step["id"])
                continue
            if kind in ("item", "prove"):
                self.add_step(kind, statement, parent)
                continue
            if kind == "let":
                step = self.add_step("let", statement, parent, pattern=statement["pat"])
                if statement["init"] is not None:
                    self.expr(statement["init"], step, guard, role=("init", statement["pat"]))
                if statement["else"] is not None:
                    other = self.add_step("else", statement["else"], step["id"], pattern=statement["pat"],
                                          value=self.code(statement["init"]))
                    inner = guard + [{"k": "let-else", "step": step["id"], "pattern": statement["pat"],
                                      "value": self.code(statement["init"])}]
                    self.block_steps(statement["else"], inner, False, other["id"])
                    guard = guard + [{"k": "let-match", "step": step["id"], "pattern": statement["pat"],
                                      "value": self.code(statement["init"])}]
                self.bind_pattern(statement, step)
                continue
            expression = statement["x"]
            leaves = self.statement_expr(expression, guard, parent)
            # Code after an `if` whose branch always leaves, with no `else`, runs only when the
            # condition is false.
            if expression["k"] == "if" and expression["else"] is None and not leaves and self.always_leaves(expression["then"]):
                guard = guard + [{"k": "after-if", "step": self.last_control, "cond": self.code(expression["cond"])}]
            if expression["k"] in ("while", "for") or expression["k"] == "loop" and self.has_break(expression):
                guard = guard + [{"k": "after-loop", "step": self.last_control, "head": loop_head(self, expression)}]
        if block["tail"] is not None and not leaves:
            if tail:
                leaves = self.tail(block["tail"], guard, parent) or leaves
            else:
                leaves = self.statement_expr(block["tail"], guard, parent, value_role=role) or leaves
        elif tail and block["tail"] is None and not leaves:
            # The block runs off its closing brace: the function ends with `()` there.
            step = self.add_step("end", {"s": block["e"], "e": block["e"]}, parent, value="()")
            self.add_end("tail", "()", guard, step, {"s": block["e"], "e": block["e"]})
            leaves = True
        return leaves

    def statement_expr(self, node, guard, parent, value_role=None):
        """A statement's expression as a step (control steps get children). Whether it always leaves."""
        kind = node["k"]
        if kind == "if":
            return self.if_step(node, guard, parent, tail=False)
        if kind == "match":
            return self.match_step(node, guard, parent, tail=False)
        if kind in ("loop", "while", "for"):
            return self.loop_step(node, guard, parent)
        if kind == "block":
            step = self.add_step("block", node, parent, unsafe=bool(node.get("unsafe")))
            self.last_control = step["id"]
            return self.block_steps(node, guard, False, step["id"])
        if kind == "return":
            step = self.add_step("return", node, parent)
            if node["x"] is not None:
                self.expr(node["x"], step, guard, role=("returned", None))
            self.add_end("return", self.code(node["x"]) if node["x"] else "()", guard, step, node)
            return True
        if kind in ("break", "continue"):
            step = self.add_step(kind, node, parent, label=node.get("label"))
            if node.get("x") is not None:
                self.expr(node["x"], step, guard)
            return True
        if kind == "assign":
            step = self.add_step("assign", node, parent, target=self.code(node["target"]), op=node["op"])
            self.risk(node, step)
            self.expr(node["value"], step, guard, role=("assigned", self.code(node["value"]), self.code(node["target"])))
            self.expr(node["target"], step, guard, role=("target", self.code(node["target"])), reading=False)
            self.record_assignment(node, step)
            return False
        step = self.add_step("expr" if value_role is None else "value", node, parent)
        self.expr(node, step, guard, role=("statement", None) if value_role is None else value_role)
        return self.diverges(node)

    def tail(self, node, guard, parent):
        """The function's tail: each value it can end with."""
        kind = node["k"]
        if kind == "if":
            return self.if_step(node, guard, parent, tail=True)
        if kind == "match":
            return self.match_step(node, guard, parent, tail=True)
        if kind == "block":
            step = self.add_step("block", node, parent, unsafe=bool(node.get("unsafe")))
            return self.block_steps(node, guard, True, step["id"])
        if kind in ("loop", "while", "for", "return", "break", "continue"):
            leaves = self.statement_expr(node, guard, parent)
            if kind in ("while", "for") or kind == "loop" and self.has_break(node):
                after = guard + [{"k": "after-loop", "step": self.last_control, "head": loop_head(self, node)}]
                step = self.add_step("end", {"s": node["e"], "e": node["e"]}, parent, value="()")
                self.add_end("tail", "()", after, step, node)
            return leaves or kind == "loop" and not self.has_break(node)
        step = self.add_step("end", node, parent, value=self.code(node))
        self.expr(node, step, guard, role=("returned", None))
        if self.diverges(node):
            return True
        self.add_end("tail", self.code(node), guard, step, node)
        return True

    def if_step(self, node, guard, parent, tail):
        step = self.add_step("if", {"s": node["s"], "e": node["cond"]["e"]}, parent, cond=self.code(node["cond"]))
        step["span"] = self.span(node)
        self.last_control = step["id"]
        self.expr(node["cond"], step, guard, role=("condition", self.code(node["cond"])))
        bound = self.cond_bindings(node["cond"], step)
        yes = guard + [{"k": "if", "step": step["id"], "cond": self.code(node["cond"]), "branch": True}]
        no = guard + [{"k": "if", "step": step["id"], "cond": self.code(node["cond"]), "branch": False}]
        then_step = self.add_step("then", node["then"], step["id"])
        saved = dict(self.scope)
        for name, ident in bound:
            self.scope[name] = ident
        left_then = self.block_steps(node["then"], yes, tail, then_step["id"])
        self.scope = saved
        if node["else"] is None:
            if tail:
                end = self.add_step("end", {"s": node["e"], "e": node["e"]}, step["id"], value="()")
                self.add_end("tail", "()", no, end, node)
            self.last_control = step["id"]
            return False
        else_step = self.add_step("else", node["else"], step["id"])
        if node["else"]["k"] == "if":
            left_else = self.if_step(node["else"], no, else_step["id"], tail)
        else:
            left_else = self.block_steps(node["else"], no, tail, else_step["id"])
        self.last_control = step["id"]
        return left_then and left_else

    def match_step(self, node, guard, parent, tail):
        step = self.add_step("match", {"s": node["s"], "e": node["x"]["e"]}, parent, scrutinee=self.code(node["x"]))
        step["span"] = self.span(node)
        self.last_control = step["id"]
        self.expr(node["x"], step, guard, role=("scrutinee", self.code(node["x"])))
        leaves = bool(node["arms"])
        for arm in node["arms"]:
            arm_step = self.add_step("arm", arm, step["id"], pattern=arm["pat"], guard_text=self.code(arm["guard"]) if arm["guard"] else None)
            inner = guard + [{"k": "arm", "step": arm_step["id"], "match": step["id"], "scrutinee": self.code(node["x"]),
                              "pattern": arm["pat"], "guard": self.code(arm["guard"]) if arm["guard"] else None}]
            saved = dict(self.scope)
            self.bind_arm(arm["pat"], node["x"], arm_step)
            if arm["guard"] is not None:
                self.expr(arm["guard"], arm_step, inner, role=("condition", self.code(arm["guard"])))
            body = arm["body"]
            if body["k"] == "block":
                arm_leaves = self.block_steps(body, inner, tail, arm_step["id"])
            elif tail:
                arm_leaves = self.tail(body, inner, arm_step["id"])
            else:
                arm_leaves = self.statement_expr(body, inner, arm_step["id"], value_role=("value", None))
            self.scope = saved
            leaves = leaves and arm_leaves
        self.last_control = step["id"]
        return leaves

    def loop_step(self, node, guard, parent):
        head = loop_head(self, node)
        step = self.add_step("loop", {"s": node["s"], "e": node["body"]["s"]}, parent, loop_kind=node["k"], head=head,
                             cond=self.code(node["cond"]) if node["k"] == "while" else None,
                             pattern=node.get("pat"), iterator=self.code(node["iter"]) if node["k"] == "for" else None,
                             label=node.get("label"))
        step["span"] = self.span(node)
        self.last_control = step["id"]
        loop = {"id": self.new_id("l"), "step": step["id"], "kind": node["k"], "head": head, "label": node.get("label"),
                "cond": step["cond"], "iterator": step["iterator"], "exits": [], "guard": guard}
        self.loops.append(loop)
        step["loop"] = loop["id"]
        if node["k"] == "while":
            self.expr(node["cond"], step, guard, role=("condition", self.code(node["cond"])))
            loop["exits"].append({"kind": "condition", "text": f"`{self.code(node['cond'])}` is false" if node["cond"]["k"] != "letcond"
                                  else f"`{self.code(node['cond']['x'])}` does not match `{node['cond']['pat']}`"})
        elif node["k"] == "for":
            self.expr(node["iter"], step, guard, role=("iterator", self.code(node["iter"])))
            loop["exits"].append({"kind": "condition", "text": f"`{self.code(node['iter'])}` has no more items"})
        inner = guard + [{"k": "loop", "step": step["id"], "loop": loop["id"], "head": head}]
        saved = dict(self.scope)
        if node["k"] == "for":
            for name in pattern_names(node["pat"]):
                self.bind(name, {"kind": "pattern", "pattern": node["pat"], "of": self.code(node["iter"])}, step, None)
        bound = self.cond_bindings(node["cond"], step) if node["k"] == "while" else []
        for name, ident in bound:
            self.scope[name] = ident
        self.loop_stack = getattr(self, "loop_stack", []) + [loop]
        self.block_steps(node["body"], inner, False, step["id"])
        self.loop_stack = self.loop_stack[:-1]
        self.scope = saved
        self.last_control = step["id"]
        # A `loop` with no `break` that targets it leaves only by return, `?` or a panic.
        return node["k"] == "loop" and not self.has_break(node)

    # Expressions: calls, ends by `?`, uses of variables

    def expr(self, node, step, guard, role=None, reading=True, context=None):
        """Walks an expression in evaluation order, recording calls, `?` ends and variable uses."""
        if node is None:
            return
        kind = node["k"]
        context = context or {"role": role, "closure": False}
        if not context.get("closure"):
            self.risk(node, step)
        if kind == "path":
            if reading and len(node["names"]) == 1:
                self.use(node["names"][0], node, step, context)
            if node["names"] and node["names"][-1] in self.consts and node["names"][-1] not in self.scope:
                self.value_of_const(node, step)
            return
        if kind == "lit":
            self.literal(node, step)
            return
        if kind == "try":
            inner = node["x"]
            self.expr(inner, step, guard, context=context)
            call = self.last_call_of(inner)
            if call is not None:
                call["checked"] = "?"
            if not context.get("closure"):
                what = f"the error of `{self.code(inner)}`"
                self.add_end("try", what, guard, step, node, call=call["id"] if call else None, expr=self.code(node))
            return
        if kind == "await":
            self.expr(node["x"], step, guard, context=context)
            call = self.last_call_of(node["x"])
            if call is not None:
                call["awaited"] = True
            return
        if kind in ("call", "mcall"):
            outer = context
            if kind == "mcall":
                receiver = context
                if context.get("role") is None or context["role"][0] in WHOLE + ("operand",):
                    receiver = dict(context, role=("receiver", self.code(node), node["name"]))
                self.expr(node["recv"], step, guard, context=receiver)
                callee = node["name"]
                name_at = node["name_at"]
            else:
                if node["f"]["k"] == "path":
                    callee = "::".join(node["f"]["names"])
                    name_at = node["f"].get("at", node["f"]["s"])
                else:
                    self.expr(node["f"], step, guard, context=context)
                    callee, name_at = self.code(node["f"]), node["f"]["s"]
            for argument in node["args"]:
                inner = dict(context)
                if context.get("role") is None or context["role"][0] in ("statement", "init", "value", "returned", "scrutinee", "target"):
                    inner["role"] = ("argument", self.code(argument), callee)
                self.expr(argument, step, guard, context=inner)
            self.add_call(node, callee, name_at, [self.code(it) for it in node["args"]], step, guard, context,
                          receiver=self.code(node["recv"]) if kind == "mcall" else None)
            return
        if kind == "macro":
            name = node["name"]
            args = squeeze(self.text[node["args_s"]:node["args_e"]])
            self.add_call(node, name + "!", node["s"], [args] if args else [], step, guard, context, macro=True)
            self.macro_arguments(node, step, guard, context)
            if name.split("::")[-1] in PANICS and not context.get("closure"):
                self.add_end("panic", f"a panic (`{self.code(node)}`)", guard, step, node)
            return
        if kind == "binary":
            if context.get("role") is None or context["role"][0] in WHOLE:
                context = dict(context, role=("operand", self.code(node)))
            self.expr(node["l"], step, guard, context=context)
            if node["op"] in ("&&", "||"):
                short = guard + [{"k": "short", "cond": self.code(node["l"]), "branch": node["op"] == "&&"}]
                self.expr(node["r"], step, short, context=context)
            else:
                self.expr(node["r"], step, guard, context=context)
            return
        if kind == "letcond":
            self.expr(node["x"], step, guard, context=context)
            return
        if kind == "assign":
            self.expr(node["value"], step, guard, context=dict(context, role=("assigned", self.code(node["value"]), self.code(node["target"]))))
            self.expr(node["target"], step, guard, context=dict(context, role=("target", self.code(node["target"]))), reading=False)
            self.record_assignment(node, step)
            return
        if kind == "closure":
            self.closures += 1
            inner = dict(context, closure=True)
            closure_guard = guard + [{"k": "closure", "text": f"|{node['params']}|"}]
            saved = dict(self.scope)
            for name in parameter_names(node["params"]):
                self.bind(name, {"kind": "parameter", "of": "closure"}, step, None)
            self.expr(node["body"], step, closure_guard, context=inner)
            self.scope = saved
            return
        if kind == "async":
            inner = dict(context, closure=True)
            self.inline_block(node["body"], step, guard + [{"k": "async", "text": "async block"}], inner)
            return
        if kind == "block":
            self.inline_block(node, step, guard, context)
            return
        if kind == "if":
            self.expr(node["cond"], step, guard, context=dict(context, role=("condition", self.code(node["cond"]))))
            yes = guard + [{"k": "if", "step": step["id"], "cond": self.code(node["cond"]), "branch": True, "at": node["s"]}]
            no = guard + [{"k": "if", "step": step["id"], "cond": self.code(node["cond"]), "branch": False, "at": node["s"]}]
            saved = dict(self.scope)
            for name, ident in self.cond_bindings(node["cond"], step):
                self.scope[name] = ident
            self.inline_block(node["then"], step, yes, context)
            self.scope = saved
            if node["else"] is not None:
                self.expr(node["else"], step, no, context=context)
            return
        if kind == "match":
            self.expr(node["x"], step, guard, context=dict(context, role=("scrutinee", self.code(node["x"]))))
            for arm in node["arms"]:
                inner = guard + [{"k": "arm", "step": step["id"], "scrutinee": self.code(node["x"]), "pattern": arm["pat"],
                                  "guard": self.code(arm["guard"]) if arm["guard"] else None, "at": node["s"]}]
                saved = dict(self.scope)
                self.bind_arm(arm["pat"], node["x"], step)
                if arm["guard"] is not None:
                    self.expr(arm["guard"], step, inner, context=context)
                self.expr(arm["body"], step, inner, context=context)
                self.scope = saved
            return
        if kind in ("loop", "while", "for"):
            inner = guard + [{"k": "loop", "step": step["id"], "head": loop_head(self, node)}]
            if kind == "while":
                self.expr(node["cond"], step, guard, context=dict(context, role=("condition", self.code(node["cond"]))))
            if kind == "for":
                self.expr(node["iter"], step, guard, context=context)
            self.inline_block(node["body"], step, inner, context)
            return
        if kind == "return":
            self.expr(node["x"], step, guard, context=dict(context, role=("returned", None)))
            if not context.get("closure"):
                self.add_end("return", self.code(node["x"]) if node["x"] else "()", guard, step, node)
            return
        if kind in ("break",):
            self.expr(node.get("x"), step, guard, context=context)
            return
        if kind == "continue":
            return
        if kind == "struct":
            for name, value in node["fields"]:
                inner = context
                if context.get("role") is None or context["role"][0] in WHOLE + ("operand",):
                    inner = dict(context, role=("field", self.code(node), name))
                self.expr(value, step, guard, context=inner)
            return
        if kind == "repeat":
            self.expr(node["x"], step, guard, context=context)
            self.expr(node["n"], step, guard, context=context)
            return
        for key in ("x", "l", "r", "i"):
            if isinstance(node.get(key), dict):
                self.expr(node[key], step, guard, context=context, reading=reading if key == "x" else True)
        for item in node.get("items", ()):
            self.expr(item, step, guard, context=context)

    # Operators that may panic

    def risk(self, node, step):
        """Notes an index, or arithmetic that may overflow or divide by zero. One that can't, by its text alone, is left
        out: an index by `..`, a division by a literal other than 0, a shift by a literal under 8, and floats."""
        kind = node["k"]
        if kind == "index":
            if not (node["i"]["k"] == "range" and node["i"]["l"] is None and node["i"]["r"] is None):
                self.risks.append({"kind": "index", "step": step["id"]})
            return
        if kind == "unary" and node["op"] == "-":
            left, right, op, at = node["x"], None, "-", None
            if left["k"] == "lit" or self.number(left) != "integer":  # What isn't known to be an integer may be a float.
                return
        elif kind == "binary" and node["op"] in ARITHMETIC:
            left, right, op, at = node["l"], node["r"], node["op"], node["at"]
        elif kind == "assign" and node["op"][:-1] in ARITHMETIC:
            left, right, op, at = node["target"], node["value"], node["op"][:-1], node["at"]
        else:
            return
        number = self.number(left) or (self.number(right) if right and op not in ("<<", ">>") else None)
        known = integer_value(self.code(right)) if right and right["k"] == "lit" else None
        if number == "float" or known and op in ("/", "%") or known is not None and known < 8 and op in ("<<", ">>"):
            return
        self.risks.append({"kind": "arithmetic", "op": op, "step": step["id"], "number": number, "at": None if at is None else self.source.byte(at)})

    def number(self, node):
        """"integer" or "float", where the text of the expression says so, else None."""
        kind = node["k"]
        if kind == "lit" and node["lit"] == "num":
            return number_literal(self.code(node))
        if kind == "cast":
            return number_named(node["ty"])
        if kind in ("paren", "unary", "ref"):
            return self.number(node["x"])
        if kind == "binary" and node["op"] in ARITHMETIC:
            return self.number(node["l"]) or (self.number(node["r"]) if node["op"] not in ("<<", ">>") else None)
        if kind == "path" and len(node["names"]) == 1:
            return self.numbers.get(self.scope.get(node["names"][0]))
        return None

    def inline_block(self, block, step, guard, context):
        """A block inside an expression: its statements are walked, but make no steps of their own."""
        if block["k"] == "opaque":
            self.opaque.append(step["id"])
            return
        saved = dict(self.scope)
        for statement in block["stmts"]:
            if statement["k"] == "let":
                self.expr(statement["init"], step, guard, context=dict(context, role=("init", statement["pat"])))
                if statement["else"] is not None:
                    self.inline_block(statement["else"], step, guard + [{"k": "let-else", "step": step["id"], "pattern": statement["pat"],
                                                                         "value": self.code(statement["init"])}], context)
                self.bind_pattern(statement, step)
            elif statement["k"] == "expr":
                self.expr(statement["x"], step, guard, context=context)
            elif statement["k"] == "opaque":
                self.opaque.append(step["id"])
        if block["tail"] is not None:
            self.expr(block["tail"], step, guard, context=context)
        self.scope = saved

    def macro_arguments(self, node, step, guard, context):
        """Arguments of a macro call that read as comma-separated expressions; others stay text."""
        if node["name"].split("::")[-1] in ("prove",):
            return
        parser = BodyParser(self.text)
        parser.pos = node["args_s"]
        try:
            while parser.peek().start < node["args_e"]:
                value = parser.expression()
                self.expr(value, step, guard, context=context)
                if not parser.eat(",") and not parser.eat(";"):
                    break
        except (Opaque, ScanError):
            pass

    def last_call_of(self, node):
        """The call record whose call is `node` itself (after parentheses)."""
        while node["k"] == "paren":
            node = node["x"]
        if node["k"] not in ("call", "mcall", "macro"):
            return None
        return next((it for it in reversed(self.calls) if it["s"] == node["s"] and it["e"] == node["e"]), None)

    def add_call(self, node, callee, name_at, args, step, guard, context, receiver=None, macro=False):
        role = context.get("role") or ("statement", None)
        byte = self.source.byte(name_at)
        call = {"id": self.new_id("c"), "callee": callee, "args": args, "receiver": receiver, "text": self.code(node),
                "line": self.line(node["s"]), "span": self.span(node), "s": node["s"], "e": node["e"], "step": step["id"],
                "guard": [dict(it) for it in guard], "role": role[0], "role_text": role[1] if len(role) > 1 else None,
                "role_callee": role[2] if len(role) > 2 else None,
                "checked": None, "awaited": False, "spawned": callee.split("::")[-1] in SPAWNS,
                "in_closure": bool(context.get("closure")), "macro": macro, "fact_call": self.calls_at.get(byte)}
        if role[0] == "statement":
            call["checked"] = "ignored"
        elif role[0] == "scrutinee":
            call["checked"] = "match"
        elif role[0] == "init":
            call["checked"] = "ignored" if role[1] in ("_",) else f"bound to `{role[1]}`"
        elif role[0] == "returned":
            call["checked"] = "returned"
        elif role[0] == "condition":
            call["checked"] = "condition"
        elif role[0] == "argument":
            call["checked"] = f"passed to `{role[2]}`" if len(role) > 2 and role[2] != callee else "argument"
        elif role[0] == "assigned":
            call["checked"] = f"assigned to `{role[2]}`"
        elif role[0] == "receiver":
            call["checked"] = f"receiver of `{role[2]}`"
        elif role[0] == "operand":
            call["checked"] = "operand"
        elif role[0] == "field":
            call["checked"] = f"field `{role[2]}`"
        elif role[0] == "target":
            call["checked"] = "target"
        self.calls.append(call)
        step["calls"].append(call["id"])
        return call

    def add_end(self, kind, value, guard, step, node, **more):
        end = {"id": self.new_id("e"), "kind": kind, "value": value, "guard": [dict(it) for it in guard],
               "step": step["id"], "line": self.line(node["s"]), "text": self.code(node)}
        end.update(more)
        self.ends.append(end)
        for loop in getattr(self, "loop_stack", []):
            if kind in ("return", "try", "panic"):
                loop["exits"].append({"kind": kind, "end": end["id"], "text": end["text"]})
        return end

    def literal(self, node, step):
        text = self.code(node)
        kind = node["lit"]
        if kind in ("num", "string", "char"):
            if not any(it["text"] == text and it["kind"] == "literal" for it in self.values):
                self.values.append({"id": self.new_id("v"), "kind": "literal", "text": text, "literal": kind,
                                    "line": self.line(node["s"]), "step": step["id"]})

    def value_of_const(self, node, step):
        name = node["names"][-1]
        const = self.consts[name]
        if not any(it["kind"] == "constant" and it["name"] == name for it in self.values):
            self.values.append({"id": self.new_id("v"), "kind": "constant", "name": name, "text": self.code(node),
                                "value": const["value"], "resolved": const["value"] is not None,
                                "source": {"file": const["file"], "line": const["line"]}, "step": step["id"],
                                "line": self.line(node["s"])})

    # Data flow

    def bind(self, name, origin, step, node):
        binding = {"id": self.new_id("b"), "name": name, "from": origin, "step": step["id"] if step else None,
                   "line": self.line(node["s"]) if node else None, "uses": []}
        self.bindings.append(binding)
        self.scope[name] = binding["id"]
        return binding["id"]

    def bind_arm(self, pattern, scrutinee, step):
        """Binds the variables of a match arm. One that is the whole pattern has the scrutinee's own type."""
        whole = re.fullmatch(r"(?:mut\s+)?[a-z_]\w*", pattern.strip())
        for name in pattern_names(pattern):
            ident = self.bind(name, {"kind": "pattern", "pattern": pattern, "of": self.code(scrutinee)}, step, None)
            self.numbers[ident] = self.number(scrutinee) if whole else None

    def binding(self, ident):
        return next(it for it in self.bindings if it["id"] == ident)

    def bind_pattern(self, statement, step):
        init = statement["init"]
        names = pattern_names(statement["pat"])
        if not names:
            return
        simple = re.fullmatch(r"(?:mut\s+)?([a-z_]\w*)", statement["pat"])
        for name in names:
            if simple:
                origin = self.origin(init)
            else:
                origin = {"kind": "pattern", "pattern": statement["pat"], "of": self.code(init)}
            number = simple and (number_named(statement["ty"]) if statement["ty"] else init and self.number(init))
            self.numbers[self.bind(name, origin, step, statement)] = number or None

    def origin(self, node):
        """What produced a value: a call's result, a literal, a constant, a variable, or an expression."""
        if node is None:
            return {"kind": "uninitialised"}
        inner = node
        checked = ""
        while inner["k"] in ("try", "await", "paren"):
            checked = checked or ("?" if inner["k"] == "try" else "")
            inner = inner["x"]
        if inner["k"] in ("call", "mcall", "macro"):
            call = self.last_call_of(inner)
            return {"kind": "call", "call": call["id"] if call else None, "text": self.code(node), "callee": call["callee"] if call else None,
                    "runtime": True}
        if inner["k"] == "lit" or inner["k"] == "repeat" and is_literal(inner["x"]) and is_literal_or_const(inner["n"], self.consts) \
                or inner["k"] == "array" and all(is_literal(it) for it in inner["items"]):
            return {"kind": "literal", "text": self.code(node), "value": self.literal_value(inner)}
        if inner["k"] == "path" and len(inner["names"]) == 1 and inner["names"][0] in self.scope:
            return {"kind": "variable", "name": inner["names"][0], "binding": self.scope[inner["names"][0]], "text": self.code(node)}
        if inner["k"] == "path" and inner["names"][-1] in self.consts:
            const = self.consts[inner["names"][-1]]
            return {"kind": "constant", "name": inner["names"][-1], "value": const["value"], "text": self.code(node)}
        return {"kind": "expression", "text": self.code(node)}

    def literal_value(self, node):
        if node["k"] == "repeat":
            count = self.code(node["n"])
            if node["n"]["k"] == "path" and node["n"]["names"][-1] in self.consts:
                count = self.consts[node["n"]["names"][-1]]["value"] or count
            return {"repeat": self.code(node["x"]), "count": count}
        return self.code(node)

    def use(self, name, node, step, context):
        ident = self.scope.get(name)
        if ident is None:
            return
        role = context.get("role") or ("statement", None)
        binding = self.binding(ident)
        use = {"step": step["id"], "line": self.line(node["s"]), "role": role[0],
               "text": role[1] if len(role) > 1 and role[1] else self.step(step["id"])["text"]}
        if len(role) > 2:
            use["target" if role[0] == "assigned" else "callee"] = role[2]
        if not any(it["step"] == use["step"] and it["role"] == use["role"] and it["text"] == use["text"] for it in binding["uses"]):
            binding["uses"].append(use)

    def record_assignment(self, node, step):
        target = self.code(node["target"])
        name = node["target"]["names"][0] if node["target"]["k"] == "path" and len(node["target"]["names"]) == 1 else None
        origin = self.origin(node["value"]) if node["op"] == "=" else {"kind": "expression", "text": f"{target} {node['op'][:-1]} {self.code(node['value'])}"}
        loops = [loop["id"] for loop in getattr(self, "loop_stack", []) if loop.get("cond") and name and
                 re.search(rf"\b{re.escape(name)}\b", loop["cond"])]
        record = {"id": self.new_id("b"), "name": name or target, "assignment": True, "op": node["op"], "from": origin,
                  "value": self.code(node["value"]), "step": step["id"], "line": self.line(node["s"]), "uses": [],
                  "loop_condition": loops, "reads": sorted({n for n in identifiers(self.code(node["value"])) if n in self.scope})}
        self.bindings.append(record)
        if name and name in self.scope:
            self.numbers[record["id"]] = self.numbers.get(self.scope[name])
            self.scope[name] = record["id"]

    def cond_bindings(self, node, step):
        found = []
        if node is None:
            return found
        if node["k"] == "letcond":
            for name in pattern_names(node["pat"]):
                ident = self.bind(name, {"kind": "pattern", "pattern": node["pat"], "of": self.code(node["x"])}, step, node)
                found.append((name, ident))
        elif node["k"] == "binary" and node["op"] == "&&":
            found += self.cond_bindings(node["l"], step) + self.cond_bindings(node["r"], step)
        return found

    # Divergence

    def always_leaves(self, block):
        for statement in block["stmts"]:
            if statement["k"] == "expr" and self.diverges(statement["x"]):
                return True
        return block["tail"] is not None and self.diverges(block["tail"])

    def diverges(self, node):
        kind = node["k"]
        if kind in ("return", "break", "continue"):
            return True
        if kind == "macro":
            return node["name"].split("::")[-1] in PANICS
        if kind == "block":
            return self.always_leaves(node)
        if kind == "if":
            return node["else"] is not None and self.always_leaves(node["then"]) and (
                self.diverges(node["else"]) if node["else"]["k"] == "if" else self.always_leaves(node["else"]))
        if kind == "match":
            return bool(node["arms"]) and all(self.diverges(arm["body"]) for arm in node["arms"])
        if kind == "loop":
            return not self.has_break(node)
        return False

    def has_break(self, loop):
        """Whether a `break` leaves this loop (unlabelled in its own body, or by its label)."""
        label = loop.get("label")

        def walk(node, depth):
            if not isinstance(node, dict):
                return False
            kind = node.get("k")
            if kind == "break" and (node.get("label") is None and depth == 0 or label and node.get("label") == label):
                return True
            if kind == "closure":
                return False
            nested = depth + (1 if kind in ("loop", "while", "for") else 0)
            for key, value in node.items():
                if key in ("s", "e", "k"):
                    continue
                if isinstance(value, dict) and walk(value, nested if key == "body" else depth):
                    return True
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict) and walk(item, depth):
                            return True
                        if isinstance(item, tuple) and walk(item[1], depth):
                            return True
            return False

        return walk(loop["body"], 0)

    def link_loops(self):
        for loop in self.loops:
            step = self.step(loop["step"])
            node_breaks = [it for it in self.steps if it["kind"] == "break" and self.inside(it, step)]
            for it in node_breaks:
                loop["exits"].append({"kind": "break", "step": it["id"], "text": it["text"]})
            loop["has_exit"] = bool(loop["exits"])

    def inside(self, step, ancestor):
        parent = step["parent"]
        while parent is not None:
            if parent == ancestor["id"]:
                return True
            parent = self.step(parent)["parent"]
        return False

    def to_json(self):
        clean_calls = [{k: v for k, v in it.items() if k not in ("s", "e")} for it in self.calls]
        return {"steps": self.steps, "calls": clean_calls, "ends": self.ends, "loops": self.loops,
                "bindings": self.bindings, "values": self.values, "opaque": sorted(set(self.opaque), key=lambda it: int(it[1:])),
                "closures": self.closures, "risks": self.risks}


MOST_PASSED = 3  # A condition that names more branches than this is said as "none of the returns above".


def same_place(one, two):
    return one["k"] == two["k"] and (one.get("match") or one.get("step"), one.get("at")) == (two.get("match") or two.get("step"), two.get("at"))


def ruled_out(before, end):
    """Whether the guard of `end` already says that `before` didn't happen: another branch or arm of the same statement,
    or the code after an `if` or a `let .. else` whose block always leaves."""
    for one in before["guard"]:
        for two in end["guard"]:
            if one["k"] in ("if", "arm") and same_place(one, two) and any(one.get(it) != two.get(it) for it in ("branch", "pattern", "guard")):
                return True
            if (one["k"], two["k"]) in (("if", "after-if"), ("let-else", "let-match")) and one["step"] == two["step"]:
                return True
    return False


def earlier_ends(end, ends):
    """(ids of the ends before `end` that its guard doesn't rule out, what must have been passed or None).

    The second is {"at", "over"}: `end` is reached only if none of the branches in `over` was taken, said after the first
    `at` entries of its guard. It is None when that isn't the whole condition: a `?`, or an end deeper in a loop or in another branch.
    """
    left = [it for it in ends[:ends.index(end)] if not ruled_out(it, end)]
    if not left:
        return [], None
    over, rest, places = [], [], set()
    for before in left:
        shared = 0
        while shared < min(len(before["guard"]), len(end["guard"])) and before["guard"][shared] == end["guard"][shared]:
            shared += 1
        extra = before["guard"][shared:]
        if len(extra) == 1 and extra[0]["k"] in ("if", "arm", "let-else") and before["kind"] in ("return", "panic"):
            if extra[0] not in over:
                over.append(dict(extra[0]))
            places.add(shared)
        else:
            rest.append(before)
    # A `?` in a branch that ends in any case is covered by that branch.
    rest = [it for it in rest if not any(one == two for one in it["guard"] for two in over)]
    whole = not rest and over and len(over) <= MOST_PASSED and len(places) == 1
    return [it["id"] for it in left], {"at": places.pop(), "over": over} if whole else None


def loop_head(skeleton, node):
    if node["k"] == "loop":
        return "loop"
    if node["k"] == "while":
        return f"while {skeleton.code(node['cond'])}"
    return f"for {node['pat']} in {skeleton.code(node['iter'])}"


def number_named(name):
    """"integer" or "float" for the name of such a type, else None."""
    return "float" if name in ("f32", "f64") else "integer" if re.fullmatch(r"[iu](?:8|16|32|64|128|size)", name or "") else None


def number_literal(text):
    if re.match(r"0[xob]", text):
        return "integer"
    return "float" if re.search(r"\.|f(?:32|64)$|[0-9_][eE]", text) else "integer"


def integer_value(text):
    """The value of an integer literal, or None."""
    text = re.sub(r"_?[iu](?:8|16|32|64|128|size)$", "", text).replace("_", "")
    try:
        return int(text, 0) if re.match(r"0[xob]", text) else int(text)
    except ValueError:
        return None


def is_literal(node):
    return node["k"] == "lit" or node["k"] == "unary" and node["op"] == "-" and node["x"]["k"] == "lit"


def is_literal_or_const(node, consts):
    return is_literal(node) or node["k"] == "path" and node["names"][-1] in consts


_PATTERN_WORDS = {"mut", "ref", "box", "_", "true", "false", "None", "Some", "Ok", "Err", "self", "Self", "in", "if"}


def pattern_names(pattern):
    """The variables a pattern binds: lower-case words that are not a path, a field name or a keyword."""
    if pattern is None:
        return []
    text = re.sub(r'b?"(?:[^"\\]|\\.)*"', " ", pattern)
    text = re.sub(r"b?'(?:\\.[^']*|[^\\'])'", " ", text)
    found = []
    for match in re.finditer(r"(?<![\w.:])([a-z_][A-Za-z0-9_]*)\b(?!\s*(?:::|\(|\{|!))", text):
        name = match.group(1)
        after = text[match.end():].lstrip()
        if name in _PATTERN_WORDS or name.startswith("_") and name == "_":
            continue
        if after.startswith(":") and not after.startswith("::"):
            # A struct pattern's `field: binding`: the binding comes after.
            continue
        if name not in found:
            found.append(name)
    return found


def parameter_names(parameters):
    found = []
    depth, part, parts = 0, "", []
    for char in parameters or "":
        if char in "([<{":
            depth += 1
        elif char in ")]>}":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(part)
            part = ""
        else:
            part += char
    parts.append(part)
    for part in parts:
        head = part.split(":", 1)[0] if ":" in part else ""
        for name in pattern_names(head):
            if name not in found:
                found.append(name)
    return found


def identifiers(text):
    return re.findall(r"(?<![\w.:])[a-z_]\w*\b", text)


def const_values(source_text, items):
    """{name: {value, file, line}} for `const` items: the value if it is a literal, else None."""
    found = {}
    for item in items:
        text = item["text"]
        match = re.match(r"(?s).*?\bconst\s+(\w+)\s*:\s*[^=]+=\s*(.+?)\s*;\s*$", text)
        if not match:
            continue
        value = squeeze(match.group(2))
        literal = re.fullmatch(r"-?(?:0x[0-9A-Fa-f_]+|[0-9][0-9_]*)(?:[iu](?:8|16|32|64|128|size))?|b?\"(?:[^\"\\]|\\.)*\"|b?'(?:\\.|[^\\'])'|true|false", value)
        found[match.group(1)] = {"value": value if literal else None, "text": value, "file": item["file"], "line": item["line"]}
    return found


def body_start(source, position):
    """The character position of the body's `{` at or after `position`."""
    token = source.token(position)
    return token.start if token.text == "{" else None


def char_of_byte(text, byte):
    return len(text.encode("utf-8")[:byte].decode("utf-8", "ignore"))


def function_skeleton(text, item, clauses, consts, calls):
    """The skeleton of one function item (a row of the extraction's `items`), or None without a body.

    `text`: its file's text. `clauses`: its clause rows. `consts`: `const_values` of its crate.
    `calls`: its rows of the extraction's `calls`, linked to call sites by their byte offset.
    """
    if not item.get("has_body"):
        return None
    source = Source(text)
    after = max([item["header_end"]] + [it["end"] for it in clauses])
    start = body_start(source, char_of_byte(text, after))
    end = char_of_byte(text, item["end"])
    if start is None:
        body = {"k": "opaque", "s": char_of_byte(text, after), "e": end, "why": "no body found", "at": 0}
    else:
        body = parse_body(text, start, end)
    calls_at = {it["start"]: it["position"] for it in calls}
    skeleton = Skeleton(text, body, source, consts, item.get("parameters", ""), calls_at).run()
    return skeleton.to_json()
