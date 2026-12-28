"""The rule that decides a claim's proof status: one pure function over a small closed set of inputs.

`rad2v.ingest` reads what the evidence holds for a claim and asks this for the status. The same function is
written in Rattle, with contracts and proofs, in `rattle/status_rule/`. Both are compared, on every input, with
`tests/fixtures/status_rule/table.txt`:

    python -m rad2v.status_rule      # prints that table

This file is what rad2v runs. The proofs are about the Rattle function; that the two agree rests on that test.
"""

import itertools
from typing import NamedTuple

BUILDS = ("none", "passed", "failed")
GOALS = ("none", "unanswered", "tactic")


class Evidence(NamedTuple):
    """What the captured evidence holds for one claim (a function's contract and safety)."""

    verdict: bool = False   # A verdict covers it: its crate's proved target built, and its module isn't left out.
    build: str = "none"     # Its own crate's build: none captured, passed, or failed.
    goal: str = "none"      # An error that names it: a goal with no answer, or one whose tactic failed.
    assumed: bool = False   # A verdict's list of axioms names it.
    trial: bool = False     # A trial of it passed.


def status_of(evidence):
    """The status. A failure is said first; then an assumption, then a verdict; a trial is no verdict."""
    if evidence.goal == "unanswered":
        return "unanswered-goal"
    if evidence.goal == "tactic":
        return "tactic-failed"
    if evidence.build == "failed":
        return "build-failed"
    if evidence.assumed:
        return "assumed"
    if evidence.verdict:
        return "verdict"
    if evidence.trial:
        return "trial-passed"
    return "not-run"


def table():
    """Every input with its status, one per line: `verdict build goal assumed trial -> status`."""
    lines = []
    for verdict, build, goal, assumed, trial in itertools.product((False, True), BUILDS, GOALS, (False, True), (False, True)):
        status = status_of(Evidence(verdict, build, goal, assumed, trial))
        words = ["yes" if verdict else "no", build, goal, "yes" if assumed else "no", "yes" if trial else "no"]
        lines.append(" ".join(words) + " -> " + status)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(table(), end="")
