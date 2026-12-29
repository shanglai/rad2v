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
 FETCH                         PROCESS                                   PACK              RENDER
 source (.rt, .antt, BUILD)    signals: facts (contracts, control,       <project>.rad2v   index.html (viewer)
 README                  -->   values, calls, statuses)            -->   (one viz file) -->STORY.md
 captured builds               insights: features, story tree,                             STORY.llm.<provider>.md
 (run.json, bep.json, ...)     findings                                                    another viewer (P4)
```

Each stage reads only what the one before it wrote, and renderings read only the viz file.

1. **Fetch.** `extract` ([rad2v/extract.py](../rad2v/extract.py), [rad2v/parser.py](../rad2v/parser.py))
   reads source text only; it never runs a compiler. It records each function with its byte
   span, its clauses verbatim, its marks, the names of `specs` its clauses use, and its *calls*.
   `ingest` ([rad2v/ingest.py](../rad2v/ingest.py)) reads what a build left behind, from one evidence folder or several.
   `rad2v capture` writes such a folder: it is the only command that runs something, and it runs the build that you type
   ([CAPTURE.md](CAPTURE.md)).
2. **Process.** Calls are *resolved* by path or `self`'s type, *by type* when the receiver's type
   can be read from the source (see below), *by macro* when a printing macro of the library, such as `println!`, says in its own
   rules which library function it starts, *by name* when only one function anywhere has that name, and
   otherwise *ambiguous*, with every candidate listed ([rad2v/metrics.py](../rad2v/metrics.py)).
   Each function gets two *axes*, *claim* and *behavior*, plus *deductions* and *review prompts*;
   each value names its rule and the line of Rattle's `docs/REFERENCE.md` it rests on. `ingest`
   gives each function one *status* (`verdict`, `assumed`, `unanswered-goal`, `tactic-failed`,
   `build-failed`, `trial-passed`, `not-run`) with the command, exit status, file and SHA-256 it
   rests on. **Control** ([rad2v/control.py](../rad2v/control.py)) parses each function body into a
   *control skeleton* (below). Then [rad2v/pack.py](../rad2v/pack.py) turns all of it into facts
   with ids, *features* per part, the top-down *story tree* and *findings*.
3. **Pack.** `rad2v build` writes the viz file, `<project>.rad2v`: compact sorted JSON, each
   string once, byte-identical across runs ([docs/FORMAT.md](FORMAT.md)).
4. **Render.** `rad2v story FILE` writes `STORY.md` ([rad2v/markdown.py](../rad2v/markdown.py));
   `rad2v html FILE` writes the viewer with the file inside ([rad2v/viewer.py](../rad2v/viewer.py));
   the empty viewer opens any `.rad2v`.

## How a status is picked

What the evidence holds for one claim is five answers: whether a verdict covers it, whether its crate's build passed or
failed, whether an error names its function, whether a verdict's list of axioms names it, and whether a trial passed.
[rad2v/status_rule.py](../rad2v/status_rule.py) turns them into one word, trying in this order: `unanswered-goal`,
`tactic-failed`, `build-failed`, `assumed`, `verdict`, `trial-passed`, `not-run`. So a failure is said before anything good,
an assumption before a verdict, and `verdict` only when a verdict covers the claim.

The same rule is written in Rattle in [rattle/status_rule](../rattle/status_rule/README.md), with three contracts about it.
rad2v doesn't run that program. Python and Rattle are compared on every one of the 72 possible inputs, through
[one table](../tests/fixtures/status_rule/table.txt): the proof is about the Rattle function, and the comparison ties the
Python one to it. How evidence is read from files is in neither.

A crate of Rattle's library, or of another folder, is not judged function by function. With a verdict of its own, rad2v says so
and names the modules that its build file lists as `unproved`: the verdict doesn't cover those.

## How a method call finds its function

`it.len()` names no crate. rad2v reads the receiver's type where the source states it: a parameter, a `let` with a type, a
struct's field, a cast, a literal, or the declared result of a function that it has already resolved
([rad2v/receivers.py](../rad2v/receivers.py)). Then it looks the method up in the order that Rattle's compiler uses
(`compiler/typeck/src/checker/methods/search.rt`): what a reference points to, the type by value, by shared and by unique
reference, and last the slice that an array or a `Vec` lends. Methods of a dialect's second version hide the first ones, as in
`compiler/resolve/src/definitions.rt:554`.

Most methods of integers and slices are written by `macro_rules!` in `library/core`. [rad2v/macros.py](../rad2v/macros.py)
expands those item-level macros from their text (no compiler runs), and each function keeps the file and line of the macro's
text that defines it. If the type isn't readable, or two functions fit, or a trait's blanket impl may apply, the call stays
*ambiguous* with its candidates listed: a name alone never decides between two. Every step after an ambiguous call in the
same function is marked in the story and on the map.

## The control skeleton

A tolerant parser reads each body into an ordered tree of steps: sequences, `if`/`else` (with
the condition's text), `match` (scrutinee and each arm's pattern), `loop`/`while`/`for` (with the
condition or iterator), calls, `?`, `return`, the tail value, `break` and `continue`. From the tree
it derives, as facts:

- **each call's guard**: the conditions under which it runs ("in each iteration of `loop`, when
  `count == 0` is false"), and how its result is used (bound to a name, the scrutinee of a
  `match`, passed to another call, returned, checked with `?`, ignored), whether it is awaited or
  spawned, and its arguments' text;
- **each way the function ends**: a tail value, a `return`, a `?` (which ends it with the
  error), a panic macro, or running off its closing brace, each with its guard. When an earlier end could have come first,
  the condition says so ("when `match goal` takes none of the arms …", "if the `?` exit above did not happen, and …") and cites
  it. Then the count ("has no other end: 3 in all, each listed above"), with "a call in it may still panic or never return" only when
  the body has a call. Without a call, the line says "an index or arithmetic in it may still panic" where the body has an index, or arithmetic
  that may overflow or divide by zero, in a module of the Rust dialect, unless the function's behavior fact says that it never
  panics. In plain Rattle those operators are goals of the proof, not checks at run time, so nothing is added there;
- **each loop's exits**: its condition, a `break`, a `return`, a `?`; a loop with none is said to
  have no exit;
- **values**: a literal is shown as it is, a constant is resolved to its value and line, and
  anything else is "known only at run time"; rad2v never guesses one;
- **simple data flow**: where each `let` or assignment gets its value and where it is next used,
  and whether an assigned name is in a loop's condition. Flow through fields, references,
  closures and calls is not tracked.

Conditions and expressions are always quoted verbatim as code; a condition is never paraphrased.
A statement the parser cannot read is an `opaque` step with its text. A closure's calls are
marked as in a closure, with the guard "when the closure is called".

## Facts: five kinds, twelve id prefixes

| Kind | What it is | Who stands behind it | A sentence about it starts with |
|---|---|---|---|
| `comment` | the author's own words: `//!`, `///` in `.rt`, also on a field or a variant; `--` lines directly above a definition in `.antt`; README paragraphs | the author; nothing checks it | "(author's words)" |
| `contract` | a clause, a mark, or a definition, verbatim | the compiler proves code against it when the crate's verdict build succeeds | "It promises", "It needs" |
| `status` | what a captured build printed, with file and hash | the toolchain's output | "Proof", "status" |
| `toolchain` | a sentence of Rattle's own documents about its limits, verbatim, with file and line | Rattle's authors | "Rattle's authors say" |
| `derived` | a rad2v rule applied to the facts above, including the control skeleton | rad2v's rule, named in the fact | the template's words |

Ids: `A` comment, `C` clause, `M` mark or contract source, `D` definition, `S` status, `F`
function, `K` crate, `R` derived by a rule, `X` control (a call with its guard, an end, a loop),
`V` value or data flow, `G` a rule of rad2v itself, `Q` a quote from Rattle's documents. Ids are numbered by first use, so the same
project gives the same ids.

**Meaning** ([rad2v/meaning.py](../rad2v/meaning.py)) attaches to each clause the definitions of
every `specs.*` name it uses, unfolded to depth 3. A cycle, or a definition deeper than 3, is
cut and the cut is marked. Definitions from AnTT's logic libraries (`std`, `native`) are listed
but not unfolded.

## Templates and features

[rad2v/templates.py](../rad2v/templates.py) holds the sentence templates, each with an id, the
shape of fact it words and a tested example. **Content templates**
([rad2v/antt_words.py](../rad2v/antt_words.py)) word the commonest shapes of clause *bodies*
(`a ≡ b`, `a ≤ b`, `A × B`, `A → B`, `(x : T) → P`, `elim result [ Ok … | Err … ]`, …), measured
over the corpus's 1,936 project clauses; they cover 64.7% of them (P2's exact forms covered
1.4%; `python -m tests.shapes CORPUS.json` counts the shapes). A bare application such as `specs.Copying io.log` is not worded by rule: a named
definition whose body is itself a worded shape is unfolded once and worded (marked
"`Copying` unfolded once").

A **feature** is one line about a part (the system, a crate, a function), in one of five groups:
*does*, *promises*, *needs*, *may*, *status*. It has its text, *how* (the code or clause it rests
on), its *basis* (fact ids), the *source* of its wording and the part's status. The wording is
chosen in a fixed order: a template, the author's comment (labelled "author's words"), a model
(labelled, checked, only with a key), else the original text. A feature backed only by an
author's comment is flagged "stated by the author, not backed by a contract" in *Where to look*.

## The story

`STORY.md` has five sections and two appendices:

1. **The story, top-down** (a fixed grammar, no model): the system's description (author's
   words), what it promises and what is proved; then "To do that it has N process(es)", one per
   entry point; per process, each part in call order: what it is made of, who calls it and when,
   what it calls and when, how it ends and when, what it needs, guarantees and may do, and its
   proof status. The meaning of a called name comes from its contract, then its IO effect, then
   its author's comment (unverified), then a model.
2. **Parts**: per function, a one-line description, then tables: features (Feature, How, Basis,
   Proved?), needs and guarantees (plain words, original clause, definitions), calls (callee,
   when, how the result is used, resolution), ends (value, when), values and data flow.
3. **Proof, in plain English** ([rad2v/proof.py](../rad2v/proof.py), templates only, no model). Four short
   blocks per crate: *what was checked* (who checked what against what, and the result); *function by
   function* (first what all its functions share, once; then a row for each: at most two sentences of what is
   proved and one of what it needs, the rest folded; and what the contract does not claim: its result, that it ends, that
   it does not panic, its IO); *what the proof rests on* (library contracts and what the evidence says of their crates,
   contracts of crates outside the project, axioms, one build per crate); *what it does not tell you*. Six sentences quoted
   from Rattle's own documents come once per project, after the crates. A definition that a promise names is worded one level
   deep: by a content template if its body names no further definition; else by its author's comment, labelled "author's
   words"; else by a template that leaves the inner names; else it stays as its original text, marked "no plain wording
   yet". No model writes in this section unless the viewer's "Model wording" toggle is on, and then it is labelled. The evidence (command,
   exit status, files with their hash) comes once per crate, folded. When a build failed, block 1 shows the
   compiler's own line with its kind, the name of the missing item, and, beside it, any step of the named function whose
   call or keyword is in that name: two facts side by side, never a cause. Block 2 marks the function that the line names.
4. **Where to look**: ambiguous calls, author-only features, opaque steps, review prompts.
5. **How to read this**.
- Appendix A, definitions (original, author's comment); Appendix B, the fact index.

A failure's kind is a **diagnostic code**, the variant of the compiler's own error type, such as
`prover::Error::Unanswered`. `python -m rad2v catalog RATTLE` reads the compiler's source as text and writes a
table of the message patterns it can print (`rad2v/diagnostics.json`: 3,305 patterns at the pinned commit);
`ingest` matches captured lines against it. No pattern is written by hand. A line that fits none, or several
equally well, is `unclassified`: rad2v shows it and says that it does not know its kind. The table names its
commit, and `ingest` warns when the evidence comes from another one. Pass or fail is the build's exit
status, never the code.

The viewer shows the same units: on the left the story's tabs, with each fact id as a chip
that opens the fact (original text, reading, evidence line); top right a top-down diagram of the
system, processes and parts (shape by kind, outline by status, dashed for an ambiguous call,
not UML); bottom right the selected function's process map (branches with their condition,
loops as a box with a visible back edge and their exits, `?` exits, calls marked, spawned calls
marked apart, ends). Selecting a sentence lights its steps and nodes; selecting a step or node
lights the sentences about it. Previous/Next (arrow keys, `j`/`k`) walks the story in order.
In P4 the middle of the page became an **isometric map** of the same file (see
[ISO-MAP.md](ISO-MAP.md)): the system as a building, one floor per level of the top-down story
(promises, processes, parts, the system slab, the foundation of library calls and proof
pillars), drawn in hand-written SVG. It links both ways with the story, the diagram and the
process map, and the story walk moves a marker through it. Since P5 each room shows its function's
control skeleton at every zoom level, and the page carries its viz file compressed. "2D only" (`#2d`) gives back the P3
layout. The model's wording, when the file has any, shows behind a toggle that is off by default
and labels every sentence it changed. Dark theme by default, light with `#light`. One file,
Content-Security-Policy `default-src 'none'`: it loads nothing.

Every output is byte-identical across runs and across `PYTHONHASHSEED` values (gate M5).

## A workspace of several crates

`rad2v build` on a folder with several crates (or `--crate` for each) writes one viz file. The story
([rad2v/workspace_view.py](../rad2v/workspace_view.py)) starts with the README's words, the crates with their authors' words and
which one uses which, how many are proved, the programs with the crates that each one goes through, and what the functions
promise that the programs call in other crates. Each crate's processes follow, folded; a function is told once, in its own
crate. A call into another crate is resolved through the workspace's own crates before Rattle's library, following a re-export
(`pub use zlib::decode;`) and, for an alias in a build file, its default choice, which "Where to look" names. A source file
that no build rule has is named and left out. "Where to look" also counts every call by where it leads.

## Rattle's library

rad2v reads the contracts of Rattle's library, and from the captured build only what it holds: a library crate with a target
of its own has a verdict or not; one that appears only among what the build made is "built as part of this build; no separate
verdict captured"; one that the record doesn't mention is said to be so. What the library's own `BUILD.bazel` lists as
`unproved` is quoted beside it, with file and line. The map's foundation draws the same fact as an outline.

## The model, if you bring one

Nothing is sent without `--llm`. Before the first call rad2v prints which provider and model, what is sent and the estimated
cost, and waits for Enter (`--yes` skips the wait). See "What leaves your machine" in the [README](../README.md).

`rad2v build … --llm anthropic,google` ([rad2v/wording.py](../rad2v/wording.py)) asks a model
to word only the features that no template and no author's comment words: in P3, 5 features in
vec and none in cat or zlib. The prompt gives each feature's clause and its facts with their ids
and a short primer on Rattle's notation, and asks for JSON. Answers are cached by the SHA-256 of
model, system prompt and prompt, so a rerun costs nothing.

Providers ([rad2v/llm.py](../rad2v/llm.py)): `anthropic` (Claude Haiku 5.5, key in
`ANTHROPIC_API_KEY`), `google` (Gemini 3.8 Flash through the Gemini API, key in
`GOOGLE_API_KEY`) and `vertex` (the same model through Vertex AI, location `global` only; any
other `VERTEX_LOCATION` is refused; with `VERTEX_PROJECT` set it uses the project URL, else
the express-mode URL; same `GOOGLE_API_KEY`). No temperature or other sampling parameter is
sent (Gemini 3.8 Flash ignores them); repeatability comes from the cache, not from
sampling. Gemini is asked for thinking level `LOW`, recorded in the viz file. A call that fails
with 429, 5xx or a timeout is retried at most 3 times, waiting 4, 12 and 30 s (60 s at most in
all); every attempt counts against `--budget` at its worst-case estimate (the run prints a ledger
with the actual cost and the worst case side by side), and the failed
attempts are written to the viz file's `model` section (`failures`), so a reader sees that the
wording needed retries or that the provider failed. Prices, with their source and the date read,
are in `llm.py`.

Every model sentence then passes two deterministic guards; a feature with a sentence that fails
is *rejected*, and every rendering shows its original text instead (once; no second try):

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

Then each sentence's **claims** are checked ([rad2v/claims.py](../rad2v/claims.py)). A labelling model, of the
other provider when both keys are present, says which of fifteen labels the sentence carries (`terminates`,
`never-panics`, `is-proved`, `returns`, `guarantees`, …) and about what; code compares each label with the
facts. *Contradicted* and *not established by the facts it cites*: the words stay, marked so. *Supported*: they stay.
The check is **on trial** since P7: on P6's fresh sample all its "contradicted" verdicts were false alarms, so it marks and
never replaces. A name in a contract (a clause's or a definition's) is no longer read as a call or as IO. 200 sentences in
`tests/claims/blind/` wait for labels by hand, with the word lint's verdicts beside it as a baseline. The verdicts are in the viz file's `prose_checks`. The labelling
model never sees or gives a verdict. On 54 labelled sentences, 28 of them wrong, 25 were caught with either
provider's labels; the misses were a wrong adjective ("positive" for a value that may be 0), "if" for "only
if", and a claim about raw memory that no label covers ([REPORT-P6](../reports/REPORT-P6.md)).

Each provider has two **tiers**: `standard` words, `fast` labels. Ids and prices are in `rad2v/llm.py`.

**What the word lint cannot catch.** It is a list of words, not an understanding. It misses:
a misreading of a definition (Gemini wrote of cat's `Exits` only that it "defines the
relationship between the exit status and the history"; Haiku narrowed `HasFailed`, a failed
read or write, to "a read failed"); wrong numbers or roles; claims in words outside its lists
("guaranteed not to panic", "successfully completes"); and a sentence that cites the right ids
for content they don't hold. It can also reject a true sentence ("`fail` always returns none" is
about a parser definition, but `main`, whose clauses use it, may not end). That is why the
original text is always printed beside the reading, and why the model's file is a second file,
never the story itself. The same lint runs, as a standing gate, on every template sentence
of every committed story (`tests/relint.py`), with one exception: a sentence that cites only
definitions is not checked by L1.

## What rad2v cannot tell you

- Whether a contract says what its authors meant. It shows the contract; you judge it.
- A proof per function. A verdict is per crate; a per-function trial is not a verdict.
- Whether the evidence came from the source you are looking at. It records hashes of the
  evidence files, not of the source the build used.
- Anything about code that no captured build covers (`not-run`), or, beyond what the build file and
  the build's record say, about Rattle's library's own proofs.
- Types. Calls it cannot resolve soundly stay ambiguous, so a process may miss steps after one.
