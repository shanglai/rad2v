"""Reads the edits of Rattle's `*variants.sh` as data. No shell runs, and no file of theirs is written.

Each script edits a program in a few places, and then says that it `fails` (or `refuses`) or still
`proves`. This follows the small part of the shell language that those edits use, and says which
variants need more than that.
"""

import re

_TOKEN = re.compile(
    r"(?P<space>(?:[ \t]|\\\n)+)|(?P<comment>(?:(?<=\s)|\A)#[^\n]*)|(?P<end>\n|;|&&)|(?P<heredoc><<\s*'?(\w+)'?)"
    r"|(?P<redirect>2?>>?|<)|(?P<raw>'[^']*')|(?P<ansi>\$'(?:\\.|[^'\\])*')"
    r'|(?P<double>"(?:\\.|[^"\\])*")|(?P<open>\$?\()|(?P<other>\\.|\$\{[^}]*\}|\$(?:\d|\w+)|[^\s;\'"<>()]|[()])',
    re.S,
)



class Unsupported(Exception):
    pass


class Variant:
    def __init__(self, script, check, program, title, expected, edits, problem):
        self.script, self.check, self.program, self.title = script, check, program, title
        self.expected, self.edits, self.problem = expected, edits, problem


def functions(text):
    """{name: body} of each `name() {` that starts a line and ends with a `}` that does, too."""
    found = dict(re.findall(r"^(\w+)\(\) \{ (.*?); \}$", text, re.M))
    for it in re.finditer(r"^(\w+)\(\) [{(]\n(.*?)^[})]$", text, re.M | re.S):
        body = it.group(2)
        # A heredoc may hold such a line as well.
        end = it.end()
        while body.count("<<") and _open_heredoc(body):
            close = re.compile(r"^[})]$", re.M).search(text, end)
            body, end = text[it.start(2):close.start()], close.end()
        found[it.group(1)] = body
    return found


def _open_heredoc(body):
    for it in re.finditer(r"<<\s*'?(\w+)'?", body):
        if not re.search(rf"^{it.group(1)}$", body[it.end():], re.M):
            return True
    return False


def commands(body):
    """Each command as a list of words. A word is a list of (text, quoting) parts."""
    position, words, word, documents = 0, [], None, []
    while position < len(body):
        it = _TOKEN.match(body, position)
        if not it:
            raise Unsupported(f"shell text {body[position:position + 20]!r}")
        position, kind = it.end(), it.lastgroup
        text = it.group(kind) if kind else ""
        if it.group("heredoc"):
            documents.append(it.group())
            words.append([(it.group(), "heredoc")])
            word = None
        elif kind in ("space", "comment"):
            word = None
        elif kind == "end":
            if text == "\n" and documents:
                for mark in documents:
                    name = re.search(r"\w+", mark).group()
                    close = re.compile(rf"^{name}$", re.M).search(body, position)
                    quoting = "raw" if "'" in mark else "double"
                    words.append([(body[position:close.start()], quoting)])
                    position = close.end()
                documents = []
            if words:
                yield words
            words, word = [], None
        elif kind == "redirect":
            words.append([(text, "redirect")])
            word = None
        else:
            if word is None:
                word = []
                words.append(word)
            if kind == "open":
                end = closed(body, position)
                word.append((body[position:end - 1], "command" if text == "$(" else "array"))
                position = end
            elif kind == "raw":
                word.append((text[1:-1], "raw"))
            elif kind == "ansi":
                plain = re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), text[2:-1])
                word.append((plain, "raw"))
            elif kind == "double":
                word.append((text[1:-1], "double"))
            else:
                word.append((text, "other"))
    if words:
        yield words


def closed(text, position):
    """Past the `)` of a `(` that ends at `position`."""
    depth = 1
    for it in re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"|[()]", re.S).finditer(text, position):
        depth += {"(": 1, ")": -1}.get(it.group(), 0)
        if depth == 0:
            return it.end()
    raise Unsupported("an open `(`")


class Replay:
    """Runs one script's `check_*` functions over `files`, a function from a path to its text."""

    def __init__(self, script, text, read):
        self.script, self.read = script, read
        self.functions, self.variants = functions(text), []
        self.reset()

    def reset(self):
        self.edits, self.problem = {}, None

    def run(self):
        for name in self.functions:
            if name.startswith("check_") and name != "check_in_copy":
                self.check = name
                self.call(name, [], {"here": "$HERE"})
                self.reset()
        return self.variants

    def call(self, name, arguments, variables):
        variables = dict(variables)
        variables.update({str(i + 1): it for i, it in enumerate(arguments)})
        variables["@"] = list(arguments)
        for words in commands(self.functions[name]):
            try:
                self.command(words, variables)
            except Unsupported as error:
                self.problem = self.problem or str(error)

    def expand(self, word, variables):
        """The word's text, or a list for `"${all[@]}"`."""
        done = []
        if len(word) == 1 and word[0][1] == "array":
            items = [it for words in commands(word[0][0]) for it in words]
            return [self.expand(it, variables) for it in items]
        for text, quoting in word:
            if quoting in ("command", "array"):
                raise Unsupported("a command's output")
            if quoting == "raw":
                done.append(text)
                continue
            if quoting == "double" and re.fullmatch(r'\$\{\w+\[@\]\}|\$@', text) and len(word) == 1:
                name = re.search(r"\w+|@", text).group()
                return list(variables.get(name, []))
            if quoting in ("double", "other") and re.search(r"(?<!\\)(\$\(|`)", text):
                raise Unsupported("a command's output")
            done.append(self.fill(text, variables))
        return "".join(done)

    def fill(self, text, variables):
        def value(it):
            if it.group().startswith("\\"):
                return "" if it.group()[1] == "\n" else it.group()[1]
            name = re.search(r"\w+|@", it.group()).group()
            if name not in variables or re.search(r"[#%/:]", it.group()):
                raise Unsupported(f"the variable {it.group()}")
            found = variables[name]
            return " ".join(found) if isinstance(found, list) else found

        return re.sub(r'\\["$`\\\n]|\$\{[^}]*\}|\$\d|\$\w+|\$@', value, text)

    def path(self, text):
        return text.replace("$HERE/", "")

    def text_of(self, path):
        return self.edits[path] if path in self.edits else self.read(path)

    def command(self, words, variables):
        # Joins the parts of `name=value`, which the tokens split at each character.
        first = "".join(text for text, quoting in words[0] if quoting == "other")
        if first.startswith("edited+=") or first in ("local", "declare") and len(words) == 1:
            return None
        if first in ("local", "declare"):
            return self.assign(words[1:], variables)
        if re.match(r"\w+=", first) and words[0][0][1] == "other":
            return self.assign(words, variables)
        if any(it[0][1] in ("redirect", "heredoc") for it in words):
            return self.append(first, words, variables)
        arguments = []
        for word in words[1:]:
            found = self.expand(word, variables)
            arguments += found if isinstance(found, list) else [found]
        if first == "edit":
            path = self.path(arguments[0])
            text = self.text_of(path)
            if arguments[1] not in text:
                raise Unsupported(f"{path} doesn't have {arguments[1][:40]!r}")
            # The script's `$(< file)` drops the last newlines, and its `printf` writes one.
            self.edits[path] = text.rstrip("\n").replace(arguments[1], arguments[2]) + "\n"
        elif first in ("fails", "proves", "refuses"):
            program = self.path(arguments[0])
            title = arguments[1] if first != "refuses" else "each of " + ", ".join(arguments[1:])
            expected = "proves" if first == "proves" else "fails"
            problem = self.problem or (None if self.edits else "no edit to a file")
            variant = Variant(self.script, self.check, program, title, expected, dict(self.edits), problem)
            # What the first error must say, for `fails`: the script checks each as a substring.
            variant.reasons = arguments[2:] if first == "fails" else []
            self.variants.append(variant)
            self.reset()
        elif first in self.functions:
            self.call(first, arguments, variables)
        else:
            raise Unsupported(f"the command `{first}`")

    def assign(self, words, variables):
        for word in words:
            head = "".join(text for text, quoting in word if quoting == "other")
            name = re.match(r"(\w+)=", head)
            if not name:
                if re.fullmatch(r"\w+|-A", head):
                    continue
                raise Unsupported("an array")
            rest, left = [], len(name.group())
            for text, quoting in word:
                if quoting == "other" and left:
                    cut = min(left, len(text))
                    text, left = text[cut:], left - cut
                if text or quoting != "other":
                    rest.append((text, quoting))
            variables[name.group(1)] = self.expand(rest, variables)

    def append(self, first, words, variables):
        """`cat >> FILE << END` and `echo TEXT >> FILE`."""
        kinds = [(it[0][0], it[0][1]) for it in words]
        if (">>", "redirect") not in kinds or first not in ("cat", "echo"):
            raise Unsupported(f"the command `{first}` with a redirect")
        at = kinds.index((">>", "redirect"))
        path = self.path(self.expand(words[at + 1], variables))
        if first == "cat":
            text = self.expand(words[-1], variables)
        else:
            text = " ".join(self.expand(it, variables) for it in words[1:at]) + "\n"
        self.edits[path] = self.text_of(path) + text
