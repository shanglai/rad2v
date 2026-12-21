# rad2v

rad2v reads a project built with [Rattle](https://github.com/anthropics/rattle) and records, as plain facts, what its functions promise, what its proofs answer, and which of its claims the compiler proved, only assumed, or never checked. The aim is that a developer who did not write a crate can see in minutes what it does and how far each claim is backed.

Every status comes from a deterministic, reproducible fact: source text, or the output that Rattle's own toolchain left behind. A language model, if you bring one, only puts those facts into words, and each sentence cites the fact it words.

rad2v is an independent project. It is not affiliated with or endorsed by Anthropic. Rattle itself is an unmaintained research preview.

## Status

| Phase | What | State |
|---|---|---|
| P0 | Static facts and metrics, and a probe of what Rattle's tools can report | Done: [reports/REPORT-P0.md](reports/REPORT-P0.md) |
| P1 | Rattle's library as a dependency, two axes per function, review prompts, proof status ingested from the real toolchain, a standalone project checked against a known answer, first LLM wording | Done: [REPORT.md](REPORT.md) |
| Later | A viewer; per-function status at scale; test reach | Not started |

## Install and run

You need Python 3.11 or later, and nothing else: no packages, no network, no WSL. It runs on Windows, macOS and Linux. rad2v never runs Rattle's compiler: you build your project as usual (Rattle runs on x86-64 Linux only), and rad2v reads what the build left.

```powershell
python -m rad2v extract path\to\project --out out\facts
```

The folder may be one crate or hold many. rad2v finds Rattle's `rattle/` folder, whose `library/` it reads for the contracts of `core`, `alloc`, `std` and the allocators, in this order: the folder that holds the project, `--override_module=rattle=PATH` in the project's `user.bazelrc` or `.bazelrc`, `local_path_override` in its `MODULE.bazel`, or `--rattle PATH`. `--no-library` skips it. This writes `out\facts.sqlite` and `out\facts.json`, with the same tables. The same input gives the same output, byte for byte in the JSON.

Then, with the output of your builds captured as folders that each hold `run.json` (command, exit status), `stdout.txt`, `stderr.txt` and Bazel's build event file `bep.json`, plus any `*.verdict.axioms`:

```powershell
python -m rad2v ingest path\to\evidence --facts out\facts.json --out out\status
```

```powershell
python -m rad2v explain --facts out\facts.json --status out\status.json --entry main
```

`ingest` gives each function one proof status, with the command, exit status, file and SHA-256 that it rests on. `explain` prints the process skeleton of an entry point: each step, its clauses, its two axes and its proof status, as facts with ids and no prose.

To reproduce the corpus, clone Rattle outside this folder at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, and then run:

```powershell
python -m rad2v extract ..\rattle-src\rattle\tests\programs ..\rattle-src\rattle\tests\first_programs ..\rattle-src\rattle\examples --out out\corpus --revision 3237c1496bb7566637d2bacf51c67d8c984d4e56
```

The tests need no clone. The gates do:

```powershell
python -m unittest
```

```powershell
python -m tests.gates g1 ..\rattle-src\rattle
```

`g2`, `g3` and `g4` work the same way.

`fixtures/standalone/cat` and `fixtures/standalone/vec` are two of Rattle's test programs set up as projects of their own, in their own Bazel module, that use Rattle as a dependency (see [fixtures/standalone/README.md](fixtures/standalone/README.md) and its `NOTICE`). Give each a `user.bazelrc` with `common --override_module=rattle=PATH` to build it, or to let rad2v find Rattle:

```powershell
python -m rad2v extract fixtures\standalone\cat --out out\standalone_cat
```

The P1 evidence (raw toolchain output for the corpus and for the standalone `cat`) is kept in the private bucket `gs://example-bucket/p1/2026-12-21/`, with a `MANIFEST.txt` of sizes and SHA-256s. See [REPORT.md](REPORT.md).

## What it records

- `items`, `clauses`, `ghosts`: each function, type, trait and impl with its exact byte span, its marks and its contract's raw text. `origin` is `project` or `library`; no total counts the library.
- `spec_references`, `spec_definitions`: each name of `specs/` that a contract uses, with the file and line that define it.
- `proof_answers`, `proof_files`, `default_tactics`: what `proofs/` answers, how, and with how many holes.
- `rules`, `crates`: what `BUILD.bazel` says, such as `proved`, `unproved` and `axioms`.
- `calls`: callees by name, including Rattle's library by path. These are approximate: no types are inferred.
- `functions`: two independent axes per function. `claim` is `none`, `safe`, `functional` or `functional+effects`; `behavior` is `may-panic-may-not-end`, `may-not-end`, `may-panic` or `total`. Deductions, such as `unconfined` or `library-trait`, are separate flags. Each value's rule and the line of Rattle's `docs/REFERENCE.md` it rests on are at the top of [rad2v/metrics.py](rad2v/metrics.py).
- `review_prompts`: questions for a reader, each with a category, such as `missing contract` or `broken link`, and the id of the rule that raised it. `spec outside contracts` is hidden by default (`shown` is false). A review prompt is never a verdict on the program.
- `processes`, `process_steps`: the call path from each entry point, with the contract at each step. It stops at Rattle's library.
- From `ingest`: `runs`, `crate_status`, `proof_status` (`verdict`, `assumed`, `unanswered-goal`, `tactic-failed`, `build-failed`, `trial-passed`, `not-run`) and `proof_evidence`. Only `verdict` may be shown as "proved".

## Optional wording by a language model

Bring your own key in `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY`. [rad2v/llm.py](rad2v/llm.py) asks for sentences that each cite a fact id, caches answers by the SHA-256 of model and prompt, and checks the citations deterministically. A model never decides a status.

## What it can't do yet

- **It doesn't decide that code meets its contract.** Only Rattle's compiler does; rad2v reads its verdict. The static tier alone sees what a function claims, not whether the claim holds: in P0 it raised a prompt on 5.2% of the variants that Rattle's tests expect to fail, and on 4.0% of the harmless edits beside them.
- Proof status is per crate: a verdict build succeeds or fails as a whole, and a failure that names no function (an `omega` step, a missing field) marks every function of the crate `build-failed`. Per function there is only a trial (`--only PREFIX --no-callees`), which is not a verdict: P1 ran 100 sampled functions, all passed, median 2.7 s each after the crate's own trial. The trial's output doesn't say which functions a prefix selected, so a prefix that begins other names covers them too.
- A build of an edited copy (a variant) gives no status to the project as it is; `tests/p1_cat_variants.py` shows how to read one as the edited copy's own verdict.
- It doesn't expand macros, infer types, or resolve most method calls; a method name that the library has more than once is `ambiguous`.
- It has no viewer, and no measure of which tests reach a function.
