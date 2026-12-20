# P0 report: static facts tier and environment probe

Evidence marks: **[V]** verified (run here, or source line read), **[I]** inferred, **[N]** not checked.
Rattle is read at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Paths below are relative to its `rattle/` folder unless they start with `rad2v/` or `tests/gates`.
No Rattle tool was run in this session. The compiler, not this tool, decides whether code meets its contract. This tier reports existence, sufficiency and structural drift. Proof status from the real toolchain is a later tier.

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| G1 coverage | **Pass** [V] | 392 of 392 files (354 `.rt`, 38 `.rs`) with no crash and 0 parse diagnostics. `fn`: 2,130 of 2,130 (100%; 1,894 in `.rt`). Clauses with the right kind: 1,918 of 1,918 (100%). `ghost` members, fields and clauses: 325 of 325. Clauses that only the extractor has: 0 |
| G2 determinism | **Pass** [V] | Two full runs, in separate processes with different `PYTHONHASHSEED` and 1 against 3 workers: identical JSON (`888f4b2c…968`, 10,864,797 bytes) and identical SQLite content hash (`381f61b6…b84`) |
| G3 hand check | **Pass** [V] | 20 of 20 functions match on contract, proof answer and level (table below) |
| G4 negative corpus | **Measured; the static tier can't detect wrong programs** [V] | Alarm on 16 of 305 replayed variants that must fail (5.2%), and on 4 of 101 harmless controls (4.0%). `tests/errors`: 6 of 230 inputs rejected |

**G1.** The independent count is a separate scanner in `tests/gates.py` (own comment and string blanking, then regular expressions). Matches are by file and byte offset, not by totals. The raw count is higher than the prompt's ~1,660 `fn` because it includes `.rs` files and bodies of macros. The counter was corrected three times while it was compared with the extractor: `step-fn f (` in AnTT text counted as a function, `for "…"` clauses were missed, and `ghost` offsets were compared with the wrong token. So the two are separate code, but not blind to each other.

| Kind | Count | Kind | Count | Kind | Count |
|---|---|---|---|---|---|
| `ensures` | 1,038 | `total_if` | 63 | `for "CPU"` | 26 |
| `requires` | 591 | `spec` | 57 | `requires io` | 16 |
| `always io` | 46 | `panics_only_if` | 41 | `canceled` | 5 |
| `ensures io` | 31 | | | `ensures*`, `requires*` | 2 + 2 |

**G2.** The first run of this gate **failed**: a Python object's memory address leaked into a `BUILD.bazel` value (`"%s" % unknown`). That is fixed, and a unit test covers it.

**G3.** Seed `987654`: one function from each of `cat`, `vec` and `separate/a`, then 17 from the rest. For each, the source at the recorded span, the crate's inner marks, and the names in its `proofs/` were read. Three answer-free rows rest on a default tactic, which was also found in the source. One caveat: that `#[unconfined]` keeps the crate's `#![never_panics]` (row 20) follows `docs/REFERENCE.md`'s wording, and wasn't tested with the compiler [I].

| # | Function | Level | Proof answer |
|---|---|---|---|
| 1 | `cat/vectored` `main` | functional+effects | whole |
| 2 | `vec/vec` `Vec::len` | functional | by hand |
| 3 | `separate/a` `Tally::new` | functional | whole |
| 4 | `ray_tracer/scenes` `desk::trinkets::coin` | safe-only, unconfined | none |
| 5 | `destructors/layers/mid` `ticket` | total (crate mark) | none |
| 6 | `assembly/floats` `f64_in_avx512` (asm) | functional | by hand, default tactic |
| 7 | `zlib/common` `Bits::skip` | functional | 1 goal, default tactic |
| 8 | `ray_tracer/scenes` `room::floor::parquet` | safe-only, unconfined | none |
| 9 | `zlib/blocks` `Blocks::new` | functional | 2 goals, default tactic |
| 10 | `ray_tracer/fast` `walker::set` | functional | 1 goal, default tactic |
| 11 | `chunks` `between`, closure 1 | functional, conditional, may not end | default tactic |
| 12 | `ray_tracer/scenes` `hall::grains::thing` | safe-only, unconfined | none |
| 13 | `levels/hidden` `Score::score` | functional, may panic, may not end | default tactic |
| 14 | `separate/b` `Drop for Pair<T>` | safe-only, conditional | whole |
| 15 | `first_programs/shapes` `Circle::perimeter` | safe-only, unconfined | none |
| 16 | `allowing/fallible` `keep` | total (a limit, no result) | default tactic |
| 17 | `ray_tracer/lanes` `Indices::set` | functional | default tactic |
| 18 | `ray_tracer/fast` `dice::shift` | functional | 1 goal, default tactic |
| 19 | `ray_tracer/plain` `numbers::point` | functional | default tactic |
| 20 | `linux/sockets` `bind` | never-panics, unconfined | none needed, default tactic |

**G4.** `tests/programs/README.md` has 38 table rows, and 25 name something that must not prove. Those are coded as edits in 14 `*variants.sh` files. `tests/replay.py` reads the edits as data (no shell runs, nothing is written to the clone) and applies them in memory.

| | Must fail | Must still prove (control) |
|---|---|---|
| Variants found | 338 | 117 |
| Not replayed (they use `sed`, a command's output, and so on) | 33 | 16 |
| Replayed | 305 | 101 |
| A new finding (an alarm) | 16 | 4 |
| No finding, but some function's recorded status changed | 18 | 5 |
| Nothing changed but text | 271 | 92 |

**By what the edit changes.** "Seen" means an alarm or a changed status.

| The edit changes | Must fail: seen / all | Control: seen / all |
|---|---|---|
| Only a function's body | 0 / 133 | 0 / 53 |
| A body, with its proof or spec | 0 / 19 | 0 / 5 |
| A contract or mark that was there | 21 / 53 (3 alarms, 18 statuses) | 5 / 15 (1 alarm, 4 statuses) |
| Adds a function or type | 13 / 83 (all alarms) | 4 / 26 (3 alarms, 1 status) |
| Only a spec or a proof | 0 / 17 | 0 / 2 |
| **All** | **34 / 305** | **9 / 101** |

**By what the alarm says.**

| Category | Must fail | On code that the edit adds | On code that was there | Control |
|---|---|---|---|---|
| missing contract (D01) | 8 | 7 | 1 | 2 |
| missing answer (D06) | 7 | 6 | 1 | 2 |
| unused spec (D03) | 1 | 0 | 1 | 0 |
| **All** | **16** | **13** | **3** | **4** |

- 13 of the 16 alarms say only that a function that the edit adds has no contract or answer. They don't give the reason that the program is wrong.
- An edit to a body alone is never seen: 0 of 133. This is the main blind spot, and only the compiler covers it.
- Edits to contracts are seen most, at 40%, but so are harmless ones, at 33%. The tier sees *that* a claim changed, not whether it still holds.
- With rates this close, an alarm is **not** evidence that a program is wrong. All 305 need the compiler.
- The 18 status changes are still useful as a review aid: they show an edit that weakened or strengthened a claim, such as `#[total]` to `#[never_panics]`.
- `tests/errors`: 230 `.rt` inputs have a `.stderr` of their name. The parser rejects 6, all for syntax. The other 224 need the compiler (types, lifetimes, traits).

## 2. What the static tier can and can't determine

| Question | Static tier | Basis or limit |
|---|---|---|
| Which functions, types and contracts exist, and where | Yes | G1 |
| What a function claims (panics, ends, IO, result) | Yes, from text and marks | Trait clauses are inherited only if the trait is in the corpus: 118 of 2,179 functions have an outside trait |
| Is a `specs.*` name defined | Yes | 1,743 of 1,744 references resolve to a file and line, and 1 is a name that the compiler generates |
| Is there a written answer in `proofs/` | Yes | Every one of 1,503 answers matches a function, a derived function or a type |
| Are there holes (`?`) | Yes | 0 in the corpus |
| Is an answer needed, or does the goal vanish | No | Only the compiler makes the goals |
| Does the answer prove the goal | No | Compiler |
| Does code meet its contract, or is a program well typed | No | G4 |
| Is the contract strong enough, or the right one | Only a level, not adequacy | `ensures` of anything but `⊤` counts as functional |
| Which tests reach a function | Direct calls only | The corpus has 2 `#[test]` functions, which reach 1 function |
| Who calls whom | Approximate | Below |
| What a macro writes | No | 4 functions are in `macro_rules!` bodies. See `expand` in section 3 |

**Corpus totals [V].** 257 crates (161 binaries, 78 libraries, 18 files of no crate), 2,179 functions, closures and blocks with clauses, 3,407 items, 2,490 definitions in `specs/` and `lemmas/`.

| Level | Functions | Rule |
|---|---|---|
| `unproved-build` | 155 | No build rule proves the crate: 25 in the 4 crates with `proved = False`, and 130 in files of no crate |
| `safe-only` | 699 | Nothing below holds |
| `never-panics` | 68 | Effective mark |
| `total` | 280 | Effective mark: never panics and always ends |
| `functional` | 935 | A clause states a result other than `⊤` |
| `functional+effects` | 42 | Also confined, with an IO clause or a limit |

The level is the highest rule that holds, so a functional contract doesn't imply `total`. Deductions say what is missing: `unconfined` 517, `may-not-end` 233, `may-panic` 171, `external-trait` 118, `conditional` 79, `foreign-assumed` 6, `axioms-in-scope` 4, `macro-template` 4, `foreign-in-crate` 3, `holes` 0, `unproved-module` 0.

| Existence | Functions (of 2,179) |
|---|---|
| Has a contract (own 1,101, from a trait 40) | 1,141 |
| Functional contract | 977 |
| Uses spec vocabulary | 696 |
| Has a written answer | 771 |
| Covered by a default tactic | 1,178 |
| Neither of those | 754 |
| Called directly by a test | 1 |

Answers by style: 1,105 handwritten, 312 tactics only, 86 mixed.

Each alarm has a category, kept in the `category` column of `findings`. The order isn't a severity: none of them means that a program is wrong.

| Category | Corpus | Rules | What it asks of a reader |
|---|---|---|---|
| missing contract | 223 | D01 | Should this promise something? |
| missing answer | 4 | D06 | Do its goals vanish, or is a proof missing? |
| broken link | 0 | D02, D05 | What was renamed or removed? |
| unused spec | 1 | D03 | Is it dead? |
| spec outside contracts | 982 | D04 | Usually nothing: a lemma that proofs use |
| exempt from proof | 0 | D07 | Why isn't it proved? |
| conflicting claims | 0 | D08 | Which claim is meant? |

| Rule | Candidates | Reading |
|---|---|---|
| D01 `pub` function with no contract | 223 | 190 in libraries, 33 in binaries |
| D02 `specs` name that doesn't resolve | 0 | |
| D03 `specs` definition that nothing uses | 1 | `∫_iff` in `examples/ray_tracer/darboux` |
| D04 no contract reaches it, but a proof or a dead definition uses it | 982 | Mostly lemmas kept in `specs/`. The prompt's rule as written is D03 + D04 |
| D05 answer for a function that doesn't exist | 0 | |
| D06 contract, but no answer and no default tactic | 4 | In `allowing`, `allowing/marked`, `endless` and `reports`. Their builds expect them to prove, so these goals probably vanish [I] |
| D07 module in `unproved_tests` | 0 | No build file of the corpus uses it |
| D08 `#![total]` crate with an unconfined `main` | 0 | |

**Calls.** Of 8,969: 3,392 resolved by path or `self`, 409 by a method name that is unique, 1,270 ambiguous, 2,821 outside the corpus, and 1,077 macros or constructors. All are flagged `approximate`. Process skeletons: 738 entry points (161 `main`, 2 tests, 575 `pub fn`), 9,526 steps; 10 are cut at 200 steps or depth 12.

## 3. What Rattle's tools print

All **[V]** means that the source was read. Nothing was run.

| Tool | Output | Source |
|---|---|---|
| `theorem --trial` | On success **nothing**, exit 0, no theorem. On failure, errors on stderr and a failing status | `compiler/cli/src/arguments.rt:77-82`, `compiler/cli/rattle/src/proofs.rt:375`, `compiler/cli/src/lib.rt:51` |
| its errors | ``error: `NAME` has goals that proofs/ doesn't answer`` or ``… has goals that its tactic doesn't prove``, then the goals with skeletons to paste. Only the first 100 errors, then a count | `compiler/cli/rattle/src/sources.rt:109-111, 302, 309`, `compiler/limits/src/lib.rt:224`, `compiler/proving/prover/src/error.rt:57-59` |
| `test-list` | One line per test: 16 hex digits of id, its name, then ` ignored` or ` panics HEX` if they apply | `compiler/cli/rattle/src/testing.rt:77-90` |
| `expand` | For each macro use outside bodies: `// MODULE:LINE`, then the code it writes | `compiler/cli/rattle/src/expand.rt:4, 24` |
| `.dev` target | Runs `theorem --trial`, then `NAME passes its trial. Only a build checks the rest, and gives a verdict.` or `NAME has no tests to prove.` | `bazel/dev.bzl:28-29, 48` |
| `.verdict.axioms` | A heading, then `axiom NAME, of the symbol …` and its contract. One list for each program, not for each function | `compiler/cli/rattle/src/axioms.rt:11-16, 80` |

**Can a per-function proved, unproved or axiom list be had without patching?** [I]

- **No tool prints one.** It can probably be derived:
  - *Unproved:* parse the names in the two errors above, up to 100 errors per run. Other failures give a place in a file, not a function.
  - *Passes its trial:* run `theorem --trial --only NAME --no-callees` for each function and read the exit status. `--only` is a **prefix** match (`compiler/proving/prover/src/select.rt:47`), so `foo` also selects `foo_bar`.
  - *Axioms:* per program only.
- A passed trial isn't a verdict: it skips checks such as an `asm fn`'s bytes. Only `verdict` supports the word "proved".

## 4. Machine, verdict and VM estimate

| Item | Value [V] |
|---|---|
| OS | Windows 11 Home Single Language 10.0.26300, x64 |
| CPU | Intel Core i5-10300H, 4 cores, 8 threads, AVX2 yes |
| RAM | 17,008,959,488 bytes (15.8 GiB), about 1.8 GiB free when probed |
| Free disk on C: | 41.9 GB before the clone, 36 GB after |
| WSL2 | WSL 3.0.5.0, kernel 6.18.58.1. Ubuntu and docker-desktop, both stopped |
| WSL2 memory limit | No `.wslconfig`, so the default of half the RAM, about 8 GB [I] |
| Python | 3.12.3, and 3.11 |

**Verdict: (3) neither, as the machine stands.**

1. *Build the compiler:* no. `README.md:55` asks for 32 GiB, and gives 4 to 6 hours on 12 cores. This machine has half the memory and a third of the cores.
2. *Run a prebuilt compiler:* below the stated need of 16 GiB (`README.md:31`), since WSL2 gets about 8 GB. A higher limit in `.wslconfig` might be enough for small crates [N]. `README.md` offers no prebuilt compiler, so one has to be built elsewhere first.

**One VM, if approved. Nothing was created.** Prices read on 2026-12-20 from Google's pages, for Iowa (us-central1):

| Part | Price | Source |
|---|---|---|
| `n2-standard-32` (32 vCPU, 128 GiB), on demand | $1.553888 an hour | <https://cloud.google.com/products/compute/pricing/general-purpose> |
| The same, Spot | $0.932096 an hour | <https://cloud.google.com/spot-vms/pricing> |
| Balanced persistent disk, 200 GiB | $0.000136986 per GiB-hour, so $0.0274 an hour | <https://cloud.google.com/compute/disks-image-pricing> |

| Cost | On demand | Spot |
|---|---|---|
| Bootstrap, 6 hours | $9.32 | $5.59 |
| Disk for those 6 hours | $0.16 | $0.16 |
| Disk for one idle day | $0.66 | $0.66 |
| **Total** | **$10.15** | **$6.41** |

- 32 vCPUs are 16 cores, above the 12 in the README, so 6 hours should be an upper bound [I].
- `n2-highcpu-32` ($1.147136, Spot $0.688064) has exactly the 32 GiB that the build needs, with no margin.
- Rattle's tests (`README.md:66`: 135 minutes, 100 GB) would add about $3.50 on demand.
- Excluded: tax, network and an external IP. Spot may be stopped in the middle of the build, and whether `bootstrap.sh` resumes wasn't checked [N].

## 5. LLM probe

Skipped. Neither `ANTHROPIC_API_KEY` nor `GOOGLE_API_KEY` is set [V]. Cost: $0.

## 6. Parser misses and unverified assumptions

- Misses against the independent count: none. Both could share a blind spot for code that neither sees, such as what macros write.
- No type inference. `x.len()` is never resolved if Rattle's own library has that name.
- 118 functions implement a trait outside the corpus. Their contract is marked `external trait`, not read.
- `alias` targets with a `select` count as depending on every choice.
- An answer matches the longest function name that begins its own. Goal names weren't compared with the compiler's [I].
- The rules for effective marks and unconfined crates come from `docs/REFERENCE.md:128-143`, not from a run [I].
- D06 can't know that a goal vanishes, so a clean crate may have some.
- Operators such as `◌∼◌` aren't tracked as used, so D03 and D04 skip them.
- 4 files of the clone aren't on disk, since Windows can't hold their names (`Con`, trailing characters). With their folders excluded, two `pushout` override folders of `antt/` are missing as well. None is in the corpus.
- 17 corpus files are symbolic links that Git checked out as text. The extractor follows them.

## 7. Disk

| Path | Size |
|---|---|
| `..\rattle-src` (the clone, kept as asked) | About 940 MB: `antt` 497, `rattle` 272, `.git` 156, `x86-model` 14, `skills` 1 |
| `out\corpus.json` (git-ignored) | 10,864,837 bytes, sha256 `de54dd104a71e7f1e9fca62d52dfb0cfe06ca46146d51058e48d22e6c766d908` |
| `out\corpus.sqlite` (git-ignored) | 5,869,568 bytes, content sha256 `6399df3fa24279f5658b8526fce19cde6e27acdb460272d579b5113f8d70d156` |
| `out\g1.json` to `g4.json` (git-ignored, the gates' details) | 140,777 bytes together |

- Regenerate with the corpus command in `README.md` (about 10 s). These hashes differ from G2's because they also record `--revision`.
- Deleted: scratch scripts, G2's temporary outputs and Python caches. No container or VM was made.
- One setting changed outside the repo, as the prompt asked: global git `core.longpaths` is now `true` (it was unset).

## 8. Git

Two commits on `main`, both named "P0: …" and pushed to `origin main`: `d3a7a267b1dbb07ff3b59f26eeceec9488ea721e`, and one that adds the alarm categories, which the owner asked for afterwards. A commit can't contain its own hash, so the second one's hash and push result are in the session's final message and in `git log`. The staged diff is scanned for secrets before the commit.

## 9. Questions for steering

1. **Is a VM approved** for P1, at about $10.15 on demand for one bootstrap? Without one, no proof status can be had from this machine.
2. **Should `functional` rank above `total`** for a function that may panic or never end? Today it does, and deductions carry the difference (171 may panic, 233 may not end).
3. **Should D04 stay apart from D03?** Together they're the prompt's rule, but 982 of 983 are used by proofs or other definitions.
4. **Should alarms be shown at all**, given G4? They now have categories. Suggestion: show those names, hide "spec outside contracts" by default, and never say "wrong".
5. **May the extractor read contracts of Rattle's `library/`?** That would resolve the 118 outside traits, and many calls.
6. **What should test reach mean**, when the corpus has 2 `#[test]` functions? Its programs are checked by shell scripts instead.

## 10. Proposed P1 scope

1. On an approved VM: bootstrap at the pinned commit, keep the compiler, record times and peak memory.
2. Run `theorem --trial` on the corpus and save the raw output and exit status.
3. Parse both error forms into a `proof_status` table, with the run's id and command as the source.
4. Check the claim of section 3: one function at a time by `--only … --no-callees`, with the prefix problem handled.
5. Replay G4's variants with the compiler. Target: at least 95% of failures name the function.
6. Compare goal names with the extractor's matches and D06, and report both error rates.
7. Read contracts of `library/` if question 5 is a yes.
8. Try the kept compiler in WSL2 on this machine with a higher memory limit, on three small crates.
9. No viewer yet.
