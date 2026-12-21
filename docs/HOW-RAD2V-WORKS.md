# How rad2v works

This page is for a developer who has never seen Rattle. It explains what rad2v reads, what it
writes, and why you can trust each line of a story it writes, or exactly why not. Words in
*italics* are in [GLOSSARY.md](GLOSSARY.md). A worked example is in
[WALKTHROUGH-cat.md](WALKTHROUGH-cat.md).

## The one rule

Every status on screen comes from a deterministic fact: a line of source text, or a file that
Rattle's own toolchain wrote. Templates and, if you ask for them, a language model only put
those facts into words. Each sentence ends with the ids of the facts it words, and every id
leads back to a file and a line.

## What Rattle is, in two paragraphs

[Rattle](https://github.com/anthropics/rattle) is a research language close to Rust. A function
can carry a *contract*: *clauses* such as `requires { … }` (what the caller must make true),
`ensures { … }` (what holds when it returns), `always io { … }` (what holds after each system
call), `panics_only_if { … }` and `total_if { … }` (when it may panic, when it must end), and
*marks* such as `#[never_panics]` or `#[total]`. Clause bodies are written in AnTT, a small
logic; the names they use (`specs.Copying`, `Exits`) are *definitions* in `.antt` files.

Rattle's compiler proves the code against those contracts. The unit of proof is a *crate*: a
*verdict build* of a crate either succeeds, and then every function in it is proved against its
contract, or it fails. A proof can also rest on *axioms* (contracts assumed, not proved), which
the build lists in a `.verdict.axioms` file. Rattle is an unmaintained research preview, and
rad2v is not affiliated with or endorsed by Anthropic.

## The pipeline

```
source (.rt, .rs, .antt, BUILD.bazel)          captured builds (run.json, bep.json, stderr.txt, *.verdict.axioms)
        |                                                 |
   rad2v extract  ---- facts.json / .sqlite ---->  rad2v ingest  ---- status.json / .sqlite
        |                                                 |
        +------------------------+------------------------+
                                 |
                           rad2v story
                                 |
        STORY.md   story.json   index.html   [STORY.llm.<provider>.md]
```

1. **extract** ([rad2v/extract.py](../rad2v/extract.py), [rad2v/parser.py](../rad2v/parser.py))
   reads source text only. It never runs a compiler. It records each function with its byte
   span, its clauses verbatim, its marks, the names of `specs` its clauses use, and its *calls*.
   Calls are approximate: rad2v infers no types. A call is *resolved* by its path or `self`'s
   type, *by type* when the receiver's type is written in the source (a typed parameter, an
   annotated `let`, a trait bound), *by name* when only one function anywhere has that name, and
   otherwise *ambiguous*, with every candidate listed. See [rad2v/metrics.py](../rad2v/metrics.py),
   `resolve_calls`.
2. **metrics** gives each function two *axes*: *claim* (what the contract says:
   `none`, `safe`, `functional`, `functional+effects`) and *behavior* (whether it may panic and
   whether it may not end: `total`, `may-not-end`, `may-panic`, `may-panic-may-not-end`), plus
   *deductions* and *review prompts*. Each value names its rule and the line of Rattle's
   `docs/REFERENCE.md` the rule rests on. It also builds a *process* per *entry point*: the call
   path from a binary's `main` or a library's public function, with the contract at each step.
3. **ingest** ([rad2v/ingest.py](../rad2v/ingest.py)) reads what a build left behind and gives
   each function one *status*: `verdict`, `assumed`, `unanswered-goal`, `tactic-failed`,
   `build-failed`, `trial-passed` or `not-run`. Each status carries the run's command, its exit
   status, and the file and SHA-256 it rests on. A failure is pinned to a function only when the
   compiler's diagnostic names it; otherwise it stays on the crate, with the diagnostic's file
   and line (the *place*). Rattle's library is read for its contracts only: its proof status is
   not ingested, and the story says so.
4. **story** ([rad2v/story.py](../rad2v/story.py)) turns those tables into *facts* with ids, and
   writes the three files below.

## Facts: four kinds, nine id prefixes

| Kind | What it is | Who stands behind it | A sentence about it starts with |
|---|---|---|---|
| `comment` | the author's own words: `//!`, `///` in `.rt`; `--` lines directly above a definition in `.antt`; README paragraphs | the author; nothing checks it | "The author says" |
| `contract` | a clause, a mark, or a definition, verbatim | the compiler proves code against it when the crate's verdict build succeeds | "The contract states" |
| `status` | what a captured build printed, with file and hash | the toolchain's output | "Status" |
| `derived` | a rad2v rule applied to the facts above | rad2v's rule, named in the fact | "rad2v reads this as" |

Ids: `A` comment, `C` clause, `M` mark or contract source, `D` definition, `S` status, `F`
function, `K` crate, `R` derived by a rule, `G` a rule of rad2v itself. Ids are numbered by first
use, so the same project gives the same ids.

**Meaning** ([rad2v/meaning.py](../rad2v/meaning.py)) attaches to each clause the definitions of
every `specs.*` name it uses, unfolded to depth 3. A cycle, or a definition deeper than 3, is
cut and the cut is marked. Definitions from AnTT's logic libraries (`std`, `native`) are listed
but not unfolded.

## Templates: one sentence per fact shape

[rad2v/templates.py](../rad2v/templates.py) holds 92 templates, each with an id, the shape of
fact it words, and a tested example (`tests/test_story_p2.py`). A template words a clause's
*kind* ("After each system call that it makes, this holds:") and then quotes the body as AnTT.
It never paraphrases a body, with four exceptions whose meaning is exact: `ensures { ⊤ }`,
`always io { ⊤ }`, `panics_only_if { ⊥ / ⊤ }` and `total_if { ⊤ / ⊥ }`.

## The story: six sections

`STORY.md` has the same six sections for every project:

1. **What this is**: README paragraphs, the authors' comments, sizes.
2. **What it promises**: per entry point, its marks and clauses, the definitions they use, and
   its two axes; then each project function that no entry point reaches; then the definitions.
3. **How it works**: each process, step by step. A step inside a dependency crate shows that
   crate's contract, not its inside.
4. **What is proved, assumed, or unknown**: per crate, the verdict and its evidence line, then
   each function's status with its evidence line.
5. **Where to look**: review prompts shown by default, and ambiguous calls on the processes.
6. **How to read this**: the kinds, the ids, and every rad2v rule the story used.

`story.json` holds every fact (with its template id, original text, source file and line, and
evidence), every section line with its ids, and the processes. `index.html` is a viewer of
`story.json` ([rad2v/viewer.py](../rad2v/viewer.py)): one file, CSS, script and data inline, a
Content-Security-Policy of `default-src 'none'`, so it loads nothing. Left: processes as strips
of shapes (circle entry, square function, diamond closure, triangle library, hexagon dependency,
outline coloured by status), a Previous/Next stepper (arrow keys), and the crates and functions.
Right: the selected item's facts in four blocks, each with the original text, the reading and
the evidence line. Light and dark themes (`#light`, `#dark`). It shows only what `STORY.md` says.

All three files are byte-identical across runs and across `PYTHONHASHSEED` values (gate K4).

## The model, if you bring one

`rad2v story … --llm anthropic,google` ([rad2v/wording.py](../rad2v/wording.py)) asks a model
to word three things only: each clause body, each definition, and one short overview per entry
point. The prompt gives the facts with their ids and a short primer on Rattle's notation, and
asks for JSON. Answers are cached by the SHA-256 of model, system prompt and prompt, so a rerun
costs nothing; temperature is 0 where the model accepts it.

Every model sentence then passes two deterministic guards, and a sentence that fails is replaced
by the template text of the facts it cites (and counted in the file's header):

1. **Citation check**: the sentence must end with ids, and each id must exist.
2. **Contradiction lint** ([rad2v/lint.py](../rad2v/lint.py)), on the functions the sentence is
   about (those its ids name; for a sentence that cites only definitions, the functions whose
   clauses use them; else the entry points):

| Rule | Wording it looks for | Rejected when |
|---|---|---|
| L1 | ending: "terminates", "always returns", "will finish" | a subject's behavior is not `total` |
| L2 | "never panics", "cannot fail", "always succeeds" | a subject may panic |
| L3 | "proved", "verified", "formally checked" (not "proved by hand") | a subject's status is not `verdict` |
| L4 | IO: "standard input", "stdout", "reads from", "system call" | a subject has no IO clause and is not unconfined |
| L5 | "file" (not "file descriptor", "file 0", a named source file) | nothing in the project names a file, and the cited facts don't use the word |

A phrase under a negation ("does not terminate", "does no IO") is not a claim, and text in a
code span or a "(rule …)" reference is quoted, not worded, so the lint skips it.

**What the lint cannot catch.** It is a list of words, not an understanding. It misses:
a misreading of a definition (Gemini wrote of cat's `Exits` only that it "defines the
relationship between the exit status and the history"; Haiku narrowed `HasFailed`, a failed
read or write, to "a read failed"); wrong numbers or roles; claims in words outside its lists
("guaranteed not to panic", "successfully completes"); and a sentence that cites the right ids
for content they don't hold. It can also reject a true sentence ("`fail` always returns none" is
about a parser definition, but `main`, whose clauses use it, may not end). That is why the
original text is always printed beside the reading, and why the model's file is a second file,
never the story itself.

## What rad2v cannot tell you

- Whether a contract says what its authors meant. It shows the contract; you judge it.
- A proof per function. A verdict is per crate; a per-function trial is not a verdict.
- Whether the evidence came from the source you are looking at. It records hashes of the
  evidence files, not of the source the build used.
- Anything about code that no captured build covers (`not-run`), or about Rattle's library's
  own proofs.
- Types. Calls it cannot resolve soundly stay ambiguous, so a process may miss steps after one.
