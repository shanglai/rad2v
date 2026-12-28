"""P8b on a disposable VM: time, peak memory, disk and exit status of verdict builds. Standard library only.

    python3 p8b_measure.py PROJECT ...     # appends one JSON line per run to ~/measure.jsonl

Three runs per project: `cold` (new output base, empty disk cache: the logic and the library are checked too), `warm`
(new output base, and a disk cache that another project's build filled, so the logic and the library are there and the
project is not) and `again` (the warm run's own output base, nothing changed). Memory is the run's own cgroup:
`peak` counts the page cache, `anon` is the largest sample of memory that can't be dropped.
"""

import json
import os
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
RATTLE = os.path.join(HOME, "src", "rattle-repo", "rattle")
ZLIB = ["benchmark/drivers/rattle:driver", "blocks:blocks", "bytes:bytes", "cli:cli", "common:common", "compress:compress",
        "decompress:decompress", "deflate:deflate", "format:format", "inflate:inflate", "lemmas:lemmas", "reference:reference",
        "round_trip:round_trip", "sized:sized", "variants/assembly:codec", "variants/faster:codec", "variants/lean_zip:codec", "zip:zip"]
# name: (workspace, targets, the project whose disk cache makes it warm)
PROJECTS = {
    "hello": (RATTLE, ["//tests/programs/hello:hello"], "hello"),
    "cat": (os.path.join(HOME, "standalone", "cat"), ["//:cat"], "vec"),
    "vec": (os.path.join(HOME, "standalone", "vec"), ["//app:app", "//vec:vec"], "cat"),
    "exprc": (RATTLE, ["//examples/exprc/cli:cli", "//examples/exprc:exprc"], "hello"),
    "zlib": (RATTLE, ["//examples/zlib/" + it for it in ZLIB], "hello"),
}
CGROUP = "/sys/fs/cgroup/rad2v-measure"
WORK = os.path.join(HOME, "work")
TIMEOUT = int(os.environ.get("RUN_TIMEOUT", "7200"))


def read(name):
    try:
        with open(os.path.join(CGROUP, name)) as file:
            return file.read()
    except OSError:
        return ""


def field(text, name):
    return next((int(it.split()[1]) for it in text.splitlines() if it.startswith(name + " ")), 0)


def size(path):
    if not os.path.isdir(path):
        return 0
    return int(subprocess.run(["sudo", "du", "-sk", path], capture_output=True, text=True).stdout.split()[0]) * 1024


def remove(path):
    if os.path.isdir(path):
        subprocess.run(["chmod", "-R", "u+w", path], stderr=subprocess.DEVNULL)
        shutil.rmtree(path, ignore_errors=True)


def run(name, mode, base, cache):
    workspace, targets, _ = PROJECTS[name]
    subprocess.run(["sudo", "rmdir", CGROUP], stderr=subprocess.DEVNULL)
    subprocess.run(["sudo", "mkdir", "-p", CGROUP], check=True)
    logs = os.path.join(HOME, "logs", f"{name}-{mode}")
    os.makedirs(logs, exist_ok=True)
    command = ["bazel", f"--output_base={base}", "build", "--color=no", "--curses=no", "--noshow_progress", "--keep_going",
               f"--disk_cache={cache}", f"--build_event_json_file={logs}/bep.json"] + targets
    enter = f'sudo sh -c "echo $$ > {CGROUP}/cgroup.procs"; exec "$@"'
    clock, anon, timed_out = time.time(), 0, False
    with open(os.path.join(logs, "out.txt"), "wb") as out:
        child = subprocess.Popen(["bash", "-c", enter, "enter"] + command, cwd=workspace, stdout=out, stderr=subprocess.STDOUT)
        while child.poll() is None:
            anon = max(anon, field(read("memory.stat"), "anon"))
            if time.time() - clock > TIMEOUT:
                child.kill()
                timed_out = True
            time.sleep(0.5)
    seconds = time.time() - clock
    events = read("memory.events")
    row = {"nproc": os.cpu_count(), "project": name, "mode": mode, "exit": child.returncode, "timed_out": timed_out,
           "seconds": round(seconds, 1), "peak": int(read("memory.peak") or 0), "anon": anon, "oom_kill": field(events, "oom_kill"),
           "output_base": size(base), "disk_cache": size(cache)}
    subprocess.run(["bazel", f"--output_base={base}", "shutdown"], cwd=workspace, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(os.path.join(HOME, "measure.jsonl"), "a") as file:
        file.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)
    return child.returncode == 0


def cache_of(name):
    return os.path.join(WORK, "cache-" + name)


def main():
    given = sys.argv[1:]
    for name in given:
        base = os.path.join(WORK, "base")
        remove(base)
        remove(cache_of(name))
        good = run(name, "cold", base, cache_of(name))
        remove(base)
        if not good:
            print("stopped at", name, flush=True)
            break
    for name in given:
        other = PROJECTS[name][2]
        if not os.path.isdir(cache_of(other)) or not os.path.isdir(cache_of(name)):
            continue
        cache, base = os.path.join(WORK, "cache-warm"), os.path.join(WORK, "base")
        remove(cache)
        subprocess.run(["cp", "-al", cache_of(other), cache], check=True)
        remove(base)
        if run(name, "warm", base, cache):
            run(name, "again", base, cache)
        remove(base)
        remove(cache)


if __name__ == "__main__":
    main()
