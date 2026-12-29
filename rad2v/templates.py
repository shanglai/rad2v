"""Plain-language sentences for facts, with no model: one template per fact shape, each with an id.

A template words only what its fact's shape makes certain. A clause body that no template can
word is shown as its original AnTT text, with its definitions unfolded beside it; nothing here
paraphrases a body by rule. Meanings follow Rattle's `docs/REFERENCE.md` at the pinned commit
(the tables "Written | Means" at lines 129-136 and 176-187), quoted where they are short.

Each entry: `kind` (one of the four fact kinds), `shape` (what fact it words), `text` (a
`str.format` pattern), and `example` (fields, expected sentence), which the tests render.
"""

COMMENT, CONTRACT, STATUS, DERIVED, TOOLCHAIN = "comment", "contract", "status", "derived", "toolchain"
KINDS = {
    COMMENT: "The author's own description. Nothing checks it.",
    CONTRACT: "A clause or mark in the source, with the definitions it names. The compiler proves the "
    "code against it when the crate's verdict build succeeds.",
    STATUS: "Evidence from the compiler: what a captured build or trial printed, with its file and hash.",
    DERIVED: "A rule of rad2v applied to the facts above: the two axes, deductions, review prompts, "
    "calls and sizes. Each names its rule.",
    TOOLCHAIN: "What Rattle's authors say of the tool itself, quoted from their documents with file and line. "
    "rad2v doesn't judge it.",
}
# How a reading of each kind starts on screen.
LEADS = {COMMENT: "The author says", CONTRACT: "The contract states", STATUS: "Status", DERIVED: "rad2v reads this as",
         TOOLCHAIN: "Rattle's authors say"}

T = {}


def template(ident, kind, shape, text, example_fields, expected):
    T[ident] = {"kind": kind, "shape": shape, "text": text, "example": (example_fields, expected)}


# Comments

template("comment.module", COMMENT, "`//!` lines at the head of a module file",
         'The author says, of this module: "{text}"',
         {"text": "Copies its input to its output."}, 'The author says, of this module: "Copies its input to its output."')
template("comment.item", COMMENT, "`///` lines above an item",
         'The author says, of `{name}`: "{text}"',
         {"name": "write_all", "text": "A write may take only some of the bytes."},
         'The author says, of `write_all`: "A write may take only some of the bytes."')
template("comment.member", COMMENT, "`///` lines above a type's field or variant",
         'The author says, of `{name}`: "{text}"', {"name": "Evidence.verdict", "text": "A compiler verdict covers the claim."},
         'The author says, of `Evidence.verdict`: "A compiler verdict covers the claim."')
template("comment.definition", COMMENT, "`--` lines directly above an AnTT definition",
         'The author says, of the definition `{name}`: "{text}"',
         {"name": "Copying", "text": "The output is a prefix of the input."},
         'The author says, of the definition `Copying`: "The output is a prefix of the input."')
template("comment.file", COMMENT, "`--` lines at the head of an AnTT file",
         'The author says, of the file `{file}`: "{text}"',
         {"file": "specs/Lib.antt", "text": "What `cat` claims of its system calls."},
         'The author says, of the file `specs/Lib.antt`: "What `cat` claims of its system calls."')
template("comment.readme", COMMENT, "A paragraph of the project's README",
         'The README says: "{text}"', {"text": "It compresses."}, 'The README says: "It compresses."')
template("comment.no_readme", DERIVED, "No README.md in the project's folder or above it",
         "The project has no README.md, so the author's words here are only its comments.", {},
         "The project has no README.md, so the author's words here are only its comments.")

# Size and structure

template("size.project", DERIVED, "Counts of what rad2v read",
         "rad2v read {crates} crate(s), {functions} function(s) and {entries} entry point(s): {entry_list}.",
         {"crates": 1, "functions": 3, "entries": 1, "entry_list": "`main`"},
         "rad2v read 1 crate(s), 3 function(s) and 1 entry point(s): `main`.")
template("crate.kind", DERIVED, "A crate: its kind, root and functions",
         "Crate `{crate}` is a {kind} with root `{root}` and {functions} function(s).",
         {"crate": ".", "kind": "binary", "root": "src/main.rt", "functions": 3},
         "Crate `.` is a binary with root `src/main.rt` and 3 function(s).")
template("function.where", DERIVED, "A function: where it is",
         "`{name}` is a {kind} in crate `{crate}`, at `{file}:{line}`.",
         {"name": "copy", "kind": "fn", "crate": ".", "file": "src/main.rt", "line": 26},
         "`copy` is a fn in crate `.`, at `src/main.rt:26`.")
template("entry.main", DERIVED, "An entry point: a binary's `main`",
         "`{name}` is the program's entry point: a binary's `main`.", {"name": "main"},
         "`main` is the program's entry point: a binary's `main`.")
template("entry.pub", DERIVED, "An entry point: a library's public function",
         "`{name}` is an entry point: a public function of a library.", {"name": "push"},
         "`push` is an entry point: a public function of a library.")
template("entry.test", DERIVED, "An entry point: a test",
         "`{name}` is a test.", {"name": "checks"}, "`checks` is a test.")

# Marks (contract)

template("mark.never_panics", CONTRACT, "`#[never_panics]` on a function",
         "`{name}` is marked `#[never_panics]`: it doesn't panic.", {"name": "main"},
         "`main` is marked `#[never_panics]`: it doesn't panic.")
template("mark.total", CONTRACT, "`#[total]` on a function",
         "`{name}` is marked `#[total]`: it doesn't panic, and it ends.", {"name": "encode"},
         "`encode` is marked `#[total]`: it doesn't panic, and it ends.")
template("mark.unconfined", CONTRACT, "`#[unconfined]` on a function",
         "`{name}` is marked `#[unconfined]`: it may exit and do any IO.", {"name": "main"},
         "`main` is marked `#[unconfined]`: it may exit and do any IO.")
template("mark.partial", CONTRACT, "`#[partial]` on a function",
         "`{name}` is marked `#[partial]`: it is not held to the crate's `#![total]`.", {"name": "f"},
         "`f` is marked `#[partial]`: it is not held to the crate's `#![total]`.")
template("crate_mark.never_panics", CONTRACT, "`#![never_panics]` on a crate",
         "Crate `{crate}` is marked `#![never_panics]`: by default its functions don't panic.", {"crate": "."},
         "Crate `.` is marked `#![never_panics]`: by default its functions don't panic.")
template("crate_mark.total", CONTRACT, "`#![total]` on a crate",
         "Crate `{crate}` is marked `#![total]`: by default its functions don't panic, and they end.", {"crate": "zip"},
         "Crate `zip` is marked `#![total]`: by default its functions don't panic, and they end.")
template("contract.nothing", CONTRACT, "A function with no clause and no mark of its own",
         "`{name}` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO "
         "of its own) and its crate's marks apply.", {"name": "level"},
         "`level` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO "
         "of its own) and its crate's marks apply.")
template("contract.from_trait", CONTRACT, "Clauses that come from a trait's declaration",
         "`{name}` has no clause of its own; its clauses come from `{holder}` in crate `{crate}`.",
         {"name": "clone", "holder": "clone", "crate": "core"},
         "`clone` has no clause of its own; its clauses come from `clone` in crate `core`.")
template("contract.trait_without_clauses", CONTRACT, "A trait method whose trait declares no clause",
         "`{name}` implements `{holder}`, whose declaration has no clause.", {"name": "drop", "holder": "drop"},
         "`drop` implements `drop`, whose declaration has no clause.")

# Clauses (contract): each kind, then the exact trivial bodies that can be worded

_NAMED = " (named `{label}`)"
template("clause.requires", CONTRACT, "`requires { P }`",
         "The caller must ensure, before each call{named}: `{text}`.", {"named": "", "text": "x < 10"},
         "The caller must ensure, before each call: `x < 10`.")
template("clause.ensures", CONTRACT, "`ensures { Q }`",
         "If it returns, this holds{named}: `{text}`.", {"named": "", "text": "result ≡ 33"},
         "If it returns, this holds: `result ≡ 33`.")
template("clause.ensures.trivial", CONTRACT, "`ensures { ⊤ }`",
         "Its `ensures` clause is `⊤` (true): it states nothing about the result.", {},
         "Its `ensures` clause is `⊤` (true): it states nothing about the result.")
template("clause.requires io", CONTRACT, "`requires io { P }`",
         "Of the system calls made before the call, the caller must ensure{named}: `{text}`.",
         {"named": "", "text": "specs.Behind io.old []"},
         "Of the system calls made before the call, the caller must ensure: `specs.Behind io.old []`.")
template("clause.always io", CONTRACT, "`always io { P }`",
         "After each system call that it makes, this holds{named}: `{text}`.",
         {"named": "", "text": "specs.Own specs.Copying io.log"},
         "After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.")
template("clause.always io.trivial", CONTRACT, "`always io { ⊤ }`",
         "Its `always io` clause is `⊤` (true): it states nothing about its system calls. "
         "It does not say that the function ends.", {},
         "Its `always io` clause is `⊤` (true): it states nothing about its system calls. "
         "It does not say that the function ends.")
template("clause.ensures io", CONTRACT, "`ensures io { Q }`",
         "Of the system calls that it made, once it returns, this holds{named}: `{text}`.",
         {"named": "", "text": "specs.Exits result (specs.all_calls io.log)"},
         "Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`.")
template("clause.panics_only_if.never", CONTRACT, "`panics_only_if { ⊥ }`",
         "It never panics (`panics_only_if {{ ⊥ }}`).", {}, "It never panics (`panics_only_if { ⊥ }`).")
template("clause.panics_only_if.any", CONTRACT, "`panics_only_if { ⊤ }`",
         "It may panic: its `panics_only_if` is `⊤`, which sets no condition.", {},
         "It may panic: its `panics_only_if` is `⊤`, which sets no condition.")
template("clause.panics_only_if", CONTRACT, "`panics_only_if { P }`",
         "If it panics, this holds: `{text}`.", {"text": "n ≡ 0"}, "If it panics, this holds: `n ≡ 0`.")
template("clause.total_if.always", CONTRACT, "`total_if { ⊤ }`",
         "It ends (`total_if {{ ⊤ }}`).", {}, "It ends (`total_if { ⊤ }`).")
template("clause.total_if.never", CONTRACT, "`total_if { ⊥ }`",
         "Its `total_if` is `⊥`: nothing is promised about its ending.", {},
         "Its `total_if` is `⊥`: nothing is promised about its ending.")
template("clause.total_if", CONTRACT, "`total_if { P }`",
         "It ends if this holds: `{text}`.", {"text": "forever ≡ false"}, "It ends if this holds: `forever ≡ false`.")
template("clause.canceled", CONTRACT, "`canceled { P }` on an `async fn`",
         "If its future is dropped before it is ready, this holds: `{text}`.", {"text": "n.new ≡ n.old"},
         "If its future is dropped before it is ready, this holds: `n.new ≡ n.old`.")
template("clause.requires*", CONTRACT, "`requires* { .. }`: raw memory it takes",
         "It takes this raw memory from the caller (`requires*`, proved by hand): `{text}`.", {"text": "specs.bytes_at p n"},
         "It takes this raw memory from the caller (`requires*`, proved by hand): `specs.bytes_at p n`.")
template("clause.ensures*", CONTRACT, "`ensures* { .. }`: raw memory it gives back",
         "It gives back this raw memory (`ensures*`, proved by hand): `{text}`.", {"text": "specs.bytes_at p n"},
         "It gives back this raw memory (`ensures*`, proved by hand): `specs.bytes_at p n`.")
template("clause.ghost", CONTRACT, "`ghost NAME: { T }`: a parameter only clauses see",
         "It has a parameter that only clauses see, `{label}`: `{text}`.", {"label": "limit", "text": "ℕ"},
         "It has a parameter that only clauses see, `limit`: `ℕ`.")
template("clause.spec", CONTRACT, "`spec { .. }`: the whole contract, or a limit on what it does",
         "Its `spec` clause, which states the whole contract or a limit on what it may do: `{text}`.",
         {"text": "λ run. limited_to (λ _ _. no_effects) this-clauses run"},
         "Its `spec` clause, which states the whole contract or a limit on what it may do: "
         "`λ run. limited_to (λ _ _. no_effects) this-clauses run`.")
template("clause.other", CONTRACT, "Any other clause kind (`spec rows`, `spec defaults`, `for`)",
         "Its `{clause_kind}` clause{named}: `{text}`.", {"clause_kind": "spec rows", "named": "", "text": "rows"},
         "Its `spec rows` clause: `rows`.")
template("clause.named", CONTRACT, "The name part of a named clause", _NAMED, {"label": "sum"}, " (named `sum`)")
template("definition", CONTRACT, "An AnTT definition that a clause uses; its original text follows as a block",
         "`{name}` is defined at `{file}:{line}`, depth {depth} from a clause, as the block below shows.",
         {"name": "Copying", "file": "specs/Lib.antt", "line": 26, "depth": 0},
         "`Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.")
template("definition.logic", CONTRACT, "A name from AnTT's logic libraries, not unfolded",
         "`{name}` comes from AnTT's logic libraries (`{file}:{line}`); rad2v does not unfold it.",
         {"name": "List", "file": "@rattle/antt/lib/src/List/Defs.antt", "line": 36},
         "`List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.")
template("definition.cut", CONTRACT, "A definition whose uses are not unfolded",
         "rad2v stops unfolding at `{name}` ({why}).", {"name": "joined", "why": "depth 3 reached"},
         "rad2v stops unfolding at `joined` (depth 3 reached).")

# The two axes, confinement and deductions (derived)

template("claim.functional+effects", DERIVED, "claim axis: `functional+effects`",
         "rad2v reads `{name}`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).",
         {"name": "main"}, "rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).")
template("claim.functional", DERIVED, "claim axis: `functional`",
         "rad2v reads `{name}`'s claim as `functional`: its contract states a result (rule claim.functional).",
         {"name": "new"}, "rad2v reads `new`'s claim as `functional`: its contract states a result (rule claim.functional).")
template("claim.safe", DERIVED, "claim axis: `safe`",
         "rad2v reads `{name}`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).",
         {"name": "level"}, "rad2v reads `level`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).")
template("claim.none", DERIVED, "claim axis: `none`",
         "rad2v reads `{name}`'s claim as `none`: no build proves it, because {reason} (rule claim.none).",
         {"name": "f", "reason": "its crate's rule has `proved = False`"},
         "rad2v reads `f`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).")
template("behavior.total", DERIVED, "behavior axis: `total`",
         "rad2v reads `{name}`'s behavior as `total`: it never panics, and it ends (rule behavior.total).",
         {"name": "encode"}, "rad2v reads `encode`'s behavior as `total`: it never panics, and it ends (rule behavior.total).")
template("behavior.may-not-end", DERIVED, "behavior axis: `may-not-end`",
         "rad2v reads `{name}`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).",
         {"name": "main"}, "rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).")
template("behavior.may-panic", DERIVED, "behavior axis: `may-panic`",
         "rad2v reads `{name}`'s behavior as `may-panic`: it may panic, and it ends if it doesn't (rule behavior.may-panic).",
         {"name": "f"}, "rad2v reads `f`'s behavior as `may-panic`: it may panic, and it ends if it doesn't (rule behavior.may-panic).")
template("behavior.may-panic-may-not-end", DERIVED, "behavior axis: `may-panic-may-not-end`",
         "rad2v reads `{name}`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).",
         {"name": "level"}, "rad2v reads `level`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).")
template("io.confined", DERIVED, "IO: confined",
         "rad2v reads `{name}`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).",
         {"name": "copy"}, "rad2v reads `copy`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).")
template("io.unconfined", DERIVED, "IO: unconfined",
         "rad2v reads `{name}`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).",
         {"name": "io-read"}, "rad2v reads `io-read`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).")
template("deduction", DERIVED, "A deduction of rad2v (metrics.DEDUCTIONS)",
         "rad2v notes of `{name}` the deduction `{deduction}`: {meaning} (rule deduction.{deduction}).",
         {"name": "f", "deduction": "conditional", "meaning": "it ends only under a condition"},
         "rad2v notes of `f` the deduction `conditional`: it ends only under a condition (rule deduction.conditional).")

# Calls and steps (derived)

template("call.resolved", DERIVED, "A call that rad2v resolved by path or by type",
         "`{caller}` calls `{target}` (rule call.{how}).", {"caller": "main", "target": "copy", "how": "resolved"},
         "`main` calls `copy` (rule call.resolved).")
template("call.by-macro", DERIVED, "A printing macro of Rattle's library, followed to the function that starts the print",
         "`{caller}` calls `{target}` through the library's macro `{macro}!` (rule call.by-macro).", {"caller": "main", "target": "Arguments::begin", "macro": "println"},
         "`main` calls `Arguments::begin` through the library's macro `println!` (rule call.by-macro).")
template("call.ambiguous", DERIVED, "A call with several candidates",
         "`{caller}` calls `{name}`, one of {count} candidates: {candidates} (rule call.ambiguous).",
         {"caller": "f", "name": "len", "count": 2, "candidates": "`a`, `b`"},
         "`f` calls `len`, one of 2 candidates: `a`, `b` (rule call.ambiguous).")
template("call.ambiguous.one", DERIVED, "A method call matched by name alone to one function, whose name Rattle's library also has",
         "`{caller}` calls `{name}`: the only candidate rad2v found is {candidates}, but it matched by name alone and Rattle's "
         "library has that name, so the call stays unsure (rule call.ambiguous).",
         {"caller": "level", "name": "next_bytes", "candidates": "`env-impl-Args-next_bytes` (library/std)"},
         "`level` calls `next_bytes`: the only candidate rad2v found is `env-impl-Args-next_bytes` (library/std), but it matched "
         "by name alone and Rattle's library has that name, so the call stays unsure (rule call.ambiguous).")
template("call.external", DERIVED, "A call to nothing rad2v read",
         "`{caller}` calls `{name}`, which is outside what rad2v read (rule call.external).",
         {"caller": "f", "name": "split_at"}, "`f` calls `split_at`, which is outside what rad2v read (rule call.external).")
template("call.other", DERIVED, "A macro use or a constructor",
         "`{caller}` uses `{name}` ({how}; rule call.{how}).", {"caller": "f", "name": "Ok", "how": "constructor"},
         "`f` uses `Ok` (constructor; rule call.constructor).")
template("step", DERIVED, "A step of a process: what the entry point reaches by resolved calls",
         "Step {position} (depth {depth}): `{name}` in crate `{crate}` ({where}).",
         {"position": 1, "depth": 0, "name": "main", "crate": ".", "where": "project"},
         "Step 1 (depth 0): `main` in crate `.` (project).")
template("step.repeat", DERIVED, "A step already shown above",
         "Step {position} (depth {depth}): `{name}` again; it is shown above.",
         {"position": 4, "depth": 2, "name": "copy"}, "Step 4 (depth 2): `copy` again; it is shown above.")
template("process.summary", DERIVED, "A process: steps and calls left out",
         "The process of `{name}` has {steps} step(s); {external} call(s) go outside what rad2v read and {ambiguous} are ambiguous{cut}.",
         {"name": "main", "steps": 5, "external": 0, "ambiguous": 3, "cut": ""},
         "The process of `main` has 5 step(s); 0 call(s) go outside what rad2v read and 3 are ambiguous.")

# Status (from evidence)

template("crate_status.success", STATUS, "A crate whose verdict build succeeded",
         "Proved (crate verdict): the verdict build of crate `{crate}` succeeded, so every function in it that the build covers is proved against its contract.",
         {"crate": "."}, "Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract.")
template("crate_status.failed", STATUS, "A crate whose verdict build failed",
         "Not proved: the verdict build of crate `{crate}` failed: {detail}.",
         {"crate": ".", "detail": "error: missing field(s) at proofs/Lib.antt:45"},
         "Not proved: the verdict build of crate `.` failed: error: missing field(s) at proofs/Lib.antt:45.")
template("crate_status.incompatible", STATUS, "A crate that the build's platform could not build",
         "Not run: crate `{crate}`'s target is incompatible with the build's platform, so nothing was built.",
         {"crate": "m"}, "Not run: crate `m`'s target is incompatible with the build's platform, so nothing was built.")
template("crate_status.not-run", STATUS, "A crate with no captured verdict build",
         "Not run: no verdict build was captured for crate `{crate}` ({detail}).", {"crate": ".", "detail": "no verdict build captured"},
         "Not run: no verdict build was captured for crate `.` (no verdict build captured).")
template("crate_status.unknown", STATUS, "A crate whose build exited with an error but has no outcome",
         "Unknown: the build that names crate `{crate}` exited with an error, and its build event file has no outcome for it.",
         {"crate": "."}, "Unknown: the build that names crate `.` exited with an error, and its build event file has no outcome for it.")
template("status.verdict", STATUS, "A function in a crate whose verdict build succeeded",
         "Proved (crate verdict): `{name}` is part of crate `{crate}`, whose verdict build succeeded.",
         {"name": "copy", "crate": "."}, "Proved (crate verdict): `copy` is part of crate `.`, whose verdict build succeeded.")
template("status.assumed", STATUS, "A function whose contract the verdict assumes",
         "Assumed: the verdict of crate `{crate}` rests on `{name}`'s contract as an axiom; it is not proved.",
         {"name": "exchange", "crate": "numbers"},
         "Assumed: the verdict of crate `numbers` rests on `exchange`'s contract as an axiom; it is not proved.")
template("status.unanswered-goal", STATUS, "A function that the compiler named: unanswered goals",
         "Not proved: the compiler names `{name}`: it has goals that `proofs/` doesn't answer.", {"name": "add"},
         "Not proved: the compiler names `add`: it has goals that `proofs/` doesn't answer.")
template("status.tactic-failed", STATUS, "A function that the compiler named: a tactic failed",
         "Not proved: the compiler names `{name}`: it has goals that its tactic doesn't prove.", {"name": "add"},
         "Not proved: the compiler names `add`: it has goals that its tactic doesn't prove.")
template("status.build-failed", STATUS, "A function in a crate whose build failed, the compiler naming none of it",
         "Not proved: crate `{crate}`'s build failed and the compiler named no function of it, so the failure belongs to the crate, not to `{name}`.",
         {"crate": ".", "name": "copy"},
         "Not proved: crate `.`'s build failed and the compiler named no function of it, so the failure belongs to the crate, not to `copy`.")
template("status.build-failed.named", STATUS, "A function in a crate whose build failed on an error that names it",
         "Not proved: crate `{crate}`'s build failed, and the compiler's error names `{name}` (`{code}`).",
         {"crate": ".", "name": "main", "code": "antt::Finding::MissingFieldsOfARecord"},
         "Not proved: crate `.`'s build failed, and the compiler's error names `main` (`antt::Finding::MissingFieldsOfARecord`).")
template("status.build-failed.other", STATUS, "A function in a crate whose build failed on an error that names another function",
         "Not proved: crate `{crate}`'s build failed; the compiler's error names {names}, not `{name}`, but a build proves its whole crate or nothing.",
         {"crate": ".", "names": "`main`", "name": "copy"},
         "Not proved: crate `.`'s build failed; the compiler's error names `main`, not `copy`, but a build proves its whole crate or nothing.")
template("status.trial-passed", STATUS, "A function that passed a trial only",
         "Trial passed only: `{name}` passed a trial, which is not a verdict.", {"name": "advance"},
         "Trial passed only: `advance` passed a trial, which is not a verdict.")
template("status.not-run", STATUS, "A function with no evidence",
         "Not run: `{name}` has no proof status, because {reason}.", {"name": "f", "reason": "its crate's rule has `proved = False`"},
         "Not run: `f` has no proof status, because its crate's rule has `proved = False`.")
# How a library crate's outcome in the ingested evidence reads as a status.
LIBRARY = {"verdict": "library-verdict", "failed": "library-failed", "built-below": "library-built", "not-in-record": "library-no-record", "no-build": "library-no-build"}
template("status.library-built", STATUS, "A library function whose crate the project's build proved on the way, with no verdict of its own",
         "Library: `{name}` is in Rattle's library crate `{crate}`, which was built as part of this build; no separate verdict captured.",
         {"name": "read", "crate": "std"}, "Library: `read` is in Rattle's library crate `std`, which was built as part of this build; no separate verdict captured.")
template("status.library-unproved", STATUS, "A library function in a module that the library's build file leaves out of its theorem",
         "Library: `{name}` is in a module that Rattle's library crate `{crate}` lists as `unproved`, so its theorem leaves it out.",
         {"name": "f", "crate": "std"}, "Library: `f` is in a module that Rattle's library crate `std` lists as `unproved`, so its theorem leaves it out.")
template("status.library-verdict", STATUS, "A library function whose crate has a verdict in the evidence",
         "Library: `{name}` is in Rattle's library crate `{crate}`, whose own verdict build succeeded.",
         {"name": "read", "crate": "std"}, "Library: `read` is in Rattle's library crate `std`, whose own verdict build succeeded.")
template("status.library-failed", STATUS, "A library function whose crate has no successful outcome in the evidence",
         "Library: `{name}` is in Rattle's library crate `{crate}`, whose own target in this build did not give a verdict.",
         {"name": "read", "crate": "std"}, "Library: `read` is in Rattle's library crate `std`, whose own target in this build did not give a verdict.")
template("status.library-no-record", STATUS, "A library function whose crate the build's record doesn't mention",
         "Library: `{name}` is in Rattle's library crate `{crate}`, which the captured build record does not mention.",
         {"name": "read", "crate": "std"}, "Library: `read` is in Rattle's library crate `std`, which the captured build record does not mention.")
template("status.library-no-build", STATUS, "A library function, with no evidence of a build",
         "Library: `{name}` is in Rattle's library crate `{crate}`; no build was captured, so rad2v knows its contract only.",
         {"name": "read", "crate": "std"}, "Library: `read` is in Rattle's library crate `std`; no build was captured, so rad2v knows its contract only.")
template("crate_status.library-built", STATUS, "A library crate that the project's build proved on the way",
         "Library crate `{name}` was built as part of this build; no separate verdict captured. The build's record lists its theorem file, `{theorem}`.",
         {"name": "std", "theorem": "library/std/std.tests.theorem"},
         "Library crate `std` was built as part of this build; no separate verdict captured. The build's record lists its theorem file, `library/std/std.tests.theorem`.")
template("crate_status.library-verdict", STATUS, "A library crate with a verdict of its own", "Library crate `{name}` has a verdict of its own in this evidence.",
         {"name": "std"}, "Library crate `std` has a verdict of its own in this evidence.")
template("crate_status.library-verdict.part", STATUS, "A library crate with a verdict of its own, whose rule leaves modules out",
         "Library crate `{name}` has a verdict of its own in this evidence, which leaves out the {count} module(s) that its rule lists as `unproved`: {modules}.",
         {"name": "alloc", "count": 1, "modules": "`vec-unproved`"},
         "Library crate `alloc` has a verdict of its own in this evidence, which leaves out the 1 module(s) that its rule lists as `unproved`: `vec-unproved`.")
template("crate_status.library-failed", STATUS, "A library crate whose own target gave no verdict", "Library crate `{name}` has no verdict: its own target in this build did not succeed, or its rule turns proofs off.",
         {"name": "std"}, "Library crate `std` has no verdict: its own target in this build did not succeed, or its rule turns proofs off.")
template("crate_status.library-no-record", STATUS, "A library crate that the build's record doesn't mention",
         "The captured build record does not mention library crate `{name}`: nothing captured says whether it is proved.",
         {"name": "std"}, "The captured build record does not mention library crate `std`: nothing captured says whether it is proved.")
template("crate_status.library-no-build", STATUS, "A library crate, with no evidence of a build", "No build was captured, so nothing says whether library crate `{name}` is proved.",
         {"name": "std"}, "No build was captured, so nothing says whether library crate `std` is proved.")
template("library.unproved", CONTRACT, "Modules that a library crate's own build file leaves out of its theorem",
         "The `BUILD.bazel` of library crate `{name}` lists {count} module(s) as `unproved`: {modules}.",
         {"name": "alloc", "count": 1, "modules": "`vec-unproved`"}, "The `BUILD.bazel` of library crate `alloc` lists 1 module(s) as `unproved`: `vec-unproved`.")
template("status.dependency", STATUS, "A function of a crate outside the project that the project depends on",
         "Dependency: `{name}` is in crate `{crate}`, outside this project; its status is that crate's.",
         {"name": "compress", "crate": "zip"}, "Dependency: `compress` is in crate `zip`, outside this project; its status is that crate's.")
template("evidence", STATUS, "The evidence line of a status",
         "Evidence: `{file}`{at}, sha256 `{sha}`{copy}, from `{command}`, exit {exit}.",
         {"file": "verdict/bep.json", "at": "", "sha": "6aaa3392c875", "copy": "", "command": "bazel build //:cat", "exit": 0},
         "Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build //:cat`, exit 0.")
template("evidence.none", STATUS, "A status with no evidence file, and why",
         "Evidence: none; {reason}.",
         {"reason": "library proof status is out of scope"},
         "Evidence: none; library proof status is out of scope.")
template("evidence.place", STATUS, "The compiler's place beside rad2v's line",
         "The compiler points at `{place}`; rad2v's line for `{name}` is `{file}:{line}`.",
         {"place": "src/main.rt:11", "name": "add", "file": "src/main.rt", "line": 10},
         "The compiler points at `src/main.rt:11`; rad2v's line for `add` is `src/main.rt:10`.")
template("named_error", STATUS, "A compiler error that names an item, and what rad2v makes of the name",
         "The compiler names `{name}` ({status}); rad2v reads the name as: {resolution}.",
         {"name": "global-extern-allocate", "status": "tactic-failed", "resolution": "generated by `#[global_allocator]`"},
         "The compiler names `global-extern-allocate` (tactic-failed); rad2v reads the name as: generated by `#[global_allocator]`.")

# Review prompts (derived), phrased as questions

template("prompt.D01", DERIVED, "D01: a public function with no clause",
         "`{subject}` is public and has no clause, of its own or from its trait: what does it promise its callers? (rule D01)",
         {"subject": "f"}, "`f` is public and has no clause, of its own or from its trait: what does it promise its callers? (rule D01)")
template("prompt.D02", DERIVED, "D02: a name in a contract with no definition found",
         "A contract names `{subject}`, and rad2v found no definition for it ({detail}): where is it defined? (rule D02)",
         {"subject": "specs.x", "detail": "missing, via specs"},
         "A contract names `specs.x`, and rad2v found no definition for it (missing, via specs): where is it defined? (rule D02)")
template("prompt.D03", DERIVED, "D03: a definition nothing uses",
         "Nothing uses the definition `{subject}`: no contract, proof or other definition. Is it still needed? (rule D03)",
         {"subject": "x"}, "Nothing uses the definition `x`: no contract, proof or other definition. Is it still needed? (rule D03)")
template("prompt.D04", DERIVED, "D04: a definition only proofs use (hidden by default)",
         "No contract reaches the definition `{subject}`; a proof or an unused definition does. Is it a lemma? (rule D04, hidden by default)",
         {"subject": "x"}, "No contract reaches the definition `x`; a proof or an unused definition does. Is it a lemma? (rule D04, hidden by default)")
template("prompt.D05", DERIVED, "D05: an answer that names no function",
         "The answer `{subject}` in `proofs/` {detail}, which names no function of the crate: what does it answer? (rule D05)",
         {"subject": "x-needs", "detail": "answers `x`"},
         "The answer `x-needs` in `proofs/` answers `x`, which names no function of the crate: what does it answer? (rule D05)")
template("prompt.D06", DERIVED, "D06: clauses with no answer and no default tactic (hidden by default)",
         "`{subject}` has clauses ({detail}) but no answer in `proofs/` and no default tactic: what proves its goals? (rule D06, hidden by default)",
         {"subject": "f", "detail": "clauses: ensures"},
         "`f` has clauses (clauses: ensures) but no answer in `proofs/` and no default tactic: what proves its goals? (rule D06, hidden by default)")
template("prompt.D07", DERIVED, "D07: a module exempt from proof",
         "The crate's rule lists `{subject}` in `unproved_tests`: why is it exempt from proof? (rule D07)",
         {"subject": "shapes"}, "The crate's rule lists `shapes` in `unproved_tests`: why is it exempt from proof? (rule D07)")
template("prompt.D08", DERIVED, "D08: a total crate with an unconfined main",
         "The crate is `#![total]` but its `main` is unconfined: which promise holds? (rule D08)", {"subject": "main"},
         "The crate is `#![total]` but its `main` is unconfined: which promise holds? (rule D08)")
template("prompt.none", DERIVED, "No review prompt for the project",
         "rad2v raises no review prompt that is shown by default for this project.", {},
         "rad2v raises no review prompt that is shown by default for this project.")
template("prompt.hidden", DERIVED, "Review prompts hidden by default",
         "{count} prompt(s) of rule {rule} are hidden by default: {why}", {"count": 2, "rule": "D04", "why": "they are mostly lemmas."},
         "2 prompt(s) of rule D04 are hidden by default: they are mostly lemmas.")

# Model wording (A3): what replaces a rejected sentence

template("model.replaced", DERIVED, "A model sentence that the contradiction lint rejected",
         "[The model's sentence was rejected by lint rule {rule}; the template reads:] {fallback}",
         {"rule": "L1", "fallback": "It may run forever."},
         "[The model's sentence was rejected by lint rule L1; the template reads:] It may run forever.")


# P3: the control skeleton, values and data flow (derived from the body's source text)

template("control.call", DERIVED, "A call site with its guard and how its result is used",
         "`{caller}` calls {callee} {when}{checked}.",
         {"caller": "copy", "callee": "`io::read(INPUT, &mut buffer)`", "when": "in each iteration of `loop`",
          "checked": "; `?` ends `copy` with its error"},
         "`copy` calls `io::read(INPUT, &mut buffer)` in each iteration of `loop`; `?` ends `copy` with its error.")
template("control.end", DERIVED, "A way the function ends: the value and the guard that leads to it",
         "`{name}` ends with {value} {when}.", {"name": "copy", "value": "`Ok(())`", "when": "when `count == 0`"},
         "`copy` ends with `Ok(())` when `count == 0`.")
template("control.loop", DERIVED, "A loop and its exits",
         "`{name}` repeats `{head}`{condition}; it leaves the loop {exits}.",
         {"name": "copy", "head": "loop", "condition": ", which has no condition", "exits": "only by `return Ok(())` and 2 `?`"},
         "`copy` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(())` and 2 `?`.")
template("control.loop.no_exit", DERIVED, "A loop with no exit",
         "`{name}` repeats `{head}`, which has no condition, `break`, `return` or `?`: it leaves only by a panic or never.",
         {"name": "serve", "head": "loop"},
         "`serve` repeats `loop`, which has no condition, `break`, `return` or `?`: it leaves only by a panic or never.")
template("control.only_ends", DERIVED, "The ends of a function are all listed",
         "The body of `{name}` has no other end: {count} in all, each listed above; a call in it may still panic or never return.", {"name": "copy", "count": 3},
         "The body of `copy` has no other end: 3 in all, each listed above; a call in it may still panic or never return.")
template("control.only_ends.no_call", DERIVED, "The ends of a function that calls nothing are all listed",
         "The body of `{name}` has no other end: {count} in all, each listed above.", {"name": "status_of", "count": 7},
         "The body of `status_of` has no other end: 7 in all, each listed above.")
template("control.only_ends.operator", DERIVED, "The ends of a function that calls nothing are all listed, and an operator may panic",
         "The body of `{name}` has no other end: {count} in all, each listed above; an index or arithmetic in it may still panic.", {"name": "pick", "count": 1},
         "The body of `pick` has no other end: 1 in all, each listed above; an index or arithmetic in it may still panic.")
template("control.opaque", DERIVED, "A statement rad2v could not read soundly",
         "rad2v could not read this statement of `{name}` soundly ({why}), so it is kept as text: `{text}`.",
         {"name": "f", "why": "expected `;`, found `$`", "text": "let a = linux::$set(s);"},
         "rad2v could not read this statement of `f` soundly (expected `;`, found `$`), so it is kept as text: `let a = linux::$set(s);`.")
template("flow.result", DERIVED, "A variable bound to a call's result, and where it is used",
         "`{var}` is the result of `{call}`, known only at run time{uses}.",
         {"var": "count", "call": "io::read(INPUT, &mut buffer)?", "uses": "; it is used in the condition `count == 0`"},
         "`count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`.")
template("flow.literal", DERIVED, "A variable bound to a literal",
         "`{var}` starts as `{value}`{words}{uses}.",
         {"var": "buffer", "value": "[0; 4096]", "words": " (an array of 4096 copies of `0`)", "uses": ""},
         "`buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`).")
template("flow.other", DERIVED, "A variable bound to another expression, a variable or a pattern",
         "`{var}` is bound to `{value}`{uses}.", {"var": "x", "value": "a + b", "uses": ""}, "`x` is bound to `a + b`.")
template("flow.parameter", DERIVED, "A parameter and where it is used",
         "`{var}` is a parameter{uses}.", {"var": "bytes", "uses": "; it is used in the condition `bytes.len() > 0`"},
         "`bytes` is a parameter; it is used in the condition `bytes.len() > 0`.")
template("flow.assign", DERIVED, "An assignment and what it reads",
         "`{target}` is set to `{value}`{reads}{loop}.",
         {"target": "bytes", "value": "bytes.split_at(written).1", "reads": ", which reads `bytes` and `written`",
          "loop": "; `bytes` is in the condition of `while bytes.len() > 0`"},
         "`bytes` is set to `bytes.split_at(written).1`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`.")
template("value.constant", DERIVED, "A constant resolved to its literal value",
         "`{name}` is `{value}` (`{file}:{line}`).", {"name": "INPUT", "value": "0", "file": "src/main.rt", "line": 10},
         "`INPUT` is `0` (`src/main.rt:10`).")
template("value.unresolved", DERIVED, "A constant whose value is not a literal",
         "`{name}` is `{text}` (`{file}:{line}`), which rad2v does not compute.",
         {"name": "LIMIT", "text": "1 << 20", "file": "src/lib.rt", "line": 3},
         "`LIMIT` is `1 << 20` (`src/lib.rt:3`), which rad2v does not compute.")
template("callee.contract", CONTRACT, "What a callee's contract says of a call, with its parameters bound to the arguments",
         "The contract of {owner}`{callee}` says, {kind}: {words}{bindings}.",
         {"owner": "the library's ", "callee": "io::read", "kind": "after each system call",
          "words": "`specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`", "bindings": ", with `file` = `INPUT` = `0`"},
         "The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0`.")
template("callee.same_value", DERIVED, "An argument whose value is that of a constant in the callee's file",
         "`{value}` is the value of `{const}` in the callee's file (`{file}:{line}`).",
         {"value": "0", "const": "STANDARD_INPUT", "file": "@rattle/rattle/library/std/src/io.rt", "line": 72},
         "`0` is the value of `STANDARD_INPUT` in the callee's file (`@rattle/rattle/library/std/src/io.rt:72`).")

# P3: features, findings and the top-down story

template("feature.body", CONTRACT, "A clause whose body a content template words",
         "{lead}{words}.", {"lead": "When it returns: ", "words": "on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds"},
         "When it returns: on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds.")
template("feature.author", COMMENT, "A feature worded by the author's comment",
         '{lead}"{text}" (author\'s words, on `{target}`).',
         {"lead": "After each system call: ", "text": "The output is a prefix of the input, and at most one buffer behind.", "target": "Copying"},
         'After each system call: "The output is a prefix of the input, and at most one buffer behind." (author\'s words, on `Copying`).')
template("feature.original", CONTRACT, "A feature shown as its original text",
         "{lead}`{text}` (original).", {"lead": "It needs: ", "text": "specs.MayStart first size"},
         "It needs: `specs.MayStart first size` (original).")
template("feature.unfolded", CONTRACT, "A clause that applies a project definition, worded through the definition's body",
         "{lead}{words} (`{name}` unfolded once).",
         {"lead": "When it returns: ", "words": "either the result is `0`, and `IsDone calls` holds, or the result is `1`, and `HasFailed calls` holds", "name": "Exits"},
         "When it returns: either the result is `0`, and `IsDone calls` holds, or the result is `1`, and `HasFailed calls` holds (`Exits` unfolded once).")
template("finding.author_only", DERIVED, "A feature that only the author's comment states",
         "Stated by the author, not backed by a contract: `{target}` has no clause and no code fact beside this comment.",
         {"target": "level"}, "Stated by the author, not backed by a contract: `level` has no clause and no code fact beside this comment.")
template('workspace.size', DERIVED, 'Counts of a workspace of several crates',
         '`{title}` is a workspace of {crates} crates: {programs} program(s) and {libraries} library crate(s), with {functions} functions, not counting closures and what macros expand to.', {'title': 'zlib', 'crates': 21, 'programs': 6, 'libraries': 15, 'functions': 300},
         '`zlib` is a workspace of 21 crates: 6 program(s) and 15 library crate(s), with 300 functions, not counting closures and what macros expand to.')
template('workspace.crate', DERIVED, 'A crate of the workspace, and which others it uses, from its `BUILD.bazel`',
         'Crate `{crate}` is a {kind}; it uses {uses}.', {'crate': 'compress', 'kind': 'program', 'uses': '`cli`, `zip`'},
         'Crate `compress` is a program; it uses `cli`, `zip`.')
template('workspace.no_words', DERIVED, 'A crate whose authors say nothing at the top of its root file',
         'Its root file has no comment on what it is for.', {},
         'Its root file has no comment on what it is for.')
template('workspace.proof', STATUS, "How many of a workspace's crates have a verdict, and what its functions call outside it that has none",
         "Proof: of this workspace's {total} crates, {proved} {have} a verdict and {without}.{outside}",
         {'total': 11, 'proved': 9, 'have': 'have', 'without': '2 do not (2 not run: `a`, `b`)', 'outside': ''},
         "Proof: of this workspace's 11 crates, 9 have a verdict and 2 do not (2 not run: `a`, `b`).")
template('workspace.proof.outside', STATUS, 'Crates outside the project that its functions call, with no verdict captured, each with the count of its callers',
         ' By the calls that rad2v resolved, {who} also use code outside this project with no verdict captured: {crates}.', {'who': 'its functions', 'crates': "crate `adler2` (from 1 function); Rattle's library crate `std` (from 4 functions), built as part of this build"},
         " By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: crate `adler2` (from 1 function); Rattle's library crate `std` (from 4 functions), built as part of this build.")
template('outside.crate', STATUS, 'A crate outside the project that functions of the project call, and its status there',
         "{count} function(s) of this project call {names} in {where} `{crate}`, outside it. {status}",
         {'count': 1, 'names': '`adler32`', 'where': 'crate', 'crate': 'adler2', 'status': 'Not run: no verdict build was captured for crate `adler2`.'},
         '1 function(s) of this project call `adler32` in crate `adler2`, outside it. Not run: no verdict build was captured for crate `adler2`.')
template('outside.library.library-built', STATUS, "Headline: library crates that the project's build built on the way", ', built as part of this build', {}, ', built as part of this build')
template('outside.library.library-failed', STATUS, 'Headline: library crates whose own target gave no verdict', ', a target of this build that gave none', {}, ', a target of this build that gave none')
template('outside.library.library-no-record', STATUS, "Headline: library crates that the build's record doesn't mention", ", which the build's record does not mention", {}, ", which the build's record does not mention")
template('outside.library.library-no-build', STATUS, 'Headline: library crates, with no evidence of a build', ', with no build captured', {}, ', with no build captured')
template('workspace.proof.outside.proved', STATUS, 'Crates outside the project that its functions call, with a verdict in the evidence',
         ' {lead}, {who} also use code outside this project that has a verdict of its own in this evidence: {crates}.', {'lead': 'By the calls that rad2v resolved', 'who': 'its functions', 'crates': "crate `adler2` (1 function); Rattle's library crate `std` (4 functions)"},
         " By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: crate `adler2` (1 function); Rattle's library crate `std` (4 functions).")
template('outside.left_out', STATUS, "Headline: a library crate whose verdict leaves out modules that the project's functions call",
         "{names} of Rattle's library crate `{crate}` ({count} function{s}), in a module that its verdict leaves out", {'names': '`f`', 'crate': 'alloc', 'count': 1, 's': ''},
         "`f` of Rattle's library crate `alloc` (1 function), in a module that its verdict leaves out")
template('workspace.proof.proved', STATUS, "One crate's line at the top of a workspace's Proof section",
         'proved; the verdict build covers {covered} of its {total} functions.', {'covered': 3, 'total': 3},
         'proved; the verdict build covers 3 of its 3 functions.')
template('workspace.proof.other', STATUS, "One crate's line at the top of a workspace's Proof section, without a verdict",
         'not proved: the outcome of its build is `{outcome}`.', {'outcome': 'not-run'},
         'not proved: the outcome of its build is `not-run`.')
template('workspace.calls', DERIVED, "Where the calls of a workspace's own functions lead",
         "rad2v read {count} calls in the workspace's own functions, besides {macros} macro(s) and {built} value(s) built by a constructor: {split}.", {'count': 10, 'macros': 2, 'built': 3, 'split': "7 inside one crate; 3 to Rattle's library"},
         "rad2v read 10 calls in the workspace's own functions, besides 2 macro(s) and 3 value(s) built by a constructor: 7 inside one crate; 3 to Rattle's library.")
template('workspace.main', DERIVED, 'A program of the workspace, and the crates that its process goes through',
         'Program `{crate}`: its process goes through {count} function(s) in crates {path}{more}. {ends}.', {'crate': 'compress', 'count': 12, 'path': '`compress` → `cli`', 'more': '; 7 of their calls lead to nothing that rad2v resolved, so there may be more', 'ends': 'It may never end'},
         'Program `compress`: its process goes through 12 function(s) in crates `compress` → `cli`; 7 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end.')
template('workspace.public', DERIVED, "The public functions of a workspace's library crates",
         'Other code can start at {count} public function(s) of the library crates {crates}; each is a process of its own.', {'count': 30, 'crates': '`zip`, `format`'},
         'Other code can start at 30 public function(s) of the library crates `zip`, `format`; each is a process of its own.')
template('workspace.goes_on', DERIVED, 'Where a process leaves a crate',
         "From `{name}` the process goes on in crate `{crate}`, at {names}; that crate's part tells the inside.", {'name': 'main', 'crate': 'zip', 'names': '`compress`'},
         "From `main` the process goes on in crate `zip`, at `compress`; that crate's part tells the inside.")
template("workspace.loose", DERIVED, "Source files in the workspace that no build rule has",
         "{count} source file(s) belong to no Rattle crate, so no build here checks them, and this story leaves them out: {files}.",
         {"count": 1, "files": "`drivers/other.rs`"},
         "1 source file(s) belong to no Rattle crate, so no build here checks them, and this story leaves them out: `drivers/other.rs`.")
template("workspace.no_promise", DERIVED, "Functions that a program calls in another crate, with no `ensures` clause",
         "Without an `ensures` clause: {names}.", {"names": "`cli: read_input`"}, "Without an `ensures` clause: `cli: read_input`.")
template('workspace.empty', DERIVED, 'A crate with no function to tell',
         '`{crate}`: it has no function outside its tests and proofs.', {'crate': 'lemmas'},
         '`lemmas`: it has no function outside its tests and proofs.')
template('workspace.sections', DERIVED, "The section headings of the project's README, in order",
         "Its README (`{file}`) has {count} section(s). Each opens to its authors' own text, whole.", {'file': 'README.md', 'count': 9},
         "Its README (`README.md`) has 9 section(s). Each opens to its authors' own text, whole.")
template('workspace.section', DERIVED, "One section of the project's README, quoted whole under its heading",
         "The section \"{heading}\" of `{file}`, lines {line} to {end}, word for word (author's words):", {'heading': 'What is Trusted', 'file': 'README.md', 'line': 280, 'end': 283},
         "The section \"What is Trusted\" of `README.md`, lines 280 to 283, word for word (author's words):")
template('workspace.variant', DERIVED, 'Which of several crates the programs use, chosen in a build file',
         "{users} use{s} `{alias}`, a name in the build file (`{place}`) for one of {count} crates: {choices}. Its default is `{chosen}`, and that is the one in this story.",
         {'users': 'Crate `zip`', 's': 's', 'alias': '//examples/zlib:codec', 'place': 'BUILD.bazel:27', 'count': 2, 'choices': '`variants/assembly`, `variants/faster`', 'chosen': 'variants/faster'},
         "Crate `zip` uses `//examples/zlib:codec`, a name in the build file (`BUILD.bazel:27`) for one of 2 crates: `variants/assembly`, `variants/faster`. "
         "Its default is `variants/faster`, and that is the one in this story.")
template('workspace.same_contract', DERIVED, 'Crates that a build chooses between, whose public functions have the same clauses on the same definitions',
         'These {count} crates state the same contract: in each, {functions} {have} the same clauses, word for word, and the clauses use the same definitions ({definitions}).',
         {'count': 2, 'functions': '`deflate`', 'have': 'has', 'definitions': '`Deflated`'},
         'These 2 crates state the same contract: in each, `deflate` has the same clauses, word for word, and the clauses use the same definitions (`Deflated`).')
template('workspace.other_contract', DERIVED, 'Crates that a build chooses between, whose contracts differ',
         'These {count} crates do not state the same contract: {differences}.',
         {'count': 2, 'differences': "`fast`'s `inflate` differs from `slow`'s"}, "These 2 crates do not state the same contract: `fast`'s `inflate` differs from `slow`'s.")
template('workspace.contract_differs', DERIVED, "One difference between two crates' contracts", "`{crate}`'s `{name}` differs from `{chosen}`'s",
         {'crate': 'fast', 'name': 'inflate', 'chosen': 'slow'}, "`fast`'s `inflate` differs from `slow`'s")
template('workspace.runs', CONTRACT, 'Whether a promising function ends and panics, in the first view', '`{name}` of `{crate}` {ends}, and {panics}.{made}',
         {'name': 'compile', 'crate': 'exprc', 'ends': 'ends on every run', 'panics': 'never panics', 'made': ' It is made of `link`.'},
         '`compile` of `exprc` ends on every run, and never panics. It is made of `link`.')
template('workspace.runs.made', CONTRACT, 'The project functions that a promising function calls', ' It is made of {parts}.', {'parts': '`link`'}, ' It is made of `link`.')
template('theorem.given', CONTRACT, "What a promise's definition is applied to", 'Here {given}.',
         {'given': '`executable` is `result`, and `text` is `twin.interpret expr`'}, 'Here `executable` is `result`, and `text` is `twin.interpret expr`.')
template('theorem.returns', CONTRACT, 'A value in a promise, which another function returns by its own contract',
         '`{name}` is what the function `{function}` returns{through}, by its contract{comment}.',
         {'name': 'twin.interpret', 'function': 'interpret', 'through': '', 'comment': ' ("What a compiled program should print.", author\'s words)'},
         '`twin.interpret` is what the function `interpret` returns, by its contract ("What a compiled program should print.", author\'s words).')
template('theorem.defined', CONTRACT, 'How a value in a promise is defined, by its one equation',
         'By definition, `{value}` is `{body}`{comments}.', {'value': 'interpret e', 'body': 'line (eval e)', 'comments': ', where `line` is "The number, and a line feed." (author\'s words)'},
         'By definition, `interpret e` is `line (eval e)`, where `line` is "The number, and a line feed." (author\'s words).')
template('workspace.alias', DERIVED, 'A build alias that stands for one of several crates',
         "`{alias}` is an alias for one of {count} crates, chosen when building; rad2v follows the build file's default, `{chosen}`.", {'alias': '//examples/zlib:codec', 'count': 3, 'chosen': 'variants/faster'},
         "`//examples/zlib:codec` is an alias for one of 3 crates, chosen when building; rad2v follows the build file's default, `variants/faster`.")
template("topdown.processes", DERIVED, "The processes of the system",
         "To do that it has {count} process(es): {list}.", {"count": 1, "list": "`main`"},
         "To do that it has 1 process(es): `main`.")
template("topdown.after_unsure", DERIVED, "After a step that follows an ambiguous call in the same function",
         "(This step comes after an ambiguous call, which may lead somewhere this story doesn't show.)", {},
         "(This step comes after an ambiguous call, which may lead somewhere this story doesn't show.)")
template("topdown.made_of", DERIVED, "The project functions a part calls directly",
         "`{name}` is made of {parts}.", {"name": "copy", "parts": "`write_all`"}, "`copy` is made of `write_all`.")
template("part.summary", DERIVED, "A part without a comment: its top-level calls and the values it ends with",
         "`{name}` calls {calls}, and ends with {ends}.", {"name": "main", "calls": "`copy`", "ends": "`0` or `1`"},
         "`main` calls `copy`, and ends with `0` or `1`.")
template("topdown.may", DERIVED, "What a part may do, and its status, in one line",
         "`{name}` {panics}, {ends}, its IO is {io}; status `{status}` ({grain}).",
         {"name": "copy", "panics": "never panics", "ends": "may not end", "io": "confined", "status": "verdict", "grain": "crate"},
         "`copy` never panics, may not end, its IO is confined; status `verdict` (crate).")
template("topdown.called_by", DERIVED, "Who calls a part, and when",
         "`{name}` is called by `{caller}` {when}.", {"name": "write_all", "caller": "copy", "when": "in each iteration of `loop`"},
         "`write_all` is called by `copy` in each iteration of `loop`.")

# P6: the Proof tab in plain English

template("proof.checked", STATUS, "Block 1: a crate whose verdict build succeeded",
         "Rattle's compiler checked crate `{crate}`'s functions against their contracts and accepted the proof: {count} of {total} are proved.",
         {"crate": ".", "count": 3, "total": 3},
         "Rattle's compiler checked crate `.`'s functions against their contracts and accepted the proof: 3 of 3 are proved.")
template("proof.unproved_crate", STATUS, "Block 1: a crate that built but whose rule turns proofs off",
         "Crate `{crate}` was built without checking its contracts (`proved = False` in its build rule), so nothing in it is proved.",
         {"crate": "demo"}, "Crate `demo` was built without checking its contracts (`proved = False` in its build rule), so nothing in it is proved.")
template("proof.trial", STATUS, "Block 1: functions that passed a trial only",
         "A trial run accepted {names}; a trial isn't a verdict, so it proves nothing by itself.", {"names": "`advance`"},
         "A trial run accepted `advance`; a trial isn't a verdict, so it proves nothing by itself.")
template("proof.failed", STATUS, "Block 1: a crate whose verdict build failed",
         "Rattle's compiler checked crate `{crate}` against its contracts and rejected it, so its {count} function(s) are not proved.",
         {"crate": ".", "count": 3}, "Rattle's compiler checked crate `.` against its contracts and rejected it, so its 3 function(s) are not proved.")
template("proof.failed.elsewhere", STATUS, "Block 1: a failed build with no error line of this crate's",
         "The build's output has no error line about this crate: {detail}.", {"detail": "a dependency failed: //lib:lib"},
         "The build's output has no error line about this crate: a dependency failed: //lib:lib.")
template("proof.more_errors", STATUS, "Block 1: errors past the first five",
         "The build printed {count} more error(s); the fact index lists them.", {"count": 2},
         "The build printed 2 more error(s); the fact index lists them.")
template("diagnostic.Unanswered", STATUS, "An error of the kind `prover::Error::Unanswered`",
         "The proof of `{name}` is incomplete: something it has to show has no answer in `proofs/` (`{code}`).",
         {"name": "copy", "code": "prover::Error::Unanswered"},
         "The proof of `copy` is incomplete: something it has to show has no answer in `proofs/` (`prover::Error::Unanswered`).")
template("diagnostic.TacticFailed", STATUS, "An error of the kind `prover::Error::TacticFailed`",
         "The automatic proof of `{name}` failed: its tactic leaves something unproved (`{code}`).",
         {"name": "copy", "code": "prover::Error::TacticFailed"},
         "The automatic proof of `copy` failed: its tactic leaves something unproved (`prover::Error::TacticFailed`).")
template("diagnostic.described", STATUS, "An error whose kind the compiler's source describes in a comment",
         "The compiler stopped at an error{about}. Its source describes this kind of error (`{code}`) so: \"{doc}.\"",
         {"about": " about `main`", "code": "antt::Finding::MissingFieldsOfARecord", "doc": "A record value at a declared record lacks fields"},
         "The compiler stopped at an error about `main`. Its source describes this kind of error (`antt::Finding::MissingFieldsOfARecord`) so: "
         "\"A record value at a declared record lacks fields.\"")
template("diagnostic.named", STATUS, "An error whose kind has a name and no description",
         "The compiler stopped at an error{about}, of the kind it calls \"{words}\" (`{code}`).",
         {"about": "", "words": "unsatisfied bound", "code": "typeck::Error::UnsatisfiedBound"},
         "The compiler stopped at an error, of the kind it calls \"unsatisfied bound\" (`typeck::Error::UnsatisfiedBound`).")
template("diagnostic.unclassified", STATUS, "An error line that no pattern of the catalog fits, or that several fit",
         "The compiler stopped at an error{about}, and rad2v does not know its kind.", {"about": ""},
         "The compiler stopped at an error, and rad2v does not know its kind.")
template("proof.row.proved", STATUS, "Block 2: what is proved of a function in a proved crate",
         "Proved: {said}", {"said": "It never panics."}, "Proved: It never panics.")
template("proof.row.assumed", STATUS, "Block 2: a function whose contract the verdict assumes",
         "Assumed, not proved: the proof takes this contract as true. {said}", {"said": "It never panics."},
         "Assumed, not proved: the proof takes this contract as true. It never panics.")
template("proof.why.trial", STATUS, "Why not proved: a trial only", "it passed a trial only, which isn't a verdict", {},
         "it passed a trial only, which isn't a verdict")
template("proof.why.not_run", STATUS, "Why not proved: nothing checked it", "nothing checked it, because {reason}", {"reason": "no evidence folder was given"},
         "nothing checked it, because no evidence folder was given")
template("proof.row.not_proved", STATUS, "Block 2: a function that isn't proved, and what its contract states",
         "Not proved{why}. Its contract states: {said}", {"why": ": the compiler's error names this function", "said": "It never panics."},
         "Not proved: the compiler's error names this function. Its contract states: It never panics.")
template("proof.why.named", STATUS, "Why not proved: the compiler named it", ": the compiler's error names this function", {},
         ": the compiler's error names this function")
template("proof.gap.none", DERIVED, "Not claimed: no gap on the axes", "nothing, of the four points that rad2v checks", {},
         "nothing, of the four points that rad2v checks")
template("proof.row.above", DERIVED, "Block 2: a function of which only the shared lines above the table speak",
         "what the lines above say of it, and no more.", {}, "what the lines above say of it, and no more.")
template("proof.default", CONTRACT, "Block 2: a function with no clause of its own",
         "It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own.", {},
         "It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own.")
template("proof.shared", STATUS, "Block 2: what several functions of a crate share, said once above the table",
         "{who}{how}: {said}", {"who": "All 3 functions", "how": "", "said": "It never panics."}, "All 3 functions: It never panics.")
template("proof.shared.stated", STATUS, "Block 2: the word for a shared line that isn't proved", " (stated, not proved)", {}, " (stated, not proved)")
template("proof.shared.assumed", STATUS, "Block 2: the word for a shared line that is assumed", " (assumed, not proved)", {}, " (assumed, not proved)")
template("proof.author", COMMENT, "A definition's name in a clause, worded by the author's comment on it",
         '"{text}" (author\'s words, on `{name}`{given})', {"text": "The output is a prefix of the input.", "name": "Copying", "given": ""},
         '"The output is a prefix of the input." (author\'s words, on `Copying`)')
template("proof.author.again", COMMENT, "A definition's name in a row that quoted its author's comment already",
         "the same of `{name}`{given}", {"name": "Behind", "given": ", with `waiting` = `[]`"}, "the same of `Behind`, with `waiting` = `[]`")
template("proof.unfolded", CONTRACT, "A definition's name in a clause, worded by its body",
         "{words} (from `{name}`)", {"words": "`get_elem? list index` is `some x`", "name": "IsAt"}, "`get_elem? list index` is `some x` (from `IsAt`)")
template("proof.no_words", CONTRACT, "A definition's name in a clause that has neither a template nor a comment",
         "`{text}` (no plain wording yet)", {"text": "specs.HasFailed io.new"}, "`specs.HasFailed io.new` (no plain wording yet)")
template("proof.note.none", CONTRACT, "A value's definition with neither a template nor a comment", "`{name}`: no plain wording yet", {"name": "sum"},
         "`sum`: no plain wording yet")
template("proof.note.author", COMMENT, "A value's definition, by the author's comment on it", "`{name}`: \"{text}\", author's words",
         {"name": "decode", "text": "Reads a stream."}, "`decode`: \"Reads a stream.\", author's words")
template("proof.note.twin", CONTRACT, "A value that a function's contract says it returns", "`{name}`: what the function `{function}` returns{through}, by its contract",
         {"name": "decode", "function": "zlib::decode", "through": ""}, "`decode`: what the function `zlib::decode` returns, by its contract")
template("proof.note.twin.through", CONTRACT, "How a contract reads the returned value", ", read as `{value} result`", {"value": "word"}, ", read as `word result`")
template("proof.note.twin.author", COMMENT, "The author's comment on that function", ", of which its author says \"{text}\"", {"text": "What a compiled program should print."},
         ", of which its author says \"What a compiled program should print.\"")
template("proof.note.twin.self", CONTRACT, "A value that this function's own contract says it returns", "`{name}`: the name that contracts use for what this function returns",
         {"name": "decode"}, "`decode`: the name that contracts use for what this function returns")
template("proof.note.truth", CONTRACT, "A truth value's definition, by its body", "`{application}` is true when {words}",
         {"application": "is_complete ls", "words": "`used ls` equals `2 ^ 15`"}, "`is_complete ls` is true when `used ls` equals `2 ^ 15`")
template("proof.note.long", CONTRACT, "A definition whose words are too long for the sentence", "`{text}` says: {words}.",
         {"text": "Reads input b 64", "words": "all of these hold: (`few`) `b.count` is less than `64`"}, "`Reads input b 64` says: all of these hold: (`few`) `b.count` is less than `64`.")
template("proof.unfolded.below", CONTRACT, "In the sentence, for a definition whose words follow under the row", "`{text}` holds (words below)",
         {"text": "Reads input b 64"}, "`Reads input b 64` holds (words below)")
template("proof.note.words", CONTRACT, "A definition that another one is applied to, by its body", "`{name}` says: {words}.",
         {"name": "Compresses", "words": "`take 1 stream` is `[ 0x78 ]`"}, "`Compresses` says: `take 1 stream` is `[ 0x78 ]`.")
template("proof.missing_item", STATUS, "Block 1: the item that a failed build's error names, and the steps whose names hold a word of it, side by side",
         "Two facts, side by side. The missing item is named `{missing}`. {steps}",
         {"missing": "abort-allowed", "steps": "`main` calls `abort()` at `src/main.rt:52`, when `failed`."},
         "Two facts, side by side. The missing item is named `abort-allowed`. `main` calls `abort()` at `src/main.rt:52`, when `failed`.")
template("proof.missing_item.step", STATUS, "Block 1: a step whose callee's name is in the missing item's name", "`{name}` calls `{call}` at `{place}`, {when}.",
         {"name": "main", "call": "abort()", "place": "src/main.rt:52", "when": "when `failed`"}, "`main` calls `abort()` at `src/main.rt:52`, when `failed`.")
template("proof.missing_item.keyword", STATUS, "Block 1: a step whose keyword is in the missing item's name", "`{name}` has a `{word}` at `{place}`.",
         {"name": "main", "word": "loop", "place": "src/main.rt:52"}, "`main` has a `loop` at `src/main.rt:52`.")
template("proof.missing_item.none", STATUS, "Block 1: no step's name is in the missing item's name", "No call or keyword of `{name}` has a word of that name.",
         {"name": "main"}, "No call or keyword of `main` has a word of that name.")
template("proof.caveats.quote", TOOLCHAIN, "What Rattle's authors say about its guarantees: one sentence of theirs", '"{text}" (`{file}:{line}`)',
         {"text": "Tested, not proved.", "file": "README.md", "line": 3}, '"Tested, not proved." (`README.md:3`)')
template("proof.never_panics", DERIVED, "Block 2: panics axis `never`", "It never panics.", {}, "It never panics.")
template("proof.ends", DERIVED, "Block 2: ends axis `always`", "It always ends.", {}, "It always ends.")
template("proof.confined", DERIVED, "Block 2: IO confined", "It does no IO beyond its contract.", {},
         "It does no IO beyond its contract.")
template("proof.gap.ends", DERIVED, "Not claimed: ends axis `may`", "that it ends", {}, "that it ends")
template("proof.gap.ends_if", DERIVED, "Not claimed: ends axis `conditional`", "that it ends when its `total_if` condition doesn't hold", {},
         "that it ends when its `total_if` condition doesn't hold")
template("proof.gap.panics", DERIVED, "Not claimed: panics axis `may`", "that it doesn't panic", {}, "that it doesn't panic")
template("proof.gap.panics_if", DERIVED, "Not claimed: panics axis `conditional`", "that it doesn't panic when its `panics_only_if` condition holds", {},
         "that it doesn't panic when its `panics_only_if` condition holds")
template("proof.gap.nothing", DERIVED, "Not claimed: claim axis `none`", "anything: no build proves it", {}, "anything: no build proves it")
template("proof.gap.result", DERIVED, "Not claimed: claim axis `safe`", "anything about its result", {}, "anything about its result")
template("proof.gap.io", DERIVED, "Not claimed: IO unconfined", "what IO it does (it may exit and do any IO)", {}, "what IO it does (it may exit and do any IO)")
template("proof.authors_words", DERIVED, "Block 2: author's words in the table",
         "The compiler checked the definitions, not the author's words quoted here.", {},
         "The compiler checked the definitions, not the author's words quoted here.")
template("proof.evidence", STATUS, "The evidence of a crate, once",
         "Command: `{command}`. Exit status: {exit}. Captured in: {files}.",
         {"command": "bazel build //:cat", "exit": 0, "files": "`verdict/bep.json` (sha256 `6aaa3392c875`)"},
         "Command: `bazel build //:cat`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `6aaa3392c875`).")
template("proof.library", STATUS, "Block 3: the library functions that the crate calls",
         "It uses the contracts of {least}{count} library function(s): {names}. {status}",
         {"least": "at least ", "count": 2, "names": "`io::read`, `io::write`", "status": "Their crate `std` was built as part of this build; no separate verdict captured."},
         "It uses the contracts of at least 2 library function(s): `io::read`, `io::write`. Their crate `std` was built as part of this build; no separate verdict captured.")
template("proof.dependency.verdict", STATUS, "Block 3: functions of crates outside the project, whose own verdict build succeeded",
         "It uses the contracts of {least}{count} function(s) of {crates}, outside this project, each proved by the verdict build of its own crate: {names}.",
         {"least": "", "count": 2, "crates": "`zip`", "names": "`compress`, `compress_bound`"},
         "It uses the contracts of 2 function(s) of `zip`, outside this project, each proved by the verdict build of its own crate: `compress`, `compress_bound`.")
template("proof.dependency.other", STATUS, "Block 3: functions of crates outside the project, with no verdict captured",
         "It uses the contracts of {least}{count} function(s) of {crates}, outside this project, for which no successful verdict build was captured: {names}.",
         {"least": "", "count": 1, "crates": "`adler2`", "names": "`adler32`"},
         "It uses the contracts of 1 function(s) of `adler2`, outside this project, for which no successful verdict build was captured: `adler32`.")
template("proof.library.library-built", STATUS, "Block 3: library crates that this build proved on the way", "Their {crates} built as part of this build; no separate verdict captured.",
         {"crates": "crate `std` was"}, "Their crate `std` was built as part of this build; no separate verdict captured.")
template("proof.library.library-verdict", STATUS, "Block 3: library crates with a verdict", "Their {crates} proved by {verdict} own.",
         {"crates": "crate `std` was", "verdict": "a verdict of its"}, "Their crate `std` was proved by a verdict of its own.")
template("proof.library.library-failed", STATUS, "Block 3: library crates whose own target gave no verdict", "Their {crates} a target of this build and got no verdict.",
         {"crates": "crate `std` was"}, "Their crate `std` was a target of this build and got no verdict.")
template("proof.library.library-no-record", STATUS, "Block 3: library crates that the build's record doesn't mention",
         "The captured build record does not mention their {crates}, so nothing captured says whether they are proved.",
         {"crates": "crate `std`"}, "The captured build record does not mention their crate `std`, so nothing captured says whether they are proved.")
template("proof.library.library-no-build", STATUS, "Block 3: library crates, with no evidence of a build", "No build was captured, so nothing says whether those contracts are proved.",
         {}, "No build was captured, so nothing says whether those contracts are proved.")
template("proof.library.unproved_call", STATUS, "Block 3: library functions that the crate calls in a module left out of the library's theorem",
         "Of these, {names} is in a module that the library itself lists as `unproved`.", {"names": "`vec::f`"},
         "Of these, `vec::f` is in a module that the library itself lists as `unproved`.")
template("proof.assumed", STATUS, "Block 3: the axioms that the build listed",
         "It takes {count} contract(s) as true without proof, by the build's own list of axioms: {names}.",
         {"count": 1, "names": "`numbers::quotient`"}, "It takes 1 contract(s) as true without proof, by the build's own list of axioms: `numbers::quotient`.")
template("proof.assumed_here", STATUS, "Block 3: functions of this crate that another crate's verdict assumes",
         "A verdict that uses this crate takes these contracts as true without proof: {names}.", {"names": "`quotient`"},
         "A verdict that uses this crate takes these contracts as true without proof: `quotient`.")
template("proof.no_axioms", DERIVED, "Block 3: no list of axioms in the evidence",
         "No list of axioms was captured; the build writes one only when the crate's rule allows axioms.", {},
         "No list of axioms was captured; the build writes one only when the crate's rule allows axioms.")
template("proof.grain", DERIVED, "Block 3: the grain of a verdict",
         "One build proves every function that its crate's rule covers, or none.", {},
         "One build proves every function that its crate's rule covers, or none.")
template("toolchain.quote", TOOLCHAIN, "A sentence of Rattle's own documents about what a proof trusts",
         'Rattle\'s authors say: "{text}"', {"text": "Tested, not proved."}, 'Rattle\'s authors say: "Tested, not proved."')
template("proof.open.contract", DERIVED, "Block 4: the contract itself",
         "Whether the contract asks for what you wanted: nothing checks that.", {},
         "Whether the contract asks for what you wanted: nothing checks that.")
template("proof.open.runtime", DERIVED, "Block 4: run-time values",
         "What happens in one run: its values, time and memory.", {},
         "What happens in one run: its values, time and memory.")
template("proof.open.uncovered", STATUS, "Block 4: the functions that are not proved",
         "Anything about the functions here that are not proved: {names}.", {"names": "`main`"},
         "Anything about the functions here that are not proved: `main`.")
template("proof.open.outside", DERIVED, "Block 4: code outside the crate",
         "Anything about code outside this crate.", {},
         "Anything about code outside this crate.")


def render(ident, **fields):
    return T[ident]["text"].format(**fields)


def clause_sentence(kind, text, name=""):
    """(template id, sentence) for a clause. Only exact trivial bodies get a worded meaning."""
    body = " ".join(text.split())
    named = render("clause.named", label=name) if name else ""
    if kind == "ensures" and body in ("⊤", "tt", "Unit"):
        return "clause.ensures.trivial", render("clause.ensures.trivial")
    if kind == "always io" and body == "⊤":
        return "clause.always io.trivial", render("clause.always io.trivial")
    if kind == "panics_only_if":
        ident = {"⊥": "clause.panics_only_if.never", "⊤": "clause.panics_only_if.any"}.get(body, "clause.panics_only_if")
        return ident, render(ident, text=body)
    if kind == "total_if":
        ident = {"⊤": "clause.total_if.always", "⊥": "clause.total_if.never"}.get(body, "clause.total_if")
        return ident, render(ident, text=body)
    if kind == "ghost":
        return "clause.ghost", render("clause.ghost", label=name, text=body)
    ident = f"clause.{kind}"
    if ident in T and "{named}" in T[ident]["text"]:
        return ident, render(ident, named=named, text=body)
    if ident in T:
        return ident, render(ident, text=body)
    return "clause.other", render("clause.other", clause_kind=kind, named=named, text=body)
