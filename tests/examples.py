"""Rebuilds the seven committed example stories, or checks that a rebuild holds the same data.

    python -m tests.examples write [NAME ...]          # into examples/stories
    python -m tests.examples check [NAME ...] [--seeds 1,42]
    python -m tests.examples build OUT_FOLDER [NAME ...]
    python -m tests.examples digest [NAME ...]         # needs only this repository

Each build runs in its own process, one at a time. The projects are this repository's fixtures and Rattle's
clone (`RAD2V_RATTLE`); the evidence is a redacted copy (`tools/redact.py`, `tests/fixtures/README.md`) of P1's (`RAD2V_EVIDENCE`)
and of P8b's builds of the library, of three third_party
crates and of `rattle/status_rule` (`RAD2V_EVIDENCE_P8B`). Model wording, where an example has any, is
replayed from `out/llm_cache`: this script never calls a model, and stops if an answer is missing.
`check` compares the data (the JSON inside each file), not compressed bytes: see `docs/FORMAT.md`.
`digest` writes each committed viz file and page again on this machine, compares the data, and prints its SHA-256.
"""

import argparse
import os
import subprocess
import sys
import tempfile

from rad2v import markdown, pack, viewer

from . import cat_broken

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STORIES = os.path.join(ROOT, "examples", "stories")
RATTLE = os.environ.get("RAD2V_RATTLE", os.path.normpath(os.path.join(ROOT, "..", "rattle-src", "rattle")))
EVIDENCE = os.environ.get("RAD2V_EVIDENCE", os.path.normpath(os.path.join(ROOT, "..", "rattle-evidence-redacted", "p1-2026-12-21", "evidence")))
OUTSIDE = os.environ.get("RAD2V_EVIDENCE_P8B", os.path.normpath(os.path.join(ROOT, "..", "rattle-evidence-redacted", "p8b-2026-12-27", "evidence")))
LIBRARY, THIRD_PARTY = os.path.join(OUTSIDE, "library"), os.path.join(OUTSIDE, "third-party")
LLM = ("anthropic", "google")
BIG = 1_000_000  # A STORY.md over this many bytes is not committed (P8a).

# name: (project folder, evidence folders, file's name, extra options, whether it has model wording)
EXAMPLES = {
    "cat": (os.path.join(ROOT, "fixtures", "standalone", "cat"), [os.path.join(EVIDENCE, "standalone-cat"), LIBRARY], "cat.rad2v", [], True),
    "cat-broken": (None, [cat_broken.EVIDENCE, LIBRARY], "cat-broken.rad2v", ["--variant"], False),
    "vec": (os.path.join(ROOT, "fixtures", "standalone", "vec"), [os.path.join(EVIDENCE, "standalone-vec"), LIBRARY], "vec.rad2v", [], False),
    "zlib-compress": (os.path.join(RATTLE, "examples", "zlib", "compress"), [os.path.join(EVIDENCE, "corpus"), LIBRARY, THIRD_PARTY], "compress.rad2v", [], True),
    "exprc": (os.path.join(RATTLE, "examples", "exprc"), [os.path.join(EVIDENCE, "corpus"), LIBRARY, THIRD_PARTY], "exprc.rad2v", [], False),
    "zlib": (os.path.join(RATTLE, "examples", "zlib"), [os.path.join(EVIDENCE, "corpus"), LIBRARY, THIRD_PARTY], "zlib.rad2v", ["--gzip"], False),
    "status-rule": (os.path.join(ROOT, "rattle", "status_rule"), [os.path.join(OUTSIDE, "status-rule"), LIBRARY], "status-rule.rad2v", [], False),
}


def build(name, folder, seed="0"):
    """Builds one example's viz file into `folder`, as the command line does; returns its path."""
    project, evidence, file, options, worded = EXAMPLES[name]
    out = os.path.join(folder, name, file)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    environment = dict(os.environ, PYTHONHASHSEED=seed)
    # Which provider checks the other's sentences depends on which keys are set. With a budget of 0 only cached
    # answers are used, and nothing is sent.
    environment.update({key: "cached-answers-only" for key in ("ANTHROPIC_API_KEY", "GOOGLE_API_KEY")})
    with tempfile.TemporaryDirectory() as scratch:
        project = project or cat_broken.make(scratch)
        command = [sys.executable, "-m", "rad2v", "build", project, *(part for it in evidence for part in ("--evidence", it)), "--rattle", RATTLE, "--out", out] + options
        if worded:
            command += ["--llm", ",".join(LLM), "--yes", "--budget", "0"]
        subprocess.run(command, cwd=ROOT, env=environment, check=True, stdout=subprocess.DEVNULL)
    if worded:
        model = pack.read_pack(out).get("model") or {}
        if any(it.get("failed") for it in model.values()) or sorted(model) != sorted(LLM):
            raise SystemExit(f"{name}: no cached model answer for the prompt this build makes; nothing was sent")
    return out


def same(one, two):
    """Whether two outputs hold the same data: a page's or a viz file's JSON, any other file's text. A page's own
    bytes outside its data block count too."""
    return parts(one) == parts(two)


def parts(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    if path.endswith(".rad2v"):
        return pack.dumps(pack.read_pack(path))
    if path.endswith(".html"):
        return viewer.unpack(raw.decode("utf-8"))
    return raw


def render(name, out):
    """STORY.md and index.html beside the viz file, and the model-worded stories if it has any."""
    folder, data = os.path.dirname(out), pack.read_pack(out)
    texts = {"STORY.md": markdown.render(data), "index.html": viewer.page(data)}
    for provider in sorted(data.get("model") or {}):
        texts[f"STORY.llm.{provider}.md"] = markdown.render(data, provider)
    if folder.startswith(STORIES) and len(texts["STORY.md"].encode("utf-8")) > BIG:
        # Too large for the repository: `README.md` gives the command that writes it from the viz file.
        del texts["STORY.md"]
        if os.path.exists(os.path.join(folder, "STORY.md")):
            os.remove(os.path.join(folder, "STORY.md"))
    for file, text in texts.items():
        with open(os.path.join(folder, file), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    return texts


def digest(name):
    """Whether the committed page and viz file hold the data that this machine writes; prints the data's SHA-256."""
    file, compress = EXAMPLES[name][2], "--gzip" in EXAMPLES[name][3]
    data = pack.read_pack(os.path.join(STORIES, name, file))
    with tempfile.TemporaryDirectory() as scratch:
        again = pack.write_pack(data, os.path.join(scratch, file), compress)
        page = os.path.join(scratch, "index.html")
        with open(page, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(viewer.page(data))
        ok = True
        for made in (again, page):
            committed = os.path.join(STORIES, name, os.path.basename(made))
            equal = same(made, committed)
            with open(made, "rb") as one, open(committed, "rb") as two:
                exact = one.read() == two.read()
            ok = ok and equal
            print("same data" if equal else "DIFFERENT", viewer.digest(data), f"{name}/{os.path.basename(made)}",
                  "(same bytes)" if exact else "(other bytes)", flush=True)
    return ok


def main():
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("what", choices=("write", "check", "build", "digest"))
    options.add_argument("names", nargs="*")
    options.add_argument("--seeds", default="1,42")
    given = options.parse_args()
    folder = given.names.pop(0) if given.what == "build" else STORIES
    names, failed = given.names or list(EXAMPLES), 0
    for name in names:
        if given.what == "digest":
            failed += not digest(name)
            continue
        if given.what != "check":
            out = build(name, folder)
            texts = render(name, out)
            print(name, os.path.getsize(out), {file: len(text.encode("utf-8")) for file, text in texts.items()}, flush=True)
            continue
        for seed in given.seeds.split(","):
            with tempfile.TemporaryDirectory() as scratch:
                out = build(name, scratch, seed)
                render(name, out)
                for file in sorted(os.listdir(os.path.dirname(out))):
                    committed = os.path.join(STORIES, name, file)
                    if not os.path.exists(committed) and file == "STORY.md":
                        continue  # Too large to commit; the viz file that it is written from is compared.
                    ok = os.path.exists(committed) and same(os.path.join(os.path.dirname(out), file), committed)
                    failed += not ok
                    print("same data" if ok else "DIFFERENT", f"seed {seed}", f"{name}/{file}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
