# Capturing your own build

`rad2v build` shows a claim as proved only when a compiler's verdict says so. `rad2v capture` runs **your own build**
and keeps what the compiler said, in the layout that `rad2v build --evidence` reads.

> **This command runs something.** Every other command of rad2v only reads. A build file can run any command on your
> machine, as you: that is how Bazel works, and rad2v can't make it safer. Capture a project only if you would build
> it anyway. What runs is the command that you type after `--`; rad2v isn't choosing or fetching code to run.

## Three commands

In the project's folder, with Rattle set up as its README says:

```sh
rad2v capture --out evidence -- bazel build //:cat
rad2v build . --evidence evidence --rattle /path/to/rattle --out cat.rad2v
rad2v html cat.rad2v --out cat.html
```

The first needs Python 3.11 or later, your build and nothing else: no key, no network of its own. It passes the
build's output through to your terminal, and its exit status is the build's.

- A trial works the same way: `rad2v capture --out evidence -- bazel run //:cat.dev`. It goes to `evidence/trial/`.
- Name every crate that you want a verdict for. For a library crate of Rattle's, that is a build of its own:
  `rad2v capture --out library --name core -- bazel build @rattle//library/core:core`. `rad2v build` takes
  `--evidence` more than once.
- A folder that exists is never overwritten: remove it, or give `--name`.
- Other commands (`bazel test`, a script) are refused: rad2v would have no rule for reading their output.

rad2v adds these options to the build: `--color=no --curses=no --noshow_progress`, and for `bazel build` also
`--keep_going` (so that one failure doesn't hide the others) and `--build_event_json_file`.

## What each file is

| File | What it is |
|---|---|
| `verdict/run.json` | The command, its exit status, when it started, how long it took, the targets asked for, Rattle's commit |
| `verdict/stdout.txt`, `verdict/stderr.txt` | What the build printed, byte for byte |
| `verdict/bep.json` | Bazel's record of the build: for each target, whether it was built. Only the kinds of event that rad2v reads |
| `trial/…` | The same for a `.dev` run, without `bep.json` |
| `axioms/…/NAME.verdict.axioms` | For each target of this build, the assumptions that its verdict rests on, as the compiler wrote them |
| `versions.txt` | The system, the number of processors, Python, gcc, Bazel, Rattle's commit and the compiler's SHA-256 |
| `MANIFEST.txt` | Size and SHA-256 of every other file here |
| `REDACTED.txt` | Not written by `rad2v capture`. If you replace something in a file before you publish it, list the file here, one per line under a first line of your own. A story then says "redacted copy" beside its hash |

**What is left out.** Bazel's own event file holds your whole environment, your user name and your host's name. rad2v
has Bazel write it to a private temporary folder and copies only the events about targets and output. Your home folder
is written `~` in `run.json`, and the values of options such as `--action_env` are removed. The compiler's output is
kept as it is and may hold paths of your machine, your user name in them: read the folder before you publish it.

## What it establishes, and what it doesn't

- **It does:** this command, on this machine, at that time, ended with this status, and Bazel recorded these targets as
  built or failed. A Rattle target is built only if the compiler accepted its proofs, apart from the axioms listed and
  the modules that its build rule names as `unproved`.
- **A trial isn't a verdict.** A `.dev` run checks less, and rad2v never shows its result as proved.
- **It isn't signed.** Whoever holds the folder can edit it, manifest included. The manifest shows that files changed by
  accident, not that someone is honest. To trust somebody else's evidence, build again.
- **It isn't tied to your sources.** Nothing records which version of your files was built. Capture and `rad2v build`
  the same tree.
- **A cached result is a result.** If Bazel had already built a target, the record says "built", and `seconds` is the time
  of this run, not of the proof.
- **It says nothing on whether the contract is the one you want**, nor on the compiler's own correctness.
- **No evidence isn't a failure.** What the build didn't reach is shown as `not-run`, never as failed or proved.
