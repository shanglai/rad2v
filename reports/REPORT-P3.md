# REPORT P3: one viz file and a structured story

Session of 2026-12-21 (UTC). Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` (clone at
`../rattle-src`, read only; nothing from it was executed). Evidence: P1's folder
`../rattle-evidence/p1-2026-12-21/evidence/`. Evidence marks: **[V]** I ran it or read the line,
**[I]** inferred, **[N]** not checked. Parts done in order A, P, B, C; all four are done.

## 1. Gates

| Gate | Result | Numbers behind it |
|---|---|---|
| M0 viz file | **Pass** [V] | The three committed `.rad2v` validate against `schema/rad2v-v0.1.schema.json` (jsonschema 4.23.0, Draft 2020-12): 0 errors each, with and without the `model` section. With `fixtures/standalone/cat` and the evidence folders `standalone-cat`, `standalone-vec`, `corpus` renamed away, `rad2v html` and `rad2v story` ran from each file and gave the same `STORY.md` as rendering in memory (3/3 equal); `test_m0_renderings_from_the_file_alone` repeats this from a temp folder. Byte-identical: cat built twice with `PYTHONHASHSEED` 1 and 2 (test), vec rebuilt with seed 7 and zlib with seed 11 equal the committed files (`cmp`). Sizes in §1b. |
| M1 control | **Pass** [V] | cat T1–T12: all twelve, test `test_t1_to_t12_cat_control`, source quoted in §3. Sample of 15 call sites from vec + zlib (`random.Random(987654).sample` over all 57 skeleton calls), each checked against the source: 13 right at first; 2 wrong and fixed (a call inside a returned struct literal was said to be "returned"; a call inside an assignment target had no wording); after the fix 15/15. Counts match: vec 45 skeleton calls = 45 extraction calls, all linked; zlib 12 of 15 linked, the 3 others are the `Some(...)` patterns at `compress/src/main.rt:18, 39, 40`. Corpus: 2,046 bodies, 9,321 steps, 8,309 statement steps, **2 opaque (0.024%)**, both in `$name` macro-template functions; 8,643 of 8,644 skeleton calls linked to an extraction call. |
| M2 shape | **Pass** [V] | cat top-down **45** lines (≤ 45), sections 1–5 **206** (≤ 220): 45 / 133 / 15 / 5 / 8. vec 101 / 498 / 31 / 30 / 8 = 668; zlib 42 / 132 / 15 / 6 / 8 = 203. Whole `STORY.md` before (P2) → after: cat 571 → 484, vec 912 → 1,034, zlib 1,065 → 780 lines. Tables: features, needs and guarantees, calls, ends, values, proof per crate. |
| M3 content | **Pass** [V] | cat's top-down story states T1–T12 (table with line and ids in `tests/canon/cat.md`) and all six canon statements as **yes**; S3 "short write handled" rests on T7 (lines :38–:43: X4, X2, V3, V4). Canon tables re-filled for cat, vec, zlib (§7). |
| M4 wording | **Pass** [V] | On P2's own clause sets (the contract facts of P2's `story.json`): worded by a template before → after: cat 2/20 → 12/20, vec 0/32 → 13/32, zlib 0/18 → 12/18. Corpus, 1,936 project clauses: 28 (1.4%) → 1,251 (**64.6%**). 15 content templates, each with a test (`ContentTemplates`); the operand-only `body.holds` is tested through the shapes that use it. |
| M5 ids | **Pass** [V] | `tests/story_check.py` on the three folders: every line of `STORY.md` and of each `STORY.llm.*.md` ends in ids that resolve (70 / 127 / 83 lines each); every unit (123 / 311 / 139) and feature (29 / 84 / 23) cites only existing ids; every function and status cited. Byte-identical across seeds: see M0. |
| M6 viewer | **Pass** [V] | In the browser pane on the served cat viewer: clicking the `io::read` sentence lit 2 map steps (`F2:s2`, `F2:s3`) and 1 diagram node (`F2`, copy); clicking map step `F2:s6` (`return Ok(())`) lit 2 sentences (X14, X16); `performance.getEntriesByType('resource')` 0 entries; the network log shows only the page itself; 0 console errors (cat, vec, zlib); theme toggle works, `#dark` renders dark on load. Static: 0 `src="http`, `<link`, `@import`, `url(http` in the three `index.html`; CSP `default-src 'none'`. Screenshots by headless Chrome: `docs/img/cat-light.png`, `docs/img/cat-dark.png`. |
| M7 lint | **Pass** [V] | `tests/relint.py` (reads the viz file only) on the 3 files × their renderings (template, anthropic, google): **0 violations** in 9 renderings. Every template renders its example (test). P1/P2 regression: `tests/test_rad2v.py`, `tests/test_ingest_p2.py`, `tests/test_story_p2.py` pass. Full suite: **74 tests, OK** (166.7 s). "Overview fallback prints once": P3 asks for no overviews; a rejected feature falls back to its original text once, with no second try. |
| M9 P0/P1 | **Pass** [V] | G1: 2,130/2,130 fns, 1,894/1,894 `.rt` fns, 1,918/1,918 clauses, 325/325 ghosts, 0 diagnostics. G2: both runs JSON `2daada60…32b7ac` (39,575,624 bytes), SQLite content `f2980e69…f4ae98`, same. Differs from P2's `6734e995…`: the extraction code is unchanged since P2 (`git diff` empty for extract, parser, metrics, workspace, store) [V]; the only change on that path is `__version__` 0.1.0 → 0.3.0, same length, so same byte count [I]. P1 ingest H3 on P2's facts: both seeds JSON `fd06154f…c58180` (21,218,508 bytes), SQLite content `a3a2fa2e…64ef`, **identical to P2's final** [V]. |
| M10 hygiene | **Pass** [V] | SSH: `~/.ssh` holds only `known_hosts`, `known_hosts.old` (Oct 11); the three `google_compute_engine*` files were already gone (removed in the P2 follow-up), so decision 6 had nothing to delete. No cloud resource; nothing touched GCP. LLM: $0.0028 recorded, ≤ $0.0091 worst case (§10). Local server stopped; scratch listed and removed (§11). |

## 1b. The viz file

Format `rad2v/0.1`, documented in `docs/FORMAT.md`, schema `schema/rad2v-v0.1.schema.json`.
Sections: `format`, `generator`, `project`, `files` (path + SHA-256), `runs`, `templates`,
`signals` (facts, functions, control), `insights` (parts, features, tree, findings),
`renderings` (units, documents), `prose_checks` (reserved for P4, empty), optional `model`.
Compact sorted JSON; each fact's text once, each rendered sentence once as a unit that
documents refer to by id. [V]

| Project | `.rad2v` | gzip −9 | without `model` | signals / insights / renderings | P2 `story.json` | `index.html` P2 → P3 |
|---|---|---|---|---|---|---|
| cat | 105,179 | 18,610 | 104,922 | 55,116 / 10,590 / 34,653 | 122,986 | 119,034 → 142,834 |
| vec | 290,857 | 35,467 | 289,081 | 174,774 / 29,218 / 80,191 | 229,824 | 209,655 → 328,512 |
| zlib | 147,738 | 28,299 | 147,481 | 76,074 / 9,517 / 46,859 | 272,799 | 254,715 → 185,398 |

vec grew because each of its 12 functions now carries a skeleton (174 KB of signals); zlib shrank
because P2 inlined 63 definitions' text several times. `index.html` = viewer (~37 KB) + the file.

## 2. Side effects

| What | Where | Removed? |
|---|---|---|
| `python -m http.server` on 127.0.0.1:8765 (viewer checks) | local process | stopped; `curl` gets no answer [V] |
| headless Chrome profile, screenshots, packs, scratch scripts | session scratchpad | deleted (§11) |
| LLM answers cache | `out/llm_cache/` (gitignored) | kept: makes reruns free; 40 small JSON files |
| API keys | read from a folder outside the repository into an environment variable for one `python` process each; never printed (outputs piped through a redaction filter), never written | nothing to remove |
| Cloud | none | n/a |

The Anthropic key file has another name on disk than the prompt says;
I used that file. [V]

## 3. Control skeleton (A1)

`rad2v/control.py`: a tolerant recursive-descent parser over rad2v's own lexer reads each body
into steps (`let`, `else`, `if`/`then`, `match`/`arm`, `loop`, `block`, `return`, `break`,
`continue`, `assign`, `expr`, `value`, `end`, `opaque`, `item`, `prove`), then derives calls
(guard; how the result is used: `?`, match scrutinee, bound, returned, condition, argument of,
assigned to, receiver of, operand of, field of, assignment target, ignored; awaited; spawned;
arguments), ends (`try`, `return`, `tail`, `panic`, and running off the closing brace), loops
with their exits, bindings (origin: parameter, call, literal, constant, expression, pattern;
next uses; assignments that feed a loop condition) and values (literals; constants resolved to
value and line; otherwise "known only at run time"). Each becomes an X or V fact. [V]

Closures: walked, their calls marked `in_closure`, guard "when the closure is called"; a `?`
or `return` inside a closure does not end the function. Macros: `panic!`, `unreachable!`,
`todo!`, `unimplemented!` end the function; other macro arguments are walked when they parse
as expressions; `prove!` blocks are steps of their own and not read. Not tracked: values
through calls, fields, references, closures. [V]

cat T1–T12, with the source each rests on (`fixtures/standalone/cat/src/main.rt`) [V]:

| T | Fact | Source |
|---|---|---|
| T1 | X18 | `:46 match copy() {` |
| T2 | X19, X20, X21 | `:47 Ok(()) => 0,` `:48 Err(_) => 1,` |
| T3 | X12 (exits: return, 2 × `?`) | `:32 loop {` |
| T4 | X9 | `:33 let count = io::read(INPUT, &mut buffer)?;` |
| T5 | X14 | `:34 if count == 0 {` `:35 return Ok(());` |
| T6 | X11 (guard after-if) | `:37 write_all(buffer.split_at(count).0)?;` |
| T7 | X4, X2, V4 | `:19 while bytes.len() > 0 {` `:20 let written = io::write(OUTPUT, bytes)?;` `:21 bytes = bytes.split_at(written).1;` |
| T8 | X6 | `:23 Ok(())` |
| T9 | X16 | (3 ends in all) |
| T10 | V6, V1, V7 | `:10 const INPUT … = 0` `:11 const OUTPUT … = 1` `:31 let mut buffer = [0; 4096];` |
| T11 | V8 | uses at `:34`, `:37` |
| T12 | V3, V4 | `:21`, and `bytes` in the condition at `:19` |

## 3b. Narration of an inner function, and where a callee's meaning comes from

Order: the callee's contract, then its IO effect, then its author's comment (unverified), then
a model. [V]

- **cat `write_all`**: `io::write` is a library function; its meaning is its contract, with
  the argument bound: "The contract of the library's `io::write` says, after each system call:
  `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `OUTPUT` = `1`
  (`STANDARD_OUTPUT` in the callee's file)" [X8, C1, V5]: source 1, the contract; the
  `STANDARD_OUTPUT` name is a constant of the same value in the callee's file.
- **vec `impl-Vec-T-push`**: `allocate` and `deallocate` are "not found in what rad2v read"
  (X33, X37); `ptr::copy_nonoverlapping` and `ptr::write` are the library's, with no contract
  sentence because their clauses are `requires*` raw-memory ones. No meaning is invented.
- **zlib `main`**: `cli::read_input` and `cli::write_output` are in a dependency crate; their
  meaning is their `always io` contract (X8 + C1, X9 + C2).

No callee in the three projects needed an author's comment or a model for its meaning. [V]

## 4. Features (A2)

| Project | Features | does / promises / needs / may / status | template / unfolded / author / original | Model slots | Author-only flags |
|---|---|---|---|---|---|
| cat | 29 | 5 / 6 / 2 / 13 / 3 | 23 / 2 / 4 / 0 | 0 | 0 |
| vec | 84 | 6 / 17 / 3 / 46 / 12 | 74 / 2 / 3 / 5 | 5 | 0 |
| zlib | 23 | 3 / 4 / 0 / 13 / 3 | 19 / 1 / 3 / 0 | 0 | 0 |

No feature in these three is backed only by an author's comment, so "Where to look" has no
author-only finding; the rule is in place (`function_features`). Findings: ambiguous calls
3 / 28 / 4. [V]

## 5. Wording coverage (M4)

The 20 commonest clause body shapes were measured over the corpus's 1,936 project clauses
(`ensures E ≡ E` 404, `ensures E` 273, `requires E` 166, `requires E < E` 90, …). The sound
ones got content templates (`rad2v/antt_words.py`): `body.eq`, `body.eq.result`, `body.lt`,
`le`, `gt`, `ge`, `ne`, `body.and`, `body.both`, `body.or`, `body.implies`, `body.forall`,
`body.exists`, `body.elim`, `body.elim.result`, `body.true`, `body.false`, `body.holds`. Refused
on purpose: bare applications (`specs.Copying io.log`: worded only by unfolding a named
`abbrev` once), `λ`, records, `let`. Clauses per template over the corpus: eq.result 368, eq 305,
le 278, and 236, lt 227, holds 206, implies 109, forall 68, exists 27, or 5, elim 4,
elim.result 4, true 1. Coverage before → after in §1 (M4). [V]

## 6. cat top-down story (`examples/stories/cat/STORY.md`, lines 7–49)

```markdown
**`cat`**: "Copies its input to its output. The input may never end." (author's words) [A1]

- It promises: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C9, A3, D2, D3]
- It promises: of its system calls, once it returns: either both the result is `0` and `IsDone (specs.all_calls io.log)` holds, or both the result is `1` and `HasFailed (specs.all_calls io.log)` holds (`Exits` unfolded once). [C10, D6, D7]
- Crate `.` is marked `#![never_panics]`: by default its functions don't panic; rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). [M1, R19]
- Proof: Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract. [S4]
- To do that it has 1 process(es): `main`. [R21, R22]

### Process `main`

- `main` is made of `copy`. [X18]
- `main` calls `copy()` once, unguarded, as the scrutinee of `match copy()`. [X18]
- `main` ends with `0` on arm `Ok(())` of `match copy()`. [X19]
- `main` ends with `1` on arm `Err(_)` of `match copy()`. [X20]
- `main` has no other end: 2 in all, each listed above. [X21, X19, X20]
- `main` never panics, may not end, its IO is confined; status `verdict` (crate). [M1, M2, R18, R19, R20, S3]
- `copy` is made of `write_all`. [X11]
- `copy` is called by `main` once, unguarded. [X18]
- `buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`); it is used in the argument `&mut buffer` of `io::read`, and in the argument `buffer.split_at(count).0` of `write_all`. [V7]
- `copy` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(())` and 2 `?`. [X12]
- `copy` calls the library's `io::read(INPUT, &mut buffer)` in each iteration of `loop`; `?` ends `copy` with its error (`INPUT` is `0` (`src/main.rt:10`)). [X9, V6]
- The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0` (`STANDARD_INPUT` in the callee's file). [X17, C5, V9]
- `count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`, and in the argument `buffer.split_at(count).0` of `write_all`. [V8]
- `copy` ends with `Ok(())` in each iteration of `loop`, when `count == 0`. [X14]
- `copy` calls `write_all(buffer.split_at(count).0)` in each iteration of `loop`, when `count == 0` is false; `?` ends `copy` with its error. [X11]
- `copy` has no other end: 3 in all, each listed above. [X16, X13, X14, X15]
- `copy` needs: before the call, of the system calls so far: `Lags io.old []` holds, and `all has_succeeded io.old` is `true` (`Behind` unfolded once). [C6, D1]
- `copy` guarantees: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C7, A3, D2, D3]
- `copy` guarantees: of its system calls, once it returns: on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds. [C8, D4, D5]
- `copy` never panics, may not end, its IO is confined; status `verdict` (crate). [M1, R12, R13, R14, S2]
- `write_all` is called by `copy` in each iteration of `loop`, when `count == 0` is false. [X11]
- Of `write_all`, its author says: "A write may take only some of the bytes." (author's words) [A2]
- `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. [X4]
- `write_all` calls the library's `io::write(OUTPUT, bytes)` in each iteration of `while bytes.len() > 0`; `?` ends `write_all` with its error (`OUTPUT` is `1` (`src/main.rt:11`)). [X2, V1]
- The contract of the library's `io::write` says, after each system call: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `OUTPUT` = `1` (`STANDARD_OUTPUT` in the callee's file). [X8, C1, V5]
- `written` is the result of `io::write(OUTPUT, bytes)?`, known only at run time; it is used in `bytes.split_at(written).1`, which is assigned to `bytes`. [V3]
- `bytes` is set to `bytes.split_at(written).1`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. [V4]
- `write_all` ends with `Ok(())` after the loop `while bytes.len() > 0` ends. [X6]
- `write_all` has no other end: 2 in all, each listed above. [X7, X5, X6]
- `write_all` needs: before the call, of the system calls so far: `specs.Behind io.old bytes.now` holds, and `length bytes.now` is at most `4096`. [C2, D1]
- `write_all` guarantees: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C3, A3, D2, D3]
- `write_all` guarantees: of its system calls, once it returns: on success, `specs.Behind io.new []` holds; on failure, `specs.HasFailed io.new` holds. [C4, D1, D4]
- `write_all` never panics, may not end, its IO is confined; status `verdict` (crate). [M1, R5, R6, R7, S1]
```

## 7. Story sizes and canon tables

Section line counts in §1 (M2). Canon (`tests/canon/*.md`, new "P3" sections) [V]:

- **cat**: S1–S6 all **yes** (P2: S3 and S6 partial). S3 rests on T7; S6 is worded from `Exits`
  unfolded once and from `main`'s two ends.
- **vec**: 8 of 12 **yes** (V1, V4–V8, V10; as in P2). V2, V3, V11, V12 are in Rattle's
  `tests/programs/README.md`, outside the project folder; V9 is a plain `//` comment in a body,
  left unread by decision. V10 moved to Appendix A ("the authors' other notes").
- **zlib**: 8 **yes**, Z9 and Z10 **partial**, Z7 no (P2: Z9, Z10 partial, Z7 no). Z1–Z4 are now
  in the top-down story, Z2 and Z4 also from the code's ends.

## 8. Viewer

`examples/stories/<p>/index.html` for cat, vec, zlib-compress (one file each, no network);
`rad2v html --empty` gives the viewer that opens a `.rad2v` by button or drag and drop (gzip
read with `DecompressionStream`). Left: tabs Story, Parts, Proof, Where to look, How to read,
Definitions; fact ids as chips that open the fact. Top right: top-down diagram (system pill,
process hexagon, function box, library trapezoid, ambiguous dashed, outline by status). Bottom
right: the selected function's process map (if/match diamonds with labelled branches, let-else
as a pattern test, loop box with back edge and exits, `? → Err` side exits, call marks, a circle
for spawned calls, ends as pills). Linking both ways; ←/→ or j/k walks the story; `#dark`,
`#walk=N`. The viewer shows the deterministic text only; model wording appears in
`STORY.llm.<provider>.md`. Screenshots: `docs/img/cat-light.png`, `docs/img/cat-dark.png`. [V]

## 9. What P4 needs

- `prose_checks` is reserved (empty array) at the top level; a P4 checker can write one entry
  per model sentence with its verdict without touching other sections. [V]
- Model content is only in `model.<provider>.features.<T>`: `{verdict, text, ids, problems}`,
  droppable. [V]
- A second viewer needs only `renderings.documents` + `units`, `signals.facts`,
  `signals.control`, `insights.tree` (`docs/FORMAT.md`, "What a second viewer needs"). [V]
- `files` also lists rad2v's own docs cited by rule facts (`docs/HOW-RAD2V-WORKS.md`,
  `rad2v/ingest.py`) with `sha256: null`; a bridge should skip null-hash paths. [V]

## 10. LLM

| Provider | Model | Calls | Tokens in / out | Cost |
|---|---|---|---|---|
| anthropic | `claude-haiku-4-5` | 1 (vec) | 1,219 / 197 | $0.002204 |
| google | `gemini-3.1-flash-lite` | 1 answered (vec); 3 failed: two HTTP 503 "high demand", one client timeout after 120 s | 1,177 / 184 | $0.000570 |

cat and zlib have no model slot, so no call was made for them. Recorded total **$0.002774**; if
the timed-out Google request was billed, at most another $0.0063 (1.2k input + 4,000 output
tokens at $0.25 / $1.50 per M), so ≤ **$0.0091** of the 1 USD cap [I for the worst case].
Verdicts: anthropic 5/5 accepted, google 5/5 accepted. Pricing source: the constants in
`rad2v/llm.py` (anthropic.com/pricing, aistudio.google.com/docs/pricing, as of P1/P2). [V]

## 11. On disk outside the repo

| Path | Size | Why it stays |
|---|---|---|
| `../rattle-src` | git pack 155.68 MiB; working tree not measured (`du` did not finish in 100 s) [V for the pack] | Rattle clone at the pinned commit, read as data; needed by every build |
| `../rattle-evidence/p1-2026-12-21` | 11 MB [V] | P1 evidence, input of `--evidence` |
| `out/` in the repo (gitignored) | 316 MB [V] | P0–P2 corpus outputs and `out/llm_cache` (40 files) |
| session scratchpad | 0 files [V] | emptied: dev packs and caches, pickles, Chrome profile, screenshots drafts, scripts (266 MB) |

Nothing else was added outside the repo. [V]

## 12. Git

One commit on `main`, on top of `15ed145`, with the message "P3: one viz file and a structured
story (features, top-down view, linked process maps)". Its hash and the push result are given
in the session's closing message, since this file is inside that commit. The staged diff, `out/`,
`reports/`, `examples/` and `docs/` are scanned for key prefixes and for the two key values
before committing. [V]

## 13. Questions for steering

1. vec's top-down story names functions by item id (`impl-Vec-T-push`). Use the source name
   (`Vec::push`) in prose, keeping the id in the fact?
2. The top-down story keeps the first two description paragraphs (crate `//!` first, then the
   README); the rest go to Appendix A. Is two the right cut for a README-heavy project like zlib?
3. A model wording is shown only in `STORY.llm.*.md`; should the viewer show it too, labelled,
   when the file has a `model` section?
4. Closures are walked but their body's guard is only "when the closure is called". Worth a
   per-closure process map in P4, or out of scope?
5. Narration lists only calls whose result is used directly (bound, returned, scrutinee,
   statement); nested calls are in the Parts tables. Keep that split?
6. `rad2v/story.py`'s P2 rendering code (sections, `story.json` writer) is dead now that `story`
   renders from the viz file; delete it in P4?

## 14. Proposed P4 scope

1. Claim-label check on model prose, writing `prose_checks` in the viz file.
2. Diagnostic catalog from the compiler's source (error kind → plain words), as facts.
3. ad2v bridge: a reader of `rad2v/0.1` in ad2v's viewer, using §9's contract.
4. Viewer: show labelled model wording; names by source path; per-closure maps.
5. Remove `story.py`'s dead P2 rendering; one `docs/FORMAT.md` changelog entry per change.
