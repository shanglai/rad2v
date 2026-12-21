"""P1's runs on the disposable VM. Standard library only; runs Rattle's Bazel targets, never its scripts.

    python3 vm_runs.py verdicts | trials | functions | variants | standalone | cat-variants

Every invocation is captured as a folder with `run.json` (the command, its folder, exit status,
start, seconds, and what it is about), `stdout.txt` and `stderr.txt`, and for Bazel builds
`bep.json`, its build event file. `rad2v ingest` reads that layout.
"""

import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
REPO = os.path.join(HOME, "src", "rattle-repo")
RATTLE = os.path.join(REPO, "rattle")
INPUTS = os.path.join(HOME, "inputs")
EVIDENCE = os.path.join(HOME, "evidence")
BAZEL = ["bazel"]
COMMON = ["--color=no", "--curses=no", "--noshow_progress"]


def load(name):
    with open(os.path.join(INPUTS, name), encoding="utf-8") as file:
        return json.load(file)


def safe(text):
    return "".join(it if it.isalnum() or it in "-_." else "_" for it in text).strip("_")[:150]


def run(command, cwd, folder, about, timeout=None, env=None, stdin=None):
    """Runs one command and keeps everything that it printed. Returns its exit status."""
    os.makedirs(folder, exist_ok=True)
    started, clock = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), time.time()
    with open(os.path.join(folder, "stdout.txt"), "wb") as out, open(os.path.join(folder, "stderr.txt"), "wb") as err:
        try:
            status = subprocess.run(command, cwd=cwd, stdout=out, stderr=err, timeout=timeout,
                                    env=env, input=stdin).returncode
            timed_out = False
        except subprocess.TimeoutExpired:
            status, timed_out = None, True
    record = {"command": command, "cwd": cwd.replace(HOME, "~"), "exit": status, "timed_out": timed_out,
              "started": started, "seconds": round(time.time() - clock, 3), **about}
    with open(os.path.join(folder, "run.json"), "w", encoding="utf-8") as file:
        json.dump(record, file, indent=1, sort_keys=True)
    return status


def bazel_build(labels, cwd, folder, about, timeout=None, extra=()):
    command = BAZEL + ["build"] + COMMON + ["--keep_going", f"--build_event_json_file={folder}/bep.json"] + list(extra) + labels
    os.makedirs(folder, exist_ok=True)
    return run(command, cwd, folder, about, timeout)


# B2


def verdicts():
    crates = load("crates.json")
    folder = os.path.join(EVIDENCE, "corpus", "verdicts")
    status = bazel_build([it["label"] for it in crates], RATTLE, folder,
                         {"kind": "verdict-build", "targets": [it["label"] for it in crates]}, timeout=3 * 3600)
    copy_axioms(RATTLE, os.path.join(EVIDENCE, "corpus", "axioms"))
    print("verdicts exit", status)


def copy_axioms(workspace, target):
    found = os.path.join(workspace, "bazel-bin")
    for at, _, names in os.walk(found, followlinks=False):
        if ".runfiles" in at:
            continue
        for name in names:
            if name.endswith(".verdict.axioms"):
                source = os.path.join(at, name)
                inner = os.path.relpath(source, found)
                os.makedirs(os.path.join(target, os.path.dirname(inner)), exist_ok=True)
                shutil.copyfile(source, os.path.join(target, inner))


# B3 and B4


def dev_label(label):
    return label + ".dev"


def dev_paths(workspace, label):
    package, _, name = label[2:].partition(":")
    script = os.path.join(workspace, "bazel-bin", package, name + ".dev")
    return script, script + ".runfiles", name


def runfiles_main(runfiles):
    for name in ("_main",):
        if os.path.isdir(os.path.join(runfiles, name)):
            return os.path.join(runfiles, name)
    return runfiles


def trial(workspace, label, arguments, folder, about, timeout=3600):
    script, runfiles, name = dev_paths(workspace, label)
    if not os.path.exists(script):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "run.json"), "w", encoding="utf-8") as file:
            json.dump({"kind": "trial", "target": dev_label(label), "arguments": arguments, "exit": None,
                       "skipped": "no .dev script was built", **about}, file, indent=1, sort_keys=True)
        return None
    env ={**os.environ, "RATTLE_DEV_STATE": os.path.join(HOME, "devstate", safe(label))}
    return run([script] + arguments, runfiles_main(runfiles), folder,
               {"kind": "trial", "target": dev_label(label), "arguments": arguments, **about}, timeout, env)


def proved_crates():
    return [it for it in load("crates.json") if it["proved"] and "." not in it["label"].split(":")[1]]


def build_devs(labels, workspace, folder):
    return bazel_build([dev_label(it) for it in labels], workspace, folder,
                       {"kind": "dev-build", "targets": [dev_label(it) for it in labels]}, timeout=3600)


def trials():
    crates = proved_crates()
    labels = [it["label"] for it in crates]
    print("dev build exit", build_devs(labels, RATTLE, os.path.join(EVIDENCE, "corpus", "dev-build")))
    built = [it for it in labels if os.path.exists(dev_paths(RATTLE, it)[0])]

    def one(label):
        return label, trial(RATTLE, label, [], os.path.join(EVIDENCE, "corpus", "trials", safe(label)), {"crate_label": label})

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for label, status in pool.map(one, built):
            print("trial", label, status, flush=True)


def functions():
    sample = load("functions.json")["sample"]
    by_label = {}
    for it in sample:
        by_label.setdefault(it["label"], []).append(it)
    # A prefix that no function has: does a trial that selects nothing pass?
    controls = sorted(by_label)[:3]

    def one_crate(label):
        found = []
        if not os.path.exists(dev_paths(RATTLE, label)[0]):
            return [(label, "no .dev script")]
        for it in by_label[label]:
            folder = os.path.join(EVIDENCE, "corpus", "functions", safe(it["item"]))
            found.append((it["item"], trial(RATTLE, label, ["--only", it["only"], "--no-callees"], folder,
                                            {"crate_label": label, "item": it["item"], "only": it["only"]})))
        if label in controls:
            folder = os.path.join(EVIDENCE, "corpus", "functions", "control_" + safe(label))
            found.append(("control", trial(RATTLE, label, ["--only", "zz_no_such_function_zz", "--no-callees"], folder,
                                           {"crate_label": label, "item": None, "only": "zz_no_such_function_zz"})))
        return found

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for result in pool.map(one_crate, sorted(by_label)):
            for item, status in result:
                print("function", item, status, flush=True)


# B5


def program_label(workspace, program):
    for base in ("tests/programs", "library", "tests/library"):
        if os.path.isfile(os.path.join(workspace, base, program, "BUILD.bazel")):
            return f"//{base}/{program}:{program.rsplit('/', 1)[-1]}"
    return None


def make_copy(index):
    """A copy of the repository whose files are hard links, so it costs no disk until edited."""
    target = os.path.join(HOME, "work", f"w{index}")
    if not os.path.isdir(target):
        os.makedirs(os.path.dirname(target), exist_ok=True)
        subprocess.run(["cp", "-al", REPO, target], check=True)
        for name in os.listdir(os.path.join(target, "rattle")):
            if name.startswith("bazel-"):
                os.unlink(os.path.join(target, "rattle", name))
        shutil.rmtree(os.path.join(target, ".git"), ignore_errors=True)
    return os.path.join(target, "rattle")


def apply(workspace, edits):
    for path, text in edits.items():
        full = os.path.join(workspace, path)
        if os.path.lexists(full):
            os.unlink(full)  # Breaks the hard link, so the original stays as it is.
        with open(full, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)


def restore(workspace, edits):
    for path in edits:
        full = os.path.join(workspace, path)
        os.unlink(full)
        original = os.path.join(RATTLE, path)
        if os.path.exists(original):
            os.link(original, full)


def variants(workers=4, name="variants.json", out="variants"):
    chosen = load(name)
    queues = [chosen[index::workers] for index in range(workers)]

    def work(index):
        workspace = make_copy(index)
        done = []
        for it in queues[index]:
            label = program_label(workspace, it["program"])
            folder = os.path.join(EVIDENCE, out, f"{it['index']:03d}")
            about = {"kind": "variant-build", "variant": {k: v for k, v in it.items() if k != "edits"},
                     "edited": sorted(it["edits"]), "targets": [label]}
            if label is None:
                os.makedirs(folder, exist_ok=True)
                with open(os.path.join(folder, "run.json"), "w") as file:
                    json.dump({**about, "exit": None, "skipped": "no package for the program"}, file, indent=1)
                continue
            apply(workspace, it["edits"])
            try:
                status = bazel_build([label], workspace, folder, about, timeout=40 * 60, extra=["--jobs=8"])
            finally:
                restore(workspace, it["edits"])
            done.append((it["index"], status))
            print("variant", it["index"], it["expected"], status, flush=True)
        subprocess.run(BAZEL + ["shutdown"], cwd=workspace)
        return done

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(work, range(workers)))


# C2


STANDALONE = os.path.join(HOME, "standalone", "cat")


def standalone():
    folder = os.path.join(EVIDENCE, "standalone-cat")
    with open(os.path.join(STANDALONE, "user.bazelrc"), "w") as file:
        file.write(f"common --override_module=rattle={RATTLE}\n")
    status = bazel_build(["//:cat"], STANDALONE, os.path.join(folder, "verdict"),
                         {"kind": "verdict-build", "targets": ["//:cat"], "project": "standalone-cat"}, timeout=3600)
    copy_axioms(STANDALONE, os.path.join(folder, "axioms"))
    build_devs(["//:cat"], STANDALONE, os.path.join(folder, "dev-build"))
    trial(STANDALONE, "//:cat", [], os.path.join(folder, "trial"), {"crate_label": "//:cat", "project": "standalone-cat"})
    binary = os.path.join(STANDALONE, "bazel-bin", "cat")
    run([binary], STANDALONE, os.path.join(folder, "run-hello"),
        {"kind": "program-run", "target": "//:cat", "stdin": "hello\n", "project": "standalone-cat"},
        timeout=60, stdin=b"hello\n")
    print("standalone verdict", status)


def cat_variants():
    """`cat`'s variants from Rattle's variants.sh, read as data on the laptop, on the standalone copy."""
    folder = os.path.join(EVIDENCE, "standalone-cat", "variants")
    for it in load("cat_variants.json"):
        target = os.path.join(folder, f"{it['index']:03d}")
        saved = {}
        for path, text in it["edits"].items():
            full = os.path.join(STANDALONE, path)
            with open(full, encoding="utf-8") as file:
                saved[path] = file.read()
            with open(full, "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
        try:
            status = bazel_build(["//:cat"], STANDALONE, target,
                                 {"kind": "variant-build", "project": "standalone-cat", "targets": ["//:cat"],
                                  "variant": {k: v for k, v in it.items() if k != "edits"}, "edited": sorted(it["edits"])},
                                 timeout=3600)
        finally:
            for path, text in saved.items():
                with open(os.path.join(STANDALONE, path), "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
        print("cat variant", it["index"], it["expected"], status, flush=True)


if __name__ == "__main__":
    {"verdicts": verdicts, "trials": trials, "functions": functions, "variants": variants,
     "standalone": standalone, "cat-variants": cat_variants,
     # The `assuming` variants that its script checks with a wider `--axiom` list.
     "variants-options": lambda: variants(2, "variants_options.json", "variants-options")}[sys.argv[1]]()
