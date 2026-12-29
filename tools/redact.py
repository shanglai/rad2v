"""Replaces account details by neutral values, the same everywhere, so that files stay valid and the examples rebuild.

    python tools/redact.py tree --pairs FILE [FOLDER]            # each tracked file of a working tree, in place
    python tools/redact.py evidence --pairs FILE SOURCE TARGET   # a redacted copy of an evidence folder
    python tools/redact.py history --pairs FILE --mailmap FILE MIRROR   # each version of each file, in a fresh mirror clone

FILE has one replacement per line, `old<TAB>new`, tried in that order. It holds the very texts to remove, so keep it outside
the repository; none is written here. What changes in a file, and nothing else:

- a Bazel event file that still has the environment of the machine keeps only the events that rad2v reads, the filter
  that `rad2v capture` applies (`capture.KEPT`);
- the replacements, also inside a gzip file and inside the data of a page, whose SHA-256 is computed again.

An evidence folder that a file changed in gets `REDACTED.txt`, the list of those files. rad2v reads it, and a story then
says "redacted copy" beside the file's hash. `history` needs git-filter-repo (2.47.0 was used) and rewrites every commit:
give it a mirror clone, never the repository you work in.
"""

import argparse
import base64
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rad2v import capture, viewer  # noqa: E402

BIG = 2_000_000  # `history` drops a version of a file over this size, unless the last commit has it.
PAGE = re.compile(rb'(<script type="application/json" id="data")( data-sha256="[0-9a-f]{64}")?( data-encoding="gzip-base64")?>(.*?)</script>', re.S)


def read_pairs(path):
    pairs = []
    with open(path, "rb") as file:
        for line in file.read().splitlines():
            old, tab, new = line.partition(b"\t")
            if tab and old:
                pairs.append((old, new))
                if b"\\" in old:
                    pairs.append((old.replace(b"\\", b"\\\\"), new))  # As JSON writes it.
    return pairs


def replaced(raw, pairs):
    for old, new in pairs:
        raw = raw.replace(old, new)
    return raw


def kept_events(raw):
    """The lines of an event file that hold a kind of event that rad2v reads."""
    out = []
    for line in raw.splitlines():
        try:
            kind = next(iter(json.loads(line).get("id", {})), "")
        except ValueError:
            continue
        if kind in capture.KEPT:
            out.append(line + b"\n")
    return b"".join(out)


def redact(raw, pairs):
    """The content with the replacements made; the same bytes when there is nothing to replace."""
    if raw[:4] == b"\x89PNG":
        return raw
    if raw[:2] == b"\x1f\x8b":
        text = gzip.decompress(raw)
        clean = replaced(text, pairs)
        if clean == text:
            return raw
        out = io.BytesIO()
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as packed:
            packed.write(clean)
        return out.getvalue()
    if re.match(rb'\s*\{\s*"id"\s*:\s*\{', raw):
        raw = kept_events(raw)
    found = PAGE.search(raw)
    if found and found.group(4).strip():
        try:
            body = gzip.decompress(base64.b64decode(found.group(4), validate=True)) if found.group(3) else found.group(4)
            json.loads(body)
        except ValueError:
            body = b""  # Source code that writes or reads such a block, not a page.
        clean = replaced(body, pairs)
        if clean != body:
            digest = viewer.digest(json.loads(clean)).encode()
            block = found.group(1) + (b' data-sha256="' + digest + b'"' if found.group(2) else b"") + (found.group(3) or b"") + b">"
            block += (base64.b64encode(viewer.gzip_bytes(clean)) if found.group(3) else clean) + b"</script>"
            raw = raw[:found.start()] + block + raw[found.end():]
    return replaced(raw, pairs)


def redact_file(path, pairs):
    with open(path, "rb") as file:
        raw = file.read()
    clean = redact(raw, pairs)
    if clean != raw:
        with open(path, "wb") as file:
            file.write(clean)
    return clean != raw


def tree(folder, pairs):
    names = subprocess.run(["git", "-C", folder, "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    return [name for name in names if name and os.path.isfile(os.path.join(folder, name)) and redact_file(os.path.join(folder, name), pairs)]


def evidence(source, target, pairs):
    if os.path.abspath(source) != os.path.abspath(target):
        shutil.copytree(source, target)
    changed = []
    for at, folders, names in os.walk(target):
        folders.sort()
        changed += [os.path.relpath(os.path.join(at, name), target).replace(os.sep, "/") for name in sorted(names)
                    if name not in ("MANIFEST.txt", "REDACTED.txt") and redact_file(os.path.join(at, name), pairs)]
    if changed:
        noted = os.path.join(target, "REDACTED.txt")  # A folder that was redacted before keeps the names it has.
        if os.path.isfile(noted):
            with open(noted, encoding="utf-8") as file:
                changed = sorted({*changed, *file.read().splitlines()[1:]})
        with open(noted, "w", encoding="utf-8", newline="\n") as file:
            file.write("# Files that account details were taken out of: their SHA-256 is that of this copy, not of the file that the build wrote.\n"
                       + "\n".join(changed) + "\n")
        if os.path.isfile(os.path.join(target, "MANIFEST.txt")):
            capture.manifest(target)
    return changed


def history(mirror, pairs, mailmap):
    """Rewrites every version of every file in a mirror clone; returns how many it changed and how many it dropped."""
    import git_filter_repo

    def git(*words):
        return subprocess.run(["git", "-C", mirror, *words], capture_output=True, check=True).stdout.decode("utf-8", "replace")

    final = {line.split()[2] for line in git("ls-tree", "-r", "HEAD").splitlines()}
    count = {"changed": 0, "dropped": 0}
    before = os.getcwd()

    def each(blob, _):
        if len(blob.data) > BIG and blob.original_id.decode() not in final:
            count["dropped"] += 1
            blob.skip()
            return
        clean = redact(blob.data, pairs)
        if clean != blob.data:
            count["changed"] += 1
            blob.data = clean

    options = git_filter_repo.FilteringOptions.parse_args(
        ["--force", "--mailmap", os.path.abspath(mailmap), "--prune-empty", "never", "--prune-degenerate", "never", "--preserve-commit-hashes"])
    os.chdir(mirror)
    try:
        git_filter_repo.RepoFilter(options, blob_callback=each).run()
    finally:
        os.chdir(before)
    return count


def main(arguments=None):
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("what", choices=("tree", "evidence", "history"))
    options.add_argument("folders", nargs="*")
    options.add_argument("--pairs", required=True)
    options.add_argument("--mailmap")
    given = options.parse_intermixed_args(arguments)
    pairs = read_pairs(given.pairs)
    if given.what == "tree":
        changed = tree(given.folders[0] if given.folders else ".", pairs)
    elif given.what == "evidence":
        if len(given.folders) != 2:
            options.error("evidence needs SOURCE and TARGET")
        changed = evidence(*given.folders, pairs)
    else:
        if len(given.folders) != 1 or not given.mailmap:
            options.error("history needs --mailmap and one MIRROR")
        print(history(given.folders[0], pairs, given.mailmap))
        return 0
    print(f"{len(changed)} files changed")
    for name in changed:
        print(" ", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
