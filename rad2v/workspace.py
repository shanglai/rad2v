"""Files of a Bazel workspace: reading them, and finding the AnTT module or definition a name means."""

import ast
import hashlib
import os
import posixpath
import re

from . import antt

_ROOT_FILES = ("MODULE.bazel", "WORKSPACE", "WORKSPACE.bazel")

# A path in Rattle's repository, when that is outside the project, starts with this. The rest is
# relative to the repository's root, the folder that holds `rattle/`, `antt/` and `x86-model/`.
RATTLE = "@rattle/"

# Rattle's own crates that a project's crate may depend on: `README.md`'s "core, alloc, std and the
# allocators", with the crates that `std` depends on.
LIBRARY_CRATES = ("core", "alloc", "std", "os", "heap", "global", "access", "arena", "bump")


def inside(package, path):
    """`path` below a package. The package at a module's root is ``."""
    return f"{package}/{path}" if package else path


def is_rattle_folder(folder):
    """Whether `folder` is the `rattle/` folder of Rattle's repository."""
    return all(os.path.exists(os.path.join(folder, it)) for it in ("library/core", "bazel/rules.bzl"))


def find_rattle(root):
    """Rattle's `rattle/` folder for a project: the project itself, if it is that folder or inside
    it; else `--override_module=rattle=PATH` in its `user.bazelrc` or `.bazelrc`; else the `path` of
    `local_path_override(module_name = "rattle", ...)` in its `MODULE.bazel`. None if none says.
    """
    at = os.path.abspath(root)
    while True:
        if is_rattle_folder(at):
            return at
        above = os.path.dirname(at)
        if above == at:
            break
        at = above
    for name in ("user.bazelrc", ".bazelrc"):
        settings = os.path.join(root, name)
        if os.path.isfile(settings):
            with open(settings, encoding="utf-8") as file:
                for line in file:
                    found = re.match(r"\s*\w+\s+.*--override_module[= ]rattle=(\S+)", line)
                    if found:
                        path = os.path.normpath(os.path.join(root, os.path.expanduser(found.group(1))))
                        if is_rattle_folder(path):
                            return path
    module = os.path.join(root, "MODULE.bazel")
    if os.path.isfile(module):
        with open(module, encoding="utf-8") as file:
            text = file.read()
        for call in re.finditer(r"local_path_override\s*\((.*?)\)", text, re.S):
            name = re.search(r'module_name\s*=\s*"([^"]+)"', call.group(1))
            path = re.search(r'path\s*=\s*"([^"]+)"', call.group(1))
            if name and path and name.group(1) == "rattle":
                found = os.path.normpath(os.path.join(root, path.group(1)))
                if is_rattle_folder(found):
                    return found
    return None


def find_workspace(folder):
    """The closest folder above with a `MODULE.bazel`, or the folder itself."""
    at = os.path.abspath(folder)
    while True:
        if any(os.path.isfile(os.path.join(at, name)) for name in _ROOT_FILES):
            return at
        above = os.path.dirname(at)
        if above == at:
            return os.path.abspath(folder)
        at = above


class Workspace:
    """Reads files under a root."""

    def __init__(self, root, rattle=None):
        """`rattle` is Rattle's `rattle/` folder, if the project isn't inside it."""
        self.root = os.path.abspath(root)
        self.rattle_root = os.path.abspath(rattle) if rattle else None
        inside = self.rattle_root and (self.rattle_root + os.sep).startswith(self.root + os.sep)
        if self.rattle_root and (self.root == self.rattle_root or inside):
            self.rattle_root = None
        # The repository that holds `rattle/`, which `RATTLE` paths start from.
        self.repository = os.path.dirname(self.rattle_root) if self.rattle_root else None
        self.overlay, self._texts, self._parsed = {}, {}, {}
        # What the disk says, which doesn't change during a run.
        self._is_file, self._targets, self._files = {}, {}, {}
        self._logic = self._library = None

    def edited(self, overlay):
        """The same workspace with other text for some files, to study an edit in memory."""
        found = Workspace(self.root)
        found.rattle_root, found.repository = self.rattle_root, self.repository
        found.overlay = overlay
        found._logic, found._library = self._logic, self._library
        found._is_file, found._targets, found._files = self._is_file, self._targets, self._files
        found._texts = {path: text for path, text in self._texts.items() if path not in overlay}
        found._parsed = {path: it for path, it in self._parsed.items() if path not in overlay}
        return found

    def relative(self, path):
        full = os.path.abspath(path)
        if self.repository and not (full + os.sep).startswith(self.root + os.sep):
            if (full + os.sep).startswith(self.repository + os.sep):
                return RATTLE + os.path.relpath(full, self.repository).replace(os.sep, "/")
        return os.path.relpath(full, self.root).replace(os.sep, "/")

    def full(self, path):
        if path.startswith(RATTLE):
            return os.path.normpath(os.path.join(self.repository, path[len(RATTLE):]))
        return os.path.normpath(os.path.join(self.root, path))

    def rattle(self, path):
        """A path below Rattle's `rattle/` folder, as this workspace writes it."""
        if self.repository:
            return RATTLE + posixpath.normpath("rattle/" + path)
        return posixpath.normpath(path)

    def library_folders(self):
        """The folders of Rattle's library crates that exist."""
        return [it for it in (self.rattle(f"library/{name}") for name in LIBRARY_CRATES)
                if os.path.isdir(self.full(it))]

    def is_file(self, path):
        if path in self.overlay:
            return True
        if path not in self._is_file:
            self._is_file[path] = os.path.isfile(self.full(path))
        return self._is_file[path]

    def target(self, path):
        if path in self.overlay:
            return path
        if path not in self._targets:
            self._targets[path] = self._target(path)
        return self._targets[path]

    def _target(self, path):
        """Follows links. Git for Windows may check one out as a file that holds only its target."""
        for _ in range(8):
            full = self.full(path)
            if os.path.islink(full):
                path = self.relative(os.path.realpath(full))
                continue
            if not os.path.isfile(full) or os.path.getsize(full) > 400:
                return path
            with open(full, "rb") as file:
                text = file.read()
            if not text or b"\n" in text or b" " in text:
                return path
            beside = os.path.join(os.path.dirname(full), text.decode("utf-8", "replace"))
            if not os.path.isfile(beside):
                return path
            path = self.relative(os.path.normpath(beside))
        return path

    def read(self, path):
        if path not in self._texts:
            found = self.target(path)
            if found in self.overlay:
                self._texts[path] = self.overlay[found]
            else:
                with open(self.full(found), "rb") as file:
                    self._texts[path] = file.read().decode("utf-8")
        return self._texts[path]

    def digest(self, path):
        return hashlib.sha256(self.read(path).encode("utf-8")).hexdigest()

    def files(self, folder, endings):
        """Paths below `folder` from the root, sorted."""
        if (folder, endings) in self._files:
            return list(self._files[folder, endings])
        found = []
        for at, folders, names in os.walk(self.full(folder)):
            folders.sort()
            found += [
                self.relative(os.path.join(at, name)) for name in names if name.endswith(endings)
            ]
        self._files[folder, endings] = sorted(found)
        return sorted(found)

    # AnTT

    def parsed(self, path):
        path = self.target(path)
        if path not in self._parsed:
            self._parsed[path] = antt.parse(self.read(path))
        return self._parsed[path]

    def logic_folder(self, library):
        """The folder of an AnTT library, from the table in Rattle's `bazel/BUILD.bazel`."""
        if self._logic is None:
            self._logic = {
                "std": self.rattle("../antt/lib/src"), "native": self.rattle("../antt/lib/native/src"),
                "X86": self.rattle("../x86-model/x86/antt/X86"),
                "X86User": self.rattle("../x86-model/x86-user/antt/X86User"),
            }
            table = self.rattle("bazel/BUILD.bazel")
            if self.is_file(table):
                for node in ast.walk(ast.parse(self.read(table))):
                    if isinstance(node, ast.Dict):
                        for key, value in zip(node.keys, node.values):
                            label, name = getattr(key, "value", None), getattr(value, "value", None)
                            if isinstance(label, str) and isinstance(name, str) and label[:2] == "//":
                                self._logic.setdefault(name, self.rattle(label[2:].replace(":", "/") + "/src"))
        return self._logic.get(library)

    def library_names(self):
        """Each function name in Rattle's own `library/`, which a method call may mean."""
        if self._library is None:
            self._library = set()
            for path in self.files(self.rattle("library"), (".rt",)):
                self._library.update(re.findall(r"\bfn\s+([a-z_]\w*)", self.read(path)))
        return self._library

    def line(self, path, position):
        return self.read(path).count("\n", 0, position) + 1


class Names:
    """Resolves AnTT names as one crate sees them. `crates` maps a crate's name to its folder."""

    def __init__(self, workspace, crates):
        self.workspace, self.crates = workspace, crates
        self._found = {}

    def crate_folder(self, name):
        if name in self.crates:
            return self.crates[name]
        library = self.workspace.rattle(f"library/{name}")
        return library if os.path.isdir(self.workspace.full(library)) else None

    def module(self, path, beside=None):
        """('file', path), or ('generated' | 'builtin' | 'missing', None) for a dotted module path."""
        parts = path.split(".")
        files = self.workspace
        if parts[0] == "Prim":
            return "builtin", None
        if parts[0] == "Rattle" and len(parts) >= 3:
            folder = self.crate_folder(parts[1])
            if folder is None:
                return "missing", None
            if parts[2] == "specs":
                below = parts[3:]
                base = "specs"
            elif parts[2:4] == ["crate", "proofs"]:
                below, base = parts[4:], "proofs"
            elif parts[2:4] == ["crate", "invariants"]:
                below, base = ["Invariants"] + parts[4:], "proofs"
            else:
                return "generated", None
            if base == "specs" and below[:1] == ["Lemmas"] and len(below) > 1:
                lemma = inside(folder, f"lemmas/{'/'.join(below[1:])}.antt")
                if files.is_file(lemma):
                    return "file", lemma
            found = inside(folder, f"{base}/{'/'.join(below) or 'Lib'}.antt")
            if files.is_file(found):
                return "file", found
            # `pub use .. as name` in a library's root makes a path that no file has.
            library = inside(folder, f"{base}/Lib.antt")
            if below and files.is_file(library):
                named = self.exported(library, below[0])
                if named["status"] == "module" and len(below) == 1:
                    return "file", named["file"]
            return "missing", None
        folder = files.logic_folder(parts[0])
        if folder:
            found = posixpath.normpath(f"{folder}/{'/'.join(parts[1:]) or 'Lib'}.antt")
            return ("file", found) if files.is_file(found) else ("missing", None)
        if beside:
            # A path may start at the file's own child module.
            stem = beside[:-len(".antt")]
            inner = os.path.dirname(beside) if stem.endswith("/Lib") else stem
            found = f"{inner}/{'/'.join(parts)}.antt"
            if files.is_file(found):
                return "file", found
            if stem.endswith("/Lib") and parts[0] == "Lemmas" and len(parts) > 1:
                found = f"{os.path.dirname(inner)}/lemmas/{'/'.join(parts[1:])}.antt"
                if files.is_file(found):
                    return "file", found
        return "missing", None

    def exported(self, file, name, private=False):
        """Where `file` gets `name`: a dict with a status, and a file and line if it is found."""
        key = (file, name, private)
        if key not in self._found:
            self._found[key] = {"status": "unresolved"}  # For an import in a circle.
            self._found[key] = self._exported(file, name, private)
        return self._found[key]

    def _exported(self, file, name, private):
        parsed = self.workspace.parsed(file)
        for it in parsed["declarations"]:
            if it["name"] == name or name in it["members"]:
                return {
                    "status": "resolved", "file": file, "name": it["name"],
                    "line": self.workspace.line(file, it["start"]),
                }
        for it in parsed["imports"]:
            if not (it["public"] or private):
                continue
            for outer, local in it["names"]:
                if local == name:
                    status, path = self.module(it["module"], file)
                    if it["form"] == "use":
                        return {"status": "module" if path else status, "file": path}
                    if status != "file":
                        return {"status": status}
                    return self.exported(path, outer)
                if outer == "*" and it["form"] == "from":
                    status, path = self.module(it["module"], file)
                    found = self.exported(path, name) if status == "file" else {"status": status}
                    if found["status"] == "resolved":
                        return found
        for it in parsed["modules"]:
            if it["name"] == name:
                status, path = self.module(name, file)
                if path:
                    return {"status": "module", "file": path}
        return {"status": "unresolved"}

    def dotted(self, file, name, private=False):
        """The same for `a.b.c`, which may go through modules and end in fields."""
        found, parts = {"status": "unresolved"}, name.split(".")
        for index, part in enumerate(parts):
            found = self.exported(file, part, private and index == 0)
            if found["status"] != "module":
                return found
            file = found["file"]
        return found


_USE_WORD = re.compile(r"[A-Za-z_]\w*|\*|::|[{},]")


def use_tree(text):
    """`a::{b, c as d}` as {local name: full path}. A glob has the name `*::a`."""
    words, names = _USE_WORD.findall(text), {}

    def read(at, prefix):
        path = list(prefix)
        while at < len(words):
            word = words[at]
            if word == "{":
                at += 1
                while at < len(words) and words[at] != "}":
                    at = read(at, path)
                    if at < len(words) and words[at] == ",":
                        at += 1
                return at + 1
            if word in (",", "}"):
                break
            if word == "as":
                names[words[at + 1]] = path
                return at + 2
            if word == "*":
                names["*::" + "::".join(path)] = path
                return at + 1
            if word != "::" and not (word == "self" and path):
                path.append(word)
            at += 1
        if path:
            names[path[-1]] = path
        return at

    read(0, [])
    return names
