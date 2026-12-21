"""H3: the same evidence folder, two `ingest` runs in fresh processes with different hash seeds.

    python -m tests.p1_h3 EVIDENCE FACTS.json
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

from rad2v import store


def main():
    evidence, facts = sys.argv[1:3]
    results = []
    with tempfile.TemporaryDirectory() as folder:
        for seed in ("1", "2"):
            out = os.path.join(folder, f"run{seed}")
            subprocess.run([sys.executable, "-m", "rad2v.ingest", evidence, "--facts", facts, "--out", out],
                           env={**os.environ, "PYTHONHASHSEED": seed}, check=True, stdout=subprocess.DEVNULL)
            with open(out + ".json", "rb") as file:
                text = file.read()
            results.append({"json sha256": hashlib.sha256(text).hexdigest(), "json bytes": len(text),
                            "sqlite content sha256": store.sqlite_hash(out + ".sqlite")})
    print(json.dumps({"runs": results, "same": results[0] == results[1]}, indent=1))


if __name__ == "__main__":
    main()
