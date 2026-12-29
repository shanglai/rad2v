"""`python -m rad2v COMMAND ...`: extract, ingest, explain, build, html, story, catalog, capture or demo."""

import sys

from . import capture, catalog, demo, explain, extract, ingest, pack, render, story

COMMANDS = {
    "extract": extract.main, "ingest": ingest.main, "explain": explain.main, "build": pack.main,
    "html": render.html_main, "story": render.story_main, "catalog": catalog.main,
    "capture": capture.main, "demo": demo.main,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("usage: python -m rad2v {" + ",".join(COMMANDS) + "} ...", file=sys.stderr)
        return 2
    return COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
