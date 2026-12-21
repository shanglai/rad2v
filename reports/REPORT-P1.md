# rad2v P1 report: proof status from the real toolchain, and a sharper static tier

Session of 2026-12-21 (UTC). Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Evidence marks: **[V]** verified (I ran it, or read the line), **[I]** inferred, **[N]** not checked.

## 1. Stopped-VM notice

None. The VM, its disk and its service account are deleted (section 3) [V]. Nothing in the cloud costs money now except the bucket, about 0.001 USD a month [V].

## 2. Gates

| Gate | Result | Numbers |
|---|---|---|
| H1 bootstrap | **Pass** [V] | `bootstrap.sh` exit 0; wall time 2:46:45 (00:05:08Z to 02:51:53Z); "Stages 4 and 5 are equal."; `build/rattle` 111,869,920 bytes, sha256 `f33002fb…747e0`; `build/rattle --help` prints its usage. Peak memory: 7,651,052 kB max RSS of one process (`/usr/bin/time -v`), 46.8 GB used on the machine at the 30 s sample of 01:50:40Z. |
| H2 corpus status | **Pass** [V] | 257 of 257 crates have a status with evidence or a stated reason: 238 verdict builds succeeded, 1 `incompatible` (Bazel's own line), 18 loose files `not-run` ("a file of no crate: no build rule"). Of the 239 crates with a build rule, 239 have toolchain evidence. |
| H3 ingest determinism | **Pass** [V] | Two `ingest` runs, `PYTHONHASHSEED` 1 and 2, same evidence: JSON sha256 `7a62c313…96dbec` (21,077,764 bytes) both times; SQLite content sha256 `88b50cc4…482de` both times. |
| H4 negative corpus | **Pass, after one correction** [V] | Must-fail: 60 of 60 sampled failed (100%), and 16 of 16 that the static tier flagged in P0. Controls: 18 of 20 passed as first run (90%, below 95%); both failures were `assuming` variants that Rattle's script checks with a wider `--axiom` list (`assuming/variants.sh:56`), which my runner hadn't given. Run again with that list as the rule's `axioms`: 20 of 20 passed (100%), and the 5 must-fail variants after that line still failed. Share that names a function (``error: `NAME` has goals that …``): 26 of 60 must-fail, 7 of 16 flagged; with any error naming an item in backticks: 59 of 60 and 16 of 16. |
| H5 per-function | **Pass** [V] | 100 functions from 55 crates, seed 987654, `NAME.dev --only PREFIX --no-callees`: 100 of 100 exit 0, consistent with their crates' verdicts (all 100 `verdict`). 3 controls with a prefix that matches nothing: exit 1, "no function's name starts with …". Cost: median 2.67 s, max 13.46 s, total 312.1 s; about 1.9 hours one at a time for 2,179 functions [I: extrapolated, and measured after each crate's own trial had warmed its `$0.state`]. Collisions: 63 of 2,000 named functions are a prefix of another name; 2 sampled (`examples/rounding` `cos` also selects `cosh`; `examples/zlib/format` `deflate-run` also selects `deflate-runs`). |
| H6 library | **Pass** [V] | 115 of 119 outside-trait functions resolve to a library contract (96.6%): 111 to a trait with clauses, 4 to a trait without clauses; 4 implement traits outside the corpus and the library (`GlobalAlloc` ×2, `Key` ×2). The prompt says 118; I count 119 [V], and haven't found the difference [N]. Calls: 460 of P0's 2,821 external calls now resolve into the library; overall 3,390 resolved in the project, 460 in the library, 2,969 ambiguous, 756 constructors, 409 by name, 321 macros, 664 external. |
| H7 static tier intact | **Pass** [V] | G1: 2,130/2,130 functions, 1,894/1,894 `.rt` files, 1,918/1,918 clauses, 325/325 ghosts, 0 extra, 0 diagnostics. G2: both runs JSON sha256 `b746ff9f…3086db`, SQLite content `3d052784…a10`. |
| H9 standalone | **Pass** [V] | Standalone `cat` (own module, Rattle as a `bazel_dep`): verdict exit 0, trial passes, `echo hello \|` gives `hello`, exit 0. rad2v facts: 0 differences against the in-repo `cat` in 7 tables. Proof status: 3 of 3 `verdict`, same as in-repo. The 4 must-fail variants: every function `build-failed`, none `verdict`. Details in [reports/P1-standalone-cat.md](reports/P1-standalone-cat.md). |
| H8 cost and cleanup | **Pass** [V] | Cloud about 5.81 USD of 30. LLM 0.0641 USD of 1. `gcloud compute instances list` and `disks list`: 0 items; `rad2v-vm-writer` gone from `iam service-accounts list`. Bucket 43.13 MiB, public access prevention enforced, uniform access, manifest hashes checked (section 10). |

## 3. Cloud ledger

Prices are the ones P0 looked up for us-central1: `n2-standard-32` on demand 1.553888 USD/h (<https://cloud.google.com/products/compute/pricing/general-purpose>), balanced PD 0.000136986 USD per GiB-hour (<https://cloud.google.com/compute/disks-image-pricing>), Standard storage 0.020 USD per GiB-month (<https://cloud.google.com/storage/pricing>). The ephemeral external IPv4 at 0.005 USD/h is from <https://cloud.google.com/vpc/network-pricing> [I: read in P1's planning, not re-read].

| Item | Created | Deleted | Hours | Rate | USD |
|---|---|---|---|---|---|
| VM `rad2v-p1`, n2-standard-32, us-central1-a, Ubuntu 24.04 (`ubuntu-2404-noble-amd64-v20261217`), label `project=rad2v` | 00:02:42Z | 03:42:08Z | 3.657 | 1.553888/h | 5.68 |
| Boot disk 200 GiB balanced PD, auto-deleted with the VM | 00:02:42Z | 03:42:08Z | 3.657 | 0.0274/h | 0.10 |
| Ephemeral external IPv4 | with the VM | with the VM | 3.657 | 0.005/h | 0.02 |
| Egress to the laptop (about 46 MB: two scp'd archives, the evidence download) | | | | 0.12/GB | < 0.01 |
| Bucket `gs://example-bucket`, Standard, us-central1, label `project=rad2v`; public access prevention enforced, uniform access on | 00:01:49Z | kept | | 0.020/GiB-month | about 0.001/month |
| Service account `rad2v-vm-writer`, `roles/storage.objectCreator` on the bucket only | before the VM | 03:43Z | | free | 0 |
| **Total** | | | | | **about 5.81** |

All [V] for times and sizes; USD [I] (rate × time, not a bill). Kill switches were set and checked: `maxRunDuration` 57,600 s with `instanceTerminationAction: STOP`, and `shutdown -h +960` [V]. Neither fired.

**What changed in the project** [V unless marked]: the bucket (kept, 4 objects); the VM, disk, service account and its bucket binding (all removed; the bucket's IAM policy now holds only the four `projectOwner/Editor/Viewer` legacy bindings); 1 object `p1/probe/vm-write-check.txt` (16 bytes, deleted). The project metadata `ssh-keys` holds one key, `owner@example-host`, which `gcloud compute ssh` adds [I: I didn't see the project's metadata before the session]; I left it in place. No API was enabled (compute, IAM and storage were already on), no firewall rule, snapshot, image, static IP, NAT or quota request. The gcloud default project on the laptop stays `another-project`; every command passed `--project example-project`.

**Write-only check** [V], from the VM with the service account's token, against the JSON API (`tests/vm/sa_check.sh`): create 200; list 403; read 403; delete 403; overwrite 403. `gcloud storage cp` itself fails for this account, because it reads the object first; the uploads used the JSON API with `curl`.

**Teardown proof** [V], from the laptop at about 03:43Z: `gcloud compute instances list` → "Listed 0 items."; `gcloud compute disks list` → "Listed 0 items."; `gcloud iam service-accounts list` → six accounts, none `rad2v-*` (Default compute, OFAC Pipeline SA, firebase-adminsdk, SQL Scheduler SA, Run Invoker SA, Sanctions pipeline workflow orchestrator).

## 4. Toolchain output, as observed

Every form below was read from the captured runs [V]. They match what `rad2v/ingest.py` parses, which I wrote from Rattle's source (`compiler/cli/rattle/src/sources.rt:299-312`).

- **Verdict build, success**: nothing on stderr per crate; Bazel's build event file has `{"id":{"targetCompleted":{"label":"//examples/chunks/tests:tests",…}},"completed":{"success":true,…}}`. The whole corpus (239 labels) built in one `bazel build --keep_going` in 402.4 s, exit 1 because of one target.
- **Incompatible target** (new to rad2v; now `not-run` with its reason): `Target //examples/ray_tracer/avx512/machine:machine is incompatible and cannot be built, but was explicitly requested.`, with `"aborted":{"reason":"ANALYSIS_FAILURE"}` in the event file.
- **Notes on success**: `note: this verdict is for `--processor x86-64-v4+vbmi2+vnni+vpopcntdq`, which needs VBMI too, and says nothing of others`; `note: this verdict is conditional: the program's MIR keeps `main`'s contract if these axioms hold`, followed by the axioms.
- **`.verdict.axioms`**: only `tests/programs/assuming` writes one. Form: `axiom numbers::quotient, of the symbol `quotient``, then the declaration with its clauses. The first path segment is the crate, which may be a dependency.
- **Unanswered goal**: ``error: `counting-look_up-closure-1-FnMut-call_mut` has goals that proofs/ doesn't answer`` then `  --> tests/programs/allowing/library/src/main.rt:15:65`, the source line, and `-- …` hints.
- **Tactic failed**: ``error: `add` has goals that its tactic doesn't prove``, `  --> …/main.rt:11:1`, then the goal's context (`this-call : ThisCall`, `args : { … }`).
- **Failures that name no function** (the standalone `cat`'s variants): `error: under `only` the hypotheses are just those that the goal binds: `omega`: the goal does not follow from what it read. …`; `error: missing field(s) of `main-needs`: abort-allowed`. Each comes after Bazel's `ERROR: …/BUILD.bazel:9:14: Checking the theorem of //:cat failed: (Exit 1)`.
- **Crate trial** (`NAME.dev`): `cat passes its trial. Only a build checks the rest, and gives a verdict.`; 235 of 235 proved crates printed this form [V]. None printed "has no tests to prove".
- **Function trial**: `exprc passes its trial, given --only assembler-assemble --no-callees. Only a build checks the rest, and gives a verdict.` It doesn't say which functions the prefix selected.
- **Function trial, no match**: `error: no function's name starts with `zz_no_such_function_zz``, `found 1 error`, exit 1.

## 5. Proof-status results

Corpus, `rad2v ingest` on the bucket's evidence (`out/p1/status_corpus.json`) [V]:

| Status | Functions | Evidence |
|---|---|---|
| `verdict` | 2,017 | the corpus build's event file, per crate |
| `assumed` | 6 | `assuming.verdict.axioms`, one line each (3 in `assuming`, 3 in its dependency `numbers`) |
| `trial-passed` | 1 | `avx512/machine` `advance`: its crate's trial passed, its verdict target is incompatible with the host |
| `not-run` | 155 | 130 in loose files with no build rule; 25 in crates whose rule says `proved = False` |
| `unanswered-goal`, `tactic-failed`, `build-failed` | 0 | the unedited corpus has none |

Crates: 238 `success` (234 proved, 4 `proved = False`), 1 `incompatible`, 18 `not-run`. Evidence rows: 2,023 verdict, 2,124 trial-passed, 6 assumed [V]; `proof_evidence` keeps every row, `proof_status` the strongest, so the 6 assumed functions also have a verdict row.

Per function in practice [V unless marked]: a function's trial is cheap (median 2.67 s after its crate's trial; the 235 crate trials took 4.4 minutes on 4 threads) but it isn't a verdict, and `--only` takes a prefix: 63 of 2,000 names collide, and the output doesn't list what was checked. Running every function would take about 1.9 hours serially [I]. What fails is reported per crate unless the error is one of the two named forms.

## 6. Negative corpus: the static tier beside the compiler, same variants

96 variants of Rattle's own `variants.sh`, applied to 4 hard-linked copies of the tree on the VM, one Bazel build each (`tests/vm/vm_runs.py variants`; table `out/p1/analysis.json`) [V]:

| Group | Variants | Compiler: fail | Compiler: pass | Static tier raised a prompt or changed a status (P0's G4 replay) |
|---|---|---|---|---|
| Flagged in P0 (all must fail) | 16 | 16 | 0 | 16 |
| Must fail, sampled | 60 | 60 | 0 | 3 (5.0%) |
| Controls (must prove), as first run | 20 | 2 | 18 | 1 |
| Controls, with the script's `--axiom` list | 20 | 0 | 20 | 1 |

The expected reason from the script appears in the output of 59 of 59 must-fail variants that give one, and 16 of 16 flagged. The 8 variants run again with the script's options: 47, 49, 50, 54, 59 failed; 58, 61, 62 passed [V]. The 4 chosen variants that come after `asm_identity`'s `--processor` options in the root `variants.sh` (445, 450, 451, 453) needed no rerun: they belong to other programs, and the script checks each program in its own background subshell (`check_in_copy $program … &` at its end), so `check_asm_identity`'s options never reach them [V].

## 7. Reconciliation with the static tier

(`tests/p1_reconcile.py`, `out/p1/reconcile.json`.) [V unless marked]

- **Names.** The compiler names a function as rad2v's item path (`impl-Vec-T-new`, `counting-look_up-closure-1-FnMut-call_mut`). 54 named errors in the variant builds. Against each edited program's own facts: 39 exact, 4 to the enclosing function (closures), 6 unresolved, 5 in a crate outside the folder I extracted. Unresolved: 4 functions that `#[global_allocator]` generates (`global-extern-allocate` …), one `thread_local` key (`impl-COUNT-LocalKey-replace`, a macro template), one library `Drop` impl. 0 resolved to a function in another file. **Name error rate: 6 of 49 in scope (12%)**, all generated or macro items [I on the cause].
- **Lines.** 30 of 43 resolved names agree on file and line. The other 13 differ by 1 to 3 lines, all the same way: the compiler's `-->` points at `fn`, rad2v's `line` at the item's first attribute or doc line [V for the 13; the cause I for all].
- **D06 (missing answer) in the corpus.** 4 prompts; all 4 crates' verdict builds succeeded, so the compiler found every goal answered. **The 4 D06 goals vanish: confirmed.** The static tier doesn't model what answers them (a default tactic, derived answers) [I].
- **D06 on the variants.** 8 D06 prompts on edited code: 2 confirmed by an unanswered-goal error on the same function (274, 451); one more (107) has the same function named, as `tactic-failed`. **False-prompt rate 6 of 8**, or 5 of 8 counting 107. The compiler raised 7 unanswered-goal errors; 5 had no D06 prompt: **miss rate 5 of 7**.
- **Assumed.** The 6 `assumed` functions against the static `foreign-assumed` deduction: 5 agree. The static tier also marks `allocate` in a loose `.rs` file with no build; it misses `assuming::text::impl-Drop-for-Text::drop`, which it calls `foreign-in-crate` and `library-trait`.
- **Answer matching.** The extractor's matches stand as in P0 (exact 503, prefix 988, type 7, derived 5); every crate with answers built, so the compiler contradicts none [I: success doesn't check each match one by one].

## 8. Library contracts and the two axes

Library read as a dependency: 9 crates (`core`, `alloc`, `std`, `os`, `heap`, `global`, `access`, `arena`, `bump`), 10,487 functions, `origin = library`, never counted in totals [V]. Project: 257 crates, 2,179 functions [V].

| claim \ behavior | total | may-panic | may-not-end | may-panic-may-not-end | Sum |
|---|---|---|---|---|---|
| functional | 763 | 5 | 51 | 193 | 1,012 |
| functional+effects | 5 | 1 | 27 | 13 | 46 |
| safe | 227 | 4 | 68 | 667 | 966 |
| none | 0 | 0 | 0 | 155 | 155 |
| Sum | 995 | 10 | 146 | 1,028 | 2,179 |

[V] Deductions: unconfined 517, library-trait 115, conditional 79, foreign-assumed 6, external-trait 4, macro-template 4, axioms-in-scope 4, foreign-in-crate 3. Contract source: own 1,101, none 842, trait 151, trait without clauses 81, external trait 4. Review prompts (renamed from alarms; none calls a program wrong, and a test scans the code's strings, the README and every prompt for such words): D04 spec outside contracts 982 (hidden by default), D01 missing contract 223, D06 missing answer 4, D03 unused spec 1 — the same counts as P0 [V].

## 9. LLM probe

[V] Ten contracts, seed 987654, both providers, temperature 0, answers cached by SHA-256 of model and prompt (`reports/P1-llm-probe.md`):

| Provider | Model | Calls | Input | Cache write | Cache read | Output | USD | Sentences cited | Cited ids that exist |
|---|---|---|---|---|---|---|---|---|---|
| Anthropic | `claude-haiku-4-5` | 10 | 2,787 | 11,491 | 103,419 | 631 | 0.030648 | 19 / 19 | 21 / 21 |
| Google | `gemini-3.1-flash-lite` | 10 | 42,275 | 0 | 65,320 (implicit) | 533 | 0.013001 | 23 / 23 | 23 / 23 |

Plus the standalone `cat`'s two summaries: 0.017120 and 0.003335 USD. **LLM total 0.0641 USD** of 1. Prices: Anthropic 1/5 USD per million tokens in/out, cache write 1.25, read 0.10 (the skill's model table, 2026-11-03); Google 0.25/1.50 (<https://aistudio.google.com/docs/pricing>). The readings are not graded [N]. One observation: the two readings of `ended`'s `[ 10 ]` disagree (file descriptor 10 against value 10) [V].

The citation check now also accepts a list (`[C3, C4]`); the probe's numbers are the same under it [V].

## 9b. Standalone project

Full checklist: [reports/P1-standalone-cat.md](reports/P1-standalone-cat.md). [V]

- **Ported**: `fixtures/standalone/cat/` (and `vec/`). Sources unchanged; `BUILD.bazel`, `MODULE.bazel`, `.bazelrc`, `.bazelversion` new, with `NOTICE`. One change after the first VM build: `.bazelrc` lost `--@rules_rust//rust/toolchain/channel=nightly`, which a module that uses Rattle can't name.
- **Monorepo assumptions removed from rad2v**: a crate at the module root (package `""`); Rattle's library found only under the workspace; `@rattle//` labels; the implicit core dependency and the library's own labels; `//:cat` in `ingest`; `antt/` found from Rattle's root.
- **C4**:

| Table | In-repo rows | Standalone rows | Differences |
|---|---|---|---|
| items | 5 | 5 | 0 |
| clauses | 3 | 3 | 0 |
| functions | 3 | 3 | 0 |
| spec_references | 14 | 14 | 0 |
| proof_answers | 3 | 3 | 0 |
| review_prompts | 0 | 0 | 0 |
| process_steps | 5 | 5 | 0 |
| proof status | 3 `verdict` | 3 `verdict` | 0 |

- **C5**: skeleton of 5 steps (3 project, 2 library), 20 clauses, 5 status lines (library steps say "no proof status: it is in Rattle's library"); two summaries of 104 and 106 words, 7/7 and 6/6 sentences cited, all cited ids exist.

## 10. What is where

**Bucket** `gs://example-bucket/p1/2026-12-21/` [V]:

| Object | Bytes | SHA-256 |
|---|---|---|
| `MANIFEST.txt` | 198,222 | `32c089dffce776e8689a4dbc4817e67a3d6befaa555db100c13b28f79d9f9c53` |
| `MANIFEST-addendum.txt` (rustc, cargo, Bazelisk versions that the manifest missed) | 375 | `4f03bb628d954225e639cb30f069c47fd83618ba687f634c048c7908be55b712` |
| `evidence.tar.zst` | 491,898 | `cd9a3240cba852a97811d1c79e748546c1924023acd2e1e0131f26d4f0f99a11` |
| `rattle-compiler.tar.zst` (`build/rattle` only) | 44,531,402 | `de885e7f3b52f6a7117c76e4e60aebc135701a4816ca995c6d9fd5875344f6e5` |

Total 45,221,897 bytes (43.13 MiB), about 0.001 USD a month [I]. The compiler archive was tested: unpacked into a fresh copy of the tree with no `build/` and no disk cache, `bazel build //tests/programs/hello:hello` built its verdict in 187 s and the program printed `hello`, exit 0 [V]. Tool versions in the manifest: Ubuntu 24.04.5, kernel 7.0.0-1021-gcp, Bazel 9.3.1 via Bazelisk v1.25.0, gcc 13.3.0, rustc 1.99.0-nightly (d453bdd8f 2026-08-14), cargo 1.99.0-nightly, Python 3.12.3, zstd 1.5.5 [V].

**Laptop, outside the repo** [V unless marked]:

- `..\rattle-evidence\p1-2026-12-21\`: `evidence.tar.zst` (hash checked against the manifest), `MANIFEST.txt`, `MANIFEST-addendum.txt`, and `evidence\` unpacked: 1,516 files, about 11 MB; every file's SHA-256 checked against the manifest, 0 mismatches. The compiler was not downloaded.
- `..\rattle-src\`: the clone, unchanged, about 940 MB as P0 measured [I: not re-measured].
- Scratchpad (session temp): `with_keys.py` (reads the key files into one child process's environment), the VM scripts, three patch helpers and a backup of `ingest.py`; under 100 kB [I].

**In the repo, not tracked** (`out/`, about 257 MB [V]): facts and status JSON/SQLite for the corpus, the standalone and in-repo `cat` and `vec`, P1 analyses, the LLM cache. Deleted this session: the dev ingest outputs, `out/library_probe.*`, the scratch copies of the evidence.

**Committed fixtures**: `tests/fixtures/p1/standalone-cat/` (114 kB: the standalone verdict run and variant 304, used by the tests) [V].

## 11. Git

One commit on `main`, parent `f5a1f02`, message beginning "P1:". A file can't hold its own commit's hash: the hash and the push result are in the session's final message [V when written there].

## 12. Questions for steering

1. **Model for wording.** I used `claude-haiku-4-5`, not the current `claude-haiku-5-5`, because the prompt asks for temperature 0 and the newer models refuse sampling parameters; caching makes reruns identical anyway. Keep temperature 0 as a rule, or drop it and rely on the cache?
2. **Raw HTTP, not the SDKs.** `rad2v/llm.py` calls both APIs with the standard library to keep rad2v free of dependencies. Accept that, or add the official SDKs as optional extras?
3. **H6's denominator.** 119 outside-trait functions, not 118; and should a trait without clauses (4) count as a resolved contract?
4. **`unproved` modules.** Functions in a rule's `unproved` list now get claim `none`. Right reading?
5. **Per-function status.** A trial is not a verdict, and `--only` is a prefix whose output doesn't list what it checked (63 of 2,000 names collide). Show `trial-passed` per function at all, or only per crate?
6. **Lines.** The compiler's line is the `fn` keyword; rad2v's is the first attribute. Record both?
7. **D06.** On the variants it confirmed 2 of 8 and missed 5 of 7; in the corpus all 4 vanish. Hide D06 by default as D04 is, now that the compiler's own unanswered-goal errors can be ingested?
8. **Library status.** rad2v ingests the project's crates only; library steps show "no proof status". Ingest the library's own verdicts in a later phase?
9. **The bucket's compiler.** 44.5 MB that builds verdicts without a 2 h 47 min bootstrap. Use it in later phases instead of bootstrapping again?
10. **The project's `ssh-keys` entry** (`owner@example-host`): leave it, or remove it?

## 13. Proposed P2 scope

1. A read-only viewer (static HTML from the facts and status JSON): per crate, per function, the two axes, the status and its evidence line, clauses, prompts.
2. Status vocabulary on screen as decided in Q5; "proved" only for `verdict`.
3. Record the compiler's `-->` line beside rad2v's span (Q6), and name generated items (`global-extern-*`, macro templates).
4. D06 per Q7; ingest the compiler's named errors as review prompts with their evidence line.
5. Variant selection that models a script's option changes (`verdict_options`, `axioms`).
6. The two standalone fixtures as the viewer's demo, built from the bucket's compiler (no bootstrap).
7. Wording: one summary per entry point, cited, word-capped, under the same 1 USD cap.
