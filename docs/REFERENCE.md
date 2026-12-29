# Commands and records

Each command, and what it writes. For a first look, start with the [README](../README.md).

## Commands

You need Python 3.11 or later, and nothing else: no packages, no network, no WSL (the browser tests use a local Chrome and `websocket-client` if present, and skip otherwise). It runs on Windows, macOS and Linux. rad2v doesn't build anything by itself: you build your project as usual (Rattle runs on x86-64 Linux only), and rad2v reads what the build left. The one command that runs something is `rad2v capture`, and it runs the build that you type.

To keep the evidence of your build, put `rad2v capture` before it, in the project's folder ([docs/CAPTURE.md](CAPTURE.md); a build file can run any command, so do this only with a project that you would build anyway):

```sh
rad2v capture --out evidence -- bazel build //:cat
```

```powershell
rad2v extract path\to\project --out out\facts
```

The folder may be one crate or hold many. rad2v finds Rattle's `rattle/` folder, whose `library/` it reads for the contracts of `core`, `alloc`, `std` and the allocators, in this order: the folder that holds the project, `--override_module=rattle=PATH` in the project's `user.bazelrc` or `.bazelrc`, `local_path_override` in its `MODULE.bazel`, or `--rattle PATH`. `--no-library` skips it. This writes `out\facts.sqlite` and `out\facts.json`, with the same tables. The same input gives the same output, byte for byte in the JSON, on every machine.

Then, with the evidence that `rad2v capture` wrote, or folders made by hand that each hold `run.json` (command, exit status), `stdout.txt`, `stderr.txt` and Bazel's build event file `bep.json`, plus any `*.verdict.axioms`:

```powershell
rad2v ingest path\to\evidence --facts out\facts.json --out out\status
```

```powershell
rad2v explain --facts out\facts.json --status out\status.json --entry main
```

A failed build's error lines get a code, the variant of the compiler's own error type, from patterns that `rad2v catalog path\to\rattle` generates out of the compiler's source (`rad2v/diagnostics.json`, for the pinned Rattle commit below; `ingest` warns when the evidence comes from another one). To read the evidence of an edited copy as that copy's own verdict, pass `--variant` to `build`.

`ingest` gives each function one proof status, with the command, exit status, file and SHA-256 that it rests on. `explain` prints the process skeleton of an entry point: each step, its clauses, its two axes and its proof status, as facts with ids and no prose.

rad2v works in four stages: **Fetch** (sources, build files, README, captured compiler output), **Process** (deterministic facts, then features and the story tree built from them), **Pack** (one viz file) and **Render** (a viewer, a self-contained HTML file, or `STORY.md`). Build the viz file for one project folder:

```powershell
rad2v build fixtures\standalone\cat --evidence path\to\evidence\standalone-cat --out out\cat.rad2v
```

It holds every fact (with its template, original text, source line and evidence), each function's control skeleton, the features, the top-down tree and every rendered sentence, and nothing outside it is needed to show them. A folder that holds several crates is a **workspace**, and gives one viz file whose story starts at the workspace: its crates, which one uses which, the programs, and then each process, folded by crate; `--crate PATH`, repeated, names the crates one by one instead. `--gzip` compresses it. `--readme PATH` adds a README that is not in the project's own folder. Without `--evidence`, every status is `not-run`. Then render it:

```powershell
rad2v story out\cat.rad2v --out out\STORY.md
```

```powershell
rad2v html out\cat.rad2v --out out\index.html
```

`STORY.md` has five sections (the top-down story; parts with features, needs and guarantees, calls, ends, values; the proof in plain English; where to look; how to read it) and two appendices (definitions, fact index); every line ends with the ids of the facts it words. `index.html` is one file with no network access: the story on the left, the isometric map of the program in the middle, the top-down diagram and the selected function's process map on the right (a column that folds away), all linked both ways, with next/previous stepping (arrow keys or `j`/`k`) that moves a marker through the map. The map has three zoom levels: far (the whole building, each room with the silhouette of its control skeleton), middle (names, calls, and the selection's notes) and near (the selected room's steps in words). Drag or the arrow keys pan, the wheel, a pinch or `+`/`-` zoom, `0` or Fit shows the whole building, ⟲ ⟳ turn it a quarter, Explode spreads the floors, the list shows one floor alone, Legend explains the marks, and Tab walks the elements in story order (Enter selects). Drag the bar beside the right column to widen it; its two diagrams pan by drag. Dark theme by default; `#light` opens the light theme and `#2d` the P3 layout without the map. `rad2v html --empty` writes the viewer with no data, which opens a `.rad2v` file from its button or by drag and drop. `rad2v story <project folder> --out <folder>` does both steps and writes `<project>.rad2v`, `STORY.md` and `index.html`. On one machine all outputs are byte-identical from run to run. Across machines the **data** is identical, and the compressed bytes that hold it (in `index.html` and with `--gzip`) may not be, because Python's zlib library differs between platforms. `index.html` carries the SHA-256 of its data, and `python -m tests.examples digest` checks the committed examples by it ([docs/FORMAT.md](FORMAT.md#what-is-the-same-on-every-machine)).

To reproduce the corpus, clone Rattle outside this folder at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, and then run:

```powershell
rad2v extract ..\rattle-src\rattle\tests\programs ..\rattle-src\rattle\tests\first_programs ..\rattle-src\rattle\examples --out out\corpus --revision 3237c1496bb7566637d2bacf51c67d8c984d4e56
```

The tests need no clone. The gates do:

```powershell
python -m unittest
```

```powershell
python -m tests.gates g1 ..\rattle-src\rattle
```

`g2`, `g3` and `g4` work the same way.

`fixtures/standalone/cat` and `fixtures/standalone/vec` are two of Rattle's test programs set up as projects of their own, in their own Bazel module, that use Rattle as a dependency (see [fixtures/standalone/README.md](../fixtures/standalone/README.md) and its `NOTICE`). Give each a `user.bazelrc` with `common --override_module=rattle=PATH` to build it, or to let rad2v find Rattle:

```powershell
rad2v extract fixtures\standalone\cat --out out\standalone_cat
```

The evidence of the examples (the toolchain's raw output for the corpus, for the standalone projects, for Rattle's library and for `rattle/status_rule`) isn't in this repository, apart from the small folders in [tests/fixtures](../tests/fixtures/README.md). With a redacted copy of it beside the repository, `python -m tests.examples write` rebuilds the seven stories; without it, `python -m tests.examples digest` still checks their data.

## What it records

- `items`, `clauses`, `ghosts`: each function, type, trait and impl with its exact byte span, its marks and its contract's raw text. `origin` is `project` or `library`; no total counts the library.
- `spec_references`, `spec_definitions`: each name of `specs/` that a contract uses, with the file and line that define it.
- `proof_answers`, `proof_files`, `default_tactics`: what `proofs/` answers, how, and with how many holes.
- `rules`, `crates`: what `BUILD.bazel` says, such as `proved`, `unproved` and `axioms`.
- `calls`: callees by name, including Rattle's library by path. These are approximate: no types are inferred.
- `functions`: two independent axes per function. `claim` is `none`, `safe`, `functional` or `functional+effects`; `behavior` is `may-panic-may-not-end`, `may-not-end`, `may-panic` or `total`. Deductions, such as `unconfined` or `library-trait`, are separate flags. Each value's rule and the line of Rattle's `docs/REFERENCE.md` it rests on are at the top of [rad2v/metrics.py](../rad2v/metrics.py).
- `review_prompts`: questions for a reader, each with a category, such as `missing contract` or `broken link`, and the id of the rule that raised it. `spec outside contracts` is hidden by default (`shown` is false). A review prompt is never a verdict on the program.
- `processes`, `process_steps`: the call path from each entry point, with the contract at each step. It stops at Rattle's library.
- From `ingest`: `runs`, `crate_status`, `proof_status` (`verdict`, `assumed`, `unanswered-goal`, `tactic-failed`, `build-failed`, `trial-passed`, `not-run`) and `proof_evidence`. Only `verdict` may be shown as "proved".

## Optional wording by a language model

Bring your own key in `ANTHROPIC_API_KEY` (Claude Haiku 5.5) or `GOOGLE_API_KEY` (Gemini 3.8 Flash; provider `google` for a Gemini API key, `vertex` for Vertex AI; the location setting, `VERTEX_LOCATION`, applies only to `vertex`, which takes `global` alone, and the Gemini API has none), and add `--llm anthropic,google` (and `--budget USD` per provider, default 0.25) to `rad2v build` or `rad2v story`. A feature is worded, in this order, by a template (including content templates for the commonest clause shapes), by the author's comment (labelled "author's words"), by a model (labelled "model-worded"), or else shown as its original text; the model is asked only for features nothing before it words, in one call per project and provider. Its answers go to the viz file's own `model` section, which can be dropped; `rad2v story FILE --provider anthropic` renders `STORY.llm.anthropic.md`. A provider that fails is reported and left out. Answers are cached by the SHA-256 of model and prompt (`--cache`, default `out/llm_cache`). Each sentence must cite fact ids that exist, and a contradiction lint ([rad2v/lint.py](../rad2v/lint.py)) rejects wording the facts rule out, such as "terminates" for a function that may not end; a feature with a rejected sentence shows its original text. The lint knows words, not meanings: see [what it cannot catch](HOW-RAD2V-WORKS.md#the-model-if-you-bring-one). Then a second model, of the other provider when both keys are present, labels each sentence with the claims it makes, and code compares them with the facts ([rad2v/claims.py](../rad2v/claims.py)): a sentence that it finds contradicted, or that its cited facts do not establish, is kept and marked (the check is on trial, so it never replaces a word). A model never decides a status. No temperature is sent; a failed call is retried at most 3 times within 60 s, each attempt counts against the budget at its worst case, the run ends with a ledger of actual cost and worst case side by side, and failures are recorded in the viz file. The viewer shows model wording only when you turn on its "Model wording" toggle, labelled. Keep keys out of the repository: on the owner's machine they are files in a folder outside the repository, each loaded into its environment variable for one process only.
