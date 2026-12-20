"""Reads `BUILD.bazel` as data. Starlark's expressions are Python's, so `ast` parses them; nothing runs."""

import ast
import fnmatch
import os


class Unknown:
    """A value that can't be computed from the file alone, such as a `select`."""

    def __init__(self, text):
        self.text = text


def _has_unknown(value):
    """Whether it or a member is unknown, so that a text made of it would show an address in memory."""
    if isinstance(value, (list, tuple)):
        return any(_has_unknown(it) for it in value)
    return isinstance(value, Unknown)


def _call_name(node):
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


class _Evaluator:
    def __init__(self, folder):
        self.folder, self.names = folder, {}

    def value(self, node):
        try:
            return self._value(node)
        except (TypeError, ValueError, KeyError, IndexError, AttributeError):
            return Unknown(ast.unparse(node))

    def _value(self, node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return self.names.get(node.id, Unknown(node.id))
        if isinstance(node, (ast.List, ast.Tuple)):
            return [self.value(it) for it in node.elts]
        if isinstance(node, ast.Dict):
            return {self.value(k): self.value(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.BinOp):
            left, right = self.value(node.left), self.value(node.right)
            if _has_unknown(left) or _has_unknown(right):
                return Unknown(ast.unparse(node))
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Mod):
                return left % (tuple(right) if isinstance(right, list) else right)
            if isinstance(node.op, ast.BitOr):
                return left | right
        if isinstance(node, ast.Subscript):
            return self.value(node.value)[self.value(node.slice)]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -self.value(node.operand)
        if isinstance(node, ast.ListComp):
            found = []
            self._unroll(node.generators, lambda: found.append(self.value(node.elt)))
            return found
        if isinstance(node, ast.Call):
            return self._call(node)
        return Unknown(ast.unparse(node))

    def _call(self, node):
        name = _call_name(node)
        arguments = [self.value(it) for it in node.args]
        if name == "glob" and arguments and isinstance(arguments[0], list):
            return self._glob(arguments[0])
        if isinstance(node.func, ast.Attribute):
            owner = self.value(node.func.value)
            if isinstance(owner, str):
                allowed = ("removesuffix", "removeprefix", "replace", "format", "split", "partition", "rpartition")
                if name in allowed and not _has_unknown(arguments):
                    found = getattr(owner, name)(*arguments)
                    return list(found) if isinstance(found, tuple) else found
        return Unknown(ast.unparse(node))

    def _glob(self, patterns):
        found = []
        for folder, folders, files in os.walk(self.folder):
            folders.sort()
            inner = os.path.relpath(folder, self.folder).replace(os.sep, "/")
            for file in sorted(files):
                path = file if inner == "." else f"{inner}/{file}"
                for pattern in patterns:
                    flat = "/" not in pattern and "/" in path
                    if not flat and fnmatch.fnmatchcase(path, pattern.replace("**/", "*")):
                        found.append(path)
                        break
        return sorted(found)

    def _unroll(self, generators, action):
        if not generators:
            return action()
        first, rest = generators[0], generators[1:]
        items = self.value(first.iter)
        if isinstance(items, dict):
            items = list(items)
        if not isinstance(items, list):
            return None
        for item in items:
            if isinstance(first.target, ast.Tuple):
                for target, part in zip(first.target.elts, item):
                    self.names[target.id] = part
            else:
                self.names[first.target.id] = item
            if all(self.value(test) for test in first.ifs):
                self._unroll(rest, action)
        return None


def _plain(value):
    if isinstance(value, Unknown):
        return {"unresolved": value.text}
    if isinstance(value, list):
        return [_plain(it) for it in value]
    if isinstance(value, dict):
        return {str(_plain(k)): _plain(v) for k, v in value.items()}
    return value


def read_rules(text, folder):
    """Each top-level rule as {kind, line, attributes}, with comprehensions unrolled."""
    evaluator, rules = _Evaluator(folder), []

    def add(call):
        attributes = {it.arg: _plain(evaluator.value(it.value)) for it in call.keywords if it.arg}
        rules.append({"kind": _call_name(call), "line": call.lineno, "attributes": attributes})

    for statement in ast.parse(text).body:
        if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name):
            evaluator.names[statement.targets[0].id] = evaluator.value(statement.value)
        elif isinstance(statement, ast.Expr):
            node = statement.value
            if isinstance(node, ast.Call):
                if _call_name(node) not in ("load", "package", "licenses"):
                    add(node)
            elif isinstance(node, ast.ListComp) and isinstance(node.elt, ast.Call):
                evaluator._unroll(node.generators, lambda elt=node.elt: add(elt))
    return rules
