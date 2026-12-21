# rad2v

rad2v reads a project built with [Rattle](https://github.com/anthropics/rattle) and records, as plain facts, what its functions promise, what its proofs answer, and which of its claims the compiler proved, only assumed, or never checked. The aim is that a developer who did not write a crate can see in minutes what it does and how far each claim is backed.

Every status comes from a deterministic, reproducible fact: source text, or the output that Rattle's own toolchain left behind. A language model, if you bring one, only puts those facts into words, and each sentence cites the fact it words.

rad2v is an independent project. It is not affiliated with or endorsed by Anthropic. Rattle itself is an unmaintained research preview.

## Status

| Phase | What | State |
|---|---|---|
| P0 | Static facts and metrics, and a probe of what Rattle's tools can report | Done: [reports/REPORT-P0.md](reports/REPORT-P0.md) |
| P1 | Rattle's library as a dependency, two axes per function, review prompts, proof status ingested from the real toolchain, a standalone project checked against a known answer, first LLM wording | Done: [reports/REPORT-P1.md](reports/REPORT-P1.md) |
| P2 | Meaning (definitions to depth 3, the authors' comments), template sentences, the story (`STORY.md`, `story.json`) with a guarded model wording, a read-only viewer (`index.html`), calls resolved by declared type | Done: [REPORT.md](REPORT.md) |
| Later | Per-function status at scale; test reach; a story for a whole workspace | Not started |

Start here:

- [docs/HOW-RAD2V-WORKS.md](docs/HOW-RAD2V-WORKS.md): what rad2v reads and writes, and why each line can be traced.
- [docs/WALKTHROUGH-cat.md](docs/WALKTHROUGH-cat.md): one claim of `cat`, from source to screen.
- [docs/GLOSSARY.md](docs/GLOSSARY.md): the terms.
- Example stories, each with `STORY.md`, two model-worded versions, `story.json` and `index.html` (open it in a browser; it loads nothing): [cat](examples/stories/cat/STORY.md), [vec](examples/stories/vec/STORY.md), [zlib compress](examples/stories/zlib-compress/STORY.md). The quoted comments, README lines and definitions in them are the Rattle authors' text, under Rattle's license.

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

The story puts it all together, for one project folder:

```powershell
python -m rad2v story fixtures\standalone\cat --evidence path\to\evidence\standalone-cat --out out\story_cat
```

This writes `STORY.md` (six sections; every sentence ends with the ids of the facts it words), `story.json` (every fact, with its template, original text, source line and evidence) and `index.html` (a viewer of `story.json`, one file, no network). The three are byte-identical from run to run. Without `--evidence`, every status is `not-run`.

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

Bring your own key in `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY`, and add `--llm anthropic,google` (and `--budget USD` per provider, default 0.25) to `rad2v story`. The model words clause bodies, definitions and one overview per entry point, nothing else; it writes `STORY.llm.<provider>.md` beside `STORY.md`. Answers are cached by the SHA-256 of model and prompt (`--cache`, default `out/llm_cache`). Each sentence must cite fact ids that exist, and a contradiction lint ([rad2v/lint.py](rad2v/lint.py)) rejects wording the facts rule out, such as "terminates" for a function that may not end; a rejected sentence is replaced by template text and counted. The lint knows words, not meanings: see [what it cannot catch](docs/HOW-RAD2V-WORKS.md#the-model-if-you-bring-one). A model never decides a status.

## What it can't do yet

- **It doesn't decide that code meets its contract.** Only Rattle's compiler does; rad2v reads its verdict. The static tier alone sees what a function claims, not whether the claim holds: in P0 it raised a prompt on 5.2% of the variants that Rattle's tests expect to fail, and on 4.0% of the harmless edits beside them.
- Proof status is per crate: a verdict build succeeds or fails as a whole. A failure is pinned to a function only when the compiler's diagnostic names it; a failure that names no function (an `omega` step, a missing field) marks every function of the crate `build-failed`, with the diagnostic's file and line. Per function there is only a trial (`--only PREFIX --no-callees`), which is not a verdict: P1 ran 100 sampled functions, all passed, median 2.7 s each after the crate's own trial. The trial's output doesn't say which functions a prefix selected, so a prefix that begins other names covers them too.
- A build of an edited copy (a variant) gives no status to the project as it is; `tests/p1_cat_variants.py` shows how to read one as the edited copy's own verdict.
- It doesn't expand macros or infer types. A method call is resolved only by its path, `self`'s type, or a receiver type written in the source; 2,741 of the corpus's 8,969 calls stay `ambiguous`, each with its candidates listed.
- It reads only `//!` and `///` comments in `.rt`, not plain `//` comments, and only README paragraphs that come first or name a crate.
- The proof status of Rattle's own library is not ingested.
- It has no measure of which tests reach a function, and no story for a whole workspace at once.
