"""Gate K3 on committed stories: re-lint every sentence of each `STORY.llm.*.md` and `STORY.md`.

    python -m tests.relint PROJECT STORY_FOLDER [--evidence E] [--rattle R]

Prints one JSON line per file with its violations; exits 1 if any file has one.
"""

import argparse
import glob
import json
import os
import sys

from rad2v import story as story_module
from rad2v import wording


def main(arguments=None):
    sys.stdout.reconfigure(encoding="utf-8")
    options = argparse.ArgumentParser()
    options.add_argument("project")
    options.add_argument("folder")
    options.add_argument("--evidence")
    options.add_argument("--rattle")
    given = options.parse_args(arguments)
    story = story_module.build(given.project, given.evidence, given.rattle, jobs=1)
    with open(os.path.join(given.folder, "story.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    bad = 0
    for path in [os.path.join(given.folder, "STORY.md")] + sorted(glob.glob(os.path.join(given.folder, "STORY.llm.*.md"))):
        with open(path, encoding="utf-8") as handle:
            found = wording.relint(story, data, handle.read())
        bad += len(found)
        print(json.dumps({"file": path.replace("\\", "/"), "violations": len(found), "found": found}, ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
