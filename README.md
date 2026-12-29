# rad2v

rad2v reads a project built with [Rattle](https://github.com/anthropics/rattle), a language whose compiler proves code against its contracts, and makes one page that says what the program does, function by function. For each claim the page says whether the compiler proved it, only assumed it, rejected it or never checked it. Every status comes from source text or from the compiler's own output, and every sentence names the fact it came from.

## Try it

You need Python 3.11 or later, and nothing else.

```sh
pip install rad2v
```

```sh
rad2v demo
```

It writes the pages of three small examples into `rad2v-demo` and prints the path to open. It uses no network, no Rattle and no build.

![A page of rad2v: the proof of a small program that failed to build, a map of the program, and the steps of its main function](https://raw.githubusercontent.com/shanglai/rad2v/main/docs/img/site/cat-broken-proof-light.png)

This is `cat-broken`, a program that copies its input to its output, with one line changed so that its proof fails. On the left, what the compiler said and what is not proved. In the middle, the program's functions and their promises. On the right, who calls what, and the steps of `main`.

## Your own project

In your project's folder, with Rattle set up as its README says (it runs on x86-64 Linux only):

```sh
rad2v capture --out evidence -- bazel build //:cat
```

```sh
rad2v build . --evidence evidence --rattle /path/to/rattle --out cat.rad2v
```

```sh
rad2v html cat.rad2v --out cat.html
```

1. **`capture`** runs the build that you type after `--`, on your machine, and keeps what the compiler said. It is the only command that runs anything, and a build file can run any command: use it only on a project that you would build anyway.
2. **`build`** reads your sources and that evidence, and writes one file with every fact. It executes nothing, on Windows, macOS or Linux. Without `--evidence` it works too, and every status is `not-run`.
3. **`html`** makes one page from that file. The page loads nothing. On a phone it shows the text, the map or the diagrams, one at a time.

[docs/CAPTURE.md](https://github.com/shanglai/rad2v/blob/main/docs/CAPTURE.md) says what is kept, what is left out and what it establishes. Read the folder before you publish it. [docs/REFERENCE.md](https://github.com/shanglai/rad2v/blob/main/docs/REFERENCE.md) has every command and option.

## What the statuses mean

| Status | What it says |
|---|---|
| `verdict` | Proved: the build of the function's whole crate succeeded, so the compiler accepted its proofs. The only status shown as proved |
| `assumed` | A verdict rests on this contract without proving it |
| `unanswered-goal` | Not proved: the compiler says that the function has a goal that no proof answers |
| `tactic-failed` | Not proved: the compiler says that a proof of the function doesn't work |
| `build-failed` | Not proved: its crate's build failed for another reason, or because of another function |
| `trial-passed` | Not proved: only a quick check passed, which isn't a verdict |
| `not-run` | Not known: the evidence holds nothing on it |

A status is per crate where the compiler's answer is. "Proved" means proved against the contract that is written, and a contract may promise little: the page also lists what each function does *not* claim.

## What rad2v cannot tell you

- **It doesn't decide that code meets its contract.** Only Rattle's compiler does; rad2v reads its verdict. The static tier alone sees what a function claims, not whether the claim holds: in P0 it raised a prompt on 5.2% of the variants that Rattle's tests expect to fail, and on 4.0% of the harmless edits beside them.
- Proof status is per crate: a verdict build succeeds or fails as a whole. A failure is pinned to a function only when the compiler's diagnostic names it; a failure that names no function (such as an `omega` step) marks every function of the crate `build-failed`, with the diagnostic's file and line. Per function there is only a trial (`--only PREFIX --no-callees`), which is not a verdict: P1 ran 100 sampled functions, all passed, median 2.7 s each after the crate's own trial. The trial's output doesn't say which functions a prefix selected, so a prefix that begins other names covers them too.
- A build of an edited copy (a variant) gives no status to the project as it is; `tests/p1_cat_variants.py` shows how to read one as the edited copy's own verdict.
- It doesn't infer types as a compiler does. A method call is resolved when the receiver's type can be read from the source (a parameter, a `let`, a field, a cast, a resolved function's result), and Rattle's library's own item-level macros are expanded for it; macros inside function bodies are not. In `zlib`, 92 of 1,264 calls still lead to nothing that rad2v resolved, and in `exprc` 8 of 180. Each step after an ambiguous call is marked, since that call may hide steps.
- Where the evidence holds no verdict for a crate, rad2v says that none was captured; it can't say whether one would succeed. Evidence isn't signed, and nothing ties it to the version of the sources that you give rad2v ([docs/CAPTURE.md](https://github.com/shanglai/rad2v/blob/main/docs/CAPTURE.md)).
- The control skeleton is syntactic. It does not track values through calls, fields, references or closures (a closure's calls are marked as such, with no guard of when the closure runs), and says a value is "known only at run time" unless it is a literal or a constant. Statements it cannot parse are shown as `opaque`, with their text: 2 of 7,989 statement steps in the corpus, both in `$name` macro templates.
- 35% of the corpus's project clauses still have no content template and are shown as their original AnTT text (or a model's wording, labelled, if you bring one).
- It reads only `//!` and `///` comments in `.rt`, not plain `//` comments, and only README paragraphs that come first or name a crate.
- A verdict of Rattle's own library leaves out the modules that its build files list as `unproved` (4 in `core`, 3 in `alloc`, 5 in `std`). rad2v names them, and says when a project calls into one; it doesn't say what follows from that.
- The status rule is proved in Rattle for the Rattle function only. rad2v runs the Python one, compared with it on every input; how rad2v reads evidence from files is covered by tests, not by a proof.
- A definition of the specs that neither a template nor its author words is shown as its original text, marked "no plain wording yet".
- The claim check depends on a model to read the sentence: on 54 labelled sentences it missed 3 of the 28 that the facts do not support, and it flags some true ones ([P6's report](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P6.md), section 3). It is on trial: a set of 200 sentences waits for labels by hand (`tests/claims/blind/`).
- 45 of the 1,822 expected error lines in Rattle's own tests fit more than one kind of error, and stay `unclassified`; so do 27 of the 122 error lines of P1's edited copies, mostly texts the compiler builds freely.
- It has no measure of which tests reach a function. In a workspace it follows a build file's default choice of an alias, and does not tell the story of the other choices from the programs down. It says that two choices state the same contract only when their clauses are the same, word for word, and use the same definitions.
- It quotes a workspace's README section by section, but it doesn't read it: a limit that the authors state there is no fact, and no status depends on it.
- A workspace's map opens one crate at a time at middle zoom. Calls into other crates end at those crates' blocks, and a crate of 94 functions, `zlib`'s largest, still hides many names until you zoom in or select.
- The isometric map draws one room per function and no per-closure maps. It hides labels that do not fit: on a 216-function file most names appear only on zooming in or selecting. That file's page is 1.5 MB, and a pan, a zoom step or a selection takes 22 to 33 ms (medians, headless Chrome without its frame limit); the slowest 5% of selections take about 100 ms.
- On a phone (up to 700 px wide) the map leaves out the notes beside it; the Text pane has the same sentences. Wide process maps are dragged sideways inside their pane.
- That a body without calls may still panic, at an index or arithmetic, is said for the Rust dialect only: plain Rattle proves these safe and doesn't check them when the program runs. rad2v doesn't work out whether a given one can fail.
- Vertex AI is supported in code but not tried: the owner's key is a Gemini API key, and the Vertex API is not enabled in its project.

### Before you rely on a proof

Rattle's authors say that it is not security audited, and that it has known holes. Each page quotes them, with file and line.

### What leaves your machine

Nothing, unless you give `--llm`. rad2v's facts, statuses, stories and pages are made on your machine, and the pages load nothing.

With `--llm`, rad2v sends the provider you name your project's contracts, definitions, the authors' comments on them, names, and source excerpts. Before the first call it prints which provider and model, what is sent, and the estimated cost, and waits for Enter; `--yes` skips the wait, not the notice. Without a terminal to answer on, it sends nothing unless you gave `--yes`. Counting the tokens of a Google prompt sends the prompt too, and it happens after the notice.

A free-tier key may let the provider keep and use what you send, for example to improve its models. For private code use a paid or enterprise key, and read the provider's terms for it. rad2v can't tell which kind of key you have.

## Read more

- [docs/HOW-RAD2V-WORKS.md](https://github.com/shanglai/rad2v/blob/main/docs/HOW-RAD2V-WORKS.md): what rad2v reads and writes, and why each line can be traced.
- [docs/WALKTHROUGH-cat.md](https://github.com/shanglai/rad2v/blob/main/docs/WALKTHROUGH-cat.md): one claim of `cat`, from source to screen.
- [docs/REFERENCE.md](https://github.com/shanglai/rad2v/blob/main/docs/REFERENCE.md): each command, what it records, and the optional wording by a language model.
- [docs/GLOSSARY.md](https://github.com/shanglai/rad2v/blob/main/docs/GLOSSARY.md), [docs/FORMAT.md](https://github.com/shanglai/rad2v/blob/main/docs/FORMAT.md) (the `.rad2v` file, `rad2v/0.6`), [docs/ISO-MAP.md](https://github.com/shanglai/rad2v/blob/main/docs/ISO-MAP.md) (how to read the map).
- [docs/AD2V-BRIDGE.md](https://github.com/shanglai/rad2v/blob/main/docs/AD2V-BRIDGE.md): `pip install rad2v[ad2v]` lets [ad2v](https://pypi.org/project/ad2v/) 0.7.0 open a `.rad2v` file. A Rattle verdict is not shown there as "verified", which in ad2v needs a passing test.
- Seven example stories, each with its viz file, `STORY.md` and `index.html`:
  [cat](https://github.com/shanglai/rad2v/blob/main/examples/stories/cat/STORY.md),
  [cat with one line changed](https://github.com/shanglai/rad2v/blob/main/examples/stories/cat-broken/STORY.md),
  [vec](https://github.com/shanglai/rad2v/blob/main/examples/stories/vec/STORY.md),
  [zlib's compressor](https://github.com/shanglai/rad2v/blob/main/examples/stories/zlib-compress/STORY.md),
  [exprc](https://github.com/shanglai/rad2v/blob/main/examples/stories/exprc/STORY.md) (a compiler of expressions, 2 crates),
  [zlib](https://github.com/shanglai/rad2v/blob/main/examples/stories/zlib/) (18 crates, 317 functions; its `STORY.md` is over 3 MB, so only the page and the viz file are kept, and `rad2v story examples/stories/zlib/zlib.rad2v --out STORY.md` writes it) and
  [status-rule](https://github.com/shanglai/rad2v/blob/main/examples/stories/status-rule/STORY.md) (rad2v's own rule for a status, proved in Rattle; a showcase, since the rule that ships is Python, compared with it on all 72 inputs).

## Status by phase

| Phase | What | State |
|---|---|---|
| P0 | Static facts and metrics, and a probe of what Rattle's tools can report | Done: [reports/REPORT-P0.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P0.md) |
| P1 | Rattle's library as a dependency, two axes per function, review prompts, proof status ingested from the real toolchain, a standalone project checked against a known answer, first LLM wording | Done: [reports/REPORT-P1.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P1.md) |
| P2 | Meaning (definitions to depth 3, the authors' comments), template sentences, the story (`STORY.md`, `story.json`) with a guarded model wording, a read-only viewer (`index.html`), calls resolved by declared type | Done: [reports/REPORT-P2.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P2.md) |
| P3 | The control skeleton of each function body (branches, loops, calls with their guard, every way it ends, values, simple data flow); features per part; a top-down story; one viz file (`.rad2v`) as the product; `STORY.md` and an interactive viewer (story, top-down diagram, process map) rendered from it alone | Done: [reports/REPORT-P3.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P3.md) |
| P4 | An isometric map of the program as the viewer's main view, linked to the story and both diagrams; a bridge to ad2v's viewer (an extractor plugin); Gemini 3.8 Flash as the Google model; source names (`Vec::push`) in prose; format `rad2v/0.2` | Done: [reports/REPORT-P4.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P4.md) |
| P5 | Map polish: rooms that show their control skeleton at every zoom, a building that fills its pane, labels that never overlap, a right column that cuts nothing off, a faster and smaller page; no branches as `fan_out` in the ad2v bridge; a budget ledger with actual and worst case | Done: [reports/REPORT-P5.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P5.md) |
| P6 | Proof worded in plain English by templates; each claim of model prose checked against the facts; a diagnostic catalog generated from the compiler's source; two model tiers per provider; small map fixes; format `rad2v/0.3` | Done: [reports/REPORT-P6.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P6.md) |
| P7 | A shorter Proof section that words each named definition; the claim check on trial (it marks, never replaces) with a blind set for it; what the evidence says of Rattle's library; a story and a map for a whole workspace; notice of what is sent to a model; format `rad2v/0.4` | Done: [reports/REPORT-P7.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P7.md) |
| P8a | Headlines that name the code outside a project with no verdict captured; a workspace's theorem in words, its README's headings and the build's choice at the top; more definitions worded; method calls resolved by the receiver's type and through Rattle's macros; a workspace's map that opens one crate at a time; data compared across machines, not compressed bytes; format `rad2v/0.5` | Done: [reports/REPORT-P8a.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P8a.md) |
| P8b | What a build costs on three machine sizes; `rad2v capture`, which keeps the evidence of your own build; verdicts of the library crates and `third_party` crates that the examples call; rad2v's own status rule written and proved in Rattle; a README's sections quoted whole in a workspace's story; format `rad2v/0.6` | Done: [reports/REPORT-P8b.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P8b.md) |
| P8c | Ends of a function worded with the ends before them; comments of fields and variants; printing macros followed into Rattle's library; `rad2v demo`; account details taken out of the repository, and a tool that looks for them (`tools/public_audit.py`); version 0.7.0, packaged | Done: [reports/REPORT-P8c.md](https://github.com/shanglai/rad2v/blob/main/reports/REPORT-P8c.md) |
| P8d | A top-level `NOTICE` of what derives from Rattle, in the package too; an index or arithmetic that may panic, named where a body has no call (the Rust dialect only); the page on a phone. Version 0.7.0, not tagged yet | Done: [REPORT.md](https://github.com/shanglai/rad2v/blob/main/REPORT.md) |

To run the tests: `python -m unittest`. Those that need a clone of Rattle, evidence from outside this repository or a browser skip themselves.

## Independence

rad2v is an independent project. It is not affiliated with or endorsed by Anthropic. Rattle itself is an unmaintained research preview.

## Licence

[Apache License 2.0](https://github.com/shanglai/rad2v/blob/main/LICENSE). Parts of rad2v derive from Rattle, Copyright 2026 Anthropic PBC, under the same licence: the catalog of the compiler's messages, the examples and the fixtures. [NOTICE](https://github.com/shanglai/rad2v/blob/main/NOTICE) says which files, and names the other projects whose text comes with them.
