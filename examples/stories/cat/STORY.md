# The story of `cat`

Written by rad2v 0.1.0 from facts alone: templates word each fact, and no language model was used. Crates: `.`. Every sentence ends with the ids of the facts it words; the [fact index](#fact-index) and `story.json` list them, and `index.html` shows the same facts. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. What this is

The project has no README.md, so the author's words here are only its comments. [R1]

The author says, of the file `specs/Lib.antt`: "What `cat` claims of its system calls." (`specs/Lib.antt:4`) [A1]

The author says, of this module: "Copies its input to its output. The input may never end." (`src/main.rt:4`) [A2]

rad2v read 1 crate(s), 3 function(s) and 1 entry point(s): `main` (.). [R2]

Crate `.` is a binary with root `src/main.rt` and 3 function(s). [K1]

## 2. What it promises

### `main` (crate `.`, `src/main.rt:41`)

`main` is the program's entry point: a binary's `main`. `main` is a fn in crate `.`, at `src/main.rt:41`. [R3, F1]

Crate `.` is marked `#![never_panics]`: by default its functions don't panic. [M1]

`main` is marked `#[never_panics]`: it doesn't panic. [M2]

After each system call that it makes, this holds: `specs.Own specs.Copying io.log`. [C1]

The names it uses are defined below: `Copying` [D1], `Own` [D2]. [C1, D1, D2]

Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`. [C2]

The names it uses are defined below: `Exits` [D3], `all_calls` [D4]. [C2, D3, D4]

rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). [R4]

rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). [R5]

rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R6]

### Definitions the contracts use

Each definition is shown once, in the order rad2v reached it from the clauses, to depth 3; the block under each is the original text. [G1]

#### `Behind`

`Behind` is defined at `specs/Lib.antt:33`, depth 0 from a clause, as the block below shows. [D5]

```antt
abbrev pub Behind : List Exchange → (waiting : List ℕ) → Type 0
Behind calls waiting = Lags calls waiting × (all has_succeeded calls ≡ true)
```

The author says, of the definition `Behind`: "No call has failed either. After a failure, a read can give 0 before the input's end." [A3]

It uses `Exchange` [D6], `Lags` [D7], `List` [D8], `all` [D9], `has_succeeded` [D10]. [D5, D6, D7, D8, D9, D10]

#### `Copying`

`Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows. [D1]

```antt
abbrev pub Copying : List Exchange → Type 0
Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
```

The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind." [A4]

It uses `Exchange` [D6], `Lags` [D7], `List` [D8], `length` [D11]. [D1, D6, D7, D8, D11]

#### `Own`

`Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows. [D2]

```antt
abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
Own Claim = OfLastStep (OwnStep Claim)
```

The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)." [A5]

It uses `Exchange` [D6], `List` [D8], `Log` [D12], `OfLastStep` [D13], `OwnStep` [D14]. [D2, D6, D8, D12, D13, D14]

#### `HasFailed`

`HasFailed` is defined at `specs/Lib.antt:40`, depth 0 from a clause, as the block below shows. [D15]

```antt
abbrev pub HasFailed : List Exchange → Type 0
HasFailed calls =
    EndsWith calls λ last. (is_copying last ≡ true) × (error : ℕ) × (last.result ≡ negsuc error)
```

It uses `EndsWith` [D16], `Exchange` [D6], `List` [D8], `is_copying` [D17], `negsuc` [D18]. [D15, D16, D6, D8, D17, D18]

#### `IsDone`

`IsDone` is defined at `specs/Lib.antt:45`, depth 0 from a clause, as the block below shows. [D19]

```antt
abbrev pub IsDone : List Exchange → Type 0
IsDone calls =
    EndsWith calls (λ last. (is_transfer "read" 0 last ≡ true) × (last.result ≡ pos 0))
    × Behind calls []
```

The author says, of the definition `IsDone`: "The input has ended, and the output is all of it." [A6]

It uses `Behind` [D5], `EndsWith` [D16], `Exchange` [D6], `List` [D8], `[]` [D8], `is_transfer` [D20], `pos` [D18]. [D19, D5, D16, D6, D8, D20, D18]

#### `Exits`

`Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows. [D3]

```antt
abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
```

It uses `Exchange` [D6], `HasFailed` [D15], `IsDone` [D19], `List` [D8]. [D3, D6, D15, D19, D8]

#### `Lags`

`Lags` is defined at `specs/Lib.antt:21`, depth 1 from a clause, as the block below shows. [D7]

```antt
abbrev pub Lags : List Exchange → (waiting : List ℕ) → Type 0
Lags calls waiting =
    (all is_copying calls ≡ true) × (bytes_out 1 calls ++ waiting ≡ bytes_in 0 calls)
```

The author says, of the definition `Lags`: "It has written all that it has read but `waiting`, and has done nothing else." [A7]

It uses `Exchange` [D6], `List` [D8], `all` [D9], `bytes_in` [D21], `bytes_out` [D22], `is_copying` [D17]. [D7, D6, D8, D9, D21, D22, D17]

#### `has_succeeded`

`has_succeeded` is defined at `specs/Lib.antt:29`, depth 1 from a clause, as the block below shows. [D10]

```antt
abbrev pub has_succeeded : Exchange → Bool
has_succeeded call = elim call.result [ pos _ ↦ true | negsuc _ ↦ false ]
```

It uses `Bool` [D23], `Exchange` [D6], `negsuc` [D18], `pos` [D18]. [D10, D23, D6, D18]

#### `EndsWith`

`EndsWith` is defined at `specs/Lib.antt:36`, depth 1 from a clause, as the block below shows. [D16]

```antt
abbrev pub EndsWith : List Exchange → (Exchange → Type 0) → Type 0
EndsWith calls Holds =
    (earlier : List Exchange) × (last : Exchange) × (earlier ++ [ last ] ≡ calls) × Holds last
```

It uses `Exchange` [D6], `List` [D8]. [D16, D6, D8]

#### `is_copying`

`is_copying` is defined at `specs/Lib.antt:17`, depth 1 from a clause, as the block below shows. [D17]

```antt
abbrev pub is_copying : Exchange → Bool
is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
```

It uses `Bool` [D23], `Exchange` [D6], `is_transfer` [D20]. [D17, D23, D6, D20]

#### `is_transfer`

`is_transfer` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:36`, depth 1 from a clause, as the block below shows. [D20]

```antt
abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
is_transfer name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
```

The author says, of the definition `is_transfer`: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file." [A8]

It uses `Bool` [D23], `Exchange` [D6], `eqb` [D24], `is_named` [D25]. [D20, D23, D6, D24, D25]

#### `bytes_in`

`bytes_in` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:87`, depth 2 from a clause, as the block below shows. [D21]

```antt
abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
bytes_in file calls = joined (map (input_of file) calls)
```

The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself." [A9]

It uses `Exchange` [D6], `List` [D8], `input_of` [D26], `joined` [D27], `map` [D28]. [D21, D6, D8, D26, D27, D28]

#### `bytes_out`

`bytes_out` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:91`, depth 2 from a clause, as the block below shows. [D22]

```antt
abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
bytes_out file calls = joined (map (output_of file) calls)
```

The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message." [A10]

It uses `Exchange` [D6], `List` [D8], `joined` [D27], `map` [D28], `output_of` [D29]. [D22, D6, D8, D27, D28, D29]

#### `input_of`

`input_of` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:74`, depth 3 from a clause, as the block below shows. [D26]

```antt
abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
input_of file call =
    cond (is_transfer "read" file call) (bytes_read call)
      (cond (is_vectored "readv" file call) (bytes_scattered call) [])
```

It uses `Exchange` [D6], `List` [D8], `[]` [D8], `is_transfer` [D20]. [D26, D6, D8, D20]

rad2v stops unfolding at `input_of` (depth 3 reached; not unfolded: `bytes_read`, `bytes_scattered`, `cond`, `is_vectored`). [D26, G1]

#### `joined`

`joined` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:64`, depth 3 from a clause, as the block below shows. [D27]

```antt
abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
joined [] = []
joined (first ∷ rest) = first ++ joined rest
```

It uses `List` [D8], `[]` [D8]. [D27, D8]

rad2v stops unfolding at `joined` (depth 3 reached). [D27, G1]

#### `output_of`

`output_of` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:79`, depth 3 from a clause, as the block below shows. [D29]

```antt
abbrev pub output_of : (file : ℕ) → Exchange → List ℕ
output_of file call =
    cond (is_transfer "write" file call) (bytes_written call)
      (cond (is_vectored "writev" file call) (bytes_gathered call) [])
```

It uses `Exchange` [D6], `List` [D8], `[]` [D8], `is_transfer` [D20]. [D29, D6, D8, D20]

rad2v stops unfolding at `output_of` (depth 3 reached; not unfolded: `bytes_gathered`, `bytes_written`, `cond`, `is_vectored`). [D29, G1]

These names come from AnTT's logic libraries and are not unfolded: `all_calls` (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41`) [D4], `Exchange` (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`) [D6], `List` (`@rattle/antt/lib/src/List/Defs.antt:36`) [D8], `all` (`@rattle/rattle/logic/semantics/language/src/Options.antt:35`) [D9], `length` (`@rattle/antt/lib/native/src/List.antt:25`) [D11], `Log` (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:17`) [D12], `OfLastStep` (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:82`) [D13], `OwnStep` (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:87`) [D14], `ℤ` (`@rattle/rattle/logic/semantics/integers/src/Integer.antt:17`) [D18], `Bool` (`@rattle/antt/lib/src/Bool.antt:30`) [D23], `eqb` (`@rattle/antt/lib/native/src/Bool.antt:19`) [D24], `is_named` (`@rattle/rattle/logic/guarantees/src/Calls.antt:28`) [D25], `map` (`@rattle/antt/lib/src/List/Defs.antt:68`) [D28]. [D4, D6, D8, D9, D11, D12, D13, D14, D18, D23, D24, D25, D28, G1]

## 3. How it works

### Process of `main` (crate `.`)

The process of `main` has 5 step(s); 0 call(s) go outside what rad2v read and 3 are ambiguous. [R7]

#### Step 1: `main` (project, `src/main.rt:41`)

Step 1 (depth 0): `main` in crate `.` (project). `main` is a fn in crate `.`, at `src/main.rt:41`. [R8, F1]

What it guarantees: After each system call that it makes, this holds: `specs.Own specs.Copying io.log`. [C1, D1, D2]

What it guarantees: Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`. [C2, D3, D4]

What it may do: rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R5, R6]

`main` calls `copy` (rule call.resolved). [R9]

`main` also uses these macros and constructors: `Ok`, `Err`. [R10, R11]

Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded. [S1]

#### Step 2: `copy` (project, `src/main.rt:26`)

Step 2 (depth 1): `copy` in crate `.` (project). `copy` is a fn in crate `.`, at `src/main.rt:26`. [R12, F2]

What it needs: Of the system calls made before the call, the caller must ensure: `specs.Behind io.old []`. [C3, D5]

What it guarantees: After each system call that it makes, this holds: `specs.Own specs.Copying io.log`. [C4, D1, D2]

What it guarantees: Of the system calls that it made, once it returns, this holds: `elim result [ Ok _ ↦ specs.IsDone io.new | Err _ ↦ specs.HasFailed io.new ]`. [C5, D15, D19]

What it may do: rad2v reads `copy`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `copy`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R14, R15]

`copy` calls `io-read` (rule call.resolved). [R16]

`copy` calls `write_all` (rule call.resolved). [R18]

`copy` calls `split_at`, one of 3 candidates: `slice-impl-RefSlice-a-T-split_at` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-split_at` (@rattle/rattle/library/core), `str-impl-RefStr-a-split_at` (@rattle/rattle/library/core) (rule call.ambiguous). [R19]

`copy` also uses these macros and constructors: `Ok`. [R17]

Proved (crate verdict): `copy` is part of crate `.`, whose verdict build succeeded. [S2]

#### Step 3: `io-read` (library, `@rattle/rattle/library/std/src/io.rt:82`)

Step 3 (depth 2): `io-read` in crate `@rattle/rattle/library/std` (library). `io-read` is a fn in crate `@rattle/rattle/library/std`, at `@rattle/rattle/library/std/src/io.rt:82`. [R20, F3]

What it needs: Of the system calls made before the call, the caller must ensure: `0 < length buffer.old`. [C6]

What it guarantees: If it returns, this holds (named `same_length`): `length buffer.new ≡ length buffer.old`. [C7]

What it guarantees: If it returns, this holds (named `at_most`): `(count : ℕ) → result ≡ Ok count → count ≤ length buffer.old`. [C8]

What it guarantees: After each system call that it makes, this holds: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`. [C9]

What it guarantees: Of the system calls that it made, once it returns, this holds: `(it : specs.io.Reads file (length buffer.old) io.old io.new) × specs.io.StartsWith buffer.new it.call × (result ≡ specs.io.decode Ok (λ error. Err (record { field-0 = error })) it.call.result)`. [C10]

Other clauses: It never panics (`panics_only_if { ⊥ }`). [C11]

What it may do: rad2v reads `io-read`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `io-read`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). [R22, R23]

rad2v notes of `io-read` the deduction `unconfined`: it may do any IO (REFERENCE.md:135, 139) (rule deduction.unconfined). [R24]

library: status not ingested. `io-read` is in Rattle's library; rad2v reads its contract but not its proof status. [S3]

#### Step 4: `write_all` (project, `src/main.rt:14`)

Step 4 (depth 2): `write_all` in crate `.` (project). `write_all` is a fn in crate `.`, at `src/main.rt:14`. [R25, F4]

The author says, of `write_all`: "A write may take only some of the bytes." [A11]

What it needs: Of the system calls made before the call, the caller must ensure: `specs.Behind io.old bytes.now × (length bytes.now ≤ 4096)`. [C12, D5]

What it guarantees: After each system call that it makes, this holds: `specs.Own specs.Copying io.log`. [C13, D1, D2]

What it guarantees: Of the system calls that it made, once it returns, this holds: `elim result [ Ok _ ↦ specs.Behind io.new [] | Err _ ↦ specs.HasFailed io.new ]`. [C14, D5, D15]

What it may do: rad2v reads `write_all`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `write_all`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R27, R28]

`write_all` calls `len`, one of 97 candidates: `boxed-impl-ExactSizeIterator-for-Box-I-A-len` (@rattle/rattle/library/alloc), `object-iterators-impl-ExactSizeIterator-for-BoxDyn-D-len` (@rattle/rattle/library/alloc), `vec-drain-impl-ExactSizeIterator-for-Drain-T-len` (@rattle/rattle/library/alloc), `vec-gap-impl-Gap-T-A-len` (@rattle/rattle/library/alloc), `vec-impl-Vec-T-A-len` (@rattle/rattle/library/alloc), `vec-into_iter-impl-ExactSizeIterator-for-IntoIter-T-A-len` (@rattle/rattle/library/alloc), `vec-replacing-impl-ExactSizeIterator-for-Splicing-a-T-I-len` (@rattle/rattle/library/alloc), `array-iter-impl-ExactSizeIterator-for-IntoIter-T-N-len` (@rattle/rattle/library/core), and 89 more (all in `story.json`) (rule call.ambiguous). [R29]

`write_all` calls `io-write` (rule call.resolved). [R30]

`write_all` calls `split_at`, one of 3 candidates: `slice-impl-RefSlice-a-T-split_at` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-split_at` (@rattle/rattle/library/core), `str-impl-RefStr-a-split_at` (@rattle/rattle/library/core) (rule call.ambiguous). [R31]

`write_all` also uses these macros and constructors: `Ok`. [R32]

Proved (crate verdict): `write_all` is part of crate `.`, whose verdict build succeeded. [S4]

#### Step 5: `io-write` (library, `@rattle/rattle/library/std/src/io.rt:101`)

Step 5 (depth 3): `io-write` in crate `@rattle/rattle/library/std` (library). `io-write` is a fn in crate `@rattle/rattle/library/std`, at `@rattle/rattle/library/std/src/io.rt:101`. [R33, F5]

What it needs: Of the system calls made before the call, the caller must ensure: `0 < length bytes.now`. [C15]

What it guarantees: If it returns, this holds: `(count : ℕ) → result ≡ Ok count → count ≤ length bytes.now`. [C16]

What it guarantees: After each system call that it makes, this holds: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`. [C17]

What it guarantees: Of the system calls that it made, once it returns, this holds: `(it : specs.io.Writes file bytes.now io.old io.new) × (result ≡ specs.io.decode Ok (λ error. Err (record { field-0 = error })) it.call.result)`. [C18]

Other clauses: It never panics (`panics_only_if { ⊥ }`). [C19]

Other clauses: Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ file _. call_on "write" file) this-clauses run`. [C20]

What it may do: rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). [R35, R36]

rad2v notes of `io-write` the deduction `unconfined`: it may do any IO (REFERENCE.md:135, 139) (rule deduction.unconfined). [R37]

library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status. [S5]

## 4. What is proved, assumed, or unknown

A proof is per crate: rad2v shows a function as proved when its crate's verdict build succeeded and covers it. [G2]

### Crate `.`

Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract. [S6]

Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`, exit 0. [S6]

Its 3 function(s): 3 `verdict`. [S6, S4, S2, S1]

- `write_all` (`src/main.rt:14`): Proved (crate verdict): `write_all` is part of crate `.`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`, exit 0. [F4, S4]
- `copy` (`src/main.rt:26`): Proved (crate verdict): `copy` is part of crate `.`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`, exit 0. [F2, S2]
- `main` (`src/main.rt:41`): Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`, exit 0. [F1, S1]

### Rattle's library

library: status not ingested. The processes reach these library functions: `io-read` [S3], `io-write` [S5]. [S3, S5]

## 5. Where to look

rad2v raises no review prompt that is shown by default for this project. [R38]

These calls on the processes are ambiguous, so a step may be missing after them: `split_at` [R19], `len` [R29], `split_at` [R31]. [R19, R29, R31]

## 6. How to read this

`comment` facts: The author's own description. Nothing checks it. Sentences about them start with "The author says". [G3]

`contract` facts: A clause or mark in the source, with the definitions it names. The compiler proves the code against it when the crate's verdict build succeeds. Sentences about them start with "The contract states". [G4]

`status` facts: Evidence from the compiler: what a captured build or trial printed, with its file and hash. Sentences about them start with "Status". [G5]

`derived` facts: A rule of rad2v applied to the facts above: the two axes, deductions, review prompts, calls and sizes. Each names its rule. Sentences about them start with "rad2v reads this as". [G6]

Ids: A author comment, C clause, M mark or contract source, D definition, S status, F function, K crate, R derived by a rad2v rule, G a rule of rad2v itself; `story.json` has every one. [G7]

The behavior axis value `may-not-end`: It never panics, but may not end: `#[never_panics]`, `#![never_panics]` or `panics_only_if { ⊥ }` without `total_if { ⊤ }` (REFERENCE.md:133, 191). [G8]

The claim axis value `functional`: A clause states a result: an `ensures`, `ensures io` or `ensures*` other than `⊤`, or a `spec` that is more than a limit (REFERENCE.md:131-132, 189, 195-196). [G9]

The claim axis value `functional+effects`: `functional`, and confined, with a clause on IO or a limit: `requires io`, `always io`, `ensures io`, a `spec` with `this-clauses`, or an entry for its module in `specs/Allows.antt` (REFERENCE.md:193-197). [G10]

The status `library`: Rattle's library: rad2v reads its contracts, not its proof status. [G11]

The status `verdict`: In a crate whose verdict build succeeded, and not in an unproved module. Evidence: the build event, or the exit status, of the verdict target. [G12]

The deduction `unconfined`: It may do any IO (REFERENCE.md:135, 139). [G13]

A call that is `ambiguous`: several functions could be meant; the candidates are listed and none is chosen. [G14]

A call that is `constructor`: a struct or enum constructor, not a function. [G15]

A call that is `resolved`: found by its path, or by the type of `self`. [G16]

A proof is per crate: a function shows `verdict` because its crate's verdict build succeeded; rad2v has no per-function verdict. [G17]

Calls are approximate: rad2v infers no types, so a call it cannot resolve soundly stays ambiguous or external, and a process may miss steps after it. [G18]

Comments are the authors' words: nothing checks that they agree with the code or the contract. [G19]

rad2v words a clause's kind, not its body: the body is shown as the original AnTT text with its definitions. [G20]

rad2v cannot tell whether a contract says what its authors meant, whether the evidence came from the source shown, or anything about code that no build covers. [G21]

## Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| R1 | derived | `comment.no_readme` |  |
| A1 | comment | `comment.file` | `specs/Lib.antt:4` |
| A2 | comment | `comment.module` | `src/main.rt:4` |
| R2 | derived | `size.project` |  |
| K1 | derived | `crate.kind` | `src/main.rt` |
| R3 | derived | `entry.main` |  |
| F1 | derived | `function.where` | `src/main.rt:41` |
| M1 | contract | `crate_mark.never_panics` | `src/main.rt` |
| M2 | contract | `mark.never_panics` | `src/main.rt:41` |
| D1 | contract | `definition` | `specs/Lib.antt:26` |
| D2 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:31` |
| C1 | contract | `clause.always io` | `src/main.rt:43` |
| D3 | contract | `definition` | `specs/Lib.antt:50` |
| D4 | contract | `definition.logic` | `@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41` |
| C2 | contract | `clause.ensures io` | `src/main.rt:44` |
| R4 | derived | `claim.functional+effects` |  |
| R5 | derived | `behavior.may-not-end` |  |
| R6 | derived | `io.confined` |  |
| G1 | derived | `rule` | `rad2v/meaning.py` |
| D5 | contract | `definition` | `specs/Lib.antt:33` |
| A3 | comment | `comment.definition` | `specs/Lib.antt:32` |
| D6 | contract | `definition.logic` | `@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25` |
| D7 | contract | `definition` | `specs/Lib.antt:21` |
| D8 | contract | `definition.logic` | `@rattle/antt/lib/src/List/Defs.antt:36` |
| D9 | contract | `definition.logic` | `@rattle/rattle/logic/semantics/language/src/Options.antt:35` |
| D10 | contract | `definition` | `specs/Lib.antt:29` |
| A4 | comment | `comment.definition` | `specs/Lib.antt:25` |
| D11 | contract | `definition.logic` | `@rattle/antt/lib/native/src/List.antt:25` |
| A5 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:29` |
| D12 | contract | `definition.logic` | `@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:17` |
| D13 | contract | `definition.logic` | `@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:82` |
| D14 | contract | `definition.logic` | `@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:87` |
| D15 | contract | `definition` | `specs/Lib.antt:40` |
| D16 | contract | `definition` | `specs/Lib.antt:36` |
| D17 | contract | `definition` | `specs/Lib.antt:17` |
| D18 | contract | `definition.logic` | `@rattle/rattle/logic/semantics/integers/src/Integer.antt:17` |
| D19 | contract | `definition` | `specs/Lib.antt:45` |
| A6 | comment | `comment.definition` | `specs/Lib.antt:44` |
| D20 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:36` |
| A7 | comment | `comment.definition` | `specs/Lib.antt:20` |
| D21 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:87` |
| D22 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:91` |
| D23 | contract | `definition.logic` | `@rattle/antt/lib/src/Bool.antt:30` |
| A8 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:34` |
| D24 | contract | `definition.logic` | `@rattle/antt/lib/native/src/Bool.antt:19` |
| D25 | contract | `definition.logic` | `@rattle/rattle/logic/guarantees/src/Calls.antt:28` |
| A9 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:84` |
| D26 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:74` |
| D27 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:64` |
| D28 | contract | `definition.logic` | `@rattle/antt/lib/src/List/Defs.antt:68` |
| A10 | comment | `comment.definition` | `@rattle/rattle/library/std/specs/System/Io.antt:90` |
| D29 | contract | `definition` | `@rattle/rattle/library/std/specs/System/Io.antt:79` |
| R7 | derived | `process.summary` |  |
| R8 | derived | `step` |  |
| R9 | derived | `call.resolved` | `src/main.rt:46` |
| R10 | derived | `call.other` | `src/main.rt:47` |
| R11 | derived | `call.other` | `src/main.rt:48` |
| S1 | status | `status.verdict` | `verdict/bep.json`, sha256 `6aaa3392c875` |
| R12 | derived | `step` |  |
| F2 | derived | `function.where` | `src/main.rt:26` |
| C3 | contract | `clause.requires io` | `src/main.rt:27` |
| C4 | contract | `clause.always io` | `src/main.rt:28` |
| C5 | contract | `clause.ensures io` | `src/main.rt:29` |
| R13 | derived | `claim.functional+effects` |  |
| R14 | derived | `behavior.may-not-end` |  |
| R15 | derived | `io.confined` |  |
| R16 | derived | `call.resolved` | `src/main.rt:33` |
| R17 | derived | `call.other` | `src/main.rt:35` |
| R18 | derived | `call.resolved` | `src/main.rt:37` |
| R19 | derived | `call.ambiguous` | `src/main.rt:37` |
| S2 | status | `status.verdict` | `verdict/bep.json`, sha256 `6aaa3392c875` |
| R20 | derived | `step` |  |
| F3 | derived | `function.where` | `@rattle/rattle/library/std/src/io.rt:82` |
| C6 | contract | `clause.requires io` | `@rattle/rattle/library/std/src/io.rt:89` |
| C7 | contract | `clause.ensures` | `@rattle/rattle/library/std/src/io.rt:85` |
| C8 | contract | `clause.ensures` | `@rattle/rattle/library/std/src/io.rt:86` |
| C9 | contract | `clause.always io` | `@rattle/rattle/library/std/src/io.rt:90` |
| C10 | contract | `clause.ensures io` | `@rattle/rattle/library/std/src/io.rt:91` |
| C11 | contract | `clause.panics_only_if.never` | `@rattle/rattle/library/std/src/io.rt:87` |
| R21 | derived | `claim.functional` |  |
| R22 | derived | `behavior.may-not-end` |  |
| R23 | derived | `io.unconfined` |  |
| R24 | derived | `deduction` |  |
| S3 | status | `status.library` |  |
| R25 | derived | `step` |  |
| F4 | derived | `function.where` | `src/main.rt:14` |
| A11 | comment | `comment.item` | `src/main.rt:13` |
| C12 | contract | `clause.requires io` | `src/main.rt:15` |
| C13 | contract | `clause.always io` | `src/main.rt:16` |
| C14 | contract | `clause.ensures io` | `src/main.rt:17` |
| R26 | derived | `claim.functional+effects` |  |
| R27 | derived | `behavior.may-not-end` |  |
| R28 | derived | `io.confined` |  |
| R29 | derived | `call.ambiguous` | `src/main.rt:19` |
| R30 | derived | `call.resolved` | `src/main.rt:20` |
| R31 | derived | `call.ambiguous` | `src/main.rt:21` |
| R32 | derived | `call.other` | `src/main.rt:23` |
| S4 | status | `status.verdict` | `verdict/bep.json`, sha256 `6aaa3392c875` |
| R33 | derived | `step` |  |
| F5 | derived | `function.where` | `@rattle/rattle/library/std/src/io.rt:101` |
| C15 | contract | `clause.requires io` | `@rattle/rattle/library/std/src/io.rt:108` |
| C16 | contract | `clause.ensures` | `@rattle/rattle/library/std/src/io.rt:104` |
| C17 | contract | `clause.always io` | `@rattle/rattle/library/std/src/io.rt:109` |
| C18 | contract | `clause.ensures io` | `@rattle/rattle/library/std/src/io.rt:110` |
| C19 | contract | `clause.panics_only_if.never` | `@rattle/rattle/library/std/src/io.rt:105` |
| C20 | contract | `clause.spec` | `@rattle/rattle/library/std/src/io.rt:106` |
| R34 | derived | `claim.functional` |  |
| R35 | derived | `behavior.may-not-end` |  |
| R36 | derived | `io.unconfined` |  |
| R37 | derived | `deduction` |  |
| S5 | status | `status.library` |  |
| G2 | derived | `rule` | `rad2v/ingest.py` |
| S6 | status | `crate_status.success` | `verdict/bep.json`, sha256 `6aaa3392c875` |
| R38 | derived | `prompt.none` |  |
| G3 | derived | `rule` | `rad2v/templates.py` |
| G4 | derived | `rule` | `rad2v/templates.py` |
| G5 | derived | `rule` | `rad2v/templates.py` |
| G6 | derived | `rule` | `rad2v/templates.py` |
| G7 | derived | `rule` | `rad2v/story.py` |
| G8 | derived | `rule` | `rad2v/metrics.py` |
| G9 | derived | `rule` | `rad2v/metrics.py` |
| G10 | derived | `rule` | `rad2v/metrics.py` |
| G11 | derived | `rule` | `rad2v/ingest.py` |
| G12 | derived | `rule` | `rad2v/ingest.py` |
| G13 | derived | `rule` | `rad2v/metrics.py` |
| G14 | derived | `rule` | `rad2v/metrics.py` |
| G15 | derived | `rule` | `rad2v/metrics.py` |
| G16 | derived | `rule` | `rad2v/metrics.py` |
| G17 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G18 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G19 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G20 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G21 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
