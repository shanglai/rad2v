# REPORT P8a: honest headlines, the theorem in words, fewer unknown calls, one crate at a time

Date: 2026-12-27. Rattle is read at `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Evidence marks: **[V]** verified (run, or the
source line read), **[I]** inferred, **[N]** not checked. All parts, A to G, are done. No model was called and no cloud resource
was used.

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| U1 headline | **Pass** | zlib's proof line names `third_party/adler2/checksum`, `third_party/lean-zip/lean_deflate` and `third_party/lean-zip/lean_inflate`, 1 calling function each, and the library's three crates (167 functions). A test over all six projects fails if a called crate without a verdict is missing from the line. The map draws all 6 as blocks beside the parts floor, from the same status facts, and the legend explains them. Sentences changed: §3c. [V] |
| U2 theorem | **Pass** | exprc in the first view: S2 yes, S4 yes, S3 partial, S6 partial. zlib: S2 yes (as a fact about the contracts), S3 yes, S5 partial, S11 partial (was no). Lines shown: zlib 76, exprc 20 (limit 90; blank lines are not counted, with them zlib has 103). README headings listed with file and line: 9 for zlib, 5 for exprc. The scores are mine; steering judges. [V] |
| U3 formulas | **Pass** | §5. `decompress`'s contract reads by cases. 0 templates drop a condition: a test checks every template's example, and the 525 of 758 clauses in the six examples that a template words, 48 of them with a condition or cases, for each name and number of the original. [V] |
| U4 calls | **Pass** | §6. zlib: 590 calls that led nowhere → 92; exprc: 73 → 8. Each newly resolved call goes to a function with a file and line. 0 resolved by name alone with two candidates (test). Steps after an ambiguous call are marked in the story and on the map. [V] |
| U5 zoom | **Pass on select and zoom; pan to be re-measured** | One crate open at a time (test in Chrome). Medians on zlib and the stress file, far and middle: select at most 35.4 ms (limit 60), zoom 35.6 (limit 50), pan 35.3 (limit 33). An idle frame took 35.1 ms on this screen today, so 35.3 is one frame; without the frame limit, pan is 19.6 to 24.7. §7. zlib's page is 1,768,765 bytes (limit 3 MB). 24 pictures, the largest 520,884 bytes (limit 600,000). [V] |
| U6 bytes | **Pass here; Linux not run** | §8. Mechanism confirmed on this machine: two zlib builds write different bytes for the same data. That this is what happened on steering's Linux machine is [I] until the command in §8 runs there. The test that failed now compares data. [V] |
| U7 caps | **Pass** | `cat`'s Proof: 396 visible words (limit 400), fold titles counted, which P7 did not do. No line-cap test remains. `zlib/STORY.md` is out of git and ignored. Table in §5b. [V] |
| U8 intact | **Pass** | Full suite: 166 tests, all pass, 182.8 s. P7's S1, S2, S3, S5, S7, S10 and P6's N3, N5 are in it. N4: 936 room views on five pages (`cat`, `vec`, `zlib-compress`, `cat-broken`, stress), 0 cut rooms, 0 wrong strips, 0 wrong floor names, 0 library functions shown by id. P0's G1: 2,130 of 2,130 functions and 1,918 of 1,918 clauses, 0 misses; G2: two runs equal. 0 unresolved ids, 0 uncited statuses, 0 word-lint violations in the six stories. Seeds 1 and 42 give the committed data for every file of all six. R1 to R3 and R6's links pass on three projects. [V] |
| U9 clean | **Pass** | No cloud resource. LLM: 0 calls, 0.00 USD actual, 0.00 worst case. §2, §11. [V] |

Things that went wrong on the way, and stand corrected:

- **P7 said zlib's build file offers 5 choices. It offers 3** (`examples/zlib/BUILD.bazel:27`). rad2v had counted wrongly. Fixed, and noted in
  `tests/canon/zlib.md`. [V]
- The better call resolution reached library functions that exist twice, one per dialect, and the map showed them by internal id
  (`slice-impl-RefSlice-a-T-split_at`). P6's N4 gate caught it. They now carry their file and line. [V]
- The word lint read "what the function `f` returns, by its contract" as a claim about `f`'s IO: one false alarm in zlib. It
  now leaves out a function that is named only by that template phrase; a test shows that real IO claims are still caught. [V]
- Four status facts of zlib-compress and three of zlib were in the file with no sentence citing them. The Proof section's sentence
  that rests on them cites them now. [V]

**P5's R6 pixel comparison** was run: today's viewer and P7's (`ecc8322`), given the same three viz files, in the "2D only" layout. The boxes
of all 1,619 visible elements outside the map (cat 377, vec 899, zlib-compress 343) agree to 0.1 px. `python -m tests.iso_gates flat`
does it. This compares with P7's viewer; P4's was not compared [N]. [V]

## 2. Side effects outside the repo

| What | State |
|---|---|
| Scratch folder of the session (builds, the stress file, P7's viewer, logs) | Removed: the last step after the push; the closing message confirms it [V] |
| Headless Chrome, one at a time, each with a throwaway profile in the temp folder | 0 headless processes left, 0 profiles left [V] |
| Small folders that the suite's tests left in the temp folder (`tmp????????`) | Those of this session removed. The tests now use one folder that is deleted when Python ends. 175 from earlier phases (December 20 to 26) remain; I left them, as this session didn't make them. [V] |
| Cloud, service accounts, keys, SSH, bucket | Not touched. No key was used; only the secret scan read the key files, to look for their values. The examples with model wording replay cached answers with placeholder keys and a budget of 0. [V] |
| `../rattle-src`, `../rattle-evidence` | Read only. No script of the clone was run. [V] |

## 3. The top-down stories, before any fold is opened

### 3a. Proof headlines, old and new

zlib, P7:

> Proof: 18 of 18 crates proved. [S335 … S352]

zlib, P8a:

> Proof: of this workspace's 18 crates, 18 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: crates `third_party/adler2/checksum` (1 function), `third_party/lean-zip/lean_deflate` (1 function), `third_party/lean-zip/lean_inflate` (1 function); Rattle's library crates `alloc`, `core`, `std` (167 functions), built as part of this build. [S390, S391, S392, S393, S394, S395, S396, S397, S398, S399, S400, S401, S402, S403, S404, S405, S406, S407, S409, S411, S413, S414, S415, S416]

exprc, P7:

> Proof: 2 of 2 crates proved. [S51, S52]

exprc, P8a:

> Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `alloc`, `core`, `std` (25 functions), built as part of this build. [S64, S65, S66, S67, S68]

### 3b. The stories [V]

`zlib`:

````markdown
## 1. The story, top-down

**`zlib`**: "This example performs the [lean-zip experiment](https://leodemoura.github.io/static/etaps2026/#/1) in Rattle, implementing a compressor and decompressor for the `zlib` format (RFC 1950 and 1951) in Rattle and proven correct down to the x86 executable. …" (author's words) [A54]

- Its README (`examples/zlib/README.md`) has these sections: "The Top-Level Theorem" (`README.md:10`); "Three Implementations" (`README.md:83`); "The Algorithms" (`README.md:164`); "Inline Assembly" (`README.md:197`); "Performance (preliminary)" (`README.md:232`); "Connecting Rattle to AnTT" (`README.md:242`); "From Functions to Executables" (`README.md:262`); "What is Trusted" (`README.md:280`); "Origin" (`README.md:284`). [R2333]
- `zlib` is a workspace of 18 crates: 6 program(s) and 12 library crate(s), with 317 functions, not counting closures and what macros expand to. [R2334]
- Proof: of this workspace's 18 crates, 18 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: crates `third_party/adler2/checksum` (1 function), `third_party/lean-zip/lean_deflate` (1 function), `third_party/lean-zip/lean_inflate` (1 function); Rattle's library crates `alloc`, `core`, `std` (167 functions), built as part of this build. [S390, S391, S392, S393, S394, S395, S396, S397, S398, S399, S400, S401, S402, S403, S404, S405, S406, S407, S409, S411, S413, S414, S415, S416]
- 1 source file(s) belong to no Rattle crate, so no build here checks them, and this story leaves them out: `examples/zlib/benchmark/drivers/miniz_oxide.rs`. [R2335]
- Crates `benchmark/drivers/rattle`, `zip` use `//examples/zlib:codec`, a name in the build file (`examples/zlib/BUILD.bazel:27`) for one of 3 crates: `variants/assembly`, `variants/lean_zip`, `variants/faster`. Its default is `variants/faster`, and that is the one in this story. [R2336, K7, K9, K8]
- These 3 crates state the same contract: in each, `deflate` and `inflate` have the same clauses, word for word, and the clauses use the same definitions (`Deflated`, `deflate_bound`, `Inflates`). [R2337, C641, C642, C643, C647, C648, C649, C644, C645, C646, D29, D9, D149]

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

- Program `benchmark/drivers/rattle`: its process goes through 252 function(s) in crates `benchmark/drivers/rattle` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes` → `inflate`; 70 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F2, R48, X3, X8, X2206, X1024, X505, X759, X2209]
- Program `compress`: its process goes through 197 function(s) in crates `compress` → `cli` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes`; 49 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F145, R940, X889, X897, X2223, X2206, X1024, X505, X959]
- Program `decompress`: its process goes through 71 function(s) in crates `decompress` → `cli` → `zip` → `variants/faster` → `inflate` → `common` → `bytes`; 9 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F148, R964, X910, X924, X2229, X2209, X1877, X759]
- Program `reference`: its process goes through 38 function(s) in crates `reference` → `cli` → `format`; 6 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F301, R2229, X2153, X2144]
- Program `round_trip`: its process goes through 253 function(s) in crates `round_trip` → `zip` → `variants/faster` → `deflate` → `blocks` → `common` → `bytes` → `inflate`; 55 of their calls lead to nothing that rad2v resolved, so there may be more. It ends on every run. [F304, R2256, X2160, X2223, X2206, X1024, X505, X759, X2209]
- Program `sized`: its process goes through 70 function(s) in crates `sized` → `cli` → `zip` → `variants/faster` → `inflate` → `common` → `bytes`; 12 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F305, R2273, X2190, X2192, X2229, X2209, X1877, X759]
- Other code can start at 103 public function(s) of the library crates `variants/assembly`, `variants/faster`, `variants/lean_zip`, `zip`, `cli`, `format`, `common`, `deflate`, `inflate`, `bytes`, `blocks`; each is a process of its own. [R2338, K7, K8, K9, K10, K11, K12, K14, K15, K16, K17, K18]

### What the programs call in other crates, and what that promises

- `compress_bound` of `zip`: When it returns: the result is `twin.stored_size len`. [C651, D139, F312]
- `compress_bound` of `zip` ends on every run, and never panics. [R2299, R2300]
- `compress` of `zip`: When it returns (`decodes`): `twin.decode (take result out.new)` is `Some data.now`. [C653, D97, F313]
- `twin.decode` is what the function `zlib::decode` returns, by its contract. By definition, `decode` is `all_of stream`, where `all_of` is "what p gives, if it takes the whole input" (author's words). [D97, F261, C514, D185, A284]
- `compress` of `zip`: When it returns (`short`): `result` is at most `twin.stored_size (length data.now)`. [C654, D139, F313]
- `twin.stored_size` is what the function `compress_bound` returns, by its contract ("The room that `compress` needs for `len` bytes. No stream that it writes is longer.", author's words). By definition, `stored_size n` is `6 + n + 5 * (n / 65535 + 1)`. [D139, F312, C651, A280]
- `compress` of `zip`: When it returns (`window`): `take 1 (take result out.new)` is `[ 0x78 ]`. [C655, F313]
- `compress` of `zip` ends on every run, and never panics. It is made of `flg`, `deflate` of `variants/faster`, `trailer`, `put` of `bytes`. [R2308, R2309, X2221, X2223, X2224, X2225]
- `deflate` of `variants/faster`: When it returns: "The first n bytes of `out` are such a stream, which is no longer than stored blocks." (author's words, on `Deflated`). Here `content` is `data.now` and `out` is `out.new` and `n` is `result`. [C645, D29, A285, F308]
- `deflate` of `variants/faster`: When it returns: `Deflates data.now (take result out.new)` holds, and `result` is at most `deflate_bound (length data.now)` (`Deflated` unfolded once). [C645, D29, F308]
- `deflate` of `variants/faster` ends on every run, and never panics. It is made of `deflate` of `deflate`. [R2284, R2285, X2206]
- `decompress` of `zip`: When it returns: on success with `n`, `n` is at most `length out.new`, and `twin.decode stream.now` is `Some (take n out.new)`; on `Error.Invalid`, `twin.decode stream.now` is `None`; on `Error.TooSmall`, for every `all` of `List ℕ`, if `twin.decode stream.now` is `Some all`, then `length out.new` is less than `length all`. [C656, D97, F314]
- `decompress` of `zip` ends on every run, and never panics. It is made of `is_header`, `inflate` of `variants/faster`, `trailer`. [R2319, R2320, X2228, X2229, X2230]
- `inflate` of `variants/faster`: When it returns: "An answer for the deflate stream at the start of `input`: the counts of bytes written and read." (author's words, on `Inflates`). [C646, A257, D149, F309]
- `inflate` of `variants/faster` ends on every run, and never panics. It is made of `inflate` of `inflate`. [R2288, R2289, X2209]
- `read_input` of `cli`: Of its system calls, once it returns: depending on `result`: when `Some input`, `specs.Moved io.new input []` holds, and `ReadAll io.new` holds; when `None`, it is not so that `NoneFailed io.new` holds. [C249, D65, D66, D67, F111]
- `read_input` of `cli` may never end, and never panics. [R776, R777]
- `write_output` of `cli`: Of its system calls, once it returns: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." (author's words, on `Exits`). [C253, A148, D69, D68, F112]
- `write_output` of `cli` may never end, and never panics. [R782, R783]
- `zlib::decode` of `format`: When it returns: the result is `twin.decode stream.now`. [C514, D97, F261]
- `zlib::decode` of `format` ends on every run, and never panics. It is made of `zlib::is_header`, `parser::require`, `deflate::inflate`, `adler32::adler32`. [R1920, R1921, X1856, X1857, X1862, X1858, X1859]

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

`exprc`:

````markdown
## 1. The story, top-down

**`exprc`**: "This example is a compiler from a small expression language to x86 Linux executables, written in Rattle and proven correct against our formal model of x86 processors. …" (author's words) [A9]

- Its README (`examples/exprc/README.md`) has these sections: "The Top-Level Theorem" (`README.md:11`); "Connecting Rattle to AnTT" (`README.md:45`); "Connecting to the x86 Model" (`README.md:82`); "Structure of the Proof" (`README.md:104`); "What is Trusted" (`README.md:132`). [R396]
- `exprc` is a workspace of 2 crates: 1 program(s) and 1 library crate(s), with 41 functions, not counting closures and what macros expand to. [R397]
- Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `alloc`, `core`, `std` (25 functions), built as part of this build. [S64, S65, S66, S67, S68]

### The crates, and what each is for

- `cli` (program): "Reads an expression, and writes an executable. This crate is proved safe, and has no contracts." (author's words) It uses `exprc`. [A1, K1]
- `exprc` (library): "A compiler from expressions to Linux programs for x86. The theorem is the contract of `compile`. A contract can't call a function `f`, so it names `twin.f`, which the contract of `f` ties to what `f` returns." (author's words) [A7, K2]

### Where it starts

- Program `cli`: its process goes through 37 function(s) in crates `cli` → `exprc`; 5 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F32, R315, X274]
- Other code can start at 10 public function(s) of the library crates `exprc`; each is a process of its own. [R398, K2]

### What the programs call in other crates, and what that promises

- `compile` of `exprc`: When it returns: "If writes succeed, every fair run prints the text, does nothing else and exits with zero." (author's words, on `Prints`). Here `executable` is `result` and `text` is `twin.interpret expr`. [C24, D24, A23, F21]
- `compile` of `exprc`: When it returns: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file result) launch λ _ trace status. Wrote (twin.interpret expr) trace × (status ≡ exited 0)` holds (`Prints` unfolded once). [C24, D24, D23, F21]
- `twin.interpret` is what the function `interpret` returns, by its contract ("What a compiled program should print.", author's words). By definition, `interpret e` is `line (eval e)`, where `line` is "The number, and a line feed." (author's words), and `eval` is what the function `expr::Expr::eval` returns, read as `word result`, by its contract. [D23, F20, C23, A17, D26, A24, D13, F18, C22]
- `compile` of `exprc` ends on every run, and never panics. It is made of `evaluate::evaluate`, `link::link`. [R207, R208, X174, X175]
- Without an `ensures` clause: `exprc: expr::free`. [F19]

### Each process, crate by crate

<summary><code>cli</code>: 1 process (<code>main</code>), 10 functions</summary>

<summary><code>exprc</code>: 10 processes (<code>assembler::assemble</code>, <code>assembler::encode</code>, <code>assembler::little_endian</code>, <code>compile</code>, 6 more), 31 functions</summary>
````

### 3c. Every summary sentence that changed

Each count was put to the same test: does it leave out something that a reader would think is in it?

| Where | Before | Now |
|---|---|---|
| Workspace, proof line | "N of N crates proved" | crates with a verdict, crates without one, and the called crates outside with none captured, by name |
| Single crate, proof line | the crate's verdict only | the same, then the crates outside, the library's by what the build's record says |
| Proof tab, each crate of a workspace | the crate's verdict only | the same, for that crate's own calls |
| Workspace, size | "with N functions" | "…, not counting closures and what macros expand to" |
| Programs | "goes through N function(s)" | "…; N of their calls lead to nothing that rad2v resolved, so there may be more" |
| Call counts | "rad2v read N calls" | "…, besides N macro(s) and N value(s) built by a constructor" |
| Ends of a function | "`copy` has no other end: 3 in all" | "The body of `copy` has no other end: 3 in all, each listed above; a call in it may still panic or never return." |
| Proof tab, library and other crates | "uses the contracts of N function(s)" | "at least N", where some call is unresolved |
| Proof tab, one build | "proves every function of its crate, or none" | "proves every function that its crate's rule covers, or none" |

## 4. Canon tables

### `zlib`

Same legend. Line numbers are in the `STORY.md` that `README.md`'s command writes from the committed `zlib.rad2v` (P8a took
that file out of git); the page's Story tab shows the same sentences in the same order. [V: lines read from that file]

One correction to P7's table: S3 said "its 5 choices". The build file lists 3 (`BUILD.bazel:27`); rad2v had said five.
The sentence now says 3.

| # | Facts | First view | P7's first view |
|---|---|---|---|
| S1 | A54 (README) | **yes** :7 | yes |
| S2 | R2337, C641 to C649, D9, D29, D149 | **yes, as a fact about the contracts** :14 "These 3 crates state the same contract": the same clauses, word for word, over the same definitions, which it names. The authors' phrase "the same theorem" is not used | partial |
| S3 | R2336, K7, K8, K9 | **yes** :13 the name, the build file's line, its 3 choices, the default `variants/faster`, "and that is the one in this story" | partial |
| S4 | A37 | **yes** :29 "defined by a slow decoder, `decode`" | yes |
| S5 | C653 to C656 | **partial** :51 to :61 the contracts of `compress` and `decompress` in `zip`, with what `twin.decode` is; :9 the README's heading "The Top-Level Theorem" with its line; no sentence calls these contracts the theorem | partial |
| S6 | C653, D97, F261, C514 | **yes** :51, :52 `twin.decode (take result out.new)` is `Some data.now`, and `twin.decode` is what `zlib::decode` returns (partly in symbols) | yes |
| S7 | R2308, R2309, R2319, R2320 | **yes** :56, :61 "ends on every run, and never panics" | no |
| S8 | A22 | **yes** :19 | yes |
| S9 | A23 | **yes** :20 | yes |
| S10 | R940, R964 | **yes** :40, :41 "It may never end." for both programs; the reason is not said | yes |
| S11 | R2333 | **partial** :9 only the heading "What is Trusted", with its line in the README; what it says is not repeated | no |
| S12 | A46 | **yes** :30 | yes |

### `exprc`

Same legend. Line numbers are in `examples/stories/exprc/STORY.md` as committed by P8a. [V: lines read from the committed file]

| # | Facts | First view | P7's first view |
|---|---|---|---|
| S1 | A9 (README), A7 | **yes** :7, :16 | yes |
| S2 | C24, D24, A23, D23, D26, A24, D13, C22 | **yes** :25 "every fair run prints the text", with `text` = `twin.interpret expr`; :27 `interpret e` is `line (eval e)`: "The number, and a line feed.", and `eval` is what `expr::Expr::eval` returns | partial |
| S3 | D23, F20, C23, A17 | **partial** :27 `twin.interpret` is what the function `interpret` returns, "What a compiled program should print."; the README's heading "The Top-Level Theorem" is listed with its line (:9); that the interpreter defines the language's meaning is not said | no |
| S4 | A7, C24, D24, D23, F20 | **yes** :16 "The theorem is the contract of `compile`"; :25 the program prints `twin.interpret expr`; :27 which is what `interpret` returns | partial |
| S5 | R207, R208 | **yes** :28 "ends on every run, and never panics" | no |
| S6 | X174, X175 | **partial** :28 "It is made of `evaluate::evaluate`, `link::link`"; that the theorem is their composition is not said | no |
| S7 | A1 | **yes** :15 | yes |
| S8 | A1 | **yes** :15 | yes |

## 5. Formulas

**Shapes of the corpus's 1,936 project clauses**, counted before the templates were chosen and again now [V]
(`python -m tests.shapes CORPUS.json`):

| Shape (template, or why no template fits) | Worded | Clauses |
|---|---|---|
| body.eq.result | yes | 348 |
| body.eq | yes | 261 |
| body.le | yes | 257 |
| body.lt | yes | 193 |
| body.forall | yes | 80 |
| body.holds | yes | 59 |
| `λ` at the top | no | 57 |
| body.false | yes | 20 |
| a type, not a statement | no | 13 |
| body.true | yes | 8 |
| body.in | yes | 6 |
| body.implies | yes | 5 |
| body.elim.result | yes | 4 |
| body.elim | yes | 3 |
| body.let | yes | 3 |
| body.ne | yes | 2 |
| body.elim.cases | yes | 2 |
| empty | no | 1 |
| body.not | yes | 1 |
| an application of a named definition, no structure of its own: `Own` 26, `Kept` 23, `Nearest` 20, `pre` 14, `Keeps` 13, `Reads` 13, `MayLock` 13, `post` 12, `Exits` 11, `All` 11, `Passed` 10, `Ready` 10, `machine_code` 9, `Triple` 8, … | no, by clause body (its definition is worded in the Proof section where it can be) | 613 |

**Share of clause bodies worded: 1,252 of 1,936 (64.7%).** The same counter gives 1,236 (63.8%) for P7's templates. P3's 64.6% was counted another
way, so it doesn't compare exactly [I]. The share hardly moves, because what is left is bare applications of a named definition,
and those get their words from the definition, in the Proof section:

| Project | P7: worded / original | P8a: worded / original |
|---|---|---|
| `cat` | 4 / 1 | 7 / 0 |
| `cat-broken` | 4 / 1 | 7 / 0 |
| `vec` | 1 / 5 | 4 / 2 |
| `zlib-compress` | 4 / 1 | 4 / 1 |
| `exprc` | 13 / 16 | 16 / 17 |
| `zlib` | 85 / 93 | 139 / 62 |

The totals grew because a worded definition leads to the names inside it. So the original ones fell in zlib from 93 of 178 to 62 of 201, but in
exprc from 16 of 29 to 17 of 33: **exprc's share improved little (55% to 52% original)**. What is left there are short definitions that compute a value
(`rax`, `slot`, `digit`, `BinOp-eval`, `low_bytes`), whose bodies have no shape that a template covers. [V]

New templates: results by cases (`body.elim.cases`), `let`, "it is not so that", records, membership, boolean equality; for values,
"what the function `f` returns, by its contract" and "is true when …". `cat`'s `HasFailed` and the `decode` of the `zlib` workspace have words now; `zlib-compress`'s own `decode`, a different definition (`all_of stream`), does not. A body
with a part that can't be worded stays original whole, and is marked.

`decompress`'s contract as now worded [V]:

> `decompress` of `zip`: When it returns: on success with `n`, `n` is at most `length out.new`, and `twin.decode stream.now` is `Some (take n out.new)`; on `Error.Invalid`, `twin.decode stream.now` is `None`; on `Error.TooSmall`, for every `all` of `List ℕ`, if `twin.decode stream.now` is `Some all`, then `length out.new` is less than `length all`. [C656, D97, F314]

### 5b. Word counts [V]

`python -m tests.words`. Ids, link targets and tags aren't counted; the title of a closed fold is.

| Project | Story: visible words | Story: all words | Story: lines shown | Proof: visible words | Proof: all words |
|---|---|---|---|---|---|
| `cat` | 763 | 763 | 41 | 396 | 710 |
| `cat-broken` | 781 | 781 | 42 | 469 | 790 |
| `vec` | 346 | 1,621 | 25 | 165 | 1,078 |
| `zlib-compress` | 627 | 627 | 38 | 366 | 598 |
| `exprc` | 449 | 9,198 | 20 | 198 | 2,988 |
| `zlib` | 1,586 | 85,901 | 76 | 935 | 33,390 |

## 6. Calls

P7's six columns [V]:

| | Inside one crate | To another crate of the workspace | To a crate below it | Rattle's library | Ambiguous | External | All |
|---|---|---|---|---|---|---|---|
| zlib, P7 | 460 | 170 | 3 | 40 | 448 | 142 | 1,263 |
| zlib, P8a | 510 | 195 | 3 | 463 | 79 | 13 | 1,263 |
| exprc, P7 | 93 | 2 | 0 | 12 | 66 | 7 | 180 |
| exprc, P8a | 93 | 2 | 0 | 77 | 8 | 0 | 180 |

**How.** rad2v expands the library's item-level `macro_rules!` from their text, and reads a receiver's type where the source states it. Then
it follows the lookup order of Rattle's own type checker (`compiler/typeck/src/checker/methods/search.rt`) and its rule for the two dialects
(`compiler/resolve/src/definitions.rt:554-571`). If two functions fit, or a trait's blanket impl may apply, the call stays ambiguous.

**Checks.** 187 calls of zlib that P7's rules already resolved on other grounds were resolved again by type: 187 agree, 0 differ. Of a
sample of 22 (seed 987654) I read the calls against the types that rad2v gave them, and found none wrong. No compiler output was compared [N]. [V]

**Most frequent names still ambiguous**, zlib: `unwrap` 10, `min` 8, `wrapping_sub` 5, `len` 5, `to_array` 5, `next` 4, `wrapping_add` 4, `skip` 3,
`wrapping_mul` 3, `extend_zeroed` 3 (and `finish` 3). exprc, all 8: `cast_unsigned` 2, `ok` 2, `to_string`, `push`, `len`, `parse`. [V]

**Why they stay.** The receiver is a result whose type depends on inference: a generic function's type parameter, a closure's result, an iterator
adapter, or a literal with no type written near it. zlib's 13 external calls are constructors of vector types, such as `u64x4::splat`, whose
macros sit in another library crate and take forms that rad2v doesn't expand. [I, from reading a part of them]

**Marks.** zlib: 128 sentences and 561 of 5,033 call edges come after an ambiguous call; exprc: 20 and 12 of 337. An edge is counted once for each
process that has it. [V]

## 7. Speed, sizes, pictures

Headless Chrome, 1600×1000, 90 samples per number, medians / 95th percentile in ms. The machine's load was 2% to 26% before the four
runs and 4% after the last. [V]

| | Select | Pan | Zoom | Idle frame |
|---|---|---|---|---|
| Limit (median) | 60 | 33 | 50 | |
| zlib, far | 35.4 / 107.1 | 35.3 / 36.2 | 35.5 / 36.3 | 35.1 |
| zlib, middle | 35.3 / 107.5 | 35.2 / 36.2 | 35.6 / 36.3 | 35.0 |
| Stress, far | 35.3 / 92.1 | 35.0 / 36.1 | 35.1 / 37.5 | 35.0 |
| Stress, middle | 35.3 / 103.5 | 35.0 / 36.1 | 35.0 / 36.0 | 35.0 |
| zlib, far, no frame limit | 17.3 / 98.2 | 19.6 / 21.1 | 21.0 / 22.2 | |
| zlib, middle, no frame limit | 24.4 / 111.3 | 19.9 / 21.0 | 21.1 / 22.4 | |
| Stress, far, no frame limit | 24.7 / 93.6 | 22.8 / 23.8 | 21.5 / 34.3 | |
| Stress, middle, no frame limit | 31.4 / 104.6 | 24.7 / 28.0 | 24.4 / 30.8 | |

Today Chrome gave this machine a frame every 35 ms, where P7 had about 16, so no step can read less than 35. Pan's 35.3 is over its limit for that
reason [I], and is **to be re-measured** on a screen with a normal frame rate:

```powershell
python -m tests.iso_gates perf examples\stories\zlib\index.html
```

Add `--middle` for middle zoom, and `--unlimited` for the cost without the frame limit. P7's worst number, the stress file's zoom at middle, was 88.6 ms;
it is 24.4 without the frame limit. The slowest 5% of selections still take about 100 ms.

All of it was measured on the final build. [V]

| Project | `.rad2v` | `index.html` | `STORY.md` | Data SHA-256 |
|---|---|---|---|---|
| `cat` | 110,778 | 182,732 | 36,487 | `d478e6b8d1aac281b2080c5d803476f6e22f4eaa578e20d9a0b701f3d18cfb68` |
| `cat-broken` | 114,206 | 184,019 | 37,723 | `afe9ec47b96cf6b0df1db171e7ff0c7d3677c4ac358c97313c9e1fd316a92e6e` |
| `vec` | 331,319 | 209,632 | 77,206 | `e1a0e41d87d3660847a29081fd38e8aa2f97c1b2e96a28d6304a85b097e5040a` |
| `zlib-compress` | 160,004 | 194,177 | 47,515 | `a2b113c982d0b4468079a8d13c6dfa3915c28459edd51a2d7b9e8839a62b9747` |
| `exprc` | 1,179,633 | 356,502 | 352,489 | `568410c85d1d38973a44373ec11624de2475239ed02b21a5a9be8ec2e0d5b835` |
| `zlib` | 1,206,916 (gzip) | 1,768,765 | 3,109,635 (not tracked) | `b663bd49a68a9e53537379025788f57f63eb2848817a744d3aff734c61adafa0` |

Stress file: page 1,492,635 bytes.

Pictures in `docs/img/site/`, 1600×1000; `zlib-crate` and `exprc-crate` are new, with one crate open at middle zoom [V]:

| Picture | Dark, bytes | Light, bytes |
|---|---|---|
| `cat-broken-proof` | 264,860 | 258,772 |
| `cat-map` | 354,822 | 345,312 |
| `cat-proof` | 247,579 | 243,024 |
| `cat-story` | 268,079 | 261,318 |
| `exprc-crate` | 520,884 | 505,685 |
| `exprc-map` | 318,021 | 313,329 |
| `exprc-proof` | 281,210 | 275,017 |
| `exprc-story` | 318,747 | 312,442 |
| `zlib-crate` | 193,858 | 197,850 |
| `zlib-map` | 406,953 | 399,744 |
| `zlib-proof` | 416,851 | 408,734 |
| `zlib-story` | 417,186 | 410,250 |

`zlib-map` and `exprc-map` now show the workspace as blocks; the opened crate has its own picture. `zlib-crate` is saved with 256 colors to fit the limit.

## 8. The same bytes on another machine

**Cause.** `index.html` and `--gzip` hold compressed data, and the bytes depend on which zlib library Python was built with. On this machine the
data of `vec`'s page, compressed with the same settings by [V]:

| zlib | Bytes equal to the committed page's | Decompresses to the same data |
|---|---|---|
| Python's, 1.3.1 | yes | yes |
| Perl's, 1.2.12 | yes | yes |
| Node's, 1.3.2.1-motley | **no** (40,610 bytes, not 40,507) | yes |

So different bytes with equal data do happen. That it is what steering saw on Linux is [I].

**Fix.** Compare the data, not the compressed bytes. I chose this because embedding zlib's data uncompressed would break the 3 MB limit, and a compressor of rad2v's
own would be slow code to maintain for no gain to a reader. `index.html` carries `data-sha256`, the hash of its uncompressed data; the test compares the page
around the data block and the data in it, and also passes a page made with another compression level. `--gzip` files are compared the same way.
`README.md` and `docs/FORMAT.md` say what is guaranteed (the data) and what isn't (compressed bytes).

**For steering, on Linux, in a clone of this commit** (Python 3.11 or later, nothing else needed):

```bash
python3 -m tests.examples digest
```

It must print these 12 lines, each starting with "same data" and with the same hash. The words in brackets may be "(other bytes)" instead of "(same bytes)" on the
lines of `index.html` and `zlib.rad2v`; that is the cause above. On the other `.rad2v` lines they must be "(same bytes)". The exit status must be 0.

```
same data d478e6b8d1aac281b2080c5d803476f6e22f4eaa578e20d9a0b701f3d18cfb68 cat/cat.rad2v (same bytes)
same data d478e6b8d1aac281b2080c5d803476f6e22f4eaa578e20d9a0b701f3d18cfb68 cat/index.html (same bytes)
same data afe9ec47b96cf6b0df1db171e7ff0c7d3677c4ac358c97313c9e1fd316a92e6e cat-broken/cat-broken.rad2v (same bytes)
same data afe9ec47b96cf6b0df1db171e7ff0c7d3677c4ac358c97313c9e1fd316a92e6e cat-broken/index.html (same bytes)
same data e1a0e41d87d3660847a29081fd38e8aa2f97c1b2e96a28d6304a85b097e5040a vec/vec.rad2v (same bytes)
same data e1a0e41d87d3660847a29081fd38e8aa2f97c1b2e96a28d6304a85b097e5040a vec/index.html (same bytes)
same data a2b113c982d0b4468079a8d13c6dfa3915c28459edd51a2d7b9e8839a62b9747 zlib-compress/compress.rad2v (same bytes)
same data a2b113c982d0b4468079a8d13c6dfa3915c28459edd51a2d7b9e8839a62b9747 zlib-compress/index.html (same bytes)
same data 568410c85d1d38973a44373ec11624de2475239ed02b21a5a9be8ec2e0d5b835 exprc/exprc.rad2v (same bytes)
same data 568410c85d1d38973a44373ec11624de2475239ed02b21a5a9be8ec2e0d5b835 exprc/index.html (same bytes)
same data b663bd49a68a9e53537379025788f57f63eb2848817a744d3aff734c61adafa0 zlib/zlib.rad2v (same bytes)
same data b663bd49a68a9e53537379025788f57f63eb2848817a744d3aff734c61adafa0 zlib/index.html (same bytes)
```

Then the test that failed there:

```bash
python3 -m unittest tests.test_p4.Page
```

It must end with "OK".

## 9. What a reader still can't tell

**zlib**

- Whether the three `third_party` crates would be proved. The evidence has no verdict for them; P8b's machine could make one.
- That the contracts of `compress` and `decompress` *are* the theorem. The story shows them and points to the README's heading.
- What the authors trust and don't prove. Only the heading "What is Trusted" is shown, with its line.
- What `Deflates`, `Inflates` and `decode` mean all the way down. The story stops one definition in.
- What the programs do with the other two variants, step by step. Only their contracts are compared.
- Where 92 calls lead.

**exprc**

- That the interpreter *defines* the language's meaning. The story says what `interpret` returns and how it is computed.
- That the theorem follows by composing `evaluate` and `link`. The story says only that `compile` is made of them.
- What `Correct x86Isa host …`, the statement about the x86 model, says. It is quoted as a formula.
- 17 definitions, most of them small computations on registers, bytes and numbers, stay original.

## 10. Models and cost

| | Calls | Tokens | Actual, USD | Worst case, USD |
|---|---|---|---|---|
| Anthropic | 0 | 0 | 0.00 | 0.00 |
| Google | 0 | 0 | 0.00 | 0.00 |

**`vec` lost its two model-worded stories** (`STORY.llm.anthropic.md`, `STORY.llm.google.md`). Templates now word four of the five clauses a model used to word, so
the cached answers no longer fit its prompt, and a new call was not worth making for one clause. That clause shows its original text. `cat` and
`zlib-compress` keep theirs, from the cache. [V]

## 11. On disk

| What | Size |
|---|---|
| `../rattle-evidence` | 11 MB, unchanged |
| `../rattle-src` | kept from earlier phases, unchanged; not measured |
| `out/` (ignored) | 343 MB, from earlier phases; nothing was added in this one |
| `examples/` | 7.4 MB (P7: 11), without `zlib`'s `STORY.md` |
| `docs/img/` | 11 MB (P7: 9.1), with the four new pictures |

## 12. Git

One commit, "P8a: …", on `main`, pushed to `origin main`. A commit can't hold its own hash, so the hash and the push's result are in the session's
closing message; `git log -1` shows the hash. The staged diff and `out/`, `reports/`, `examples/`, `docs/` and `tests/` were scanned for key prefixes before it: 0 matches (the values of the keys themselves were looked for too).
Version not bumped, nothing published. The blind set was not opened or scored; its tests ran.

## 13. Questions for steering

1. **README's limits.** The first view names the section "What is Trusted" but not what it says (canon zlib S11). Is the pointer enough for the public page, or
   should a fold under the headings quote that section whole?
2. **"The same contract".** rad2v says it when the clauses are equal word for word over the same definitions. Is that the wording you want in public, given that
   the authors write "the same theorem"?
3. **exprc's second line about `compile`** is the formula of `Prints`, right after the author's sentence that says it in words. Keep it in the first view, or fold it?
4. **`vec`'s model wording.** Leave it out, or approve one call for its one clause (well under 0.01 USD by the size of the prompt [I])?
5. **For P8b:** verdict builds of the three `third_party` crates would let zlib's headline say whether they are proved. Shall they be first on its list?
6. **The build got slower.** Reading the library's macros and types adds time: zlib takes about 42 s alone on this machine, exprc about 30 s. P7's times weren't
   recorded, so I can't say by how much. Is a cache of the library's facts worth a phase?
