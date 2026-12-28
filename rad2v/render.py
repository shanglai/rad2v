"""Render: the documents and the page, from a viz file alone.

    python -m rad2v html FILE.rad2v --out index.html
    python -m rad2v html --empty --out viewer.html          (the viewer with no file: it opens one)
    python -m rad2v story FILE.rad2v --out STORY.md [--provider anthropic]
    python -m rad2v story PROJECT --evidence FOLDER --out FOLDER [--readme PATH] [--llm anthropic,google|vertex]

The first three read the viz file and nothing else: no source tree, no evidence folder, no
network. The last is a shortcut: it runs `rad2v build` into FOLDER/<title>.rad2v, then renders
`STORY.md`, `index.html` and, with `--llm`, one `STORY.llm.<provider>.md` per provider.
"""

import argparse
import os
import sys

from . import markdown, pack, viewer


def write_text(path, text):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return path


def html_main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v html", description="The viewer page of a viz file, self-contained.")
    options.add_argument("file", nargs="?", metavar="FILE.rad2v")
    options.add_argument("--out", required=True)
    options.add_argument("--empty", action="store_true", help="the viewer with no file embedded; it opens one")
    given = options.parse_args(arguments)
    data = None if given.empty else pack.read_pack(given.file)
    print(write_text(given.out, viewer.page(data)))
    return 0


def story_main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v story", description="STORY.md from a viz file, or build and render a project.")
    options.add_argument("source", metavar="FILE.rad2v|PROJECT")
    options.add_argument("--out", required=True, help="STORY.md for a file; a folder for a project")
    options.add_argument("--provider", help="render STORY.llm.<provider>.md from the file's model section")
    options.add_argument("--evidence", action="append")
    options.add_argument("--readme")
    options.add_argument("--rattle")
    options.add_argument("--variant", action="store_true", help="as for `rad2v build`")
    options.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    options.add_argument("--llm", default="", help="as for `rad2v build`: the only way a model is called")
    options.add_argument("--yes", action="store_true", help="with --llm: don't pause after the notice of what is sent, to whom and for how much")
    options.add_argument("--budget", type=float, default=0.25)
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--gzip", action="store_true")
    given = options.parse_args(arguments)
    if os.path.isfile(given.source):
        data = pack.read_pack(given.source)
        print(write_text(given.out, markdown.render(data, given.provider)))
        return 0
    built = pack.build(given.source, given.evidence, given.rattle, given.jobs, given.readme, given.variant)
    data = built.to_pack(*pack.worded(built, given))
    os.makedirs(given.out, exist_ok=True)
    name = os.path.join(given.out, f"{data['project']['title']}.rad2v")
    pack.write_pack(data, name, given.gzip)
    print(name)
    data = pack.read_pack(name)
    print(write_text(os.path.join(given.out, "STORY.md"), markdown.render(data)))
    print(write_text(os.path.join(given.out, "index.html"), viewer.page(data)))
    for provider in sorted(data.get("model") or {}):
        print(write_text(os.path.join(given.out, f"STORY.llm.{provider}.md"), markdown.render(data, provider)))
    return 0


if __name__ == "__main__":
    sys.exit(story_main())
