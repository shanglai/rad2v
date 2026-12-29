"""Writes the pages of three small examples that come with rad2v, to look at before you have a project of your own.

    rad2v demo [--out FOLDER]

It reads three viz files of the package and nothing else: no network, no Rattle, no evidence folder. FOLDER gets one
page for each and `index.html`, a list of the three. Each page is one file that loads nothing.
"""

import argparse
import html
import os

from . import pack, render, viewer

HERE = os.path.dirname(os.path.abspath(__file__))
# In an installed package the files are inside it; in a checkout they are the repository's own examples (`pyproject.toml` maps one to the other).
FOLDERS = (os.path.join(HERE, "examples"), os.path.join(os.path.dirname(HERE), "examples", "stories"))
SHOWN = (
    ("cat", "a program that copies its input to its output. Its verdict build succeeded."),
    ("cat-broken", "the same program with one line changed. Its verdict build failed, and the page says where."),
    ("status-rule", "rad2v's own rule for the proof status of a claim, written in Rattle, with three contracts."),
)
LIST = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>rad2v demo</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;max-width:42rem;margin:3rem auto;padding:0 1rem;color:#1c1c1c;background:#fff}}
a{{color:#0b57d0}}@media (prefers-color-scheme:dark){{body{{color:#e8e8e8;background:#16181c}}a{{color:#8ab4f8}}}}</style></head>
<body><h1>rad2v demo</h1><ul>
{rows}
</ul><p>The first two are from Rattle's test programs, Copyright 2026 Anthropic PBC, Apache License 2.0. rad2v is an
independent project, not affiliated with or endorsed by Anthropic. Rattle is an unmaintained research preview.</p></body></html>
"""


def source(name):
    for folder in FOLDERS:
        path = os.path.join(folder, name, name + ".rad2v")
        if os.path.isfile(path):
            return path
    raise SystemExit(f"rad2v demo: the example `{name}` is missing from this installation; install rad2v again")


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v demo", description="The pages of three small examples that come with rad2v.")
    options.add_argument("--out", default="rad2v-demo", help="the folder to write (default: rad2v-demo)")
    given = options.parse_args(arguments)
    for name, _ in SHOWN:
        render.write_text(os.path.join(given.out, name + ".html"), viewer.page(pack.read_pack(source(name))))
    rows = "\n".join(f'<li><a href="{name}.html">{name}</a>: {html.escape(what)}</li>' for name, what in SHOWN)
    index = render.write_text(os.path.join(given.out, "index.html"), LIST.format(rows=rows))
    print("Open this file in a browser:")
    print(os.path.abspath(index))
    return 0
