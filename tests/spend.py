"""What the answers in the LLM cache cost, by model, from the usage each provider reported.

    python -m tests.spend [--since 2026-12-22T00:00] [--cache out/llm_cache]
"""

import argparse
import datetime
import glob
import json
import os

from rad2v import llm


def main():
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("--cache", default="out/llm_cache")
    options.add_argument("--since", default="1970-01-01T00:00")
    given = options.parse_args()
    since = datetime.datetime.fromisoformat(given.since).timestamp()
    rates = {tier["model"]: tier for tiers in llm.TIERS.values() for tier in tiers.values()}
    total = 0.0
    rows = {}
    for path in glob.glob(os.path.join(given.cache, "*.json")):
        with open(path, encoding="utf-8") as file:
            found = json.load(file)
        if os.path.getmtime(path) < since or found["model"] not in rates:
            continue
        rate, usage = rates[found["model"]], found["usage"]
        row = rows.setdefault(found["model"], {"answers": 0, "input": 0, "output": 0, "failed_attempts": 0, "usd": 0.0})
        row["answers"] += 1
        row["input"] += usage.get("input", 0) + usage.get("cache_read", 0) + usage.get("cache_write", 0)
        row["output"] += usage.get("output", 0)
        row["failed_attempts"] += len(found.get("failures", []))
        row["usd"] += sum(usage.get(k, 0) * rate[k] for k in ("input", "output", "cache_read", "cache_write")) / 1e6
    for model, row in sorted(rows.items()):
        total += row["usd"]
        print(model, {**row, "usd": round(row["usd"], 4)})
    print("total USD", round(total, 4))


if __name__ == "__main__":
    main()
