"""`python -m rad2v COMMAND ...`: extract, ingest, explain or story."""

import sys

from . import explain, extract, ingest, story

COMMANDS = {"extract": extract.main, "ingest": ingest.main, "explain": explain.main, "story": story.main}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("usage: python -m rad2v {" + ",".join(COMMANDS) + "} ...", file=sys.stderr)
        return 2
    return COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
