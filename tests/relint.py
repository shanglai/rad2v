"""Gate M7 on written viz files: lint every sentence each rendering shows, template's or model's.

    python -m tests.relint examples/stories/cat/cat.rad2v [more files]

It reads only the viz file: the subjects of each sentence come from its facts and functions.
Prints one JSON line per rendering with its violations; exits 1 if any has one.
"""

import json
import sys

from rad2v import pack, wording


def main(arguments=None):
    sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for path in (arguments if arguments is not None else sys.argv[1:]):
        data = pack.read_pack(path)
        for provider in [None] + sorted(data.get("model") or {}):
            found = wording.lint_pack(data, provider)
            bad += len(found)
            print(json.dumps({"file": path.replace("\\", "/"), "provider": provider, "violations": len(found), "found": found},
                             ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
