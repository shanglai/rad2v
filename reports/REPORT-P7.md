# P7 report: a readable Proof tab, the prose check on trial, the library's status, workspaces

Date: 2026-12-26. Start: `ea08bc5`. Marks: **[V]** verified (run, or the source line read), **[I]** inferred,
**[N]** not checked.

Parts A to E are done. Every gate passes; the speed numbers were taken under load and still meet their targets. Three
things to know first: `cat`'s story meets the 220-line cap exactly, with nothing to spare; `zlib`'s map is crowded at
middle zoom; and the blind set holds the four sentences that Part B told me to fix, so leave them out of the score or
count them apart (§4).

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| S1 proof readable | **Pass** | Definitions named in the Proof section, worded by a template or the author / left as original: `cat` 4 of 5 / 1, `vec` 1 of 6 / 5, `zlib-compress` 4 of 5 / 1, `cat-broken` 4 of 5 / 1 (names in §3). 0 promise sentences repeated across the rows of a crate. Caveats once per project. `cat`'s section: **399 visible words** (target 400). P6's 721 counted all text, ids included; counted like that it is now 645, and P6's visible words were 598. `cat`'s story: **220 lines**, cap 220. Every sentence ends in ids that resolve. 0 model calls. [V] |
| S2 failing example | **Pass** | `cat-broken` shows `abort-allowed`, the catalog's description, and `main`'s call of `abort()` at `src/main.rt:48`, side by side. A test finds no causal word in that sentence. [V] |
| S3 check demoted | **Pass** | Tests: a contradicted sentence keeps its text and is marked and counted; the four P6 false alarms are no longer contradicted; P6's labelled set replays. [V] |
| S4 blind set | **Pass** | 200 numbered sentences with facts (299 KB). A test greps for verdicts, writers and labels: none. `checker.json` has three verdict sets: word lint 200, Haiku 200, Flash-Lite 119 (the ones P6 had cached). I did not label the set, look at its verdicts, or tune on it. [V] |
| S5 library | **Pass**, outcome 2 | "built as part of this build; no separate verdict captured", plus what the library's own build files declare. For `cat` and `cat-broken` the record doesn't mention the library, and the sentence says that. The map's foundation draws the same status fact (test). §5. [V] |
| S6 workspace | **Pass**, speed under load | `zlib`: 18 crates, 317 functions, one file that validates against 0.4. Top-down 86 lines shown before any fold (limit 90). Page 1,717,692 bytes, `.rad2v` 1,176,956 gzipped (10.8 MB raw). Medians: select 16.3 ms, pan 15.8, zoom 31.8. §6. [V] |
| S7 disclosure | **Pass** | A model is called only with `--llm`; tests with a fake provider check that the notice comes before the first call and that a refusal sends nothing. README section "What leaves your machine". [V] |
| S8 intact | **Pass** | Full suite: **145 tests, OK, 197.6 s**, none skipped (P6: 119). P6's N3 and N5 by the suite; N4: 0 rooms cut, 0 wrong strips, 0 covered names (cat 12 views, vec 48, zlib-compress 12, cat-broken 12, stress 864). N8's traceability: 0 unresolved ids, 0 uncited statuses, 0 word-lint violations in all 6 stories. R1 to R4 and R6's links pass on the three projects; R6's pixel comparison of "2D only" was not repeated [N]. R5, stress file: select 32.6 ms, pan 15.6, zoom 28.6, page 1,471,810 bytes. G1: 2,130 of 2,130 `fn`, 1,918 of 1,918 clauses, 0 diagnostics. G2: two runs identical. All six examples rebuilt by the CLI with `PYTHONHASHSEED` 1 and 42: 12 of 12 folders equal the committed ones, byte for byte. [V] |
| S10 second project | **Pass** | `exprc`: 2 crates, 41 functions, validates, 24 top-down lines shown, page 345,729 bytes, `.rad2v` 1,236,886. 20 site pictures, the largest 421 KB. §7b. [V] |
| S9 clean | **Pass** | No cloud resource. LLM **0.0519 USD**, actual and worst case, cap 0.50. Leftovers in §9. [V] |

**Speed was measured under load** (CPU 7% to 40%, 3.4 GB of 15.8 free, a job of the owner's running). All medians meet
their targets, so nothing needs a new run; to repeat on a quiet machine:

```powershell
python -m tests.iso_gates perf examples\stories\zlib\index.html
```

**Changes beyond the prompt's words, for you to accept or refuse.**

- **Where `cat`'s 220 lines come from.** Hoisting and shorter rows do most of it, but part comes from layout: no blank line
  after a heading in the Proof section, and folds written on one line. A reader sees the same content.
- **Order of wordings.** A template is used first only when the definition's body names no further definition. Otherwise the
  author's comment comes first, then a template that leaves the inner names, then the original. A template alone gave
  sentences made of names still to look up.
- **The standing lint skips an author's quoted words** in rendered stories, as P6 did for Rattle's documents: "The trace has
  only writes to standard output" is the author's sentence. The lint's rules, and its use on model wording, are unchanged. [V]
- **Re-exports are followed.** `format::decode` is `pub use zlib::decode;`, and rad2v called it external. It now follows
  `use` lines, at most four in a row, and never guesses. In `zlib` calls resolved across crates went from 134 to 170. [V]
- **Files that no build rule has** (`zlib`'s `benchmark/drivers/miniz_oxide.rs`) are named and left out of a workspace.

**Bugs found on the way, both fixed.** `rad2v story PROJECT --llm` had no `--yes` and would have failed after Part B's
change. And counting a Google prompt's tokens sent the prompt before the budget was checked; the budget now comes first.

## 2. Side effects outside the repo

| Effect | State |
|---|---|
| Cloud resources, service accounts, IAM, SSH keys | None made. [V] |
| Anthropic API | 92 calls to Haiku for the blind set: 200 sentences, all about Rattle's public test programs and examples, with their facts. [V] |
| Google API | 2 labelling calls for `vec`, and one token-count request sent with a dummy key while I tested the cache, which Google refused (HTTP 400). It held text about `vec`, a public Rattle program. This is the bug above. [V] |
| Keys | Read from their files into the environment of single processes. Not printed, copied or logged. [V] |
| Temp files | My edit scripts in the shell's temp folder and four pictures in the session's scratch folder, deleted. [V] |
| `../rattle-src`, `../rattle-evidence` | Read only. [V] |

## 3. Proof in plain English

Visible words are what shows before any fold is opened, without ids and link targets. "All text" counts everything between
spaces, ids included, which is how P6 got 721. Both counters run on both versions, P6's from `ea08bc5` [V].

| Project | Visible, P6 → P7 | All text, P6 → P7 | Story lines, P6 → P7 |
|---|---|---|---|
| `cat` | 598 → **399** | 721 → 645 | 233 → 220 |
| `cat-broken` | 658 → **469** | 785 → 721 | 236 → 224 (the cap is `cat`'s) |
| `zlib-compress` | 533 → **368** | 649 → 729 | 230 → 218 |

`zlib-compress` has more text in all than before: its definitions are now explained, folded. `vec` is now told as a workspace
of two crates, with its Proof tables folded by crate, so its numbers don't compare.

**Definitions without plain wording, by name** [V]: `cat` and `cat-broken`: `HasFailed`. `zlib-compress`: `decode`. `vec`: `All`,
`Any`, `is_clone`, `node`, `sum`. In the workspaces: `exprc` 16 of 29, `zlib` 93 of 178, each marked in place.

`cat` [V]:

````markdown
## 3. Proof, in plain English

### Crate `.`

#### What was checked
Rattle's compiler checked the functions of crate `.` against their contracts, and accepted the proof: 3 of 3 are proved. [S7, S1, S2, S3]

#### What that means, function by function
- All 3 functions: After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on [`Copying`](#copying-specslibantt26)). It never panics. It does no IO beyond its contract. [C3, D2, A3, C7, C9, R6, R13, R19, R7, R14, R20, S1, S2, S3]
- Of the author's words quoted here, the compiler checked the definitions, not the words. [G1]

| Function | What is proved about it | What is not claimed | Ids |
|---|---|---|---|
| `write_all` | Proved: When it returns: on success, "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`); on failure, `specs.HasFailed io.new` (no plain wording yet). It needs, before the call: the same of [`Behind`](#behind-specslibantt33), with `waiting` = `bytes.now`, and `length bytes.now` is at most `4096`. | That it ends. | F1, S1, C4, D1, A4, D4, C2, R5, R6, R7 |
| `copy` | Proved: When it returns: on success, "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)); on failure, `specs.HasFailed io.new` (no plain wording yet). It needs, before the call: "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`). | That it ends. | F2, S2, C8, D5, A5, D4, C6, D1, A4, R12, R13, R14 |
| `main` | Proved: When it returns: either both the result is `0` and "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)), or both the result is `1` and `HasFailed (specs.all_calls io.log)` (no plain wording yet) (from [`Exits`](#exits-specslibantt50)). | That it ends. | F3, S3, C10, D6, D5, A5, D4, R18, R19, R20 |

#### What the proof rests on
- It uses the contracts of 2 library function(s): `io::read`, `io::write`. The captured build record does not mention their crate `std`, so nothing captured says whether they are proved. [S4, S5, S6, M3] <details><summary>More</summary>The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`@rattle/rattle/library/std/BUILD.bazel:12`)</details>
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S7, G2]
- One build proves every function of its crate, or none. [G3]

#### What it does not tell you
- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, its time and its memory. [G5]
- Anything about code outside this crate. [G6]

Evidence: <details><summary>Show evidence</summary>Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `6aaa3392c875`). [S7]</details>

### What Rattle's authors say about its guarantees
- "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code." (`README.md:6`) [Q1]
- "AnTT and Rattle both have known holes, and there may be more." (`README.md:72`) [Q2]
- And: <details><summary>Show 4 more</summary>"Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." (`README.md:74`) [Q3] "Its kernel and elaborator are new, and no person has read the kernel line by line." (`rattle/docs/THREAT_MODEL.md:21`) [Q4] "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement." (`rattle/docs/THREAT_MODEL.md:22`) [Q5] "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call." (`rattle/docs/THREAT_MODEL.md:15`) [Q6]</details>
````

`cat-broken` [V]:

````markdown
## 3. Proof, in plain English

### Crate `.`

#### What was checked
Rattle's compiler checked crate `.` against its contracts and rejected it, so its 3 function(s) are not proved. [S7]

- The compiler stopped at an error about `main`. Its source describes this kind of error (`antt::Finding::MissingFieldsOfARecord`) so: "A record value at a declared record lacks fields." The compiler's line: ``error: missing field(s) of `main-needs`: abort-allowed`` (`proofs/Lib.antt:73`). [S8]
- Two facts, side by side. The missing item is named `abort-allowed`. `main` calls `abort()` at `src/main.rt:48`, on arm `Err(_)` of `match copy()`. [S8, X19]

#### What that means, function by function
- All 3 functions (stated, not proved): After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on [`Copying`](#copying-specslibantt26)). It never panics. It does no IO beyond its contract. [C3, D2, A3, C7, C9, R6, R13, R20, R7, R14, R21, S1, S2, S3]
- Of the author's words quoted here, the compiler checked the definitions, not the words. [G1]

| Function | What is proved about it | What is not claimed | Ids |
|---|---|---|---|
| `write_all` | Not proved. Its contract states: When it returns: on success, "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`); on failure, `specs.HasFailed io.new` (no plain wording yet). It needs, before the call: the same of [`Behind`](#behind-specslibantt33), with `waiting` = `bytes.now`, and `length bytes.now` is at most `4096`. | That it ends. | F1, S1, C4, D1, A4, D4, C2, R5, R6, R7 |
| `copy` | Not proved. Its contract states: When it returns: on success, "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)); on failure, `specs.HasFailed io.new` (no plain wording yet). It needs, before the call: "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`). | That it ends. | F2, S2, C8, D5, A5, D4, C6, D1, A4, R12, R13, R14 |
| `main` | Not proved: the compiler's error names this function. Its contract states: When it returns: either both the result is `0` and "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)), or both the result is `1` and `HasFailed (specs.all_calls io.log)` (no plain wording yet) (from [`Exits`](#exits-specslibantt50)). | That it ends. | F3, S3, C10, D6, D5, A5, D4, R19, R20, R21 |

#### What a proof would rest on
- It uses the contracts of 2 library function(s): `io::read`, `io::write`. The captured build record does not mention their crate `std`, so nothing captured says whether they are proved. [S4, S5, S6, M3] <details><summary>More</summary>The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`@rattle/rattle/library/std/BUILD.bazel:12`)</details>
- One build proves every function of its crate, or none. [G2]

#### What it does not tell you
- Whether the contract asks for what you wanted: nothing checks that. [G3]
- What happens in one run: its values, its time and its memory. [G4]
- Anything about the functions here that are not proved: `write_all`, `copy`, `main`. [S1, S2, S3]

Evidence: <details><summary>Show evidence</summary>Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/variants/308/bep.json //:cat`. Exit status: 1. Captured in: `verdict/bep.json` line 3 (sha256 `844af1218f40`), `verdict/stderr.txt` line 3 (sha256 `a9759cb15e9c`). [S7, S1]</details>

### What Rattle's authors say about its guarantees
- "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code." (`README.md:6`) [Q1]
- "AnTT and Rattle both have known holes, and there may be more." (`README.md:72`) [Q2]
- And: <details><summary>Show 4 more</summary>"Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." (`README.md:74`) [Q3] "Its kernel and elaborator are new, and no person has read the kernel line by line." (`rattle/docs/THREAT_MODEL.md:21`) [Q4] "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement." (`rattle/docs/THREAT_MODEL.md:22`) [Q5] "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call." (`rattle/docs/THREAT_MODEL.md:15`) [Q6]</details>
````

## 4. The prose check on trial

**Demoted** [V]: a contradicted sentence keeps its words and is marked "read as contradicted by the claim check, which is on
trial"; the file's header counts them. Only the citation check and the word lint still reject a wording.

**Fixed by code** [V]: a clause's name, a clause kind or a definition's name is no longer read as a call or as IO. Such a claim is
*not established*. The four P6 sentences are tests.

**One citation covers a feature's wording** [V], at most three sentences; a longer wording is rejected.

**The blind set** [V]: `tests/claims/blind/sentences.md`, 200 sentences: 138 from the 40-function sample (all of it) and 62 drawn
with seed `987654` from the re-checked P2 stories, shuffled with the same seed. Three things that matter for scoring:

- The four false alarms of P6 are in the 138, and the checker was changed for them. Count them apart.
- A cited clause comes with the definitions it names and what those rest on, one step, not the whole tree: with the whole
  tree the page was 2 MB.
- Flash-Lite covers only 119 sentences. Compare the three sets on those, and word lint with Haiku on all 200.

Verdict counts are only in `checker.json`.

| Verdict set | Sentences | Cost per 100 sentences, from recorded usage |
|---|---|---|
| Word lint | 200 | 0 USD |
| Checker with Haiku 5.5 | 200 | 0.036 USD |
| Checker with Gemini 3.5 Flash-Lite | 119 | 0.147 USD |

## 5. The library's status

**Outcome 2** [V]. No `targetCompleted` event names a `//library/…` target in P1's evidence, so there is no verdict to ingest. The
library's `*.tests.theorem` files are listed among what the builds made:

- `corpus/verdicts/bep.json`, lines 385 (`library/core/core.tests.theorem`), 1082 os, 1086 access, 1090 global, 1094 alloc,
  1098 heap, 1102 (`library/std/std.tests.theorem`).
- `standalone-vec/verdict/bep.json`, lines 97 to 119, the same seven.
- `standalone-cat/verdict/bep.json`: no line about the library. There rad2v says "The captured build record does not mention
  their crate `std`, so nothing captured says whether they are proved."

Rattle's own rules say what building a crate does to those below it (`rattle/bazel/rules.bzl:15`): "Building a proved crate
proves that too, and every crate below." rad2v doesn't turn that into a verdict.

Declared by the library's build files, quoted with file and line in the fold beside the sentence [V]: `core`
(`library/core/BUILD.bazel:11`) lists 4 modules as `unproved`, `alloc` (`library/alloc/BUILD.bazel:11`) 3, `std`
(`library/std/BUILD.bazel:12`) 5; `os`, `heap`, `access` and `global` none.

**A verdict of the library's own** would need a VM run of `bazel build --build_event_json_file=… //library/core //library/alloc
//library/std //library/os //library/heap //library/access //library/global`, keeping `bep.json`, `stdout` and `stderr`. On P1's
machine (`n2-standard-32`, 1.553888 USD/h) I estimate one to two hours with setup, 2 to 3 USD [I]: P1 has no separate time for
the library.

## 6. The `zlib` workspace

Top-down story, as shown before any fold is opened [V]:

````markdown
## 1. The story, top-down

**`zlib`**: "This example performs the [lean-zip experiment](https://leodemoura.github.io/static/etaps2026/#/1) in Rattle, implementing a compressor and decompressor for the `zlib` format (RFC 1950 and 1951) in Rattle and proven correct down to the x86 executable. …" (author's words) [A54]

- `zlib` is a workspace of 18 crates: 6 program(s) and 12 library crate(s), with 317 functions in all. [R2333]
- Proof: 18 of 18 crates proved. [S335, S336, S337, S338, S339, S340, S341, S342, S343, S344, S345, S346, S347, S348, S349, S350, S351, S352]
- 1 source file(s) belong to no Rattle crate, so no build here checks them, and this story leaves them out: `examples/zlib/benchmark/drivers/miniz_oxide.rs`. [R2334]

### The crates, and what each is for
- `benchmark/drivers/rattle` (program): "The driver for this example's own codec. `../../README.md` says what a driver does. It may abort when memory runs out." (author's words) It uses `variants/assembly`, `variants/faster`, `variants/lean_zip`, `zip`. [A1, K1]
- `compress` (program): "`compress [0..10]`, from standard input to standard output. It exits with 0, or with 1 if a read or a write fails. It may abort when memory runs out." (author's words) It uses `cli`, `format`, `zip`. [A22, K2]
- `decompress` (program): "`decompress`, from standard input to standard output. It exits with 0, with 1 if a read or a write fails, or with 2 if the stream is invalid. It may abort when memory runs out." (author's words) It uses `cli`, `format`, `lemmas`, `zip`. [A23, K3]
- `reference` (program): "Runs `format::decode` on many streams, each after its length in four bytes. It writes each output in the same way, or four bytes 0xFF for a refusal." (author's words) It uses `cli`, `format`. [A47, K4]
- `round_trip` (program): "`round_trip TEXT` compresses the text at each level, and decompresses it again. Its verdict claims only that it ends, with status 0. It may abort when memory runs out." (author's words) It uses `zip`. [A48, K5]
- `sized` (program): "`sized SIZE` is `decompress` with room for `SIZE` bytes, and exits with 3 if that is too small. It may abort when memory runs out." (author's words) It uses `cli`, `zip`. [A49, K6]
- `variants/assembly` (library): "The faster algorithm, with kernels in AVX-512." (author's words) It uses `common`, `deflate`, `inflate`. [A50, K7]
- `variants/faster` (library): "A faster algorithm, all in Rattle." (author's words) It uses `common`, `deflate`, `inflate`. [A51, K8]
- `variants/lean_zip` (library): "lean-zip's algorithm, with the same output." (author's words) It uses `common`. [A52, K9]
- `zip` (library): "Compression and decompression of whole buffers, in the zlib format (RFC 1950). The caller gives the room for the output. Both still allocate their tables, and may abort when memory runs out." (author's words) It uses `bytes`, `common`, `format`, `lemmas`, `variants/assembly`, `variants/faster`, `variants/lean_zip`. [A53, K10]
- `cli` (library): "The input and output of the programs `compress` and `decompress`." (author's words) [A15, K11]
- `format` (library): "The zlib format, defined by a slow decoder, `decode`. A contract can't call a function `f`, so it names `twin.f`, which the contract of `f` ties to what `f` returns." (author's words) [A37, K12]
- `lemmas` (library): "Lemmas about the format, and about vectors for proofs of assembly. It has no code." (author's words) It uses `format`. [A46, K13]
- `common` (library): "What both decoders and both writers of blocks share." (author's words) It uses `bytes`, `format`, `lemmas`. [A18, K14]
- `deflate` (library): "An encoder of deflate streams." (author's words) It uses `blocks`, `bytes`, `common`, `lemmas`. [A25, K15]
- `inflate` (library): "A decoder of deflate streams." (author's words) It uses `bytes`, `common`, `format`, `lemmas`. [A42, K16]
- `bytes` (library): "Wide loads and stores in a slice of bytes." (author's words) It uses `format`, `lemmas`. [A14, K17]
- `blocks` (library): "Writes literals and matches as the blocks of a deflate stream." (author's words) It uses `bytes`, `common`, `format`, `lemmas`. [A7, K18]

### Where it starts
- Program `benchmark/drivers/rattle`: its process goes through 233 function(s) in crates `benchmark/drivers/rattle` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes` → `inflate`. It may never end. [F2, R48, X3, X8, X2205, X1023, X504, X758, X2208]
- Program `compress`: its process goes through 183 function(s) in crates `compress` → `cli` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes`. It may never end. [F145, R940, X888, X896, X2222, X2205, X1023, X504, X958]
- Program `decompress`: its process goes through 64 function(s) in crates `decompress` → `cli` → `zip` → `variants/faster` → `inflate` → `common` → `bytes`. It may never end. [F148, R964, X909, X923, X2228, X2208, X1913, X809]
- Program `reference`: its process goes through 37 function(s) in crates `reference` → `cli` → `format`. It may never end. [F301, R2229, X2152, X2143]
- Program `round_trip`: its process goes through 234 function(s) in crates `round_trip` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes` → `inflate`. It ends on every run. [F304, R2256, X2159, X2222, X2205, X1023, X504, X758, X2208]
- Program `sized`: its process goes through 63 function(s) in crates `sized` → `cli` → `zip` → `variants/faster` → `inflate` → `common` → `bytes`. It may never end. [F305, R2273, X2189, X2191, X2228, X2208, X1913, X809]
- Other code can start at 103 public function(s) of the library crates `variants/assembly`, `variants/faster`, `variants/lean_zip`, `zip`, `cli`, `format`, `common`, `deflate`, `inflate`, `bytes`, `blocks`; each is a process of its own. [R2335, K7, K8, K9, K10, K11, K12, K14, K15, K16, K17, K18]

### What the programs call in other crates, and what that promises
- `compress_bound` of `zip`: When it returns: the result is `twin.stored_size len`. [C650, D139, F312]
- `compress` of `zip`: When it returns (`decodes`): `twin.decode (take result out.new)` is `Some data.now`. [C652, D97, F313]
- `compress` of `zip`: When it returns (`short`): `result` is at most `twin.stored_size (length data.now)`. [C653, D139, F313]
- `compress` of `zip`: When it returns (`window`): `take 1 (take result out.new)` is `[ 0x78 ]`. [C654, F313]
- `deflate` of `variants/faster`: When it returns: `Deflates data.now (take result out.new)` holds, and `result` is at most `deflate_bound (length data.now)` (`Deflated` unfolded once). [C644, D29, F308]
- `decompress` of `zip`: When it returns: `elim result [ | Ok n ↦ (n ≤ length out.new) × (twin.decode stream.now ≡ Some (take n out.new)) | Err Error.Invalid ↦ twin.decode stream.now ≡ None | Err Error.TooSmall ↦ (all : List ℕ) → twin.decode stream.now ≡ Some all → length out.new < length all ]` (original). [C655, D97, F314]
- `inflate` of `variants/faster`: When it returns: "An answer for the deflate stream at the start of `input`: the counts of bytes written and read." (author's words, on `Inflates`). [C645, A258, D149, F309]
- `read_input` of `cli`: Of its system calls, once it returns: depending on `result`: when `Some input`, `specs.Moved io.new input []` holds, and `ReadAll io.new` holds; when `None`, `¬ NoneFailed io.new` holds. [C248, D65, D66, D67, F111]
- `write_output` of `cli`: Of its system calls, once it returns: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." (author's words, on `Exits`). [C252, A149, D69, D68, F112]
- `zlib::decode` of `format`: When it returns: the result is `twin.decode stream.now`. [C513, D97, F261]

### Each process, crate by crate

<summary><code>benchmark/drivers/rattle</code>: 1 process (<code>main</code>), 2 functions</summary>

<summary><code>compress</code>: 1 process (<code>main</code>), 3 functions</summary>

<summary><code>decompress</code>: 1 process (<code>main</code>), 2 functions</summary>

<summary><code>reference</code>: 1 process (<code>main</code>), 2 functions</summary>

<summary><code>round_trip</code>: 1 process (<code>main</code>), 3 functions</summary>

<summary><code>sized</code>: 1 process (<code>main</code>), 1 function</summary>

<summary><code>variants/assembly</code>: 2 processes (<code>deflate</code>, <code>inflate</code>), 2 functions</summary>

<summary><code>variants/faster</code>: 2 processes (<code>deflate</code>, <code>inflate</code>), 2 functions</summary>

<summary><code>variants/lean_zip</code>: 2 processes (<code>deflate</code>, <code>inflate</code>), 2 functions</summary>

<summary><code>zip</code>: 3 processes (<code>compress</code>, <code>compress_bound</code>, <code>decompress</code>), 6 functions</summary>

<summary><code>cli</code>: 2 processes (<code>read_input</code>, <code>write_output</code>), 2 functions</summary>

<summary><code>format</code>: 16 processes (<code>adler32::adler32</code>, <code>bits::bits</code>, <code>bits::Bits::expect</code>, <code>bits::Bits::next</code>, 12 more), 35 functions</summary>

- `lemmas`: it has no function outside its tests and proofs. [K13]

<summary><code>common</code>: 29 processes (<code>bits::Bits::byte</code>, <code>bits::Bits::fill</code>, <code>bits::Bits::refill</code>, <code>bits::Bits::skip</code>, 25 more), 32 functions</summary>

<summary><code>deflate</code>: 1 process (<code>deflate</code>), 79 functions</summary>

<summary><code>inflate</code>: 17 processes (<code>header::header</code>, <code>inflate</code>, <code>symbols::symbols</code>, <code>table::Numbers::entry</code>, 13 more), 36 functions</summary>

<summary><code>bytes</code>: 14 processes (<code>copy32</code>, <code>equal_bytes</code>, <code>extend_match</code>, <code>load128</code>, 10 more), 14 functions</summary>

<summary><code>blocks</code>: 15 processes (<code>cuts::log</code>, <code>Blocks::either</code>, <code>Blocks::finish</code>, <code>Blocks::literal</code>, 11 more), 94 functions</summary>
````

**Canon table** (`tests/canon/zlib.md`, written before the first build, filled after). In the first view 7 of 12 are there, 3 partly,
and 2 not: S7 is one fold down, and S11 is nowhere. [V]

| # | Facts | First view | Folded or elsewhere |
|---|---|---|---|
| S1 | A54 (README) | **yes** :7 | |
| S2 | A50, A51, A52 | **partial** :20, :21, :22 the three variants, each in its author's words; that all prove the same theorem is not said | |
| S3 | A51, R2341 | **partial** :21 "A faster algorithm, all in Rattle."; the choice is not said there | **yes** :20347 the alias, its 5 choices and the default (Where to look) |
| S4 | A37 | **yes** :25 "defined by a slow decoder, `decode`" | |
| S5 | C652, C653, C655 | **partial** the contracts are quoted under "What the programs call in other crates", but not called the theorem | |
| S6 | C652 | **yes** :44 `twin.decode (take result out.new)` is `Some data.now` (in symbols) | :371 |
| S7 | M53, R2308, R2319 | **no** | **yes** :389, :435 |
| S8 | A22, V737 | **yes** `compress`; for `decompress` see S9 | :115 `CALL_FAILED`, which is `1` (:5769) |
| S9 | A23 | **yes** "with 2 if the stream is invalid" | :161 |
| S10 | R940, R964 | **yes** "It may never end." for both programs; the reason (a read or a write may block) is not said | :123, :167 |
| S11 | none | **no** the first README paragraph is quoted, not its limits | **no** |
| S12 | A46 | **yes** :26 | |

**Calls** in the workspace's own functions, 1,263 [V]:

| Inside one crate | Across its crates | To a crate below, outside it | Rattle's library | Ambiguous | External |
|---|---|---|---|---|---|
| 460 | 170 | 3 | 40 | 448 | 142 |

Most external calls are integer methods whose body a macro writes, such as `wrapping_add`, which rad2v doesn't expand [I].

**Speed** (three runs, headless Chrome, under load) [V]:

| Page, view | Select, median / p95 | Pan | Zoom |
|---|---|---|---|
| `zlib`, the gate's script (far zoom, crates as blocks) | 16.3 / 87.7 ms | 15.8 / 17.4 | 31.8 / 86.8 |
| `zlib`, staying at middle zoom (every room drawn) | 40.6 / 175.0 | 15.4 / 16.4 | 32.4 / 48.8 |
| Stress file, the gate's script | 32.6 / 145.9 | 15.6 / 16.5 | 28.6 / 104.5 |
| Stress file, staying at middle zoom | 41.2 / 147.7 | 15.3 / 16.4 | **88.6** / 109.6 |

The gate's script pans at far zoom, where `zlib` now draws 18 blocks and not 317 rooms, so I also measured middle zoom. `zlib` stays
within the targets there. The stress file's zoom does not (target 50); P5 never measured that view.

**Size** [V]: page 1,717,692 bytes, `.rad2v` 1,176,956 (gzip), `STORY.md` 3,002,967. Both limits hold, so all three are
committed, but GitHub won't render a Markdown file of 3 MB [I]; the page is the way to read it.

**Map** [V]: at far zoom each crate is one block with its status, and a selected process lights its path across them. Of 317 rooms
selected in turn, 0 were cut; once, a room on the selected path lay outside the pane.

## 7. What a workspace's reader still cannot tell

- That the three variants prove the same theorem, and that `faster` is what the programs use: the first is in the README only,
  the second is one tab away, in "Where to look".
- What `decompress` promises, in words: its contract is shown as original text.
- What the authors leave unproved: rad2v quotes only the README's first paragraph, not its limits (S11).
- What 448 ambiguous calls do. A process may miss steps after one.
- Whether three `third_party` functions are proved: `adler32`, which `zip` itself calls, and the `deflate` and `inflate` that
  `variants/lean_zip` calls. No verdict was captured for their crates. The Proof section of each caller says so, but the line
  "18 of 18 crates proved" at the top does not.
- Which of 317 rooms is which at middle zoom, without selecting: most names are hidden.

## 7b. The `exprc` workspace and the site pictures

Top-down story, as shown before any fold is opened [V]:

````markdown
## 1. The story, top-down

**`exprc`**: "This example is a compiler from a small expression language to x86 Linux executables, written in Rattle and proven correct against our formal model of x86 processors. …" (author's words) [A9]

- `exprc` is a workspace of 2 crates: 1 program(s) and 1 library crate(s), with 41 functions in all. [R396]
- Proof: 2 of 2 crates proved. [S51, S52]

### The crates, and what each is for
- `cli` (program): "Reads an expression, and writes an executable. This crate is proved safe, and has no contracts." (author's words) It uses `exprc`. [A1, K1]
- `exprc` (library): "A compiler from expressions to Linux programs for x86. The theorem is the contract of `compile`. A contract can't call a function `f`, so it names `twin.f`, which the contract of `f` ties to what `f` returns." (author's words) [A7, K2]

### Where it starts
- Program `cli`: its process goes through 37 function(s) in crates `cli` → `exprc`. It may never end. [F32, R315, X274]
- Other code can start at 10 public function(s) of the library crates `exprc`; each is a process of its own. [R397, K2]

### What the programs call in other crates, and what that promises
- `compile` of `exprc`: When it returns: "If writes succeed, every fair run prints the text, does nothing else and exits with zero." (author's words, on `Prints`). [C24, A18, D24, D23, F21]
- Without an `ensures` clause: `exprc: expr::free`. [F19]

### Each process, crate by crate

<summary><code>cli</code>: 1 process (<code>main</code>), 10 functions</summary>

<summary><code>exprc</code>: 10 processes (<code>assembler::assemble</code>, <code>assembler::encode</code>, <code>assembler::little_endian</code>, <code>compile</code>, 6 more), 31 functions</summary>
````

| # | Facts | First view | Folded |
|---|---|---|---|
| S1 | A9 (README), A7 | **yes** :7, :14 | |
| S2 | C24, A18 | **partial** :21 "every fair run prints the text"; that the text is the expression's value is not said there | **partial** :271 the same words |
| S3 | A17, C23, F of `interpret` | **no** | **partial** :551, :553 "What a compiled program should print."; that it defines the language's meaning is not said |
| S4 | A7, C24, D23 | **yes** :14 "The theorem is the contract of `compile`"; **partial** on what it says, :21 | the link from `Prints` to `twin.interpret` is only in the original clause |
| S5 | M1, R207, R208 | **no** | **yes** :278 "`compile` never panics, ends" |
| S6 | X174, X175 | **no** | **partial** :272 "is made of `evaluate::evaluate`, `link::link`"; that the theorem is their composition is not said |
| S7 | A1 | **yes** :13 | |
| S8 | A1 | **yes** :13 "This crate is proved safe, and has no contracts." | :42 "may panic, may not end, its IO is unconfined" |

Site pictures, `docs/img/site/`, 1600x1000 [V]. The Story and Proof pictures show their tab beside the map at far zoom.
`zlib-map-*` were over 600 KB and are saved with a 256-color palette. `python -m tests.iso_gates site` makes them again.

| File | Bytes |
|---|---|
| `cat-broken-proof-dark.png` | 311,994 |
| `cat-broken-proof-light.png` | 304,507 |
| `cat-map-dark.png` | 403,218 |
| `cat-map-light.png` | 395,499 |
| `cat-proof-dark.png` | 302,234 |
| `cat-proof-light.png` | 295,372 |
| `cat-story-dark.png` | 317,747 |
| `cat-story-light.png` | 310,051 |
| `exprc-map-dark.png` | 204,815 |
| `exprc-map-light.png` | 207,176 |
| `exprc-proof-dark.png` | 272,921 |
| `exprc-proof-light.png` | 268,480 |
| `exprc-story-dark.png` | 320,953 |
| `exprc-story-light.png` | 317,982 |
| `zlib-map-dark.png` | 292,679 |
| `zlib-map-light.png` | 288,299 |
| `zlib-proof-dark.png` | 367,441 |
| `zlib-proof-light.png` | 377,836 |
| `zlib-story-dark.png` | 411,502 |
| `zlib-story-light.png` | 421,470 |

## 8. Models and cost

| Model | Answers | Input tokens | Output tokens | USD, list price |
|---|---|---|---|---|
| `claude-haiku-5-5` (blind set) | 92 | 293,705 | 45,675 | 0.0486 |
| `gemini-3.5-flash-lite` (labels for `vec`) | 2 | 2,958 | 951 | 0.0033 |
| **Total, actual** | 94 | | | **0.0519** |
| **Total, worst case** | | | | **0.0519** (no failed attempt) |

Prices are the ones recorded in `rad2v/llm.py`; not looked up again [N]. The Google key is on the free tier, so its share was
probably not billed [I]. 3.8 Flash was not called.

## 9. On disk

| What | Size |
|---|---|
| `../rattle-evidence` | 11 MB, unchanged |
| `../rattle-src` | kept from earlier phases, unchanged; not measured |
| `out/` (ignored) | about 343 MB, from earlier phases, with the LLM cache; P7 keeps only the rebuilt sample behind the blind set (`out/p7/viz40`) |
| `examples/` | 11 MB (P6: 2.8), mostly `zlib` |
| `docs/img/` | 9.1 MB (P6: 3.0), 6.4 MB of it the site pictures |

## 10. Git

One commit, "P7: …", on `main`, pushed to `origin main`; the hash and the push's result are in the session's closing message. The
package version stays 0.6.0, and nothing is published.

## 11. Questions for steering

1. **The cap.** `cat` meets 220 lines exactly, partly by layout. Keep the cap, or count something steadier, such as visible words?
2. **The blind set.** Should the four fixed sentences be dropped, or scored apart?
3. **The README's limits.** Should the workspace story quote a README's sentences on what is *not* proved? That needs a rule for
   finding them that isn't a guess.
4. **Aliases.** Should the top of the story say which variant the programs use, not only "Where to look"?
5. **`zlib`'s `STORY.md`.** Keep 3 MB in git, or commit only the page and the `.rad2v`?
6. **The library.** Is an own verdict worth a VM run (2 to 3 USD), or is "no separate verdict captured" enough?
7. **Middle zoom.** Should a workspace's middle zoom open one crate at a time? It would fix both the crowding and the slower zoom.

## 12. Proposed P8 scope

1. Score the blind set from steering's labels: precision, recall and cost for the three verdict sets; keep the check or drop it.
2. Content templates for the shapes left as original (`HasFailed`, `decode`, `elim result [ Ok … | Err … ]`), counted over the corpus.
3. Middle zoom for a workspace: one crate open at a time.
4. At the top of the story: the alias that the programs use, and called crates outside the workspace with no verdict captured.
5. Fewer ambiguous calls: methods on integers and slices that Rattle's library writes by macro.
