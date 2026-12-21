# rad2v P2 report: meaning first, then the story and a read-only viewer

Session of 2026-12-21 (UTC). Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` (the clone's
`FETCH_HEAD`). Evidence marks: **[V]** verified (I ran it, or read the line), **[I]** inferred,
**[N]** not checked.

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| K1 ingest reviewed | **Pass** [V] | Before any change, P1's H3 reproduced exactly: JSON `7a62c313…96dbec` (21,077,764 bytes), SQLite content `88b50cc4…482de`, both seeds. Final code, same evidence and P1 facts: both seeds JSON `fd06154f…c58180` (21,218,508 bytes), SQLite content `a3a2fa2e…64ef`. Every difference explained in §6: 6 `assumed` rows gained the run, command and exit of the verdict build that wrote their axioms file; a `place` column; a `named_errors` table (0 rows in the corpus). All other rows equal P1's. Tests: `tests/test_ingest_p2.py`, 10 tests on the committed fixture and on the full evidence folder (456 runs, 4,153 evidence rows, statuses identical to the corpus subfolder's). |
| K2 cat statements as facts | **Pass, 6 of 6** [V] | S1 A2, S2 A4 + D1 + C1, S3 A11 (the author's comment only), S4 A2 + R5, S5 M1 + M2, S6 C2 + D3. Table in §3. |
| K3 lint | **Pass** [V] | Regression test `Lint.test_p1_probe_entry_1_is_rejected` passes (L1 on "will always complete"). Re-lint of all 9 committed story files with `python -m tests.relint`: **0 violations** in each. Replaced in the committed model stories: 7 of 304 model sentences (citation 6, L1 1); per provider in §5. |
| K4 byte-identical | **Pass** [V] | `STORY.md`, `story.json`, `index.html` of cat, vec and zlib-compress, built twice with `PYTHONHASHSEED` 1 and 2 on the final code: 9 of 9 files identical to each other and to the committed copies. Hashes: cat `dcdf060a…f1f3dc`, `96cc5ccf…ab4709`, `62656677…a8e7`; vec `273ebea6…d590d2`, `ec675220…d35334`, `7618c43d…a9525`; zlib-compress `7ce73ddc…844582`, `d38decef…aabb32`, `eb9b9aac…892c9`. Also a unit test (`Story.test_k4_bytes_equal_across_hash_seeds`). |
| K5 traceable | **Pass** [V] | `python -m tests.story_check` on the 3 committed folders: STORY.md 138 / 266 / 235 sentence lines, model stories 175 / 314 / 297 each, **0** without ids, **0** unresolved ids; functions 3 / 12 / 3, **0** absent; statuses 6 / 17 / 12, every one cited, **0** without an evidence line (library and evidence-less statuses now say "Evidence: none; <reason>"). |
| K6 viewer | **Pass** [V] | Each `index.html` is one file (119,034 / 209,655 / 254,715 bytes). Static scan: 0 `src=`, 0 `<link`, 0 `@import`, 0 `url(`; the only `http` strings are the SVG namespace and, in zlib's embedded data, the README's own link text (rendered as text). CSP `default-src 'none'`. Headless Chrome 6 screenshots (3 stories × `#light` / `#dark`) render both themes; DOM dump shows `<html class="dark">` for `#dark`. In the browser pane: 0 network requests, 0 console errors (zlib). Headless Edge produced no output; I used Chrome. |
| K7 P0 gates | **Pass** [V] | G1: 2,130/2,130 functions, 1,894/1,894 `.rt`, 1,918/1,918 clauses, 325/325 ghosts, 0 extra, 0 diagnostics (as P1). G2: both runs JSON `6734e995…5d45` (39,575,624 bytes), SQLite content `c2591a66…912e`, same. The hashes differ from P1's (`b746ff9f…`) because `calls` gained `receiver`, `receiver_type`, `arity` and `options`, and callees an `open` offset. |
| K8 clean and cheap | **Pass** [V] | SSH key removed from project metadata (§2). No cloud resource created. LLM spend **0.179975 USD** of 1 (§8). Scratch deleted (§9). |

Tests: 57 in `python -m unittest discover -s tests -t .`. The final full run had 1 failure, in
K5's checker (it required ids as a line's last characters, and Gemini writes `[C1].`); I fixed
the checker and reran that test alone: OK [V]. Two P1 tests changed for steering's decisions
(D06 hidden; no verdict words in `lint.py`'s docstring) [V].

## 2. Side effects outside the repo, and their removal

| Side effect | Made by | Removed | Proof |
|---|---|---|---|
| Project metadata `ssh-keys` on `example-project`: 1 key, user `builder`, `owner@example-host`, SHA256 `[removed]` | P1 (`gcloud compute ssh`) | Yes, 2026-12-21T05:00:20Z, `gcloud compute project-info remove-metadata --keys=ssh-keys` | Before: metadata keys `[ssh-keys]`, fingerprint `c0QefjlNCf4=`. After: keys `[]`, fingerprint `w9qfXE6RZsw=`. `gcloud compute instances list`: "Listed 0 items." [V] |
| Headless browser profiles in the scratchpad (`chrome_profile`, `edge_profile`) | P2 (K6) | Yes | deleted with the scratchpad [V] |
| LLM cache entries in `out/llm_cache/` (16 new) | P2 | Kept: they make the committed model stories reproducible for free; `out/` is ignored | [V] |
| Scratchpad files | P2 | Yes, all | §9 [V] |

Removed after the P2 commit, on the owner's answer to Question 1: `~/.ssh/google_compute_engine`
(+ `.pub`, `.ppk`), made by gcloud on 2026-12-20 18:03 local time in P1. `rm -v` reported all
three removed on 2026-12-21; `~/.ssh` now holds only `known_hosts` and `known_hosts.old`, both
from 2026-10-11 and untouched; no `~/.ssh/config` referenced the key [V]. Kept by decision: the bucket
`gs://example-bucket` with the P1 evidence, about 0.001 USD a month (P1's figure) [I].
The laptop copy of the evidence was present, so nothing was downloaded; I did not recheck it
against `MANIFEST.txt` this session [N]. Nothing else touched the cloud.

## 3. Canonical checklists, before and after

Written before any story was generated (2026-12-21 05:04Z), filled after: `tests/canon/cat.md`,
`tests/canon/vec.md`, `tests/canon/zlib-compress.md`. Lines are in `examples/stories/<p>/`.

**cat**, beside P1:

| # | P1 skeleton | P1 summaries | P2 skeleton | `STORY.md` | Haiku 4.5 | Gemini 3.1 Flash-Lite |
|---|---|---|---|---|---|---|
| S1 copies input to output | No (from names) | Both; one said "file" | yes A2 | yes :11 | template only | template only |
| S2 prefix, ≤ one 4096-byte buffer behind | No | Neither | yes A4, D1, C1 | yes :64, :67 | yes :31 | partial :75 (no "prefix") |
| S3 short write handled | No | Neither | partial A11 (comment) | partial :327 | partial (template) | partial (template) |
| S4 may never end | Yes | Neither | yes A2, R5 | yes :11, :37 | yes (template) | yes (template) |
| S5 never panics | Implied | Neither | yes M1, M2 | yes :23, :25 | yes (template) | yes (template) |
| S6 exits 0, or 1 on failure | Partly | One, loosely | yes C2, D3 | partial :31, :117 (original text) | partial :37 (narrows `HasFailed` to a failed read) | partial :136 (no 0/1) |

**vec** (12 statements): 7 yes in the skeleton and `STORY.md` (V1, V4–V8, V10); 5 no: V2, V3,
V11, V12 are in Rattle's `tests/programs/README.md`, outside the project folder, and V9 is a
plain `//` comment. Both models word V1, V6 and V7 themselves. V6/V7 were missing on the first
run and fixed (§4). [V]

**zlib-compress** (10 statements): skeleton yes for Z1–Z6, Z8; partial Z9 (C1/C2 are facts, the
README sentence is not), Z10 (R4 `may-not-end`); no Z7 (outside the README cut). Haiku words
Z2, Z5, Z9; Gemini Z5, partly Z2, Z9, Z10. [V]

## 4. Templates: what they cover, and what they leave

92 templates (`rad2v/templates.py`): 37 derived, 32 contract, 18 status, 5 comment; each has an
example, and a test renders all 92 [V]. The stories use 35 (cat), 40 (vec), 34 (zlib) [V].

- **Worded by a template**: comments (quoted), marks, contract sources (own, from a trait,
  "trait without clauses" separately), every clause's kind, the two axes, deductions, calls,
  steps, statuses with their evidence lines, crate statuses, review prompts, rad2v's rules.
- **Left as original text**: every clause body except four exact forms (`ensures { ⊤ }`,
  `always io { ⊤ }`, `panics_only_if { ⊥ | ⊤ }`, `total_if { ⊤ | ⊥ }`). Clause bodies with a
  worded meaning: cat 2 of 20, vec 0 of 32, zlib 0 of 18. Definitions are always original text:
  cat 29 (16 unfolded, 13 logic, 3 cut), vec 13 (9, 4, 1 cut), zlib 63 (43, 20, 16 cut) [V].
- **Left to a model**: clause bodies and definitions (asked 36 / 41 / 61, answered all) and one
  overview per entry point (1 / 7 / 1) [V].

Changes made while checking the output [V]: a `///` above an `impl` now covers its functions;
section 2 has "Functions no entry point reaches" (vec's `clone`, `drop`, `Node::sum`), so every
project function's contract is shown; `contract.nothing` no longer says "it may panic" when the
crate is `#![never_panics]`; a by-name call with one candidate whose name Rattle's library also
has gets its own sentence (`call.ambiguous.one`) instead of "one of 1 candidates"; inline code
renders as code in the viewer.

## 5. Lint

Rules L1–L5 as in `docs/HOW-RAD2V-WORKS.md` (ending, no panic, proof, IO, file). Negation, code
spans and "(rule …)" references are skipped. Re-linting rad2v's own template lines found false
positives, which I fixed and covered by tests: L4 on "IO as confined" / "clauses about IO" /
"(rule io.confined)", L3 on "proved by hand" (`ensures*`), L5 on "the file `specs/Lib.antt`" [V].

Sentences rejected in the committed model stories [V]:

| Story | Provider | Sentences | Citation | L1 | L2–L5 |
|---|---|---|---|---|---|
| cat | Anthropic | 39 | 2 | 0 | 0 |
| cat | Google | 40 | 3 | 0 | 0 |
| vec | Anthropic | 48 | 0 | 0 | 0 |
| vec | Google | 48 | 0 | 0 | 0 |
| zlib-compress | Anthropic | 63 | 1 | 0 | 0 |
| zlib-compress | Google | 66 | 0 | 1 | 0 |

The one L1 ("`fail` is a parser that always returns none. [D58]") is a false positive: it is
about a parser definition, but its subject falls back to `main`, which may not end [V].
Earlier, superseded runs rejected an L5 ("not a file operation", now under negation) and an L4
("IO usage is confined") that the fixes above now accept [V].

**What it can't catch** (all seen in the committed stories [V]): a misreading of a definition
(Haiku narrows `HasFailed` to "a read failed", cat :37; Gemini's `Exits` reading says almost
nothing); wording outside its lists ("guaranteed not to panic", "successfully completes"); claims
true only at crate grain ("It is proven to never panic", zlib Gemini overview, passes because the
crate's status is `verdict`); and the right ids cited for content they don't hold. An overview
whose first sentences lack ids shows the same fallback line once per sentence (cat Gemini :21).

## 6. Ingest review: what was wrong

All [V], each with a test in `tests/test_ingest_p2.py`:

1. **Assumed rows had no command or exit.** The 6 `assumed` rows pointed at a run named after the
   axioms file's folder, which is no run. They now name the verdict build whose targets include
   the crate (`verdicts`, exit 1, the corpus-wide `--keep_going` build) [V]; that this build wrote
   the file is [I].
2. **"A dependency failed: X" could name a crate that is no dependency.** It now names X only if X
   is in the crate's dependency closure; else "no diagnostic names this crate or a crate that it
   depends on". Relative labels (`:library`, `:callers`, which occur in the corpus) were not
   resolved; now they are. No corpus row changed.
3. **No build outcome was treated as a failure.** An exit ≠ 0 with no BEP outcome for the crate
   gave `build-failed`; it now gives `not-run` with that reason. No corpus row changed.
4. **Status grain (A4).** A failure is pinned to a function only when a diagnostic names it; the
   compiler's place (`--> FILE:LINE:COL`) is kept beside rad2v's line. Named errors get a
   resolution: function, enclosing function, generated (`global-extern-*` from
   `#[global_allocator]`, `…-LocalKey-…` from `thread_local!`), library, or unresolved. The corpus
   evidence has 0 named errors, so this is exercised only by unit tests.

## 7. Calls

Project calls in the corpus, 8,969, same in both phases (`out/p2/corpus.json`, sha256
`54c025ec…5afc29`) [V]:

| Resolution | P1 | P2 |
|---|---|---|
| resolved | 3,850 | 3,850 |
| by type (new) | — | 309 |
| by name | 409 | 329 |
| ambiguous | 2,969 | 2,741 |
| external | 664 | 663 |
| constructor | 756 | 756 |
| macro | 321 | 321 |
| (of these, into Rattle's library) | 460 | 485 |

Moves: ambiguous → by type 198; by name → by type 110; ambiguous → by name 30 (argument count);
external → by type 1. Targets that differ from P1: 0; targets lost: 0 [V]. Every ambiguous call
lists its candidates: 1 candidate 440 (a by-name match whose name the library also has), 2: 548,
3–9: 769, 10 or more: 984 [V]. Signals used: the receiver's declared type (typed parameter,
annotated `let`, constructor pattern), `Type::method`, argument count, trait bounds; refused:
slices, tuples, `dyn`, `impl`, `fn` types and an enclosing impl's generic parameters. About 25
minutes of the 90-minute box [I: my estimate].

Status grain: see §6.4. Line numbers: both the compiler's place and rad2v's item start are
recorded and shown ("The compiler points at `…`; rad2v's line for `…` is `…`") [V].
`contract_source` in the corpus: own 1,101, none 842, trait 151, trait without clauses 81,
external trait 4 [V].

## 8. LLM

Models: `claude-haiku-4-5` (Anthropic) and `gemini-3.1-flash-lite` (Google), temperature 0, raw
HTTP, `max_output` 6,000. Prices from `rad2v/llm.py` (Anthropic 1.00 / 5.00 USD per million
tokens in/out; Google 0.25 / 1.50; sources named there). Keys were read from the keys folder into
one child process's environment only and never printed [V].

| | Calls | Input tokens | Output tokens | USD |
|---|---|---|---|---|
| Anthropic | 8 | 71,858 | 14,431 | 0.144013 |
| Google | 8 | 69,594 | 12,376 | 0.035962 |
| **Total P2** | 16 | 141,452 | 26,807 | **0.179975** |

From the usage stored in each P2 cache entry (written after 04:50Z; P1's 22 entries are older)
[V]. 6 of the 16 produced the committed stories; the other 10 were superseded by prompt or fact
changes (the last 4 because vec and zlib facts changed after review) [V].

## 9. On disk outside the repo

| Path | Size | Note |
|---|---|---|
| `..\rattle-src\` | 945 MB [V] | the pinned clone, unchanged |
| `..\rattle-evidence\p1-2026-12-21\` | 11 MB [V: `du`] | P1 evidence, archive and manifests |
| Scratchpad | deleted at the end [V] | |

In the repo but not tracked: `out\` 316 MB [V] (P0/P1 outputs, `out\p2\corpus.*` 59 MB, the LLM
cache).

## 10. Git

One commit on `main`, "P2: meaning, the story and a read-only viewer", after `9bea02b` (P1), then one owner-requested follow-up, "P2 follow-up: record removal of gcloud's local SSH key", that changes only this report and its copy. It contains this file, so it cannot name its own hash: the hash and the push result are in the session's final message, and `git log -1` shows the hash. Secret scan before the commit: 0 hits for the Anthropic and Google key prefixes in the staged diff, `out/`, `reports/` and `examples/`, and 0 matches of either key's value in the staged diff, `out/`, `reports/`, `examples/` and `docs/` [V].

## 11. Questions for steering

1. Answered by the owner: `~/.ssh/google_compute_engine*` is removed (§2). A later phase that
   runs `gcloud compute ssh` will make a new key pair and must remove it under rule 13.
2. Should the lint run on template sentences too, as a standing gate? Doing so found 4 false
   positives in rad2v's own wording this session.
3. L1's subject fallback (a definition-only sentence is about the functions whose clauses use
   it) rejected a true sentence about a parser definition. Keep it strict, or skip L1 for
   definition-only sentences?
4. README statements outside the project folder (vec V2, V3, V11, V12) are out of reach by design.
   Should `story` read the nearest README above the project (Rattle's `tests/programs/README.md`)?
5. Plain `//` comments inside bodies (vec V9) are not read. Keep it that way?
6. The 440 single-candidate ambiguous calls: allow "by name" when the only candidate is itself the
   library function of that name? It would move them out of ambiguous, but by name alone.

## 12. Proposed P3 scope

1. Per-function evidence: map `unanswered-goal` / `tactic-failed` diagnostics to functions on the
   variants evidence, with the place.
2. A story for a whole workspace (index of crates, cross-crate processes), with the viewer.
3. Test reach: which `tests/` programs' processes reach each function.
4. Lint v2 for definition-only sentences (Question 3) and a gate that re-lints templates.
5. Answer Questions 1, 4–6; measure the canon tables again.
