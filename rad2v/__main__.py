"""`python -m rad2v COMMAND ...`: extract, ingest or explain."""

import sys

from . import explain, extract, ingest

COMMANDS = {"extract": extract.main, "ingest": ingest.main, "explain": explain.main}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("usage: python -m rad2v {" + ",".join(COMMANDS) + "} ...", file=sys.stderr)
        return 2
    return COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
