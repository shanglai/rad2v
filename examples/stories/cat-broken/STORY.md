# The story of `cat-broken`

Rendered by rad2v 0.7.0 from the viz file (`rad2v/0.6`), from facts alone: no language model was used. Crates: `.`. Every line ends with the ids of the facts it words; the fact index at the end lists them. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. The story, top-down

**`cat-broken`**: "Copies its input to its output. The input may never end." (author's words) [A1]

- It promises: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C9, A3, D2, D3]
- It promises: of its system calls, once it returns: either both the result is `0` and `IsDone (specs.all_calls io.log)` holds, or both the result is `1` and `HasFailed (specs.all_calls io.log)` holds (`Exits` unfolded once). [C10, D6, D7]
- Crate `.` is marked `#![never_panics]`: by default its functions don't panic; rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). [M1, R20]
- Proof: Not proved: the verdict build of crate `.` failed: error: missing field(s) of `main-needs`: abort-allowed at proofs/Lib.antt:73. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `core` (2 functions), `std` (2 functions). [S10, S11, S12]
- To do that it has 1 process(es): `main`. [R22, R23]

### Process `main`

- `main` is made of `copy`. [X18]
- `main` calls `copy()` once, unguarded, as the scrutinee of `match copy()`. [X18]
- `main` ends with `0` on arm `Ok(())` of `match copy()`. [X20]
- `main` calls `abort()` (not found in what rad2v read) on arm `Err(_)` of `match copy()`, and returns its result. [X19]
- `main` ends with `abort()` on arm `Err(_)` of `match copy()`. [X21]
- The body of `main` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X22, X20, X21]
- `main` never panics, may not end, its IO is confined; status `build-failed` (function). [M1, M2, R19, R20, R21, S3]
- `copy` is made of `write_all`. [X11]
- `copy` is called by `main` once, unguarded. [X18]
- `buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`); it is used in the argument `&mut buffer` of `io::read`, and in the argument `buffer.split_at(count).0` of `write_all`. [V7]
- `copy` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(())` and 2 `?`. [X12]
- `copy` calls the library's `io::read(INPUT, &mut buffer)` in each iteration of `loop`; `?` ends `copy` with its error (`INPUT` is `0` (`src/main.rt:10`)). [X9, V6]
- The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0` (`STANDARD_INPUT` in the callee's file). [X17, C5, V9]
- `count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`, and in the argument `buffer.split_at(count).0` of `write_all`. [V8]
- `copy` ends with `Ok(())` if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0`. [X14, X13]
- `copy` calls `write_all(buffer.split_at(count).0)` in each iteration of `loop`, when `count == 0` is false; `?` ends `copy` with its error. [X11]
- The body of `copy` has no other end: 3 in all, each listed above; a call in it may still panic or never return. [X16, X13, X14, X15]
- `copy` needs: before the call, of the system calls so far: `Lags io.old []` holds, and `all has_succeeded io.old` is `true` (`Behind` unfolded once). [C6, D1]
- `copy` guarantees: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C7, A3, D2, D3]
- `copy` guarantees: of its system calls, once it returns: on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds. [C8, D4, D5]
- `copy` never panics, may not end, its IO is confined; status `build-failed` (crate). [M1, R12, R13, R14, S2]
- `write_all` is called by `copy` in each iteration of `loop`, when `count == 0` is false. [X11]
- Of `write_all`, its author says: "A write may take only some of the bytes." (author's words) [A2]
- `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. [X4]
- `write_all` calls the library's `io::write(OUTPUT, bytes)` in each iteration of `while bytes.len() > 0`; `?` ends `write_all` with its error (`OUTPUT` is `1` (`src/main.rt:11`)). [X2, V1]
- The contract of the library's `io::write` says, after each system call: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `OUTPUT` = `1` (`STANDARD_OUTPUT` in the callee's file). [X8, C1, V5]
- `written` is the result of `io::write(OUTPUT, bytes)?`, known only at run time; it is used in `bytes.split_at(written).1`, which is assigned to `bytes`. [V3]
- `bytes` is set to `bytes.split_at(written).1`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. [V4]
- `write_all` ends with `Ok(())` if the `?` exit above did not happen, and after the loop `while bytes.len() > 0` ends. [X6, X5]
- The body of `write_all` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X7, X5, X6]
- `write_all` needs: before the call, of the system calls so far: `specs.Behind io.old bytes.now` holds, and `length bytes.now` is at most `4096`. [C2, D1]
- `write_all` guarantees: after each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). [C3, A3, D2, D3]
- `write_all` guarantees: of its system calls, once it returns: on success, `specs.Behind io.new []` holds; on failure, `specs.HasFailed io.new` holds. [C4, D1, D4]
- `write_all` never panics, may not end, its IO is confined; status `build-failed` (crate). [M1, R5, R6, R7, S1]

## 2. Parts

### `main` (`src/main.rt:41`, crate `.`)

`main` calls `copy`, `abort`, and ends with `0` or `abort()`. [X18, X19, X20, X21]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `.` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `build-failed` |
| may | `main` is marked `#[never_panics]`: it doesn't panic. | `#[never_panics]` | M2 | `build-failed` |
| may | rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). | rule `claim.functional+effects` | R19 | `build-failed` |
| may | rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). | rule `behavior.may-not-end` | R20 | `build-failed` |
| may | rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R21 | `build-failed` |
| status | Not proved: crate `.`'s build failed, and the compiler's error names `main` (`antt::Finding::MissingFieldsOfARecord`). | the build's evidence, under Proof | S3 | `build-failed` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). | `always io { specs.Own specs.Copying io.log }` | `Copying` [D2], `Own` [D3] | C9, A3, D2, D3 |
| Of its system calls, once it returns: either both the result is `0` and `IsDone (specs.all_calls io.log)` holds, or both the result is `1` and `HasFailed (specs.all_calls io.log)` holds (`Exits` unfolded once). | `ensures io { specs.Exits result (specs.all_calls io.log) }` | `Exits` [D6] | C10, D6, D7 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `copy()` | once, unguarded | as the scrutinee of `match copy()` | resolved to `copy` | X18, R15 |
| `abort()` | on arm `Err(_)` of `match copy()` | and returns its result | external | X19, R18 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `0` | on arm `Ok(())` of `match copy()` | tail | X20 |
| `abort()` | on arm `Err(_)` of `match copy()` | tail | X21 |

### `copy` (`src/main.rt:26`, crate `.`)

`copy` calls `io::read`, `split_at`, `write_all`, and ends with `Ok(())`. [X9, X10, X11, X13, X14, X15]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `copy` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(())` and 2 `?`. | `loop` | X12 | n/a (code) |
| does | The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0` (`STANDARD_INPUT` in the callee's file). | `io::read(INPUT, &mut buffer)` and the callee's clause | X9, X17, C5, V9 | n/a (code) |
| may | Crate `.` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `build-failed` |
| may | rad2v reads `copy`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). | rule `claim.functional+effects` | R12 | `build-failed` |
| may | rad2v reads `copy`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). | rule `behavior.may-not-end` | R13 | `build-failed` |
| may | rad2v reads `copy`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R14 | `build-failed` |
| status | Not proved: crate `.`'s build failed; the compiler's error names `main`, not `copy`, but a build proves its whole crate or nothing. | the build's evidence, under Proof | S2 | `build-failed` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| Before the call, of the system calls so far: `Lags io.old []` holds, and `all has_succeeded io.old` is `true` (`Behind` unfolded once). | `requires io { specs.Behind io.old [] }` | `Behind` [D1] | C6, D1 |
| After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). | `always io { specs.Own specs.Copying io.log }` | `Copying` [D2], `Own` [D3] | C7, A3, D2, D3 |
| Of its system calls, once it returns: on success, `specs.IsDone io.new` holds; on failure, `specs.HasFailed io.new` holds. (template) | `ensures io { elim result [ Ok _ ↦ specs.IsDone io.new \| Err _ ↦ specs.HasFailed io.new ] }` | `HasFailed` [D4], `IsDone` [D5] | C8, D4, D5 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `io::read(INPUT, &mut buffer)` | in each iteration of `loop` | `?` ends `copy` with its error | resolved (library) | X9, R8 |
| `buffer.split_at(count)` | in each iteration of `loop`, when `count == 0` is false | in the argument `buffer.split_at(count).0` of `write_all` | by type (library) | X10, R11 |
| `write_all(buffer.split_at(count).0)` | in each iteration of `loop`, when `count == 0` is false | `?` ends `copy` with its error | resolved to `write_all` | X11, R10 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| the error of 'io::read(INPUT, &mut buffer)' | in each iteration of `loop` | try | X13 |
| `Ok(())` | if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0` | return | X14, X13 |
| the error of 'write_all(buffer.split_at(count).0)' | if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0` is false | try | X15, X13 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `buffer` | `buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`); it is used in the argument `&mut buffer` of `io::read`, and in the argument `buffer.split_at(count).0` of `write_all`. | V7 |
| `count` | `count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`, and in the argument `buffer.split_at(count).0` of `write_all`. | V8 |
| `INPUT` | `INPUT` is `0` (`src/main.rt:10`). | V6 |

### `write_all` (`src/main.rt:14`, crate `.`)

"A write may take only some of the bytes." (author's words) [A2]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "A write may take only some of the bytes." (author's words) | `/// comment` | A2 | n/a (comment) |
| does | `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. | `while bytes.len() > 0` | X4 | n/a (code) |
| does | The contract of the library's `io::write` says, after each system call: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `OUTPUT` = `1` (`STANDARD_OUTPUT` in the callee's file). | `io::write(OUTPUT, bytes)` and the callee's clause | X2, X8, C1, V5 | n/a (code) |
| may | Crate `.` is marked `#![never_panics]`: by default its functions don't panic. | `#![never_panics]` | M1 | `build-failed` |
| may | rad2v reads `write_all`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). | rule `claim.functional+effects` | R5 | `build-failed` |
| may | rad2v reads `write_all`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). | rule `behavior.may-not-end` | R6 | `build-failed` |
| may | rad2v reads `write_all`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R7 | `build-failed` |
| status | Not proved: crate `.`'s build failed; the compiler's error names `main`, not `write_all`, but a build proves its whole crate or nothing. | the build's evidence, under Proof | S1 | `build-failed` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| Before the call, of the system calls so far: `specs.Behind io.old bytes.now` holds, and `length bytes.now` is at most `4096`. (template) | `requires io { specs.Behind io.old bytes.now × (length bytes.now ≤ 4096) }` | `Behind` [D1] | C2, D1 |
| After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on `Copying`). | `always io { specs.Own specs.Copying io.log }` | `Copying` [D2], `Own` [D3] | C3, A3, D2, D3 |
| Of its system calls, once it returns: on success, `specs.Behind io.new []` holds; on failure, `specs.HasFailed io.new` holds. (template) | `ensures io { elim result [ Ok _ ↦ specs.Behind io.new [] \| Err _ ↦ specs.HasFailed io.new ] }` | `Behind` [D1], `HasFailed` [D4] | C4, D1, D4 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `bytes.len()` | once, unguarded | in the condition `bytes.len() > 0` | by type (library) | X1, R1 |
| `io::write(OUTPUT, bytes)` | in each iteration of `while bytes.len() > 0` | `?` ends `write_all` with its error | resolved (library) | X2, R2 |
| `bytes.split_at(written)` | in each iteration of `while bytes.len() > 0` | in the value assigned to `bytes` | by type (library) | X3, R3 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| the error of 'io::write(OUTPUT, bytes)' | in each iteration of `while bytes.len() > 0` | try | X5 |
| `Ok(())` | if the `?` exit above did not happen, and after the loop `while bytes.len() > 0` ends | tail | X6, X5 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `bytes` | `bytes` is a parameter; it is used in the condition `bytes.len() > 0`, in the argument `bytes` of `io::write`, in `bytes.split_at(written)`. | V2 |
| `written` | `written` is the result of `io::write(OUTPUT, bytes)?`, known only at run time; it is used in `bytes.split_at(written).1`, which is assigned to `bytes`. | V3 |
| `bytes` | `bytes` is set to `bytes.split_at(written).1`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. | V4 |
| `OUTPUT` | `OUTPUT` is `1` (`src/main.rt:11`). | V1 |

## 3. Proof, in plain English

### Crate `.`

#### What was checked

Rattle's compiler checked crate `.` against its contracts and rejected it, so its 3 function(s) are not proved. [S10]

- The compiler stopped at an error about `main`. Its source describes this kind of error (`antt::Finding::MissingFieldsOfARecord`) so: "A record value at a declared record lacks fields." The compiler's line: ``error: missing field(s) of `main-needs`: abort-allowed`` (`proofs/Lib.antt:73`). [S13]
- Two facts, side by side. The missing item is named `abort-allowed`. `main` calls `abort()` at `src/main.rt:48`, on arm `Err(_)` of `match copy()`. [S13, X19]

#### Function by function

- All 3 functions (stated, not proved): After each system call: "The output is a prefix of the input, and at most one buffer behind." (author's words, on [`Copying`](#copying-specslibantt26)). It never panics. It does no IO beyond its contract. [C3, D2, A3, C7, C9, R6, R13, R20, R7, R14, R21, S1, S2, S3]
- The compiler checked the definitions, not the author's words quoted here. [G1]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `write_all` | Not proved. Its contract states: When it returns: on success, "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`); on failure, `specs.HasFailed io.new` holds (words below). It needs, before the call: the same of [`Behind`](#behind-specslibantt33), with `waiting` = `bytes.now`, and `length bytes.now` is at most `4096`. <details><summary>More</summary>`specs.HasFailed io.new` says: for some `earlier` of `List Exchange`, for some `last` of `Exchange`, `earlier ++ [ last ]` is `io.new`, and `is_copying last` is `true`, and for some `error` of `ℕ`, `last.result` is `negsuc error` (`is_copying call` is true when either `is_transfer "read" 0 call` holds, or `is_transfer "write" 1 call` holds).</details> | That it ends. | F1, S1, C4, D1, A4, D4, D8, D9, C2, R5, R6, R7 |
| `copy` | Not proved. Its contract states: When it returns: on success, "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)); on failure, `specs.HasFailed io.new` holds (words below). It needs, before the call: "No call has failed either. After a failure, a read can give 0 before the input's end." (author's words, on [`Behind`](#behind-specslibantt33), with `waiting` = `[]`). <details><summary>More</summary>`specs.HasFailed io.new` says: for some `earlier` of `List Exchange`, for some `last` of `Exchange`, `earlier ++ [ last ]` is `io.new`, and `is_copying last` is `true`, and for some `error` of `ℕ`, `last.result` is `negsuc error` (`is_copying call` is true when either `is_transfer "read" 0 call` holds, or `is_transfer "write" 1 call` holds).</details> | That it ends. | F2, S2, C8, D5, A5, D4, D8, D9, C6, D1, A4, R12, R13, R14 |
| `main` | Not proved: the compiler's error names this function. Its contract states: When it returns: either both the result is `0` and "The input has ended, and the output is all of it." (author's words, on [`IsDone`](#isdone-specslibantt45)), or both the result is `1` and `HasFailed (specs.all_calls io.log)` holds (words below) (from [`Exits`](#exits-specslibantt50)). <details><summary>More</summary>`HasFailed (specs.all_calls io.log)` says: for some `earlier` of `List Exchange`, for some `last` of `Exchange`, `earlier ++ [ last ]` is `(specs.all_calls io.log)`, and `is_copying last` is `true`, and for some `error` of `ℕ`, `last.result` is `negsuc error` (`is_copying call` is true when either `is_transfer "read" 0 call` holds, or `is_transfer "write" 1 call` holds).</details> | That it ends. | F3, S3, C10, D6, D5, A5, D4, D8, D9, R19, R20, R21 |

#### What a proof would rest on

- It uses the contracts of at least 4 library function(s): `io::read`, `slice::RefSlice::split_at (slice.rt:93)`, `slice::RefSlice::len`, `io::write`. Their crates `core`, `std` were proved by verdicts of their own. [S6, S4, S5, S7, S8, S9, M3, M4] <details><summary>More</summary>The `BUILD.bazel` of library crate `core` lists 4 module(s) as `unproved`: `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved`. (`@rattle/rattle/library/core/BUILD.bazel:11`) The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`@rattle/rattle/library/std/BUILD.bazel:12`)</details>
- One build proves every function that its crate's rule covers, or none. [G2]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G3]
- What happens in one run: its values, time and memory. [G4]
- Anything about the functions here that are not proved: `write_all`, `copy`, `main`. [S1, S2, S3]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/variants/308/bep.json //:cat`. Exit status: 1. Captured in: `verdict/bep.json` line 3 (sha256 `bf299ded65f8`, redacted copy), `verdict/stderr.txt` line 3 (sha256 `f14b329c6fe1`, redacted copy). [S10, S1]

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

- rad2v raises no review prompt that is shown by default for this project. [R24]

## 5. How to read this

- The story, top-down, says what the system does and walks each process part by part; the parts view gives each function's features, contract, calls and ends as tables. [G5]
- Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them. [G6]
- A feature says where its words come from: template (a fixed pattern on the fact's content), author's words (a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original. [G7]
- Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run time is said to be so. [G8]
- Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means for each function and what is not claimed, what the proof rests on, and what it does not tell you. [G9]
- rad2v infers no types and does not track aliases, fields, references or flow between functions; an ambiguous call may hide steps. [G10]

## Appendix A. Definitions

#### `Behind` (`specs/Lib.antt:33`)

```antt
abbrev pub Behind : List Exchange → (waiting : List ℕ) → Type 0
Behind calls waiting = Lags calls waiting × (all has_succeeded calls ≡ true)
```

Author's comment: "No call has failed either. After a failure, a read can give 0 before the input's end." [A4, D1]

In words: `Lags calls waiting` holds, and `all has_succeeded calls` is `true`. [D1]

#### `Copying` (`specs/Lib.antt:26`)

```antt
abbrev pub Copying : List Exchange → Type 0
Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
```

Author's comment: "The output is a prefix of the input, and at most one buffer behind." [A3, D2]

In words: for some `waiting` of `List ℕ`, `Lags calls waiting` holds, and `length waiting` is at most `4096`. [D2]

#### `Own` (`@rattle/rattle/library/std/specs/System/Io.antt:31`)

```antt
abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
Own Claim = OfLastStep (OwnStep Claim)
```

Author's comment: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)." [A6, D3]

#### `HasFailed` (`specs/Lib.antt:40`)

```antt
abbrev pub HasFailed : List Exchange → Type 0
HasFailed calls =
    EndsWith calls λ last. (is_copying last ≡ true) × (error : ℕ) × (last.result ≡ negsuc error)
```

#### `IsDone` (`specs/Lib.antt:45`)

```antt
abbrev pub IsDone : List Exchange → Type 0
IsDone calls =
    EndsWith calls (λ last. (is_transfer "read" 0 last ≡ true) × (last.result ≡ pos 0))
    × Behind calls []
```

Author's comment: "The input has ended, and the output is all of it." [A5, D5]

In words: `EndsWith calls (λ last. (is_transfer "read" 0 last ≡ true) × (last.result ≡ pos 0))` holds, and `Behind calls []` holds. [D5]

#### `Exits` (`specs/Lib.antt:50`)

```antt
abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
```

In words: either both `status` is `0` and `IsDone calls` holds, or both `status` is `1` and `HasFailed calls` holds. [D6]

#### `Lags` (`specs/Lib.antt:21`)

```antt
abbrev pub Lags : List Exchange → (waiting : List ℕ) → Type 0
Lags calls waiting =
    (all is_copying calls ≡ true) × (bytes_out 1 calls ++ waiting ≡ bytes_in 0 calls)
```

Author's comment: "It has written all that it has read but `waiting`, and has done nothing else." [A7, D10]

In words: `all is_copying calls` is `true`, and `bytes_out 1 calls ++ waiting` is `bytes_in 0 calls`. [D10]

#### `has_succeeded` (`specs/Lib.antt:29`)

```antt
abbrev pub has_succeeded : Exchange → Bool
has_succeeded call = elim call.result [ pos _ ↦ true | negsuc _ ↦ false ]
```

In words: depending on `call.result`: when `pos _`, `true` holds; when `negsuc _`, `false` holds. [D11]

#### `EndsWith` (`specs/Lib.antt:36`)

```antt
abbrev pub EndsWith : List Exchange → (Exchange → Type 0) → Type 0
EndsWith calls Holds =
    (earlier : List Exchange) × (last : Exchange) × (earlier ++ [ last ] ≡ calls) × Holds last
```

In words: for some `earlier` of `List Exchange`, for some `last` of `Exchange`, `earlier ++ [ last ]` is `calls`, and `Holds last` holds. [D8]

#### `is_copying` (`specs/Lib.antt:17`)

```antt
abbrev pub is_copying : Exchange → Bool
is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
```

In words: either `is_transfer "read" 0 call` holds, or `is_transfer "write" 1 call` holds. [D9]

#### `is_transfer` (`@rattle/rattle/library/std/specs/System/Io.antt:36`)

```antt
abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
is_transfer name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
```

Author's comment: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file." [A8, D12]

In words: `is_named name call.request.name` holds, and depending on `call.request.arguments as (λ _. Bool)`: when `[ own, suc _ ]`, `eqb own file` holds; when `_`, `false` holds. [D12]

#### `bytes_in` (`@rattle/rattle/library/std/specs/System/Io.antt:87`)

```antt
abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
bytes_in file calls = joined (map (input_of file) calls)
```

Author's comment: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself." [A9, D13]

#### `bytes_out` (`@rattle/rattle/library/std/specs/System/Io.antt:91`)

```antt
abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
bytes_out file calls = joined (map (output_of file) calls)
```

Author's comment: "It doesn't show an empty write, though on some sockets that sends a message." [A10, D14]

#### `input_of` (`@rattle/rattle/library/std/specs/System/Io.antt:74`)

```antt
abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
input_of file call =
    cond (is_transfer "read" file call) (bytes_read call)
      (cond (is_vectored "readv" file call) (bytes_scattered call) [])
```

#### `joined` (`@rattle/rattle/library/std/specs/System/Io.antt:64`)

```antt
abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
joined [] = []
joined (first ∷ rest) = first ++ joined rest
```

#### `output_of` (`@rattle/rattle/library/std/specs/System/Io.antt:79`)

```antt
abbrev pub output_of : (file : ℕ) → Exchange → List ℕ
output_of file call =
    cond (is_transfer "write" file call) (bytes_written call)
      (cond (is_vectored "writev" file call) (bytes_gathered call) [])
```

## Appendix B. Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.module` | `src/main.rt:4` |
| A2 | comment | `comment.item` | `src/main.rt:13` |
| A3 | comment | `comment.definition` | `specs/Lib.antt:25` |
| A4 | comment | `comment.definition` | `specs/Lib.antt:32` |
| A5 | comment | `comment.definition` | `specs/Lib.antt:44` |
| A6 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:29` |
| A7 | comment | `comment.definition` | `specs/Lib.antt:20` |
| A8 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:34` |
| A9 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:84` |
| A10 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:90` |
| C1 | contract | `clause.always io` | `@rattle/rattle/library/std/src/io.rt:109` |
| C2 | contract | `clause.requires io` | `src/main.rt:15` |
| C3 | contract | `clause.always io` | `src/main.rt:16` |
| C4 | contract | `clause.ensures io` | `src/main.rt:17` |
| C5 | contract | `clause.always io` | `@rattle/rattle/library/std/src/io.rt:90` |
| C6 | contract | `clause.requires io` | `src/main.rt:27` |
| C7 | contract | `clause.always io` | `src/main.rt:28` |
| C8 | contract | `clause.ensures io` | `src/main.rt:29` |
| C9 | contract | `clause.always io` | `src/main.rt:43` |
| C10 | contract | `clause.ensures io` | `src/main.rt:44` |
| M1 | contract | `crate_mark.never_panics` | `src/main.rt` |
| M2 | contract | `mark.never_panics` | `src/main.rt:41` |
| M3 | contract | `library.unproved` | `@rattle/rattle/library/core/BUILD.bazel:11` |
| M4 | contract | `library.unproved` | `@rattle/rattle/library/std/BUILD.bazel:12` |
| D1 | contract | `definition` | `specs/Lib.antt:33` |
| D2 | contract | `definition` | `specs/Lib.antt:26` |
| D3 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:31` |
| D4 | contract | `definition` | `specs/Lib.antt:40` |
| D5 | contract | `definition` | `specs/Lib.antt:45` |
| D6 | contract | `definition` | `specs/Lib.antt:50` |
| D7 | contract | `definition.logic` | `@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41` |
| D8 | contract | `definition` | `specs/Lib.antt:36` |
| D9 | contract | `definition` | `specs/Lib.antt:17` |
| D10 | contract | `definition` | `specs/Lib.antt:21` |
| D11 | contract | `definition` | `specs/Lib.antt:29` |
| D12 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:36` |
| D13 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:87` |
| D14 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:91` |
| D15 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:74` |
| D16 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:64` |
| D17 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:79` |
| S1 | status | `status.build-failed.other` | `verdict/stderr.txt` line 3, sha256 `f14b329c6fe1`, redacted copy |
| S2 | status | `status.build-failed.other` | `verdict/stderr.txt` line 3, sha256 `f14b329c6fe1`, redacted copy |
| S3 | status | `status.build-failed.named` | `verdict/stderr.txt` line 6, sha256 `f14b329c6fe1`, redacted copy |
| S4 | status | `crate_status.library-verdict.part` | `library:std/bep.json`, sha256 `d088cd01de6f` |
| S5 | status | `status.library-verdict` |  |
| S6 | status | `crate_status.library-verdict.part` | `library:core/bep.json`, sha256 `5e311aa1be16` |
| S7 | status | `status.library-verdict` |  |
| S8 | status | `status.library-verdict` |  |
| S9 | status | `status.library-verdict` |  |
| S10 | status | `crate_status.failed` | `verdict/bep.json` line 3, sha256 `bf299ded65f8`, redacted copy |
| S11 | status | `outside.crate` |  |
| S12 | status | `outside.crate` |  |
| S13 | status | `diagnostic.described` | `verdict/stderr.txt` line 6, sha256 `f14b329c6fe1`, redacted copy |
| F1 | derived | `function.where` | `src/main.rt:14` |
| F2 | derived | `function.where` | `src/main.rt:26` |
| F3 | derived | `function.where` | `src/main.rt:41` |
| R1 | derived | `call.resolved` | `src/main.rt:19` |
| R2 | derived | `call.resolved` | `src/main.rt:20` |
| R3 | derived | `call.resolved` | `src/main.rt:21` |
| R4 | derived | `call.other` | `src/main.rt:23` |
| R5 | derived | `claim.functional+effects` |  |
| R6 | derived | `behavior.may-not-end` |  |
| R7 | derived | `io.confined` |  |
| R8 | derived | `call.resolved` | `src/main.rt:33` |
| R9 | derived | `call.other` | `src/main.rt:35` |
| R10 | derived | `call.resolved` | `src/main.rt:37` |
| R11 | derived | `call.resolved` | `src/main.rt:37` |
| R12 | derived | `claim.functional+effects` |  |
| R13 | derived | `behavior.may-not-end` |  |
| R14 | derived | `io.confined` |  |
| R15 | derived | `call.resolved` | `src/main.rt:46` |
| R16 | derived | `call.other` | `src/main.rt:47` |
| R17 | derived | `call.other` | `src/main.rt:48` |
| R18 | derived | `call.external` | `src/main.rt:48` |
| R19 | derived | `claim.functional+effects` |  |
| R20 | derived | `behavior.may-not-end` |  |
| R21 | derived | `io.confined` |  |
| R22 | derived | `topdown.processes` |  |
| R23 | derived | `entry.main` |  |
| R24 | derived | `prompt.none` |  |
| X1 | derived | `control.call` | `src/main.rt:19` |
| X2 | derived | `control.call` | `src/main.rt:20` |
| X3 | derived | `control.call` | `src/main.rt:21` |
| X4 | derived | `control.loop` | `src/main.rt:19` |
| X5 | derived | `control.end` | `src/main.rt:20` |
| X6 | derived | `control.end` | `src/main.rt:23` |
| X7 | derived | `control.only_ends` | `src/main.rt:14` |
| X8 | contract | `callee.contract` | `@rattle/rattle/library/std/src/io.rt:109` |
| X9 | derived | `control.call` | `src/main.rt:33` |
| X10 | derived | `control.call` | `src/main.rt:37` |
| X11 | derived | `control.call` | `src/main.rt:37` |
| X12 | derived | `control.loop` | `src/main.rt:32` |
| X13 | derived | `control.end` | `src/main.rt:33` |
| X14 | derived | `control.end` | `src/main.rt:35` |
| X15 | derived | `control.end` | `src/main.rt:37` |
| X16 | derived | `control.only_ends` | `src/main.rt:26` |
| X17 | contract | `callee.contract` | `@rattle/rattle/library/std/src/io.rt:90` |
| X18 | derived | `control.call` | `src/main.rt:46` |
| X19 | derived | `control.call` | `src/main.rt:48` |
| X20 | derived | `control.end` | `src/main.rt:47` |
| X21 | derived | `control.end` | `src/main.rt:48` |
| X22 | derived | `control.only_ends` | `src/main.rt:41` |
| V1 | derived | `value.constant` | `src/main.rt:11` |
| V2 | derived | `flow.parameter` | `src/main.rt:14` |
| V3 | derived | `flow.result` | `src/main.rt:20` |
| V4 | derived | `flow.assign` | `src/main.rt:21` |
| V5 | derived | `callee.same_value` | `@rattle/rattle/library/std/src/io.rt:73` |
| V6 | derived | `value.constant` | `src/main.rt:10` |
| V7 | derived | `flow.literal` | `src/main.rt:31` |
| V8 | derived | `flow.result` | `src/main.rt:33` |
| V9 | derived | `callee.same_value` | `@rattle/rattle/library/std/src/io.rt:72` |
| G1 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G2 | derived | `rule` | `rad2v/ingest.py` |
| G3 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G4 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G5 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G6 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G7 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G8 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G9 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G10 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| Q1 | toolchain | `toolchain.quote` | `@rattle/README.md:6` |
| Q2 | toolchain | `toolchain.quote` | `@rattle/README.md:72` |
| Q3 | toolchain | `toolchain.quote` | `@rattle/README.md:74` |
| Q4 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:21` |
| Q5 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:22` |
| Q6 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:15` |
