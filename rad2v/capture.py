"""Runs the user's own Rattle build and keeps what it said, in the layout that `rad2v build --evidence` reads.

    rad2v capture --out FOLDER [--name NAME] -- bazel build //:cat
    rad2v capture --out FOLDER -- bazel run //:cat.dev          # a trial, which is no verdict

This is the one command of rad2v that runs something, and what it runs is the command that you typed, on your
machine, as you. A build file can run any command, so capture only a project that you would build anyway.

FOLDER gets one folder for each capture, `verdict/` or `trial/` by default, with `run.json` (the command, its exit
status, what it was about), `stdout.txt`, `stderr.txt` and, for a build, `bep.json`; `axioms/`, the lists of axioms
that this build wrote; `versions.txt`; and `MANIFEST.txt`, the size and SHA-256 of every file.

Bazel's event file holds your whole environment, and with it any key that is set there. So the file is written to a
private folder first, and only the kinds of event in KEPT are copied, line for line. Needs Python 3.11 and your build.
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

from .catalog import pinned_commit
from .ingest import plain_label, sha256
from .workspace import find_rattle, find_workspace

PLAIN = ["--color=no", "--curses=no", "--noshow_progress"]
# The events that say what was built and what the compiler printed. Left out: the ones with command lines, options,
# the environment, the host's and the user's name (unstructuredCommandLine, structuredCommandLine, optionsParsed, workspaceStatus).
KEPT = ("pattern", "progress", "configuration", "targetConfigured", "targetCompleted", "namedSet", "actionCompleted",
        "configuredLabel", "unconfiguredLabel", "buildFinished")
SECRET = re.compile(r"^(--[\w-]*(?:env|header|credential|password|token|secret|key)[\w-]*)=.*$", re.I)
AXIOMS = ".verdict.axioms"


class Refused(Exception):
    """The command can't be captured; the text says why."""


def split_command(command):
    """(index of `build` or `run`, which one), for a Bazel command, perhaps with startup options before it."""
    at = next((n for n, word in enumerate(command) if n and word in ("build", "run")), None)
    if at is None:
        raise Refused("give a Bazel command with `build` or `run`, such as: rad2v capture --out evidence -- bazel build //:cat")
    if any(word.startswith("--build_event_json_file") for word in command):
        raise Refused("leave out --build_event_json_file: rad2v capture sets it")
    return at, command[at]


def without_secrets(words):
    return [SECRET.sub(r"\1=[removed by rad2v capture]", word) for word in words]


def keep_events(source, target):
    """Copies the events of KEPT, byte for byte, and one line on the tool; returns what the events say."""
    found = {"targets": [], "axioms": [], "bazel": None, "dropped": 0}
    if not os.path.exists(source):
        return found
    with open(source, encoding="utf-8", errors="replace") as file, open(target, "w", encoding="utf-8", newline="\n") as out:
        for line in file:
            try:
                event = json.loads(line)
            except ValueError:
                found["dropped"] += 1
                continue
            ident = event.get("id", {})
            kind = next(iter(ident), "")
            if kind == "started":
                found["bazel"] = event.get("started", {}).get("buildToolVersion")
            if kind not in KEPT:
                found["dropped"] += 1
                continue
            out.write(line.rstrip("\r\n") + "\n")
            if kind in ("targetCompleted", "configuredLabel", "unconfiguredLabel"):
                label = plain_label(ident[kind]["label"])
                if label not in found["targets"]:
                    found["targets"].append(label)
            for it in event.get("namedSetOfFiles", {}).get("files", []):
                if it.get("name", "").endswith(AXIOMS) and it.get("uri", "").startswith("file:"):
                    found["axioms"].append((it["name"], urllib.request.url2pathname(urllib.parse.urlsplit(it["uri"]).path)))
    return found


def asked_targets(command, at):
    """The labels in the command itself, for a build that ended before it had any target."""
    words = command[at + 1:]
    words = words[:words.index("--")] if "--" in words and command[at] == "run" else words
    return [plain_label(it) for it in words if it.startswith(("//", "@", ":"))]


def run(command, stdout, stderr):
    """Runs it, copying what it prints to the files and to this terminal. Its exit status, and None if it can't start."""
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def copy(pipe, path, screen):
        with open(path, "wb") as file:
            for block in iter(lambda: pipe.read1(65536), b""):
                file.write(block)
                screen.buffer.write(block) if hasattr(screen, "buffer") else screen.write(block.decode("utf-8", "replace"))
                screen.flush()

    copies = [threading.Thread(target=copy, args=it) for it in ((child.stdout, stdout, sys.stdout), (child.stderr, stderr, sys.stderr))]
    for it in copies:
        it.start()
    for it in copies:
        it.join()
    return child.wait()


def first_line(command):
    try:
        said = subprocess.run(command, capture_output=True, text=True, timeout=60)
        return (said.stdout or said.stderr).splitlines()[0]
    except (OSError, IndexError, subprocess.SubprocessError):
        return "not found"


def versions(folder, workspace, bazel):
    """Writes `versions.txt`. Only a build's record names Bazel's version, so a trial after it keeps the line that is there."""
    path = os.path.join(folder, "versions.txt")
    if not bazel and os.path.isfile(path):
        with open(path, encoding="utf-8") as file:
            bazel = next((it[len("bazel: "):].strip() for it in file if it.startswith("bazel: ")), None)
    rattle = find_rattle(workspace)
    compiler = os.path.join(rattle, "build", "rattle") if rattle else ""
    lines = [f"system: {platform.system()} {platform.release()} {platform.machine()}", f"processors: {os.cpu_count()}",
             f"python: {platform.python_version()}", f"gcc: {first_line(['gcc', '--version'])}", f"bazel: {bazel or 'not in the build record'}",
             f"rattle commit: {(pinned_commit(rattle) if rattle else None) or 'not found'}",
             f"build/rattle sha256: {sha256(compiler) if os.path.isfile(compiler) else 'not found'}"]
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines) + "\n")


def manifest(folder):
    rows = []
    for at, folders, names in os.walk(folder):
        folders.sort()
        for name in sorted(names):
            path = os.path.join(at, name)
            relative = os.path.relpath(path, folder).replace(os.sep, "/")
            if relative != "MANIFEST.txt":
                rows.append(f"{sha256(path)} {os.path.getsize(path)} {relative}")
    with open(os.path.join(folder, "MANIFEST.txt"), "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(["# rad2v capture: SHA-256, bytes, file"] + rows) + "\n")
    return rows


def capture(out, command, name=None):
    """Runs `command` and writes its evidence below `out`. Returns the command's exit status."""
    at, what = split_command(command)
    out, workspace, home = os.path.abspath(out), find_workspace(os.getcwd()), os.path.expanduser("~")
    asked = asked_targets(command, at)
    about = {"kind": "verdict-build", "project": os.path.basename(workspace)}
    given = command[:at + 1] + PLAIN
    if what == "run":
        dev = next((it for it in asked if it.endswith(".dev")), None)
        if not dev:
            raise Refused("`bazel run` is captured only for a trial, a target that ends in `.dev`")
        words = command[command.index("--") + 1:] if "--" in command else []
        about.update(kind="trial", target=dev, crate_label=dev[:-len(".dev")], arguments=words)
        if "--only" in words[:-1]:
            about["only"] = words[words.index("--only") + 1]
    folder = os.path.join(out, name or ("trial" if what == "run" else "verdict"))
    if os.path.exists(folder):
        raise Refused(f"{folder} exists already: remove it, or give --name")
    os.makedirs(folder)
    with tempfile.TemporaryDirectory() as private:  # Only this user can read it, and it is gone at the end.
        events = os.path.join(private, "bep.json")
        if what == "build":
            given += ["--keep_going", f"--build_event_json_file={events}"]
        given += command[at + 1:]
        started, clock = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), time.time()
        try:
            status = run(given, os.path.join(folder, "stdout.txt"), os.path.join(folder, "stderr.txt"))
        except OSError as error:
            shutil.rmtree(folder)
            raise Refused(f"can't run {command[0]}: {error}") from error
        seconds = round(time.time() - clock, 3)
        found = keep_events(events, os.path.join(folder, "bep.json")) if what == "build" else {}
        kept = [it.replace(events, "bep.json") for it in given]
    if what == "build":
        about["targets"] = found["targets"] or asked
        for relative, path in found["axioms"]:
            target = os.path.join(out, "axioms", *relative.split("/"))
            if ".." not in relative.split("/") and os.path.isfile(path):
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(path, target)
    rattle = find_rattle(workspace)
    commit = pinned_commit(rattle) if rattle else None
    record = {"command": [it.replace(home, "~") for it in without_secrets(kept)], "cwd": os.getcwd().replace(home, "~"),
              "exit": status, "timed_out": False, "started": started, "seconds": seconds, **about, **({"rattle_commit": commit} if commit else {})}
    with open(os.path.join(folder, "run.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump(record, file, indent=1, sort_keys=True)
        file.write("\n")
    versions(out, workspace, found.get("bazel"))
    rows = manifest(out)
    print(f"rad2v capture: exit status {status}; {len(rows)} files in {out}", file=sys.stderr)
    return status


def main(arguments=None):
    options = argparse.ArgumentParser(prog="rad2v capture", description=__doc__.split("\n")[0],
                                      epilog="It runs your command as you: a build file can run any command, so capture only a project that you would build anyway.")
    options.add_argument("--out", required=True, metavar="FOLDER", help="where the evidence goes; the same folder can take a build and a trial")
    options.add_argument("--name", help="the capture's folder below FOLDER (by default `verdict` or `trial`)")
    options.add_argument("command", nargs=argparse.REMAINDER, metavar="-- COMMAND", help="your build, such as: bazel build //:cat")
    given = options.parse_args(arguments)
    command = given.command[1:] if given.command[:1] == ["--"] else given.command
    if given.name and not re.fullmatch(r"[\w.-]+", given.name) or given.name in (".", "..", "axioms"):
        options.error("--name is one folder's name")
    try:
        return capture(given.out, command, given.name)
    except Refused as refusal:
        print(f"rad2v capture: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
