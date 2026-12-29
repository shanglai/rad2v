# Glossary

Terms used in rad2v's stories, docs and reports. "Rattle" terms are Rattle's own (its
`docs/REFERENCE.md` at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`); "rad2v" terms are
rad2v's.

**alias** (Bazel). A name in a build file that stands for one of several crates. rad2v follows the choice marked as the default, and says so.

**ambiguous call** (rad2v). A call rad2v cannot resolve soundly: several functions could be
meant, or one function matched by name alone whose name Rattle's library also has. The
candidates are listed and none is chosen. A process may miss steps after one.

**AnTT** (Rattle). The logic in which clause bodies and `specs` definitions are written. Files end
in `.antt`.

**assumed** (status). The verdict build succeeded, but its `.verdict.axioms` file lists this
function's contract as an axiom: it is relied on, not proved.

**axes** (rad2v). Two independent readings of a function's contract. *claim*: `none` (no
contract; also every function in an `unproved` module), `safe` (only Rattle's default promise of
no undefined behavior), `functional` (a clause states a result), `functional+effects` (also says
what IO it may do). *behavior*: `total` (never panics, always ends), `may-not-end`, `may-panic`,
`may-panic-may-not-end`. Each value's rule is in `rad2v/metrics.py`.

**axiom** (Rattle). A contract the proof uses without proving it; listed by the build in a
`.verdict.axioms` file.

**build-failed** (status). The crate's verdict build failed. If the compiler's diagnostic names a
function, the failure is that function's; otherwise it stays on the crate with the diagnostic's
file and line.

**clause** (Rattle). One part of a contract: `requires` (the caller must ensure), `ensures` (holds
on return), `requires io` / `always io` / `ensures io` (about the system calls made), `requires*`
/ `ensures*` (raw memory, proved by hand), `panics_only_if`, `total_if`, `ghost`, `spec`, `for`.

**comment** (fact kind). The author's own words: `//!` (about a module), `///` (about the item
below, every function of the `impl` below, or the field or variant below), `--` lines directly above an AnTT definition or at
a file's head, and README paragraphs. Nothing checks a comment.

**confined / unconfined** (rad2v, from Rattle). A function is unconfined when it may do any IO
(for example a library system call); confined when it does no IO beyond what its IO clauses allow.

**content template** (rad2v). A template that words the *body* of a clause of a common shape, such as `a ≡ b`, `A × B` or `(x : T) → P`, in [rad2v/antt_words.py](../rad2v/antt_words.py). Names and expressions stay as code. A shape it does not know stays original text.

**contract** (fact kind). A clause, a mark, or a definition, quoted verbatim with its file and
line. The compiler proves code against it when the crate's verdict build succeeds.

**control skeleton** (rad2v). The ordered tree of a function body's steps (sequence, `if`, `match`, loops, calls, `?`, `return`, tail, `break`, `continue`), with each call's *guard*, each *end*, each loop's exits, values and simple data flow. Syntactic: no types, no values through calls.

**crate** (Rattle). The unit of compilation and of proof, declared in `BUILD.bazel`.

**cut** (rad2v). A definition not unfolded further, because it is deeper than 3 from a clause or
would repeat (a cycle). The story marks it and names its uses.

**deduction** (rad2v). A flag derived from the facts, such as `unconfined`, `library-trait` (the
contract comes from a trait of Rattle's library) or `conditional`.

**definition** (fact). A `specs` name a clause uses, unfolded to depth 3, quoted from its `.antt`
file. Logic-library definitions (`std`, `native`) are listed, not unfolded.

**derived** (fact kind). A rad2v rule applied to other facts: axes, deductions, review prompts,
calls, sizes. Each names its rule.

**diagnostic code** (rad2v, from Rattle). The compiler's own name for a kind of error, such as
`prover::Error::Unanswered`, found by matching the error's line against patterns generated from the
compiler's source. `unclassified` when no single pattern fits.

**dependency** (status). A function of a crate outside the project that is not Rattle's library: its status is its own crate's.

**end** (rad2v). One way a function stops: its tail value, a `return`, a `?` (which ends it with the error), a panic macro, or running off its closing brace; each with its *guard*.

**entry point** (rad2v). A binary's `main`, or a public function of a library crate.

**evidence line** (rad2v). The file (relative to the evidence folder), its SHA-256, the command
and the exit status a status rests on; or "Evidence: none", with the reason.

**fact id** (rad2v). `A` comment, `C` clause, `M` mark or contract source, `D` definition, `S`
status, `F` function, `K` crate, `R` derived, `X` control (call, end, loop), `V` value or data
flow, `G` a rule of rad2v. Numbered by first use.

**feature** (rad2v). One line about a part, in a group (*does*, *promises*, *needs*, *may*, *status*), with *how* (the code or clause it rests on), its *basis* (fact ids), the source of its wording and its status.

**generated item** (rad2v). A function the compiler made, not the author: `global-extern-*` from
`#[global_allocator]`, `…-LocalKey-…` from `thread_local!`.

**guard** (rad2v). The conditions under which a step runs, read from the skeleton: "in each iteration of `loop`", "when `count == 0` is false", "on arm `Err(_)` of `match copy()`". Conditions are always quoted, never paraphrased.

**library** (status). A function of Rattle's library: rad2v reads its contract, and says what the
captured build shows of its crate: a verdict of its own, built as part of this build with no separate verdict captured,
not in the build's record, or no build captured; and, apart from that, whether its build file lists its module as `unproved`.

**claim label** (rad2v). One of fifteen things a sentence can claim, given by a model to a sentence that a
model wrote. Code, not the model, then says whether the facts *support* the claim, *contradict* it, or do
not *establish* it. The check is on trial: its verdict marks a sentence and never replaces it.

**lint** (rad2v). The contradiction lint on model sentences, rules L1–L5; see
[HOW-RAD2V-WORKS.md](HOW-RAD2V-WORKS.md).

**mark** (Rattle). An attribute on a function or crate: `#[never_panics]`, `#[total]`,
`#[unconfined]`, `#[partial]`; `#![…]` applies to the whole crate.

**model slot** (rad2v). A feature that no template and no author's comment words. Only these are sent to a model; without one, they show their original text.

**not-run** (status). No captured build covers it, or the build has no outcome for its crate.

**opaque** (rad2v). A statement the skeleton's parser cannot read, shown as its text; nothing is derived from it.

**Pack, Process, Fetch, Render** (rad2v). The four stages: Fetch reads sources and evidence; Process makes signals (facts) and insights (features, the story tree, findings); Pack writes the viz file; Render shows it (viewer, `index.html`, `STORY.md`).

**place** (rad2v). The file and line a compiler diagnostic points at (`--> FILE:LINE:COL`),
recorded beside rad2v's own line for the function, since the two differ (the compiler's `fn`
line, rad2v's item start including attributes and doc lines).

**process** (rad2v). The call path from an entry point, step by step, with the contract at each
step; it stops at Rattle's library and shows a dependency crate's contract, not its inside.

**process map** (rad2v). The viewer's drawing of one function's control skeleton: branches with their condition, loops as a box with a back edge and their exits, calls, `?` exits and ends.

**review prompt** (rad2v). A question for a reader (D01–D08), such as "missing contract". Never a
verdict on the program. D04 and D06 are hidden by default.

**status** (fact kind). What a captured build printed: `verdict`, `assumed`, `unanswered-goal`,
`tactic-failed`, `build-failed`, `trial-passed`, `not-run`, or `library`.

**toolchain** (fact kind). A sentence quoted verbatim from Rattle's own documents about what its proofs
rest on, with file and line. Shown as "Rattle's authors say".

**template** (rad2v). A fixed sentence with an id, one per fact shape, in
`rad2v/templates.py`, each with a tested example.

**top-down story** (rad2v). Section 1 of `STORY.md`: system, then processes (one per entry point), then parts in call order, then their steps, in fixed sentence patterns with fact ids.

**trial-passed** (status). A per-function trial (`--only PREFIX --no-callees`) passed. Not a
verdict.

**unit** (rad2v). One rendered sentence or table row in the viz file, with its fact ids and the map steps and diagram nodes it lights up.

**outside crate** (rad2v). A crate that isn't part of the project and that its functions call: another folder's crate, such as
`third_party/adler2/checksum`, or one of Rattle's library. The proof line names each one, with a verdict or with none captured, and
the map draws it as a block beside the parts floor.

**capture** (rad2v). `rad2v capture`: runs the build that you type and keeps what it said, as an evidence folder
([CAPTURE.md](CAPTURE.md)).

**verdict** (status). The function's crate's verdict build succeeded, and the function is not in
an `unproved` module. The only status shown as "proved", and only at the grain of the crate.

**verdict build** (Rattle). The build of a crate's `verdict` target, in which the compiler proves
every function of the crate against its contract.

**workspace** (rad2v). A project of several crates in one viz file. Its story starts at the crates and the programs, and each
crate's processes are folded under it.

**viz file** (rad2v). `<project>.rad2v`, the product of the Pack stage: one compact JSON file (format `rad2v/0.6`, [FORMAT.md](FORMAT.md)) from which every rendering is made.
