"""Looks for account details, addresses and keys in a repository before it is public. Prints counts and places, never the text it found.

    python tools/public_audit.py tree [FOLDER]        # each tracked file of a working tree (this repository by default)
    python tools/public_audit.py history REPOSITORY   # each blob, commit and tag that any ref reaches; a mirror works too
    python tools/public_audit.py folder FOLDER        # each file of a folder, such as an unpacked wheel

    --evidence FOLDER   the owner's original evidence, outside the repository: the address that the machine connected
                        from and the user's name are read from it now, and are never written here
    --literals FILE     more texts to look for, one per line, as `name<TAB>text`; keep that file outside the repository

Exit status: 0 with no hit, 1 with one or more, 2 when a check that was asked for can't run.

Packed content is unpacked first: a gzip file, the gzip data inside a page, the cells of a SQLite file, and the text parts of a PNG. What a picture
shows is not read: look at the pictures. Only Python 3.11 and git are needed.
"""

import argparse
import base64
import binascii
import glob
import ipaddress
import os
import re
import sqlite3
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE = os.path.join(HERE, "..", "rattle-evidence")
SEP = rb"(?:/|\\+|%2[Ff]|%5[Cc])"  # A path separator, also as JSON or a URL writes it.
NEUTRAL_USERS = rb"(?:builder|runner|rad2v|user|you|\.\.\.|<)"

# name: (what it is, pattern). None of these texts may match its own pattern: the tool is a tracked file too.
PATTERNS = {
    "environment": ("a variable of the machine that ran a build, with its value", rb"client_env=\w|\bBUILD_(?:USER|HOST)\b[\"',:\s]+value|SSH_(?:CLIENT|CONNECTION|TTY)\s*[=:]\s*\S|SSH_(?:CLIENT|CONNECTION)[\"']\s*:"),
    "home-path": ("a user's folder on Linux or macOS, or Bazel's cache folder of a user", rb"(?:" + SEP + rb"(?:home|Users)" + SEP + rb"|(?<![A-Za-z])_bazel_)(?!" + NEUTRAL_USERS + rb")[A-Za-z][\w.-]*"),
    "windows-path": ("a user's folder on Windows", rb"\b[A-Za-z]:" + SEP + rb"Users" + SEP + rb"(?!" + NEUTRAL_USERS + rb")[\w.<-]+"),
    "cloud-project": ("a cloud project's id, by its shape", rb"(?<![\w.-])[a-z][a-z0-9]+(?:-[a-z0-9]+)*-\d{6}(?![\w-])"),
    "bucket": ("a storage bucket's name", rb"gs://(?!example-bucket\b|[$<{])[a-z0-9]"),
    "service-account": ("a service account", rb"[\w-]+@(?!example-)[\w-]+\.iam\.gserviceaccount"),
    "key-file": ("the name or folder of a key file", rb"\b(?:ant[a-z]+|gem[a-z]+|goog[a-z]+|open[a-z]+|vertex[a-z]*)\.key\b|(?:\.\.|\bagents)" + SEP + rb"keys\b"),
    "machine": ("a Windows user of a machine, as in an SSH key's comment", rb"\b[\w-]+\\+[\w-]+@[\w-]+"),
    "fingerprint": ("an SSH key's fingerprint", rb"SHA256[:\s`]+[A-Za-z0-9+/]{43}(?![A-Za-z0-9+/=])"),
    "email": ("an e-mail address", rb"(?<![\w.+-])[A-Za-z0-9_.+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b"),
    "api-key": ("a key's prefix with a key's length", rb"sk-ant-[\w-]{8,}|\bAIza[\w-]{20,}|\bghp_\w{16,}|\bgithub_pat_\w{16,}|\bpypi-[\w-]{16,}"),
    "private-key": ("a private key's header", rb"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY"),
    "ipv4": ("an IPv4 address outside the reserved and documentation ranges", rb"(?<![\w.-])(?:\d{1,3}\.){3}\d{1,3}(?![\w-]|\.\d)"),
}
PATTERNS = {name: (what, re.compile(pattern)) for name, (what, pattern) in PATTERNS.items()}
NOREPLY = re.compile(rb"(?:^|[+.])no-?reply@|@users\.noreply\.github\.com$|^git@|@example[\w-]*\.|\.(?:rt|antt|bazel)$", re.I)
VERSION = re.compile(rb"(?:version|kernel|release|WSL)\s*$", re.I)  # Four numbers after one of these are a version, not an address.
LICENCE = re.compile(r"(?:^|/)(?:LICEN[CS]E|NOTICE|COPYING)[^/]*$|(?:^|/)third_party[^/]*/", re.I)
ESCAPED = re.compile(rb"\\+u00([2-7][0-9A-Fa-f])")  # Bazel's event file writes `=` as such an escape, which hides `NAME=value`.
PACKED = re.compile(rb"H4sI[A-Za-z0-9+/]{40,}={0,2}")


def views(raw):
    """The content, and whatever is packed inside it, with JSON's escapes of plain characters undone."""
    out, waiting = [], [raw]
    while waiting:
        data = waiting.pop()
        # Compressed bytes are looked at only unpacked: a match in them, or in pixels, is chance.
        if data[:2] == b"\x1f\x8b":
            waiting += unzipped(data)
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            waiting += png_texts(data)
        elif data[:16] == b"SQLite format 3\0":
            out += [data] + cells(data)
        else:
            out.append(PACKED.sub(b"", data))
            for found in PACKED.finditer(data):
                try:
                    waiting += unzipped(base64.b64decode(found.group() + b"=" * (-len(found.group()) % 4)))
                except (binascii.Error, ValueError):
                    pass
    return [ESCAPED.sub(lambda it: bytes.fromhex(it.group(1).decode()), it) for it in out]


def unzipped(data):
    try:
        return [zlib.decompressobj(47).decompress(data)]
    except zlib.error:
        return []


def cells(data):
    """Each text and blob of a SQLite file, whole: in the file a long one is cut into pages."""
    database, out = sqlite3.connect(":memory:"), []
    try:
        database.deserialize(data)
        for (name,) in database.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            for row in database.execute(f'SELECT * FROM "{name}"'):
                for cell in row:
                    if isinstance(cell, (str, bytes)):
                        out += [cell.encode("utf-8")] if isinstance(cell, str) else views(cell)
    except sqlite3.DatabaseError:
        pass
    finally:
        database.close()
    return [b"\n".join(out)]


def png_texts(data):
    out, at = [], 8
    while at + 8 <= len(data):
        size, kind = int.from_bytes(data[at:at + 4], "big"), data[at + 4:at + 8]
        body = data[at + 8:at + 8 + size]
        if kind in (b"tEXt", b"iTXt", b"zTXt", b"eXIf"):
            out.append(body)
            name, _, rest = body.partition(b"\0")
            for start in (1, 2):
                try:
                    out.append(zlib.decompress(rest.lstrip(b"\0")[start - 1:] if kind == b"iTXt" else rest[start:]))
                except zlib.error:
                    pass
        at += size + 12
    return out


def public_address(found):
    try:
        return ipaddress.ip_address(found.decode()).is_global
    except ValueError:
        return False


def scan(name, raw, literals):
    """{pattern's name: how many matches} in a file called `name`; its name is looked at too."""
    counts = {}
    for data in views(raw) + [name.encode("utf-8", "replace")]:
        for key, (_, pattern) in PATTERNS.items():
            for found in pattern.finditer(data):
                text = found.group()
                if key == "ipv4" and (not public_address(text) or VERSION.search(data[max(0, found.start() - 12):found.start()])) or key == "email" and (NOREPLY.search(text) or LICENCE.search(name)):
                    continue
                counts[key] = counts.get(key, 0) + 1
        for key, pattern in literals:
            count = len(pattern.findall(data))
            if count:
                counts[key] = counts.get(key, 0) + count
    return counts


def private_texts(folder, file):
    """([(name, pattern)], [what couldn't be read]): the texts that only the owner's own files hold."""
    found, missing, addresses, users = [], [], set(), set()
    for path in glob.glob(os.path.join(folder, "**", "*bep.json"), recursive=True) if folder else []:
        with open(path, "rb") as handle:
            text = views(handle.read())[0]
            for value in re.findall(rb"SSH_(?:CLIENT|CONNECTION)=([^\"]+)", text):
                addresses.update(it for it in value.split() if re.fullmatch(rb"[\d.]+\.[\d.]+|[0-9a-fA-F:]*:[0-9a-fA-F:.]+", it))
            users.update(re.findall(rb"\b(?:USER|LOGNAME)=([^\"]+)\"", text))
    for address in addresses:
        try:
            if ipaddress.ip_address(address.decode()).is_global:
                found.append(("owner's address", re.compile(rb"(?<![\d.])" + re.escape(address) + rb"(?![\d])")))
        except ValueError:
            pass
    if not found:
        missing.append("owner's address")
    for user in users:
        found.append(("owner's name in a path", re.compile(rb"(?:_|" + SEP + rb")" + re.escape(user) + rb"(?![A-Za-z0-9])", re.I)))
        found.append(("owner's name in a path", re.compile(rb"(?<![\w])" + re.escape(user) + rb"@", re.I)))
    if not users:
        missing.append("owner's name in a path")
    if file:
        with open(file, "rb") as handle:
            for line in handle.read().splitlines():
                name, _, text = line.partition(b"\t")
                if text:
                    found.append((name.decode(), re.compile(re.escape(text), re.I)))
    return found, missing


def git(folder, *words, data=None):
    return subprocess.run(["git", "-C", folder, *words], input=data, capture_output=True, check=True).stdout


def of_tree(folder):
    for name in git(folder, "ls-files", "-z").decode("utf-8").split("\0"):
        path = os.path.join(folder, name)
        if name and os.path.isfile(path):
            with open(path, "rb") as handle:
                yield name, handle.read(), None


def of_folder(folder):
    for at, folders, names in os.walk(folder):
        folders.sort()
        for name in sorted(names):
            with open(os.path.join(at, name), "rb") as handle:
                yield os.path.relpath(os.path.join(at, name), folder).replace(os.sep, "/"), handle.read(), None


def of_history(folder):
    """Each object that a ref reaches: a blob with one of its paths, and the text of each commit and tag, with its people."""
    names = {}
    for line in git(folder, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines():
        ident, _, name = line.partition(" ")
        names.setdefault(ident, name)
    for line in git(folder, "for-each-ref", "--format=%(objectname) %(refname)").decode().splitlines():
        ident, _, name = line.partition(" ")
        names.setdefault(ident, name)
    child = subprocess.Popen(["git", "-C", folder, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for ident, name in names.items():
        child.stdin.write(ident.encode() + b"\n")
        child.stdin.flush()
        _, kind, size = child.stdout.readline().split()
        raw = child.stdout.read(int(size) + 1)[:-1]
        if kind != b"tree":
            yield name or f"({kind.decode()} text)", raw, (kind.decode(), ident)
    child.stdin.close()
    child.wait()


def commits_with(folder, kind, ident):
    if kind != "blob":
        return [ident[:7]]
    return git(folder, "log", "--all", "--format=%h", f"--find-object={ident}").decode().split()


def audit(what, folder, literals):
    """({pattern: [(file, matches, object)]}, how many files or objects were read)"""
    hits, count = {}, 0
    for name, raw, about in {"tree": of_tree, "folder": of_folder, "history": of_history}[what](folder):
        count += 1
        for key, matches in scan(name, raw, literals).items():
            hits.setdefault(key, []).append((name, matches, about))
    return hits, count


def main(arguments=None):
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("what", choices=("tree", "history", "folder"))
    options.add_argument("folder", nargs="?", default=HERE)
    options.add_argument("--evidence", help="the owner's original evidence (by default `../rattle-evidence`, if it is there)")
    options.add_argument("--literals", help="a file of more texts to look for, kept outside the repository")
    options.add_argument("--brief", action="store_true", help="the table only, without the places")
    given = options.parse_args(arguments)
    evidence = given.evidence or (EVIDENCE if os.path.isdir(EVIDENCE) else None)
    if given.evidence and not os.path.isdir(given.evidence) or given.literals and not os.path.isfile(given.literals):
        print("public_audit: the evidence folder or the file of texts isn't there", file=sys.stderr)
        return 2
    literals, missing = private_texts(evidence, given.literals)
    hits, count = audit(given.what, given.folder, literals)
    print(f"{count} {'objects' if given.what == 'history' else 'files'} read")
    names = list(PATTERNS) + list(dict.fromkeys(key for key, _ in literals))
    print(f"{'pattern':24} {'matches':>8} {'files':>6}")
    for key in names:
        found = hits.get(key, [])
        print(f"{key:24} {sum(it[1] for it in found):8} {len(found):6}")
    for key in missing:
        print(f"{key:24} not checked: it is read from the owner's evidence, which isn't here")
    if hits and not given.brief:
        print("\nWhere (the text itself is not shown):")
        for key in names:
            for name, matches, about in hits.get(key, []):
                print(f"  {key}: {name} ({matches})" + (f" in {' '.join(commits_with(given.folder, *about))}" if about else ""))
    print("no hit" if not hits else f"{sum(len(it) for it in hits.values())} hits")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
