# Glossary

Terms used in rad2v's stories, docs and reports. "Rattle" terms are Rattle's own (its
`docs/REFERENCE.md` at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`); "rad2v" terms are
rad2v's.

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
below, or every function of the `impl` below), `--` lines directly above an AnTT definition or at
a file's head, and README paragraphs. Nothing checks a comment.

**confined / unconfined** (rad2v, from Rattle). A function is unconfined when it may do any IO
(for example a library system call); confined when it does no IO beyond what its IO clauses allow.

**contract** (fact kind). A clause, a mark, or a definition, quoted verbatim with its file and
line. The compiler proves code against it when the crate's verdict build succeeds.

**crate** (Rattle). The unit of compilation and of proof, declared in `BUILD.bazel`.

**cut** (rad2v). A definition not unfolded further, because it is deeper than 3 from a clause or
would repeat (a cycle). The story marks it and names its uses.

**deduction** (rad2v). A flag derived from the facts, such as `unconfined`, `library-trait` (the
contract comes from a trait of Rattle's library) or `conditional`.

**definition** (fact). A `specs` name a clause uses, unfolded to depth 3, quoted from its `.antt`
file. Logic-library definitions (`std`, `native`) are listed, not unfolded.

**derived** (fact kind). A rad2v rule applied to other facts: axes, deductions, review prompts,
calls, sizes. Each names its rule.

**entry point** (rad2v). A binary's `main`, or a public function of a library crate.

**evidence line** (rad2v). The file (relative to the evidence folder), its SHA-256, the command
and the exit status a status rests on; or "Evidence: none", with the reason.

**fact id** (rad2v). `A` comment, `C` clause, `M` mark or contract source, `D` definition, `S`
status, `F` function, `K` crate, `R` derived, `G` a rule of rad2v. Numbered by first use.

**generated item** (rad2v). A function the compiler made, not the author: `global-extern-*` from
`#[global_allocator]`, `…-LocalKey-…` from `thread_local!`.

**library** (status). A function of Rattle's library: rad2v reads its contract, not its proof
status ("library: status not ingested").

**lint** (rad2v). The contradiction lint on model sentences, rules L1–L5; see
[HOW-RAD2V-WORKS.md](HOW-RAD2V-WORKS.md).

**mark** (Rattle). An attribute on a function or crate: `#[never_panics]`, `#[total]`,
`#[unconfined]`, `#[partial]`; `#![…]` applies to the whole crate.

**not-run** (status). No captured build covers it, or the build has no outcome for its crate.

**place** (rad2v). The file and line a compiler diagnostic points at (`--> FILE:LINE:COL`),
recorded beside rad2v's own line for the function, since the two differ (the compiler's `fn`
line, rad2v's item start including attributes and doc lines).

**process** (rad2v). The call path from an entry point, step by step, with the contract at each
step; it stops at Rattle's library and shows a dependency crate's contract, not its inside.

**review prompt** (rad2v). A question for a reader (D01–D08), such as "missing contract". Never a
verdict on the program. D04 and D06 are hidden by default.

**status** (fact kind). What a captured build printed: `verdict`, `assumed`, `unanswered-goal`,
`tactic-failed`, `build-failed`, `trial-passed`, `not-run`, or `library`.

**template** (rad2v). A fixed sentence with an id, one per fact shape, in
`rad2v/templates.py`, each with a tested example.

**trial-passed** (status). A per-function trial (`--only PREFIX --no-callees`) passed. Not a
verdict.

**verdict** (status). The function's crate's verdict build succeeded, and the function is not in
an `unproved` module. The only status shown as "proved", and only at the grain of the crate.

**verdict build** (Rattle). The build of a crate's `verdict` target, in which the compiler proves
every function of the crate against its contract.
