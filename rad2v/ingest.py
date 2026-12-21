"""Reads captured toolchain output and gives each function a proof status, with where it comes from.

    python -m rad2v.ingest EVIDENCE --facts out/facts.json --out out/status

rad2v never runs the compiler. A user has built their crate already; this reads what that left:
folders that each hold `run.json` (the command, its folder, exit status and what it was about),
`stdout.txt`, `stderr.txt`, and for a Bazel build `bep.json`, its build event file; and any
`*.verdict.axioms` file. It writes OUT.json and OUT.sqlite with the tables below. The same evidence
gives the same output, byte for byte.

Only `verdict` may be shown as "proved".
"""

import argparse
import hashlib
import json
import os
import re
import sys

from . import store

STATUSES = {
    "verdict": "In a crate whose verdict build succeeded, and not in an unproved module. Evidence: the "
    "build event, or the exit status, of the verdict target.",
    "assumed": "Its verdict rests on it as an axiom or a foreign contract. Evidence: `.verdict.axioms`.",
    "unanswered-goal": "Named by ``error: `NAME` has goals that proofs/ doesn't answer``. Evidence: that line.",
    "tactic-failed": "Named by ``error: `NAME` has goals that its tactic doesn't prove``. Evidence: that line.",
    "build-failed": "Its crate's build failed for another reason. Evidence: the first diagnostic's file and line.",
    "trial-passed": "It passed a trial only: a `.dev` run, or one with `--only`. A trial isn't a verdict.",
    "not-run": "No evidence was captured, or none applies; `reason` says which.",
}
# From strongest to weakest: a function has the first status that some evidence gives it.
ORDER = ("unanswered-goal", "tactic-failed", "assumed", "verdict", "build-failed", "trial-passed", "not-run")

UNANSWERED = re.compile(r"^error: `([^`]+)` has goals that proofs/ doesn't answer", re.M)
TACTIC = re.compile(r"^error: `([^`]+)` has goals that its tactic doesn't prove", re.M)
AXIOM = re.compile(r"^axiom (\S+?),", re.M)
ERROR = re.compile(r"^error\b.*$", re.M)
PLACE = re.compile(r"(?:-->\s*|^|\s)((?:[\w.@+~-]+/)*[\w.+-]+\.(?:rt|rs|antt|bzl|bazel)):(\d+)(?::(\d+))?", re.M)
BAZEL_ERROR = re.compile(r"^ERROR: (.*)$", re.M)
INCOMPATIBLE = "Target {} is incompatible and cannot be built"
LABEL = re.compile(r"(?<![\w@])@{0,2}[\w.+-]*//([\w./+-]*):([\w.+-]+)")

TABLES = {
    "runs": "id kind exit timed_out seconds started command cwd targets files",
    "crate_status": "crate label proved outcome detail run file sha256 line",
    "proof_status": "item crate status reason run command exit file sha256 line detail",
    "proof_evidence": "item crate status run file sha256 line detail",
}
TABLES = {name: columns.split() for name, columns in TABLES.items()}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def plain_label(label):
    """`@@//a:b` and `//a:b` are the same; `@@rattle+//library/std:std` keeps its module."""
    label = label.strip()
    found = re.match(r"^@{0,2}([\w.+-]*)//", label)
    if found and found.group(1) in ("", "_main"):
        return "//" + label[found.end():]
    return label


def crate_of_label(label):
    """A crate's own label: `//a:b.tests`, `//a:b.dev` and `//a:b.crate` are parts of `//a:b`."""
    package, _, name = plain_label(label).partition(":")
    for ending in (".tests", ".dev", ".crate", ".imports", ".shims"):
        if name.endswith(ending):
            name = name[:-len(ending)]
    return f"{package}:{name}"


class Evidence:
    """Every run under a folder, read once."""

    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.runs, self.axioms = [], []
        for at, folders, names in os.walk(self.folder):
            folders.sort()
            if "run.json" in names:
                self.runs.append(self.read_run(at))
            for name in sorted(names):
                if name.endswith(".verdict.axioms"):
                    self.axioms.append(self.relative(os.path.join(at, name)))
        self.runs.sort(key=lambda it: it["id"])

    def relative(self, path):
        return os.path.relpath(path, self.folder).replace(os.sep, "/")

    def text(self, relative):
        path = os.path.join(self.folder, relative)
        if not os.path.exists(path):
            return ""
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read()

    def read_run(self, at):
        with open(os.path.join(at, "run.json"), encoding="utf-8") as file:
            about = json.load(file)
        files = {}
        for name in ("stdout.txt", "stderr.txt", "bep.json", "run.json"):
            path = os.path.join(at, name)
            if os.path.exists(path):
                files[name] = {"path": self.relative(path), "sha256": sha256(path), "bytes": os.path.getsize(path)}
        return {"id": self.relative(at), "about": about, "files": files}


def read_bep(text):
    """Each target's outcome, and the stderr that Bazel printed, from a build event file."""
    outcomes, stderr = {}, []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        ident = event.get("id", {})
        if "targetCompleted" in ident:
            label = plain_label(ident["targetCompleted"]["label"])
            if "completed" in event:
                outcomes[label] = "success" if event["completed"].get("success") else "failed"
            elif "aborted" in event:
                outcomes[label] = "aborted: " + event["aborted"].get("reason", "")
        elif "progress" in event:
            stderr.append(event["progress"].get("stderr", ""))
        elif "aborted" in event and "configuredLabel" in ident:
            outcomes.setdefault(plain_label(ident["configuredLabel"]["label"]), "aborted: " + event["aborted"].get("reason", ""))
        elif "aborted" in event and "unconfiguredLabel" in ident:
            outcomes.setdefault(plain_label(ident["unconfiguredLabel"]["label"]), "aborted: " + event["aborted"].get("reason", ""))
    return outcomes, "".join(stderr)


def segments(stderr):
    """Bazel's stderr cut at each `ERROR:` line, as (label or None, the segment's text, its first line)."""
    found = []
    starts = [it.start() for it in BAZEL_ERROR.finditer(stderr)]
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(stderr)
        text = stderr[start:end]
        head = text.splitlines()[0]
        labels = [f"//{it.group(1)}:{it.group(2)}" for it in LABEL.finditer(head)]
        line = stderr.count("\n", 0, start) + 1
        found.append((crate_of_label(labels[0]) if labels else None, text, line))
    return found


def first_diagnostic(text):
    """The first `error` line of a compiler's output and the first place that names a source file."""
    error = ERROR.search(text)
    if not error:
        return None, None
    place = PLACE.search(text, error.start())
    where = f"{place.group(1)}:{place.group(2)}" if place else None
    return error.group(0)[:300], where


class Ingest:
    def __init__(self, evidence, facts):
        self.evidence, self.facts = evidence, facts
        self.crates = {it["id"]: it for it in facts["crates"] if it.get("origin", "project") == "project"}
        self.labels = {}
        for crate in self.crates.values():
            if crate["kind"] != "loose":
                self.labels[f"//{crate['package']}:{crate['name']}"] = crate["id"]
        self.functions = sorted(
            (it for it in facts["functions"] if it.get("origin", "project") == "project"), key=lambda it: it["item"])
        self.items = {it["id"]: it for it in facts["items"]}
        self.rows = {it["item"]: it for it in self.functions}
        self.of_crate = {}
        for row in self.functions:
            self.of_crate.setdefault(self.items[row["item"]]["crate"], []).append(row["item"])
        self.paths = {}
        for row in self.functions:
            item = self.items[row["item"]]
            self.paths.setdefault((item["crate"], item["path"]), row["item"])
        self.evidence_rows, self.crate_rows = [], {}

    def add(self, item, status, run, file, line, detail):
        self.evidence_rows.append({
            "item": item, "crate": self.items[item]["crate"], "status": status, "run": run["id"],
            "file": file["path"] if file else None, "sha256": file["sha256"] if file else None,
            "line": line, "detail": detail,
        })

    def function_named(self, crate, name):
        """The function that a compiler's name means: its path, or the longest path that begins it."""
        parts = name.split("-")
        for size in range(len(parts), 0, -1):
            found = self.paths.get((crate, "-".join(parts[:size])))
            if found:
                return found
        return None

    def named_errors(self, crate, run, name, text, base_line=0):
        file = run["files"].get(name)
        for pattern, status in ((UNANSWERED, "unanswered-goal"), (TACTIC, "tactic-failed")):
            for found in pattern.finditer(text):
                item = self.function_named(crate, found.group(1)) if crate else None
                # 1-based, in the whole file: `base_line` lines come before `text`.
                line = base_line + text.count("\n", 0, found.start()) + 1
                if item:
                    self.add(item, status, run, file, line, found.group(0))

    def crate_functions(self, crate):
        return self.of_crate.get(crate, [])

    def run(self):
        for run in self.evidence.runs:
            kind = run["about"].get("kind")
            # A variant's build is about an edited copy, not the project as it is: it gives no status.
            if kind == "verdict-build":
                self.verdict_build(run)
            elif kind == "trial":
                self.trial(run)
        self.read_axioms()
        return self.decide()

    def verdict_build(self, run):
        bep = self.evidence.text(run["files"]["bep.json"]["path"]) if "bep.json" in run["files"] else ""
        outcomes, bep_stderr = read_bep(bep)
        stderr = self.evidence.text(run["files"]["stderr.txt"]["path"]) if "stderr.txt" in run["files"] else ""
        source = "stderr.txt" if stderr else "bep.json"
        text = stderr or bep_stderr
        by_crate = {}
        for crate, segment, line in segments(text):
            by_crate.setdefault(crate, []).append((segment, line))
        project = run["about"].get("project")
        for target in run["about"].get("targets", []):
            label = plain_label(target)
            crate = self.crate_for(label, project)
            if crate is None:
                continue
            outcome = outcomes.get(label)
            file = run["files"].get("bep.json") if outcome else run["files"].get("stderr.txt")
            if outcome is None:
                outcome = "success" if run["about"].get("exit") == 0 else "unknown"
            detail, where, line = None, None, None
            for segment, at in by_crate.get(crate_of_label(label), []):
                self.named_errors(crate, run, source, segment, at - 1)
                if detail is None:
                    detail, where = first_diagnostic(segment)
                    line = at
            if outcome.startswith("aborted"):
                # Bazel skips a target whose platform constraints the host doesn't meet: nothing was built.
                at = text.find(INCOMPATIBLE.format(label))
                if at >= 0:
                    outcome, detail = "incompatible", text[at:text.find("\n", at)]
                    line, file = text.count("\n", 0, at) + 1, run["files"].get(source)
            if outcome not in ("success", "incompatible") and detail is None and by_crate:
                # A crate below this one failed: Bazel names that one.
                for other, found in sorted(by_crate.items(), key=lambda it: str(it[0])):
                    detail = f"a dependency failed: {other}"
                    line = found[0][1]
                    break
            self.crate_rows[crate] = {
                "crate": crate, "label": label, "proved": self.crates[crate]["proved"], "outcome": outcome,
                "detail": (detail or "") + (f" at {where}" if where else ""), "run": run["id"],
                "file": file["path"] if file else None, "sha256": file["sha256"] if file else None,
                "line": line,
            }
            functions = self.crate_functions(crate)
            if outcome == "success" and self.crates[crate]["proved"]:
                for item in functions:
                    if "unproved-module" not in self.row(item)["deductions"]:
                        self.add(item, "verdict", run, file, None, f"{label} built: {outcome}")
            elif outcome not in ("success", "incompatible"):
                for item in functions:
                    self.add(item, "build-failed", run, run["files"].get(source), line,
                             (detail or outcome) + (f" at {where}" if where else ""))

    def crate_for(self, label, project):
        if label in self.labels:
            return self.labels[label]
        if project:
            # A standalone module: its root package is `//`, the crate `.`.
            package, _, name = label[2:].partition(":")
            for crate in self.crates.values():
                if crate["package"] in ("", ".") and package == "" and crate["name"] == name:
                    return crate["id"]
        return None

    def row(self, item):
        return self.rows[item]

    def trial(self, run):
        about = run["about"]
        crate = self.crate_for(plain_label(about.get("crate_label", "")), about.get("project"))
        if crate is None:
            return
        stderr = self.evidence.text(run["files"]["stderr.txt"]["path"]) if "stderr.txt" in run["files"] else ""
        self.named_errors(crate, run, "stderr.txt", stderr)
        if about.get("exit") != 0:
            return
        stdout = run["files"].get("stdout.txt")
        only = about.get("only")
        if only:
            item = about.get("item")
            if item in self.items and "--no-callees" in about.get("arguments", []):
                self.add(item, "trial-passed", run, stdout, None, f"--only {only} --no-callees: exit 0")
        else:
            for item in self.crate_functions(crate):
                self.add(item, "trial-passed", run, stdout, None, "crate trial: exit 0")

    def read_axioms(self):
        """`axiom NAME, of the symbol ...`: the verdict assumes NAME's contract."""
        for relative in self.evidence.axioms:
            text = self.evidence.text(relative)
            path = os.path.join(self.evidence.folder, relative)
            file = {"path": relative, "sha256": sha256(path)}
            target = re.sub(r"\.verdict\.axioms$", "", relative.split("axioms/", 1)[-1])
            label = "//" + os.path.dirname(target) + ":" + os.path.basename(target)
            crate = self.labels.get(label)
            run = {"id": os.path.dirname(relative)}
            for found in AXIOM.finditer(text):
                name = found.group(1)
                head, _, rest = name.partition("::")
                path_name = rest.replace("::", "-")
                # `numbers::last`: an axiom names its crate first, which is this one or one below it.
                owner = self.crate_named(crate, head) if crate else None
                item = self.function_named(owner, path_name) if owner else None
                if item:
                    self.add(item, "assumed", run, file, text.count("\n", 0, found.start()) + 1, found.group(0))

    def crate_named(self, crate, name):
        """`crate` if it has that name, else the crate of that name among those it depends on."""
        seen, queue = set(), [crate]
        while queue:
            at = queue.pop(0)
            if at in seen or at not in self.crates:
                continue
            seen.add(at)
            if self.crates[at]["name"] == name:
                return at
            for label in self.crates[at].get("deps", []):
                label = plain_label(label)
                if ":" not in label:  # `//a/b` is `//a/b:b`.
                    label += ":" + label.rstrip("/").rsplit("/", 1)[-1]
                below = self.labels.get(label)
                if below:
                    queue.append(below)
        return None

    def decide(self):
        by_item = {}
        for it in self.evidence_rows:
            by_item.setdefault(it["item"], []).append(it)
        runs = {it["id"]: it for it in self.evidence.runs}
        status_rows = []
        for row in self.functions:
            item = row["item"]
            crate = self.crates[self.items[item]["crate"]]
            found = by_item.get(item, [])
            best = min(found, key=lambda it: (ORDER.index(it["status"]), it["run"], it["line"] or 0), default=None)
            if best is None:
                reason = self.reason_not_run(crate, row)
                status_rows.append({"item": item, "crate": crate["id"], "status": "not-run", "reason": reason,
                                    "run": None, "command": None, "exit": None, "file": None, "sha256": None,
                                    "line": None, "detail": None})
                continue
            run = runs.get(best["run"])
            status_rows.append({
                "item": item, "crate": crate["id"], "status": best["status"], "reason": "",
                "run": best["run"], "command": " ".join(run["about"]["command"]) if run else None,
                "exit": run["about"].get("exit") if run else None, "file": best["file"],
                "sha256": best["sha256"], "line": best["line"], "detail": best["detail"],
            })
        for crate in self.crates.values():
            if crate["id"] not in self.crate_rows:
                self.crate_rows[crate["id"]] = {
                    "crate": crate["id"], "label": None if crate["kind"] == "loose" else f"//{crate['package']}:{crate['name']}",
                    "proved": crate["proved"], "outcome": "not-run",
                    "detail": "a file of no crate: no build rule" if crate["kind"] == "loose" else "no verdict build captured",
                    "run": None, "file": None, "sha256": None, "line": None,
                }
        run_rows = [{
            "id": it["id"], "kind": it["about"].get("kind"), "exit": it["about"].get("exit"),
            "timed_out": it["about"].get("timed_out", False), "seconds": it["about"].get("seconds"),
            "started": it["about"].get("started"), "command": it["about"].get("command"),
            "cwd": it["about"].get("cwd"), "targets": it["about"].get("targets", []),
            "files": {name: [found["path"], found["sha256"], found["bytes"]] for name, found in sorted(it["files"].items())},
        } for it in self.evidence.runs]
        return {"runs": run_rows, "crate_status": list(self.crate_rows.values()),
                "proof_status": status_rows, "proof_evidence": self.evidence_rows}

    def reason_not_run(self, crate, row):
        if crate["kind"] == "loose":
            return "a file of no crate: no build rule"
        if not crate["proved"]:
            return "its crate's rule has `proved = False`, so no build proves it"
        if "unproved-module" in row["deductions"]:
            return "its module is in the rule's `unproved` list"
        outcome = self.crate_rows.get(crate["id"], {}).get("outcome")
        if outcome is None:
            return "no verdict build or trial captured for its crate"
        if outcome == "incompatible":
            return "its crate's target is incompatible with the build's platform, so Bazel built nothing"
        return f"its crate's build: {outcome}"


def write(tables, out):
    """OUT.json and OUT.sqlite, in a fixed order, through `store`'s writers."""
    saved = dict(store.TABLES)
    store.TABLES.clear()
    store.TABLES.update(TABLES)
    try:
        return store.write(tables, out)
    finally:
        store.TABLES.clear()
        store.TABLES.update(saved)


def ingest(folder, facts):
    return Ingest(Evidence(folder), facts).run()


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v.ingest", description=__doc__.split("\n")[0])
    options.add_argument("evidence", metavar="EVIDENCE")
    options.add_argument("--facts", required=True, help="the JSON that `rad2v.extract` wrote")
    options.add_argument("--out", default="out/status")
    given = options.parse_args(arguments)
    with open(given.facts, encoding="utf-8") as file:
        facts = json.load(file)
    tables = ingest(given.evidence, facts)
    for line in write(tables, given.out):
        print(line)
    counts = {}
    for it in tables["proof_status"]:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    print(json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
