# P1: the standalone `cat`

Rattle's `tests/programs/cat`, set up as a project of its own in its own Bazel module that depends on Rattle, built on the VM outside the Rattle clone, read by rad2v, and compared with rad2v's reading of the same program inside the monorepo. Evidence marks: **[V]** verified (ran it, or read the line), **[I]** inferred, **[N]** not checked.

## Checklist

| Step | What was asked | Result | Mark |
|---|---|---|---|
| C1 | Port `cat` to `fixtures/standalone/cat/` with a `NOTICE` | `src/`, `specs/`, `proofs/` copied unchanged (byte-compared with the clone); new `BUILD.bazel` (`rattle_binary`, deps `@rattle//library/std`), `MODULE.bazel` (`bazel_dep(name = "rattle")`), `.bazelrc`, `.bazelversion`; `fixtures/standalone/NOTICE` says what came from where. Optional `vec/` done too (two crates; its `lib.rt` was a link in Rattle's tree to `third_party/nomicon`, copied as a file with that project's MIT and Apache-2.0 licenses). | [V] |
| C2 | Build on the VM outside the clone; verdict, `.dev` trial, `echo hello \| cat` | `~/standalone/cat`, Rattle given by `--override_module` in `user.bazelrc`. Verdict build `//:cat`: exit 0, 250.6 s. `cat.dev`: "cat passes its trial. Only a build checks the rest, and gives a verdict.", exit 0, 2.1 s. `bazel-bin/cat` with stdin `hello\n`: stdout `hello\n`, exit 0. No `.verdict.axioms`. Evidence: `evidence/standalone-cat/` in the bucket. First attempt failed: the copied `.bazelrc` set `--@rules_rust//rust/toolchain/channel=nightly`, which a module using Rattle can't see; removed. (Rattle's own `tests/outside` only checks `bazel build --nobuild`.) | [V] |
| C2 | Apply `cat`'s variants, read from `variants.sh` as data | 6 variants (2 must prove, 4 must fail): 6 of 6 as expected, and each failure's output holds the reason that the script expects (`read-count-requires`, `` `length (bytes_read it.call)` = 4097 ``, ``do not join `drop count``, `abort-allowed`). | [V] |
| C2 | vec (optional) | `//app:app` and `//vec:vec`: verdict exit 0 (16 s, 49 disk-cache hits); `bazel-bin/app/app` exit 33, the status its test expects. | [V] |
| C3 | `rad2v extract` then `rad2v ingest` end to end | `python -m rad2v extract fixtures/standalone/cat --out out/standalone_cat`: 3 project functions, 0 diagnostics, JSON sha256 `659054756b41…`. `python -m rad2v ingest <evidence>/standalone-cat --facts out/standalone_cat.json`: 3 of 3 `verdict`, JSON sha256 `44c10b4199be…`. | [V] |
| C3 | Monorepo assumptions removed | (1) a crate at the module root has package `""`, which broke every `package + "/src"` join: now `workspace.inside()`, crate id `.`; (2) Rattle's library was found only as `library/` under the workspace: now `find_rattle()` (the folder that holds the project, then `--override_module=rattle=` in `user.bazelrc`/`.bazelrc`, then `local_path_override` in `MODULE.bazel`, or `--rattle`), with library paths written `@rattle/…`; (3) labels `@rattle//…` and `@@rattle+//…` map to Rattle's folder; (4) the implicit core dependency is `@rattle//library/core`, and the library's own `//` labels resolve inside Rattle; (5) `ingest` maps `//:cat` of a standalone module to crate `.`; (6) `antt/` (the logic files) is found from Rattle's root. | [V] |
| C4 | Compare with the canonical answer (rad2v on the in-repo `cat`) | Facts: 0 differences in all 7 compared tables (items 5/5, clauses 3/3, functions 3/3, spec_references 14/14, proof_answers 3/3, review_prompts 0/0, process_steps 5/5), after normalizing the crate prefix and `@rattle/rattle/` (`tests/p1_compare.py`, `out/p1/c4_facts.json`). Proof status: in-repo `tests/programs/cat` 3 of 3 `verdict` (corpus verdict build); standalone 3 of 3 `verdict`. Same functions, same status. | [V] |
| C4 | Must-fail variants reported as not proved (H9) | Each variant's edited copy extracted, and its build read as that copy's verdict (`tests/p1_cat_variants.py`, `out/p1/cat_variants_status.json`): 304, 305, 307, 308 give `build-failed` for every function, none `verdict`; 303 and 306 give `verdict` for all 3. The failures name no function (`omega` steps, a missing field), so the status is per crate. | [V] |
| C5 | Deterministic skeleton with status, model summaries of at most 120 words citing fact ids | Below. Two providers, temperature 0: 104 and 106 words; 7 of 7 and 6 of 6 sentences cite ids; 17 of 17 and 16 of 16 cited ids exist. Cost 0.017120 + 0.003335 USD. The summaries are not graded for accuracy here [N]; read against the skeleton, both say "copies data from standard input to standard output", which the skeleton itself doesn't state (it comes from names and `io.log` clauses) [I]. | [V] |

## Skeleton (deterministic: `python -m rad2v explain --facts out/standalone_cat.json --status out/p1/status_standalone_cat.json --crate .`)

Process of `.|main`: 5 steps, 0 calls outside what was read, 3 ambiguous.

```
[F1] step 1, depth 0: `main` in . (project, src/main.rt:41); claim functional+effects; behavior may-not-end; io confined; deductions none
[C1] of F1: always io { specs.Own specs.Copying io.log } [.|main/0]
[C2] of F1: ensures io { specs.Exits result (specs.all_calls io.log) } [.|main/1]
[P1] of F1: proof status verdict; evidence verdict/bep.json, sha256 6aaa3392c875, exit 0, command `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`; //:cat built: success
[F2] step 2, depth 1: `copy` in . (project, src/main.rt:26); claim functional+effects; behavior may-not-end; io confined; deductions none
[C3] of F2: requires io { specs.Behind io.old [] } [.|copy/0]
[C4] of F2: always io { specs.Own specs.Copying io.log } [.|copy/1]
[C5] of F2: ensures io { elim result [ Ok _ ↦ specs.IsDone io.new | Err _ ↦ specs.HasFailed io.new ] } [.|copy/2]
[P2] of F2: proof status verdict; evidence verdict/bep.json, sha256 6aaa3392c875, exit 0, command `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`; //:cat built: success
[F3] step 3, depth 2: `io-read` in @rattle/rattle/library/std (library, @rattle/rattle/library/std/src/io.rt:82); claim functional; behavior may-not-end; io unconfined; deductions unconfined; library
[C6] of F3: ensures same_length { length buffer.new ≡ length buffer.old } [@rattle/rattle/library/std|io-read/0]
[C7] of F3: ensures at_most { (count : ℕ) → result ≡ Ok count → count ≤ length buffer.old } [@rattle/rattle/library/std|io-read/1]
[C8] of F3: panics_only_if { ⊥ } [@rattle/rattle/library/std|io-read/2]
[C9] of F3: requires io { 0 < length buffer.old } [@rattle/rattle/library/std|io-read/3]
[C10] of F3: always io { specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log } [@rattle/rattle/library/std|io-read/4]
[C11] of F3: ensures io { (it : specs.io.Reads file (length buffer.old) io.old io.new) × specs.io.StartsWith buffer.new it.call × (result ≡ specs.io.decode Ok (λ error. Err (record { field-0 = error })) it.call.result) } [@rattle/rattle/library/std|io-read/5]
[P3] of F3: no proof status: it is in Rattle's library, and rad2v ingests the project's crates only
[F4] step 4, depth 2: `write_all` in . (project, src/main.rt:14); claim functional+effects; behavior may-not-end; io confined; deductions none
[C12] of F4: requires io { specs.Behind io.old bytes.now × (length bytes.now ≤ 4096) } [.|write_all/0]
[C13] of F4: always io { specs.Own specs.Copying io.log } [.|write_all/1]
[C14] of F4: ensures io { elim result [ Ok _ ↦ specs.Behind io.new [] | Err _ ↦ specs.HasFailed io.new ] } [.|write_all/2]
[P4] of F4: proof status verdict; evidence verdict/bep.json, sha256 6aaa3392c875, exit 0, command `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`; //:cat built: success
[F5] step 5, depth 3: `io-write` in @rattle/rattle/library/std (library, @rattle/rattle/library/std/src/io.rt:101); claim functional; behavior may-not-end; io unconfined; deductions unconfined; library
[C15] of F5: ensures { (count : ℕ) → result ≡ Ok count → count ≤ length bytes.now } [@rattle/rattle/library/std|io-write/0]
[C16] of F5: panics_only_if { ⊥ } [@rattle/rattle/library/std|io-write/1]
[C17] of F5: spec { λ run. limited_to (λ _ file _. call_on "write" file) this-clauses run } [@rattle/rattle/library/std|io-write/2]
[C18] of F5: requires io { 0 < length bytes.now } [@rattle/rattle/library/std|io-write/3]
[C19] of F5: always io { specs.io.Own (specs.io.Writes file bytes.now io.old) io.log } [@rattle/rattle/library/std|io-write/4]
[C20] of F5: ensures io { (it : specs.io.Writes file bytes.now io.old io.new) × (result ≡ specs.io.decode Ok (λ error. Err (record { field-0 = error })) it.call.result) } [@rattle/rattle/library/std|io-write/5]
[P5] of F5: no proof status: it is in Rattle's library, and rad2v ingests the project's crates only
```

## Summaries by language models (they word the facts above; they decide no status)

**anthropic** (`claude-haiku-4-5`):

> The program copies data from standard input to standard output [F1, F2]. `main` promises to own and log all I/O operations, and to exit with a status reflecting whether all calls succeeded [C1, C2]. The `copy` function requires input to be available, owns the log, and ensures the operation either completes or fails [C3, C4, C5]. It calls `io-read` to fill a buffer and `write_all` to flush it [F3, F4]. `write_all` requires bytes to write and a bounded buffer, owns the log, and ensures either successful writing or failure [C12, C13, C14]. Both `io-read` and `io-write` are library functions with no proof status here [P3, P5]. All project steps are proved [P1, P2, P4].

Check: 104 words (limit 120: within); 7 of 7 sentences cite an id; 17 of 17 cited ids exist. Tokens {'input': 1806, 'output': 190, 'cache_write': 11491, 'cache_read': 0, 'stop': 'end_turn'}; 0.017120 USD (read from the cache; the first call cost that).

**google** (`gemini-3.1-flash-lite`):

> This program implements a file copying utility that processes input and output through confined I/O operations [F1, F2, F4]. The main entry point promises to log all I/O activity and ensures that the final state reflects the completion of all calls [C1, C2]. The copy function requires an empty initial I/O state and guarantees that the result indicates either successful completion or failure [C3, C4, C5]. The write_all function requires that the input bytes do not exceed a 4096-byte limit and ensures the I/O state is updated accordingly [C12, C13, C14]. The steps main, copy, and write_all are fully proved [P1, P2, P4]. The underlying library functions io-read and io-write have no proof status [P3, P5].

Check: 106 words (limit 120: within); 6 of 6 sentences cite an id; 16 of 16 cited ids exist. Tokens {'input': 12256, 'output': 181, 'cache_write': 0, 'cache_read': 0, 'stop': 'STOP'}; 0.003335 USD (read from the cache; the first call cost that).
