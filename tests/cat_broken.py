"""The failing `cat` of P1's variant 308, "aborting after an error", as a project of its own.

    python -m tests.cat_broken OUT_FOLDER

It copies `fixtures/standalone/cat` to OUT_FOLDER/cat-broken with P1's one edit: `main` calls `abort()`
where it returned 1, which its contract doesn't allow. The build of that copy was captured in P1; its
evidence is in `tests/fixtures/p6/cat-broken`. Then:

    python -m rad2v build OUT_FOLDER/cat-broken --variant --evidence tests/fixtures/p6/cat-broken --out ...
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(HERE, "..", "fixtures", "standalone", "cat")
EVIDENCE = os.path.join(HERE, "fixtures", "p6", "cat-broken")
BEFORE, AFTER = "        Err(_) => 1,\n", "        Err(_) => abort(),\n"


def make(folder):
    copy = os.path.join(folder, "cat-broken")
    if os.path.isdir(copy):
        shutil.rmtree(copy)
    shutil.copytree(CAT, copy, ignore=shutil.ignore_patterns("bazel-*"))
    path = os.path.join(copy, "src", "main.rt")
    with open(path, encoding="utf-8", newline="") as file:
        text = file.read()
    if text.count(BEFORE) != 1:
        raise ValueError(f"{path}: expected one line {BEFORE!r}")
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(text.replace(BEFORE, AFTER))
    return copy


if __name__ == "__main__":
    print(make(sys.argv[1]))
