# rad2v

rad2v reads a project built with [Rattle](https://github.com/anthropics/rattle) and records, as plain facts, what its functions promise, what its proofs answer, and which of its claims the compiler proved, only assumed, or never checked. The aim is that a developer who did not write a crate can see in minutes what it does and how far each claim is backed.

Every status comes from a deterministic, reproducible fact: source text, or the output that Rattle's own toolchain left behind. A language model, if you bring one, only puts those facts into words, and each sentence cites the fact it words.

rad2v is an independent project. It is not affiliated with or endorsed by Anthropic. Rattle itself is an unmaintained research preview.

## Status

| Phase | What | State |
|---|---|---|
| P0 | Static facts and metrics, and a probe of what Rattle's tools can report | Done: [reports/REPORT-P0.md](reports/REPORT-P0.md) |
| P1 | Rattle's library as a dependency, two axes per function, review prompts, proof status ingested from the real toolchain, a standalone project checked against a known answer, first LLM wording | Done: [reports/REPORT-P1.md](reports/REPORT-P1.md) |
| P2 | Meaning (definitions to depth 3, the authors' comments), template sentences, the story (`STORY.md`, `story.json`) with a guarded model wording, a read-only viewer (`index.html`), calls resolved by declared type | Done: [reports/REPORT-P2.md](reports/REPORT-P2.md) |
| P3 | The control skeleton of each function body (branches, loops, calls with their guard, every way it ends, values, simple data flow); features per part; a top-down story; one viz file (`.rad2v`) as the product; `STORY.md` and an interactive viewer (story, top-down diagram, process map) rendered from it alone | Done: [reports/REPORT-P3.md](reports/REPORT-P3.md) |
| P4 | An isometric map of the program as the viewer's main view, linked to the story and both diagrams; a bridge to ad2v's viewer (an extractor plugin); Gemini 3.8 Flash as the Google model; source names (`Vec::push`) in prose; format `rad2v/0.2` | Done: [reports/REPORT-P4.md](reports/REPORT-P4.md) |
| P5 | Map polish: rooms that show their control skeleton at every zoom, a building that fills its pane, labels that never overlap, a right column that cuts nothing off, a faster and smaller page; no branches as `fan_out` in the ad2v bridge; a budget ledger with actual and worst case | Done: [reports/REPORT-P5.md](reports/REPORT-P5.md) |
| P6 | Proof worded in plain English by templates; each claim of model prose checked against the facts; a diagnostic catalog generated from the compiler's source; two model tiers per provider; small map fixes; format `rad2v/0.3` | Done: [reports/REPORT-P6.md](reports/REPORT-P6.md) |
| P7 | A shorter Proof section that words each named definition; the claim check on trial (it marks, never replaces) with a blind set for it; what the evidence says of Rattle's library; a story and a map for a whole workspace; notice of what is sent to a model; format `rad2v/0.4` | Done: [reports/REPORT-P7.md](reports/REPORT-P7.md) |
| P8a | Headlines that name the code outside a project with no verdict captured; a workspace's theorem in words, its README's headings and the build's choice at the top; more definitions worded; method calls resolved by the receiver's type and through Rattle's macros; a workspace's map that opens one crate at a time; data compared across machines, not compressed bytes; format `rad2v/0.5` | Done: [reports/REPORT-P8a.md](reports/REPORT-P8a.md) |
| P8b | What a build costs on three machine sizes; `rad2v capture`, which keeps the evidence of your own build; verdicts of the library crates and `third_party` crates that the examples call; rad2v's own status rule written and proved in Rattle; a README's sections quoted whole in a workspace's story; format `rad2v/0.6` | Done: [REPORT.md](REPORT.md) |

Start here:

- [docs/HOW-RAD2V-WORKS.md](docs/HOW-RAD2V-WORKS.md): what rad2v reads and writes, and why each line can be traced.
- [docs/CAPTURE.md](docs/CAPTURE.md): how to capture your own build, and what that evidence does and doesn't establish.
- [docs/WALKTHROUGH-cat.md](docs/WALKTHROUGH-cat.md): one claim of `cat`, from source to screen.
- [docs/GLOSSARY.md](docs/GLOSSARY.md): the terms.
- [docs/FORMAT.md](docs/FORMAT.md): the viz file, format `rad2v/0.6` (schema in [schema/](schema/rad2v-v0.6.schema.json)).
- [docs/ISO-MAP.md](docs/ISO-MAP.md): how to read the isometric map, and which fact each shape draws.
- [docs/AD2V-BRIDGE.md](docs/AD2V-BRIDGE.md): the same file in ad2v's viewer, what carries over and what does not.
- Seven example stories, each with its viz file (`.rad2v`), `STORY.md` and `index.html` (open it in a browser; it loads nothing), and for two of them model-worded versions `STORY.llm.<provider>.md`: [cat](examples/stories/cat/STORY.md), [vec](examples/stories/vec/STORY.md), [zlib compress](examples/stories/zlib-compress/STORY.md), and [cat with one line changed so that its build fails](examples/stories/cat-broken/STORY.md).
- Three more: two workspaces of several crates from Rattle's own examples, and one crate of rad2v's:
  - [exprc](examples/stories/exprc/STORY.md): a compiler from expressions to x86 executables, 2 crates and 41 functions. Its theorem is the contract of one function, `compile`.
  - [zlib](examples/stories/zlib/): a compressor and decompressor, 18 crates and 317 functions. Open its `index.html`. Its `STORY.md` is over 3 MB, so it isn't kept here (no story over 1 MB is); this writes it:

```powershell
python -m rad2v story examples\stories\zlib\zlib.rad2v --out examples\stories\zlib\STORY.md
```

  - [status-rule](examples/stories/status-rule/STORY.md): rad2v's own rule for the proof status of a claim, in Rattle, with three contracts ([rattle/status_rule](rattle/status_rule/README.md)). It is a showcase, not what rad2v runs: the rule that ships is Python, and a test compares the two on all 72 possible inputs.

![The viewer on vec: the story, the isometric map of the program at middle zoom, the top-down diagram and main's process map](docs/img/iso-vec-middle-dark.png)

The quoted comments, README lines and definitions in them are the Rattle authors' text, under Rattle's license.

## Install and run

You need Python 3.11 or later, and nothing else: no packages, no network, no WSL (the browser tests use a local Chrome and `websocket-client` if present, and skip otherwise). It runs on Windows, macOS and Linux. rad2v doesn't build anything by itself: you build your project as usual (Rattle runs on x86-64 Linux only), and rad2v reads what the build left. The one command that runs something is `rad2v capture`, and it runs the build that you type.

To keep the evidence of your build, put `rad2v capture` before it, in the project's folder ([docs/CAPTURE.md](docs/CAPTURE.md); a build file can run any command, so do this only with a project that you would build anyway):

```sh
rad2v capture --out evidence -- bazel build //:cat
```

```powershell
python -m rad2v extract path\to\project --out out\facts
```

The folder may be one crate or hold many. rad2v finds Rattle's `rattle/` folder, whose `library/` it reads for the contracts of `core`, `alloc`, `std` and the allocators, in this order: the folder that holds the project, `--override_module=rattle=PATH` in the project's `user.bazelrc` or `.bazelrc`, `local_path_override` in its `MODULE.bazel`, or `--rattle PATH`. `--no-library` skips it. This writes `out\facts.sqlite` and `out\facts.json`, with the same tables. The same input gives the same output, byte for byte in the JSON, on every machine.

Then, with the evidence that `rad2v capture` wrote, or folders made by hand that each hold `run.json` (command, exit status), `stdout.txt`, `stderr.txt` and Bazel's build event file `bep.json`, plus any `*.verdict.axioms`:

```powershell
python -m rad2v ingest path\to\evidence --facts out\facts.json --out out\status
```

```powershell
python -m rad2v explain --facts out\facts.json --status out\status.json --entry main
```

A failed build's error lines get a code, the variant of the compiler's own error type, from patterns that `python -m rad2v catalog path\to\rattle` generates out of the compiler's source (`rad2v/diagnostics.json`, for the pinned Rattle commit below; `ingest` warns when the evidence comes from another one). To read the evidence of an edited copy as that copy's own verdict, pass `--variant` to `build`.

`ingest` gives each function one proof status, with the command, exit status, file and SHA-256 that it rests on. `explain` prints the process skeleton of an entry point: each step, its clauses, its two axes and its proof status, as facts with ids and no prose.

rad2v works in four stages: **Fetch** (sources, build files, README, captured compiler output), **Process** (deterministic facts, then features and the story tree built from them), **Pack** (one viz file) and **Render** (a viewer, a self-contained HTML file, or `STORY.md`). Build the viz file for one project folder:

```powershell
python -m rad2v build fixtures\standalone\cat --evidence path\to\evidence\standalone-cat --out out\cat.rad2v
```

It holds every fact (with its template, original text, source line and evidence), each function's control skeleton, the features, the top-down tree and every rendered sentence, and nothing outside it is needed to show them. A folder that holds several crates is a **workspace**, and gives one viz file whose story starts at the workspace: its crates, which one uses which, the programs, and then each process, folded by crate; `--crate PATH`, repeated, names the crates one by one instead. `--gzip` compresses it. `--readme PATH` adds a README that is not in the project's own folder. Without `--evidence`, every status is `not-run`. Then render it:

```powershell
python -m rad2v story out\cat.rad2v --out out\STORY.md
```

```powershell
python -m rad2v html out\cat.rad2v --out out\index.html
```

`STORY.md` has five sections (the top-down story; parts with features, needs and guarantees, calls, ends, values; the proof in plain English; where to look; how to read it) and two appendices (definitions, fact index); every line ends with the ids of the facts it words. `index.html` is one file with no network access: the story on the left, the isometric map of the program in the middle, the top-down diagram and the selected function's process map on the right (a column that folds away), all linked both ways, with next/previous stepping (arrow keys or `j`/`k`) that moves a marker through the map. The map has three zoom levels: far (the whole building, each room with the silhouette of its control skeleton), middle (names, calls, and the selection's notes) and near (the selected room's steps in words). Drag or the arrow keys pan, the wheel, a pinch or `+`/`-` zoom, `0` or Fit shows the whole building, ⟲ ⟳ turn it a quarter, Explode spreads the floors, the list shows one floor alone, Legend explains the marks, and Tab walks the elements in story order (Enter selects). Drag the bar beside the right column to widen it; its two diagrams pan by drag. Dark theme by default; `#light` opens the light theme and `#2d` the P3 layout without the map. `rad2v html --empty` writes the viewer with no data, which opens a `.rad2v` file from its button or by drag and drop. `python -m rad2v story <project folder> --out <folder>` does both steps and writes `<project>.rad2v`, `STORY.md` and `index.html`. On one machine all outputs are byte-identical from run to run. Across machines the **data** is identical, and the compressed bytes that hold it (in `index.html` and with `--gzip`) may not be, because Python's zlib library differs between platforms. `index.html` carries the SHA-256 of its data, and `python -m tests.examples digest` checks the committed examples by it ([docs/FORMAT.md](docs/FORMAT.md#what-is-the-same-on-every-machine)).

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

The P1 evidence (raw toolchain output for the corpus and for the standalone `cat`) is kept in the private bucket `gs://example-bucket/p1/2026-12-21/`, with a `MANIFEST.txt` of sizes and SHA-256s; P8b's (the library, three `third_party` crates, the standalone `cat` through the wrapper, `rattle/status_rule`, and the measurements) in `p8b/2026-12-27/` beside it. `python -m tests.examples write` rebuilds the seven stories from the two.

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

Bring your own key in `ANTHROPIC_API_KEY` (Claude Haiku 5.5) or `GOOGLE_API_KEY` (Gemini 3.8 Flash; provider `google` for a Gemini API key, `vertex` for Vertex AI; the location setting, `VERTEX_LOCATION`, applies only to `vertex`, which takes `global` alone, and the Gemini API has none), and add `--llm anthropic,google` (and `--budget USD` per provider, default 0.25) to `rad2v build` or `rad2v story`. A feature is worded, in this order, by a template (including content templates for the commonest clause shapes), by the author's comment (labelled "author's words"), by a model (labelled "model-worded"), or else shown as its original text; the model is asked only for features nothing before it words, in one call per project and provider. Its answers go to the viz file's own `model` section, which can be dropped; `rad2v story FILE --provider anthropic` renders `STORY.llm.anthropic.md`. A provider that fails is reported and left out. Answers are cached by the SHA-256 of model and prompt (`--cache`, default `out/llm_cache`). Each sentence must cite fact ids that exist, and a contradiction lint ([rad2v/lint.py](rad2v/lint.py)) rejects wording the facts rule out, such as "terminates" for a function that may not end; a feature with a rejected sentence shows its original text. The lint knows words, not meanings: see [what it cannot catch](docs/HOW-RAD2V-WORKS.md#the-model-if-you-bring-one). Then a second model, of the other provider when both keys are present, labels each sentence with the claims it makes, and code compares them with the facts ([rad2v/claims.py](rad2v/claims.py)): a sentence that it finds contradicted, or that its cited facts do not establish, is kept and marked (the check is on trial, so it never replaces a word). A model never decides a status. No temperature is sent; a failed call is retried at most 3 times within 60 s, each attempt counts against the budget at its worst case, the run ends with a ledger of actual cost and worst case side by side, and failures are recorded in the viz file. The viewer shows model wording only when you turn on its "Model wording" toggle, labelled. Keep keys out of the repository: on the owner's machine they are files in a folder outside the repository, each loaded into its environment variable for one process only.

## What leaves your machine

Nothing, unless you give `--llm`. rad2v's facts, statuses, stories and pages are made on your machine, and the pages load nothing.

With `--llm`, rad2v sends the provider you name your project's contracts, definitions, the authors' comments on them, names, and source excerpts. Before the first call it prints which provider and model, what is sent, and the estimated cost, and waits for Enter; `--yes` skips the wait, not the notice. Without a terminal to answer on, it sends nothing unless you gave `--yes`. Counting the tokens of a Google prompt sends the prompt too, and it happens after the notice.

A free-tier key may let the provider keep and use what you send, for example to improve its models. For private code use a paid or enterprise key, and read the provider's terms for it. rad2v can't tell which kind of key you have.

## ad2v

`pip install rad2v[ad2v]` adds an extractor plugin named `rattle` for [ad2v](https://pypi.org/project/ad2v/) 0.7.0, so ad2v's viewer can open a `.rad2v` file's modules, functions, calls and processes. See [docs/AD2V-BRIDGE.md](docs/AD2V-BRIDGE.md) for what maps and what cannot (ad2v's "verified" needs a passing test, so a Rattle verdict is not shown as one).

## What it can't do yet

- **It doesn't decide that code meets its contract.** Only Rattle's compiler does; rad2v reads its verdict. The static tier alone sees what a function claims, not whether the claim holds: in P0 it raised a prompt on 5.2% of the variants that Rattle's tests expect to fail, and on 4.0% of the harmless edits beside them.
- Proof status is per crate: a verdict build succeeds or fails as a whole. A failure is pinned to a function only when the compiler's diagnostic names it; a failure that names no function (such as an `omega` step) marks every function of the crate `build-failed`, with the diagnostic's file and line. Per function there is only a trial (`--only PREFIX --no-callees`), which is not a verdict: P1 ran 100 sampled functions, all passed, median 2.7 s each after the crate's own trial. The trial's output doesn't say which functions a prefix selected, so a prefix that begins other names covers them too.
- A build of an edited copy (a variant) gives no status to the project as it is; `tests/p1_cat_variants.py` shows how to read one as the edited copy's own verdict.
- It doesn't infer types as a compiler does. A method call is resolved when the receiver's type can be read from the source (a parameter, a `let`, a field, a cast, a resolved function's result), and Rattle's library's own item-level macros are expanded for it; macros inside function bodies are not. In `zlib`, 92 of 1,263 calls still lead to nothing that rad2v resolved, and in `exprc` 8 of 180. Each step after an ambiguous call is marked, since that call may hide steps.
- Where the evidence holds no verdict for a crate, rad2v says that none was captured; it can't say whether one would succeed. Evidence isn't signed, and nothing ties it to the version of the sources that you give rad2v ([docs/CAPTURE.md](docs/CAPTURE.md)).
- The control skeleton is syntactic. It does not track values through calls, fields, references or closures (a closure's calls are marked as such, with no guard of when the closure runs), and says a value is "known only at run time" unless it is a literal or a constant. Statements it cannot parse are shown as `opaque`, with their text: 2 of 7,989 statement steps in the corpus, both in `$name` macro templates.
- 35% of the corpus's project clauses still have no content template and are shown as their original AnTT text (or a model's wording, labelled, if you bring one).
- It reads only `//!` and `///` comments in `.rt`, not plain `//` comments, and only README paragraphs that come first or name a crate.
- A verdict of Rattle's own library leaves out the modules that its build files list as `unproved` (4 in `core`, 3 in `alloc`, 5 in `std`). rad2v names them, and says when a project calls into one; it doesn't say what follows from that.
- The status rule is proved in Rattle for the Rattle function only. rad2v runs the Python one, compared with it on every input; how rad2v reads evidence from files is covered by tests, not by a proof.
- A definition of the specs that neither a template nor its author words is shown as its original text, marked "no plain wording yet".
- The claim check depends on a model to read the sentence: on 54 labelled sentences it missed 3 of the 28 that the facts do not support, and it flags some true ones ([P6's report](reports/REPORT-P6.md), section 3). It is on trial: a set of 200 sentences waits for labels by hand (`tests/claims/blind/`).
- 45 of the 1,822 expected error lines in Rattle's own tests fit more than one kind of error, and stay `unclassified`; so do 27 of the 122 error lines of P1's edited copies, mostly texts the compiler builds freely.
- It has no measure of which tests reach a function. In a workspace it follows a build file's default choice of an alias, and does not tell the story of the other choices from the programs down. It says that two choices state the same contract only when their clauses are the same, word for word, and use the same definitions.
- It quotes a workspace's README section by section, but it doesn't read it: a limit that the authors state there is no fact, and no status depends on it.
- A workspace's map opens one crate at a time at middle zoom. Calls into other crates end at those crates' blocks, and a crate of 94 functions, `zlib`'s largest, still hides many names until you zoom in or select.
- The isometric map draws one room per function and no per-closure maps. It hides labels that do not fit: on a 216-function file most names appear only on zooming in or selecting. That file's page is 1.5 MB, and a pan, a zoom step or a selection takes 22 to 33 ms (medians, headless Chrome without its frame limit); the slowest 5% of selections take about 100 ms.
- Vertex AI is supported in code but not tried: the owner's key is a Gemini API key, and the Vertex API is not enabled in its project.
