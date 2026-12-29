# The story of `compress`

Rendered by rad2v 0.7.0 from the viz file, with feature texts worded by `claude-haiku-5-5` (anthropic) where no template and no author's comment words them: 0 accepted, 0 rejected (shown as original text), 0 sentence(s) kept but marked "not established by the facts it cites", and 0 kept but marked "read as contradicted by the claim check, which is on trial". Every other line is the same as `STORY.md`. Model-worded lines are labelled.

## 1. The story, top-down

**`compress`**: "`compress [0..10]`, from standard input to standard output. It exits with 0, or with 1 if a read or a write fails. It may abort when memory runs out." (author's words) [A1]

- It promises: after each system call: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output." (author's words, on `OnCourse`). [C3, A2, D1, D2, D4]
- It promises: of its system calls, once it returns: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." (author's words, on `Exits`). [C4, A3, D5, D6, D4]
- Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic; rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). [M1, R7]
- Proof: Proved (crate verdict): the verdict build of crate `examples/zlib/compress` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: crates `examples/zlib/cli` (1 function), `examples/zlib/zip` (1 function); Rattle's library crates `alloc` (1 function), `core` (1 function), `std` (1 function). [S16, S18, S20, S21, S22, S23]
- To do that it has 1 process(es): `main`. [R25, R26]

### Process `main`

- `main` is made of `level`, `encode`. [X2, X3]
- `main` calls `cli::read_input()` once, unguarded, and binds its result to `Some(input)`. [X1]
- The contract of `read_input` says, after each system call: `Own (OnCourse λ _ _. ⊥) io.log`. [X8, C1]
- `main` ends with `cli::CALL_FAILED` when `cli::read_input()` does not match `Some(input)`. [X5]
- `main` calls `level()` when `cli::read_input()` matches `Some(input)`, in the argument `&encode(&input, level())` of `cli::write_output`. [X2]
- `main` calls `encode(&input, level())` when `cli::read_input()` matches `Some(input)`, in the argument `&encode(&input, level())` of `cli::write_output`. [X3]
- `main` calls `cli::write_output(&encode(&input, level()))` when `cli::read_input()` matches `Some(input)`, and returns its result. [X4]
- The contract of `write_output` says, after each system call: `Own (OnCourse λ read wrote. (read ≡ bytes_in 0 io.old) × (wrote ≡ output.now)) io.log`. [X9, C2]
- `main` ends with `cli::write_output(&encode(&input, level()))` when `cli::read_input()` matches `Some(input)`. [X6]
- The body of `main` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X7, X5, X6]
- `main` never panics, may not end, its IO is confined; status `verdict` (crate). [M1, R6, R7, R8, S1]
- `level` is called by `main` when `cli::read_input()` matches `Some(input)`. [X2]
- Of `level`, its author says: "It is 6 unless the first argument is another." (author's words) [A4]
- `level` calls the library's `std::env::args()` once, unguarded, and binds its result to `mut arguments`. [X17]
- `level` calls the library's `arguments.next_bytes()` once, unguarded, and binds its result to `_path`. [X18]
- `level` calls the library's `arguments.next_bytes()` once, unguarded, as the scrutinee of `match arguments.next_bytes()`. [X19]
- `level` ends with `digit - b'0'` on arm `Some(&[digit @ b'0'..=b'9'])` of `match arguments.next_bytes()`. [X20]
- `level` ends with `10` on arm `Some(b"10")` of `match arguments.next_bytes()`. [X21]
- `level` ends with `6` on arm `_` of `match arguments.next_bytes()`. [X22]
- The body of `level` has no other end: 3 in all, each listed above; a call in it may still panic or never return. [X23, X20, X21, X22]
- `level` guarantees: `level` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M3]
- `level` never panics, may not end, its IO is confined; status `verdict` (crate). [M1, R22, R23, R24, S3]
- `encode` is called by `main` when `cli::read_input()` matches `Some(input)`. [X3]
- `encode` calls the library's `Vec::zeroed(compress_bound(input.len()))` once, unguarded, and binds its result to `mut stream`. [X12]
- `encode` calls `compress(input, level, &mut stream)` once, unguarded, and binds its result to `len`. [X13]
- `encode` calls the library's `stream.truncate(len)` once, unguarded, and does not use its result. [X14]
- `encode` ends with `stream` always. [X15]
- The body of `encode` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X16, X15]
- `encode` guarantees: when it returns: `twin.decode result` is `some input.now`, and `length result` is at most `twin.stored_size (length input.now)`, and `take 1 result` is `[ 0x78 ]` (`Compresses` unfolded once). [C5, D4]
- `encode` never panics, ends, its IO is confined; status `verdict` (crate). [M1, M2, R14, R15, R16, S2]

## 2. Parts

### `main` (`examples/zlib/compress/src/main.rt:14`, crate `examples/zlib/compress`)

`main` calls `cli::read_input`, `level`, `encode`, `cli::write_output`, and ends with `cli::CALL_FAILED` or `cli::write_output(&encode(&input, level()))`. [X1, X2, X3, X4, X5, X6]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | The contract of `read_input` says, after each system call: `Own (OnCourse λ _ _. ⊥) io.log`. | `cli::read_input()` and the callee's clause | X1, X8, C1 | n/a (code) |
| does | The contract of `write_output` says, after each system call: `Own (OnCourse λ read wrote. (read ≡ bytes_in 0 io.old) × (wrote ≡ output.now)) io.log`. | `cli::write_output(&encode(&input, level()))` and the callee's clause | X4, X9, C2 | n/a (code) |
| may | Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `verdict` |
| may | rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). | rule `claim.functional+effects` | R6 | `verdict` |
| may | rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). | rule `behavior.may-not-end` | R7 | `verdict` |
| may | rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R8 | `verdict` |
| status | Proved (crate verdict): `main` is part of crate `examples/zlib/compress`, whose verdict build succeeded. | the build's evidence, under Proof | S1 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| After each system call: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output." (author's words, on `OnCourse`). | `always io { Own (OnCourse specs.Compresses) io.log }` | `OnCourse` [D1], `Own` [D2], `Compresses` [D4] | C3, A2, D1, D2, D4 |
| Of its system calls, once it returns: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." (author's words, on `Exits`). | `ensures io { Exits (λ input stream. (result ≡ 0) × specs.Compresses input stream) (all_calls io.log) result }` | `Exits` [D5], `Compresses` [D4] | C4, A3, D5, D6, D4 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `cli::read_input()` | once, unguarded | and binds its result to `Some(input)` | resolved (dependency) | X1, R2 |
| `level()` | when `cli::read_input()` matches `Some(input)` | in the argument `&encode(&input, level())` of `cli::write_output` | resolved to `level` | X2, R5 |
| `encode(&input, level())` | when `cli::read_input()` matches `Some(input)` | in the argument `&encode(&input, level())` of `cli::write_output` | resolved to `encode` | X3, R4 |
| `cli::write_output(&encode(&input, level()))` | when `cli::read_input()` matches `Some(input)` | and returns its result | resolved (dependency) | X4, R3 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `cli::CALL_FAILED` | when `cli::read_input()` does not match `Some(input)` | return | X5 |
| `cli::write_output(&encode(&input, level()))` | when `cli::read_input()` matches `Some(input)` | tail | X6 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `input` | `input` is bound to `cli::read_input()` through the pattern `Some(input)`; it is used in the argument `&encode(&input, level())` of `cli::write_output`. | V1 |

### `level` (`examples/zlib/compress/src/main.rt:35`, crate `examples/zlib/compress`)

"It is 6 unless the first argument is another." (author's words) [A4]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "It is 6 unless the first argument is another." (author's words) | `/// comment` | A4 | n/a (comment) |
| may | Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `verdict` |
| promises | `level` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M3 | `verdict` |
| may | rad2v reads `level`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R22 | `verdict` |
| may | rad2v reads `level`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). | rule `behavior.may-not-end` | R23 | `verdict` |
| may | rad2v reads `level`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R24 | `verdict` |
| status | Proved (crate verdict): `level` is part of crate `examples/zlib/compress`, whose verdict build succeeded. | the build's evidence, under Proof | S3 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `std::env::args()` | once, unguarded | and binds its result to `mut arguments` | resolved (library) | X17, R17 |
| `arguments.next_bytes()` | once, unguarded | and binds its result to `_path` | by type (library) | X18, R18 |
| `arguments.next_bytes()` | once, unguarded | as the scrutinee of `match arguments.next_bytes()` | by type (library) | X19, R19 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `digit - b'0'` | on arm `Some(&[digit @ b'0'..=b'9'])` of `match arguments.next_bytes()` | tail | X20 |
| `10` | on arm `Some(b"10")` of `match arguments.next_bytes()` | tail | X21 |
| `6` | on arm `_` of `match arguments.next_bytes()` | tail | X22 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `arguments` | `arguments` is the result of `std::env::args()`, known only at run time; it is used in `arguments.next_bytes()`. | V6 |
| `_path` | `_path` is the result of `arguments.next_bytes()`, known only at run time. | V7 |
| `digit` | `digit` is bound to `arguments.next_bytes()` through the pattern `Some(&[digit @ b'0'..=b'9'])`; it is used in `digit - b'0'`. | V8 |

### `encode` (`examples/zlib/compress/src/main.rt:24`, crate `examples/zlib/compress`)

`encode` calls `len`, `compress_bound`, `Vec::zeroed`, `compress`, `truncate`, and ends with `stream`. [X10, X11, X12, X13, X14, X15]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `verdict` |
| may | `encode` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M2 | `verdict` |
| may | rad2v reads `encode`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R14 | `verdict` |
| may | rad2v reads `encode`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R15 | `verdict` |
| may | rad2v reads `encode`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R16 | `verdict` |
| status | Proved (crate verdict): `encode` is part of crate `examples/zlib/compress`, whose verdict build succeeded. | the build's evidence, under Proof | S2 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `twin.decode result` is `some input.now`, and `length result` is at most `twin.stored_size (length input.now)`, and `take 1 result` is `[ 0x78 ]` (`Compresses` unfolded once). | `ensures { specs.Compresses input.now result }` | `Compresses` [D4] | C5, D4 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `input.len()` | once, unguarded | in the argument `compress_bound(input.len())` of `Vec::zeroed` | by type (library) | X10, R11 |
| `compress_bound(input.len())` | once, unguarded | in the argument `compress_bound(input.len())` of `Vec::zeroed` | resolved (dependency) | X11, R10 |
| `Vec::zeroed(compress_bound(input.len()))` | once, unguarded | and binds its result to `mut stream` | resolved (library) | X12, R9 |
| `compress(input, level, &mut stream)` | once, unguarded | and binds its result to `len` | resolved (dependency) | X13, R12 |
| `stream.truncate(len)` | once, unguarded | and does not use its result | by type (library) | X14, R13 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `stream` | always | tail | X15 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `input` | `input` is a parameter; it is used in the argument `compress_bound(input.len())` of `Vec::zeroed`, and in the argument `input` of `compress`. | V2 |
| `level` | `level` is a parameter; it is used in the argument `level` of `compress`. | V3 |
| `stream` | `stream` is the result of `Vec::zeroed(compress_bound(input.len()))`, known only at run time; it is used in the argument `&mut stream` of `compress`, in `stream.truncate(len)`, in the returned value `stream`. | V4 |
| `len` | `len` is the result of `compress(input, level, &mut stream)`, known only at run time; it is used in the argument `len` of `truncate`. | V5 |

## 3. Proof, in plain English

### Crate `examples/zlib/compress`

#### What was checked

Rattle's compiler checked crate `examples/zlib/compress`'s functions against their contracts and accepted the proof: 3 of 3 are proved. [S16, S1, S2, S3]

#### Function by function

- All 3 functions: It never panics. It does no IO beyond its contract. [R7, R15, R23, R8, R16, R24, S1, S2, S3]
- The compiler checked the definitions, not the author's words quoted here. [G2]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `main` | Proved: When it returns: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." (author's words, on [`Exits`](#exits-exampleszlibclispecsfilterantt49)). After each system call: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output." (author's words, on [`OnCourse`](#oncourse-exampleszlibclispecsfilterantt40)). <details><summary>More</summary>[`Compresses`](#compresses-exampleszlibcompressspecslibantt12): "What `zip::compress` ensures of the bytes that it writes.", author's words.</details> | That it ends. | F1, S1, C4, D5, A3, D4, A5, C3, D1, A2, R6, R7, R8 |
| `encode` | Proved: When it returns: `twin.decode result` is `some input.now`, and `length result` is at most `twin.stored_size (length input.now)`, and `take 1 result` is `[ 0x78 ]` ([`decode`](#decode-exampleszlibformatspecszlibantt32): no plain wording yet) (from [`Compresses`](#compresses-exampleszlibcompressspecslibantt12)). It always ends. <details><summary>More</summary>[`stored_size`](#stored_size-exampleszlibformatspecszlibantt37): "The size of a stream that stores n bytes: 6 more for itself, and 5 for each block of up to 65535. It allows an empty block after a full one.", author's words.</details> | Nothing, of the four points that rad2v checks. | F2, S2, C5, D4, D7, D8, A6, R15, R14, R16 |
| `level` | Proved: It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own. | That it ends; anything about its result. | F3, S3, G1, R22, R23, R24 |

#### What the proof rests on

- It uses the contracts of 5 library function(s): `env::args`, `env::Args::next_bytes`, `slice::RefSlice::len`, `vec::zeroed::Vec::zeroed`, `vec::Vec::truncate`. Their crates `alloc`, `core`, `std` were proved by verdicts of their own. [S12, S9, S6, S7, S8, S10, S13, S15, M4, M5, M6] <details><summary>More</summary>The `BUILD.bazel` of library crate `alloc` lists 3 module(s) as `unproved`: `alloc-unproved`, `object-unproved`, `vec-unproved`. (`library/alloc/BUILD.bazel:11`) The `BUILD.bazel` of library crate `core` lists 4 module(s) as `unproved`: `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved`. (`library/core/BUILD.bazel:11`) The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`library/std/BUILD.bazel:12`)</details>
- It uses the contracts of 4 function(s) of `examples/zlib/cli`, `examples/zlib/zip`, outside this project, each proved by the verdict build of its own crate: `read_input`, `write_output`, `compress_bound`, `compress`. [S4, S5, S11, S14, S17, S18, S19, S20]
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S16, G3]
- One build proves every function that its crate's rule covers, or none. [G4]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G5]
- What happens in one run: its values, time and memory. [G6]
- Anything about code outside this crate. [G7]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/wi…`. Exit status: 1. Captured in: `verdicts/bep.json` (sha256 `baefcea4370e`, redacted copy). [S16]

</details>

### What Rattle's authors say about its guarantees

- "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code." (`README.md:6`) [Q1]
- "AnTT and Rattle both have known holes, and there may be more." (`README.md:72`) [Q2]

<details>
<summary>Show 4 more</summary>

- "Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." (`README.md:74`) [Q3]
- "Its kernel and elaborator are new, and no person has read the kernel line by line." (`rattle/docs/THREAT_MODEL.md:21`) [Q4]
- "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement." (`rattle/docs/THREAT_MODEL.md:22`) [Q5]
- "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call." (`rattle/docs/THREAT_MODEL.md:15`) [Q6]

</details>

## 4. Where to look

- rad2v raises no review prompt that is shown by default for this project. [R27]

## 5. How to read this

- The story, top-down, says what the system does and walks each process part by part; the parts view gives each function's features, contract, calls and ends as tables. [G8]
- Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them. [G9]
- A feature says where its words come from: template (a fixed pattern on the fact's content), author's words (a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original. [G10]
- Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run time is said to be so. [G11]
- Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means for each function and what is not claimed, what the proof rests on, and what it does not tell you. [G12]
- rad2v infers no types and does not track aliases, fields, references or flow between functions; an ambiguous call may hide steps. [G13]

## Appendix A. Definitions

#### `OnCourse` (`examples/zlib/cli/specs/Filter.antt:40`)

```antt
abbrev pub OnCourse : Type 0
  OnCourse =
      OnlyTransfers calls
      × ((bytes_out 1 calls ≡ [])
          ⊎ (ReadAll calls
              × (rest : List ℕ) × AreBytes rest
              × IsRight (bytes_in 0 calls) (bytes_out 1 calls ++ rest)))
```

Author's comment: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output." [A2, D1]

In words: `OnlyTransfers calls` holds, and either `bytes_out 1 calls` is `[]`, or `ReadAll calls` holds, and for some `rest` of `List ℕ`, `AreBytes rest` holds, and `IsRight (bytes_in 0 calls) (bytes_out 1 calls ++ rest)` holds. [D1]

#### `Own` (`library/std/specs/System/Io.antt:31`)

```antt
abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
Own Claim = OfLastStep (OwnStep Claim)
```

Author's comment: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)." [A7, D2]

#### `NoneFailed` (`examples/zlib/cli/specs/Filter.antt:30`)

```antt
abbrev pub NoneFailed : Type 0
  NoneFailed = all (λ it. elim it.result [ pos _ ↦ true | negsuc _ ↦ false ]) calls ≡ true
```

Author's comment: "No call returned an error." [A8, D9]

In words: `all (λ it. elim it.result [ pos _ ↦ true | negsuc _ ↦ false ]) calls` is `true`. [D9]

#### `ReadAll` (`examples/zlib/cli/specs/Filter.antt:34`)

```antt
abbrev pub ReadAll : Type 0
  ReadAll =
      foldl (λ ended it. cond (is_transfer "read" 0 it) (gave_zero it) ended) false calls ≡ true
```

Author's comment: "The last read found the end of the input." [A9, D10]

In words: `foldl (λ ended it. cond (is_transfer "read" 0 it) (gave_zero it) ended) false calls` is `true`. [D10]

#### `Moved` (`examples/zlib/cli/specs/Lib.antt:12`)

```antt
pub record Moved (calls : List Exchange) (input output : List ℕ) : Type 0 where
  pub only : OnlyTransfers calls
  pub well : NoneFailed calls
  pub read : bytes_in 0 calls ≡ input
  pub wrote : bytes_out 1 calls ≡ output
```

Author's comment: "For this crate's functions: all went well so far, and these bytes have moved." [A10, D11]

#### `bytes_in` (`library/std/specs/System/Io.antt:87`)

```antt
abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
bytes_in file calls = joined (map (input_of file) calls)
```

Author's comment: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself." [A11, D3]

#### `Exits` (`examples/zlib/cli/specs/Filter.antt:49`)

```antt
abbrev pub Exits : (status : ℕ) → Type 0
  Exits status =
      (NoneFailed calls → ReadAll calls × IsRight (bytes_in 0 calls) (bytes_out 1 calls))
      × (¬ NoneFailed calls → status ≡ 1)
```

Author's comment: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." [A3, D5]

In words: if `NoneFailed calls` holds, then `ReadAll calls` holds, and `IsRight (bytes_in 0 calls) (bytes_out 1 calls)` holds, and if it is not so that `NoneFailed calls` holds, then `status` is `1`. [D5]

#### `AreBytes` (`examples/zlib/cli/specs/Filter.antt:21`)

```antt
abbrev pub AreBytes : List ℕ → Type 0
AreBytes numbers = all (λ it. ltb it 256) numbers ≡ true
```

Author's comment: "Each number is below 256. A twin is tied to its function only on such lists." [A12, D12]

In words: `all (λ it. ltb it 256) numbers` is `true`. [D12]

#### `OnlyTransfers` (`examples/zlib/cli/specs/Filter.antt:26`)

```antt
abbrev pub OnlyTransfers : Type 0
  OnlyTransfers = all (λ it. is_transfer "read" 0 it || is_transfer "write" 1 it) calls ≡ true
```

Author's comment: "Each call reads standard input or writes standard output." [A13, D13]

In words: `all (λ it. is_transfer "read" 0 it || is_transfer "write" 1 it) calls` is `true`. [D13]

#### `bytes_out` (`library/std/specs/System/Io.antt:91`)

```antt
abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
bytes_out file calls = joined (map (output_of file) calls)
```

Author's comment: "It doesn't show an empty write, though on some sockets that sends a message." [A14, D14]

#### `gave_zero` (`examples/zlib/cli/specs/Filter.antt:17`)

```antt
abbrev pub gave_zero : Exchange → Bool
gave_zero it = elim it.result [ pos count ↦ eqb count 0 | negsuc _ ↦ false ]
```

Author's comment: "The call returned 0." [A15, D15]

In words: depending on `it.result`: when `pos count`, `eqb count 0` holds; when `negsuc _`, `false` holds. [D15]

#### `is_transfer` (`library/std/specs/System/Io.antt:36`)

```antt
abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
is_transfer name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
```

Author's comment: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file." [A16, D16]

In words: `is_named name call.request.name` holds, and depending on `call.request.arguments as (λ _. Bool)`: when `[ own, suc _ ]`, `eqb own file` holds; when `_`, `false` holds. [D16]

#### `input_of` (`library/std/specs/System/Io.antt:74`)

```antt
abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
input_of file call =
    cond (is_transfer "read" file call) (bytes_read call)
      (cond (is_vectored "readv" file call) (bytes_scattered call) [])
```

#### `joined` (`library/std/specs/System/Io.antt:64`)

```antt
abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
joined [] = []
joined (first ∷ rest) = first ++ joined rest
```

#### `output_of` (`library/std/specs/System/Io.antt:79`)

```antt
abbrev pub output_of : (file : ℕ) → Exchange → List ℕ
output_of file call =
    cond (is_transfer "write" file call) (bytes_written call)
      (cond (is_vectored "writev" file call) (bytes_gathered call) [])
```

#### `bytes_read` (`library/std/specs/System/Io.antt:45`)

```antt
abbrev pub bytes_read : Exchange → List ℕ
bytes_read call = take (count_of call) (get_or call.received 0 [])
```

#### `bytes_scattered` (`library/std/specs/System/Io.antt:68`)

```antt
abbrev pub bytes_scattered : Exchange → List ℕ
bytes_scattered call = take (count_of call) (joined call.received)
```

#### `is_vectored` (`library/std/specs/System/Io.antt:53`)

```antt
abbrev pub is_vectored : (name : String) (file : ℕ) → Exchange → Bool
is_vectored name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ own ∷ _ ↦ eqb own file | [] ↦ false ]
```

Author's comment: "The arguments of `readv` and `writev` are a file, a count of buffers and each one's size. Any of them may be 0." [A17, D22]

In words: `is_named name call.request.name` holds, and depending on `call.request.arguments as (λ _. Bool)`: when `own ∷ _`, `eqb own file` holds; when `[]`, `false` holds. [D22]

#### `bytes_gathered` (`library/std/specs/System/Io.antt:71`)

```antt
abbrev pub bytes_gathered : Exchange → List ℕ
bytes_gathered call = take (count_of call) (joined call.request.sent)
```

#### `bytes_written` (`library/std/specs/System/Io.antt:48`)

```antt
abbrev pub bytes_written : Exchange → List ℕ
bytes_written call = take (count_of call) (get_or call.request.sent 0 [])
```

#### `count_of` (`library/std/specs/System/Io.antt:42`)

```antt
abbrev pub count_of : Exchange → ℕ
count_of call = elim call.result [ pos count ↦ count | _ ↦ 0 ]
```

Author's comment: "How many bytes it moved. A negative result is an error." [A18, D25]

#### `Compresses` (`examples/zlib/compress/specs/Lib.antt:12`)

```antt
abbrev pub Compresses : (input stream : List ℕ) → Type 0
Compresses input stream =
    (twin.decode stream ≡ some input)
    × (length stream ≤ twin.stored_size (length input))
    × (take 1 stream ≡ [ 0x78 ])
```

Author's comment: "What `zip::compress` ensures of the bytes that it writes." [A5, D4]

In words: `twin.decode stream` is `some input`, and `length stream` is at most `twin.stored_size (length input)`, and `take 1 stream` is `[ 0x78 ]`. [D4]

#### `decode` (`examples/zlib/format/specs/Zlib.antt:32`)

```antt
unfoldable pub decode : List ℕ → Option (List ℕ)
decode = all_of stream
```

#### `stored_size` (`examples/zlib/format/specs/Zlib.antt:37`)

```antt
abbrev pub stored_size : ℕ → ℕ
stored_size n = 6 + n + 5 * (n / 65535 + 1)
```

Author's comment: "The size of a stream that stores n bytes: 6 more for itself, and 5 for each block of up to 65535. It allows an empty block after a full one." [A6, D8]

#### `all_of` (`examples/zlib/format/specs/Parser.antt:67`)

```antt
abbrev pub all_of : Parser A → List ℕ → Option A
  all_of p input = and_then (p input) λ x rest. if length rest == 0 then some x else none
```

Author's comment: "what p gives, if it takes the whole input" [A19, D26]

#### `stream` (`examples/zlib/format/specs/Zlib.antt:23`)

```antt
abbrev pub stream : ByteParser (List ℕ)
stream = do
  cmf ← next
  flg ← next
  require (is_header cmf flg)
  out ← inflate
  expect (trailer out)
  pure out
```

#### `Parser` (`examples/zlib/format/specs/Parser.antt:31`)

```antt
abbrev pub Parser : Type 0 → Type 0
Parser A = List ℕ → Option (A × List ℕ)
```

Author's comment: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early." [A20, D28]

#### `and_then` (`examples/zlib/format/specs/Parser.antt:40`)

```antt
unfoldable pub and_then {ℓ} :
    {A : Type 0} {X : Type ℓ} → Option (A × List ℕ) → (A → List ℕ → Option X) → Option X
and_then none rest = none
and_then (some found) rest = rest found.0 found.1
```

#### `ByteParser` (`examples/zlib/format/specs/Bytes.antt:10`)

```antt
abbrev pub ByteParser : Type 0 → Type 0
ByteParser = Parser
```

#### `expect` (`examples/zlib/format/specs/Parser.antt:88`)

```antt
unfoldable pub expect : List ℕ → Parser Unit
expect [] = pure tt
expect (x ∷ xs) = do found ← next; require (found == x); expect xs
```

#### `inflate` (`examples/zlib/format/specs/Deflate.antt:143`)

```antt
unfoldable pub inflate : ByteParser (List ℕ)
inflate = on_bits blocks
```

#### `is_header` (`examples/zlib/format/specs/Zlib.antt:16`)

```antt
abbrev pub is_header : (cmf flg : ℕ) → Bool
is_header cmf flg =
    cmf % 16 == 8 && cmf / 16 ≤? 7 && (cmf * 256 + flg) % 31 == 0 && flg / 32 % 2 == 0
```

Author's comment: "CM is 8, CINFO is at most 7, FCHECK holds, and FDICT is clear." [A21, D33]

In words: `cmf % 16` equals `8`, and `cmf / 16 ≤? 7` holds, and `(cmf * 256 + flg) % 31` equals `0`, and `flg / 32 % 2` equals `0`. [D33]

#### `next` (`examples/zlib/format/specs/Parser.antt:70`)

```antt
unfoldable pub next : Parser ℕ
next [] = none
next (x ∷ rest) = some (x, rest)
```

#### `pure` (`examples/zlib/format/specs/Parser.antt:55`)

```antt
abbrev pub pure : A → Parser A
  pure x input = some (x, input)
```

#### `require` (`examples/zlib/format/specs/Parser.antt:78`)

```antt
abbrev pub require : Bool → Parser Unit
require holds = if holds then pure tt else fail
```

#### `trailer` (`examples/zlib/format/specs/Zlib.antt:20`)

```antt
abbrev pub trailer : List ℕ → List ℕ
trailer out = big_endian 4 (adler32 out)
```

#### `adler32` (`examples/zlib/format/specs/Adler32.antt:12`)

```antt
unfoldable pub adler32 : List ℕ → ℕ
adler32 bytes = let sums = foldl step (1, 0) bytes in sums.1 * 2 ^ 16 + sums.0
```

#### `big_endian` (`examples/zlib/format/specs/Bytes.antt:18`)

```antt
abbrev pub big_endian : (n v : ℕ) → List ℕ
big_endian n v = reverse (little_endian n v)
```

#### `step` (`examples/zlib/format/specs/Adler32.antt:9`)

```antt
abbrev pub step : ℕ × ℕ → ℕ → ℕ × ℕ
step sums byte = let s1 = (sums.0 + byte) % 65521 in (s1, (sums.1 + s1) % 65521)
```

#### `little_endian` (`examples/zlib/format/specs/Bytes.antt:14`)

```antt
abbrev pub little_endian : (n v : ℕ) → List ℕ
little_endian zero v = []
little_endian (suc n) v = v % 256 ∷ little_endian n (v / 256)
```

Author's comment: "v's n low bytes, the lowest first" [A22, D41]

#### `blocks` (`examples/zlib/format/specs/Deflate.antt:140`)

```antt
abbrev pub blocks : BitParser (List ℕ)
blocks = loop next_block []
```

#### `on_bits` (`examples/zlib/format/specs/Bits.antt:40`)

```antt
abbrev pub on_bits : {A : Type 0} → BitParser A → ByteParser A
on_bits p bytes = and_then (p (bits bytes)) λ x bits_left.
    let bytes_left = length bits_left / 8 in some (x, drop (length bytes - bytes_left) bytes)
```

Author's comment: "Runs p on the bits of the bytes. It takes each byte of which p took a bit." [A23, D43]

#### `fail` (`examples/zlib/format/specs/Parser.antt:58`)

```antt
abbrev pub fail : Parser A
  fail input = none
```

## Appendix B. Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.module` | `examples/zlib/compress/src/main.rt:4` |
| A2 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:39` |
| A3 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:48` |
| A4 | comment | `comment.item` | `examples/zlib/compress/src/main.rt:34` |
| A5 | comment | `comment.definition` | `examples/zlib/compress/specs/Lib.antt:11` |
| A6 | comment | `comment.definition` | `examples/zlib/format/specs/Zlib.antt:35` |
| A7 | comment | `comment.definition` | `library/std/specs/System/Io.antt:29` |
| A8 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:29` |
| A9 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:33` |
| A10 | comment | `comment.definition` | `examples/zlib/cli/specs/Lib.antt:11` |
| A11 | comment | `comment.definition` | `library/std/specs/System/Io.antt:84` |
| A12 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:20` |
| A13 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:25` |
| A14 | comment | `comment.definition` | `library/std/specs/System/Io.antt:90` |
| A15 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:16` |
| A16 | comment | `comment.definition` | `library/std/specs/System/Io.antt:34` |
| A17 | comment | `comment.definition` | `library/std/specs/System/Io.antt:51` |
| A18 | comment | `comment.definition` | `library/std/specs/System/Io.antt:41` |
| A19 | comment | `comment.definition` | `examples/zlib/format/specs/Parser.antt:66` |
| A20 | comment | `comment.definition` | `examples/zlib/format/specs/Parser.antt:30` |
| A21 | comment | `comment.definition` | `examples/zlib/format/specs/Zlib.antt:15` |
| A22 | comment | `comment.definition` | `examples/zlib/format/specs/Bytes.antt:13` |
| A23 | comment | `comment.definition` | `examples/zlib/format/specs/Bits.antt:39` |
| C1 | contract | `clause.always io` | `examples/zlib/cli/src/lib.rt:30` |
| C2 | contract | `clause.always io` | `examples/zlib/cli/src/lib.rt:54` |
| C3 | contract | `clause.always io` | `examples/zlib/compress/src/main.rt:15` |
| C4 | contract | `clause.ensures io` | `examples/zlib/compress/src/main.rt:16` |
| C5 | contract | `clause.ensures` | `examples/zlib/compress/src/main.rt:26` |
| M1 | contract | `crate_mark.never_panics` | `examples/zlib/compress/src/main.rt` |
| M2 | contract | `mark.total` | `examples/zlib/compress/src/main.rt:24` |
| M3 | contract | `contract.nothing` | `examples/zlib/compress/src/main.rt:35` |
| M4 | contract | `library.unproved` | `library/alloc/BUILD.bazel:11` |
| M5 | contract | `library.unproved` | `library/core/BUILD.bazel:11` |
| M6 | contract | `library.unproved` | `library/std/BUILD.bazel:12` |
| D1 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:40` |
| D2 | contract | `definition` | `library/std/specs/System/Io.antt:31` |
| D3 | contract | `definition` | `library/std/specs/System/Io.antt:87` |
| D4 | contract | `definition` | `examples/zlib/compress/specs/Lib.antt:12` |
| D5 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:49` |
| D6 | contract | `definition.logic` | `logic/descriptions/src/Io/Sessions.antt:41` |
| D7 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:32` |
| D8 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:37` |
| D9 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:30` |
| D10 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:34` |
| D11 | contract | `definition` | `examples/zlib/cli/specs/Lib.antt:12` |
| D12 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:21` |
| D13 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:26` |
| D14 | contract | `definition` | `library/std/specs/System/Io.antt:91` |
| D15 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:17` |
| D16 | contract | `definition` | `library/std/specs/System/Io.antt:36` |
| D17 | contract | `definition` | `library/std/specs/System/Io.antt:74` |
| D18 | contract | `definition` | `library/std/specs/System/Io.antt:64` |
| D19 | contract | `definition` | `library/std/specs/System/Io.antt:79` |
| D20 | contract | `definition` | `library/std/specs/System/Io.antt:45` |
| D21 | contract | `definition` | `library/std/specs/System/Io.antt:68` |
| D22 | contract | `definition` | `library/std/specs/System/Io.antt:53` |
| D23 | contract | `definition` | `library/std/specs/System/Io.antt:71` |
| D24 | contract | `definition` | `library/std/specs/System/Io.antt:48` |
| D25 | contract | `definition` | `library/std/specs/System/Io.antt:42` |
| D26 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:67` |
| D27 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:23` |
| D28 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:31` |
| D29 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:40` |
| D30 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:10` |
| D31 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:88` |
| D32 | contract | `definition` | `examples/zlib/format/specs/Deflate.antt:143` |
| D33 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:16` |
| D34 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:70` |
| D35 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:55` |
| D36 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:78` |
| D37 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:20` |
| D38 | contract | `definition` | `examples/zlib/format/specs/Adler32.antt:12` |
| D39 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:18` |
| D40 | contract | `definition` | `examples/zlib/format/specs/Adler32.antt:9` |
| D41 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:14` |
| D42 | contract | `definition` | `examples/zlib/format/specs/Deflate.antt:140` |
| D43 | contract | `definition` | `examples/zlib/format/specs/Bits.antt:40` |
| D44 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:58` |
| S1 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S2 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S3 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S4 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S5 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S6 | status | `crate_status.library-verdict.part` | `library:std/bep.json`, sha256 `d088cd01de6f` |
| S7 | status | `status.library-verdict` |  |
| S8 | status | `status.library-verdict` |  |
| S9 | status | `crate_status.library-verdict.part` | `library:core/bep.json`, sha256 `5e311aa1be16` |
| S10 | status | `status.library-verdict` |  |
| S11 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S12 | status | `crate_status.library-verdict.part` | `library:alloc/bep.json`, sha256 `3245195495b4` |
| S13 | status | `status.library-verdict` |  |
| S14 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S15 | status | `status.library-verdict` |  |
| S16 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S17 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S18 | status | `outside.crate` |  |
| S19 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S20 | status | `outside.crate` |  |
| S21 | status | `outside.crate` |  |
| S22 | status | `outside.crate` |  |
| S23 | status | `outside.crate` |  |
| F1 | derived | `function.where` | `examples/zlib/compress/src/main.rt:14` |
| F2 | derived | `function.where` | `examples/zlib/compress/src/main.rt:24` |
| F3 | derived | `function.where` | `examples/zlib/compress/src/main.rt:35` |
| R1 | derived | `call.other` | `examples/zlib/compress/src/main.rt:18` |
| R2 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:18` |
| R3 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| R4 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| R5 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| R6 | derived | `claim.functional+effects` |  |
| R7 | derived | `behavior.may-not-end` |  |
| R8 | derived | `io.confined` |  |
| R9 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:28` |
| R10 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:28` |
| R11 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:28` |
| R12 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:29` |
| R13 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:30` |
| R14 | derived | `claim.functional` |  |
| R15 | derived | `behavior.total` |  |
| R16 | derived | `io.confined` |  |
| R17 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:36` |
| R18 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:37` |
| R19 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:38` |
| R20 | derived | `call.other` | `examples/zlib/compress/src/main.rt:39` |
| R21 | derived | `call.other` | `examples/zlib/compress/src/main.rt:40` |
| R22 | derived | `claim.safe` |  |
| R23 | derived | `behavior.may-not-end` |  |
| R24 | derived | `io.confined` |  |
| R25 | derived | `topdown.processes` |  |
| R26 | derived | `entry.main` |  |
| R27 | derived | `prompt.none` |  |
| X1 | derived | `control.call` | `examples/zlib/compress/src/main.rt:18` |
| X2 | derived | `control.call` | `examples/zlib/compress/src/main.rt:21` |
| X3 | derived | `control.call` | `examples/zlib/compress/src/main.rt:21` |
| X4 | derived | `control.call` | `examples/zlib/compress/src/main.rt:21` |
| X5 | derived | `control.end` | `examples/zlib/compress/src/main.rt:19` |
| X6 | derived | `control.end` | `examples/zlib/compress/src/main.rt:21` |
| X7 | derived | `control.only_ends` | `examples/zlib/compress/src/main.rt:14` |
| X8 | contract | `callee.contract` | `examples/zlib/cli/src/lib.rt:30` |
| X9 | contract | `callee.contract` | `examples/zlib/cli/src/lib.rt:54` |
| X10 | derived | `control.call` | `examples/zlib/compress/src/main.rt:28` |
| X11 | derived | `control.call` | `examples/zlib/compress/src/main.rt:28` |
| X12 | derived | `control.call` | `examples/zlib/compress/src/main.rt:28` |
| X13 | derived | `control.call` | `examples/zlib/compress/src/main.rt:29` |
| X14 | derived | `control.call` | `examples/zlib/compress/src/main.rt:30` |
| X15 | derived | `control.end` | `examples/zlib/compress/src/main.rt:31` |
| X16 | derived | `control.only_ends` | `examples/zlib/compress/src/main.rt:24` |
| X17 | derived | `control.call` | `examples/zlib/compress/src/main.rt:36` |
| X18 | derived | `control.call` | `examples/zlib/compress/src/main.rt:37` |
| X19 | derived | `control.call` | `examples/zlib/compress/src/main.rt:38` |
| X20 | derived | `control.end` | `examples/zlib/compress/src/main.rt:39` |
| X21 | derived | `control.end` | `examples/zlib/compress/src/main.rt:40` |
| X22 | derived | `control.end` | `examples/zlib/compress/src/main.rt:41` |
| X23 | derived | `control.only_ends` | `examples/zlib/compress/src/main.rt:35` |
| V1 | derived | `flow.other` | `examples/zlib/compress/src/main.rt:18` |
| V2 | derived | `flow.parameter` | `examples/zlib/compress/src/main.rt:24` |
| V3 | derived | `flow.parameter` | `examples/zlib/compress/src/main.rt:24` |
| V4 | derived | `flow.result` | `examples/zlib/compress/src/main.rt:28` |
| V5 | derived | `flow.result` | `examples/zlib/compress/src/main.rt:29` |
| V6 | derived | `flow.result` | `examples/zlib/compress/src/main.rt:36` |
| V7 | derived | `flow.result` | `examples/zlib/compress/src/main.rt:37` |
| V8 | derived | `flow.other` | `examples/zlib/compress/src/main.rt:35` |
| G1 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G2 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G3 | derived | `rule` | `bazel/rules.bzl` |
| G4 | derived | `rule` | `rad2v/ingest.py` |
| G5 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G6 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G7 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G8 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G9 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G10 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G11 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G12 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G13 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| Q1 | toolchain | `toolchain.quote` | `../README.md:6` |
| Q2 | toolchain | `toolchain.quote` | `../README.md:72` |
| Q3 | toolchain | `toolchain.quote` | `../README.md:74` |
| Q4 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:21` |
| Q5 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:22` |
| Q6 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:15` |
