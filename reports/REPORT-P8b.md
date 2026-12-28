# REPORT P8b: what a build costs, a capture wrapper, the missing verdicts, and rad2v's own rule proved in Rattle

Date: 2026-12-28 (the evidence folder is named for the day the session began, 2026-12-27). Rattle is read and built at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. Evidence marks: **[V]** verified (run, or the source line read), **[I]** inferred,
**[N]** not checked. Parts A to F are done. No model was called.

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| W1 budget | **Pass** | Estimate before any resource: about 7.0 USD (limit to proceed 12). Spent: about **0.92 USD** of the 15 cap, computed from run times and list prices, not from an invoice [I]. Three VMs, never two at once. [V] |
| W2 compiler | **Pass** | The stored compiler's archive matched its SHA-256 on the laptop and on each VM; `build/rattle` is `f33002fb…747e0`, as in P1. `hello` built and printed `hello`, exit 0. No Rust toolchain was installed. [V] |
| W3 sizes | **Pass** | 3 sizes, 35 runs, table in §4. 2 vCPU / 8 GB fails for memory on the first cold build; 4 / 16 and 8 / 32 build all five projects. [V] |
| W4 capture | **Pass** | §5. Standalone `cat` captured on a VM, copied here: 0 of 3 statuses differ from P1's evidence. 9 wrapper tests with a fake build. [V] |
| W5 verdicts | **Pass** | 10 of 10 crates have a verdict (7 library, 3 `third_party`). All six headlines changed. §6. [V] |
| W6 rule | **Pass** | 3 of 3 contracts proved, none weakened, 0 axioms. The program's table and the fixture have the same SHA-256, `a2a6520a…1bb6`. 3 deliberately wrong versions were rejected. §7. [V] |
| W7 intact | **Pass** | Suite: 183 tests in 10 modules, all pass, 101 s with the modules run side by side. 0 uncited sentences, 0 unresolved ids, 0 uncited statuses in seven stories; 0 word-lint violations in 11 renderings. `digest`: "same data" for all 14 files. P0's G1 and G2 pass. P8a's U1 to U4, U6, U7: below. [V] |
| W8 clean | **Pass** | 0 instances, disks, images, snapshots, addresses; 4 default firewall rules; 6 service accounts, as before, none of rad2v's. §2, §3. [V] |

P8a's gates again. U1: its test now asks for *every* outside crate in the proof line, with a verdict or without. U2: zlib shows 85 lines before any
fold, exprc 25 (limit 90; were 76 and 20, one line per README section now). U3, U4: their tests pass. U7: `cat`'s Proof is 388 visible words (limit 400).
Seeds 1 and 42 give the committed data for `cat`, `cat-broken`, `vec` and `zlib-compress`; exprc, zlib and status-rule were rebuilt once more and are
byte-identical, but not under those two seeds [N]. [V]

New data hashes, first 16 digits (`python -m tests.examples digest` prints them whole):

| Example | P8a | P8b |
|---|---|---|
| `cat` | `d478e6b8d1aac281` | `d3357beb501b9002` |
| `cat-broken` | `afe9ec47b96cf6b0` | `88aebb6cec120214` |
| `vec` | `e1a0e41d87d36608` | `3a6475b11141df44` |
| `zlib-compress` | `a2b113c982d0b446` | `86afae1b1e7321e6` |
| `exprc` | `568410c85d1d3897` | `cfb19d02b03f6ecf` |
| `zlib` | `b663bd49a68a9e53` | `d05c00f4a4dcde7b` |
| `status-rule` | `new` | `df2ef501e45dad27` |

**What went wrong or changed on the way**

- **The status rule changed its order.** The old one tried `assumed` and `verdict` before `build-failed`, so a failed build could show as proved if other
  evidence also held a verdict. That contradicts contract 2, so I changed Python to match the contract, not the reverse. The two orders
  differ on 6 of the 72 inputs, all contradictory evidence. No function of the six examples changed status. [V] Question 1.
- **The order of trials with the wrapper lost Bazel's version**: a trial after a build overwrote it in `versions.txt`. Fixed, with a test; `cat` was captured again. [V]
- **Two defects showed up once library crates had verdicts:** a status fact that no sentence cited, and "crates … were proved by a verdict of its own". Both fixed. [V]
- **Google gave the third VM the first one's address**, so SSH refused its new host key. I compared the key with the VM's own boot log through Google's API before
  accepting it. The refused step also skipped the `shutdown` timer; it was set by hand before any work. `maxRunDuration` was on from creation. [V]
- **Files were not moved with `gcloud compute scp`**, as the prompt says, but with plain `scp` and a key made for this session. `gcloud` would have written a key to the
  project's metadata; this one was only ever in each VM's own. [V]

## 2. Cloud

Project `example-project`, zone us-central1-a. Rates per hour, fetched 2026-12-27 from cloud.google.com: `/products/compute/pricing/general-purpose`,
`/spot-vms/pricing`, `/compute/disks-image-pricing`, `/vpc/network-pricing`. [V] for rates and times, [I] for cost.

| Resource | Created (UTC, 12-28) | Deleted | Minutes | Rate, USD/h | Cost, USD |
|---|---|---|---|---|---|
| `rad2v-p8b-s`, n2-standard-2 | 03:19:18 | 03:49:28 | 30 | 0.0971 | 0.058 |
| `rad2v-p8b-m`, n2-standard-4 | 03:49:29 | 06:08:17 | 139 | 0.1942 | 0.493 |
| `rad2v-p8b-l`, n2-standard-8 | 06:08:17 | 07:03:10 | 55 | 0.3885 | 0.373 |
| **Total** | | | | | **0.92** |

Each cost includes its 100 GiB `pd-balanced` disk (0.0137/h, deleted with the VM) and its address (0.005/h). Traffic out was a few MB, inside the free GiB [I].
Every VM had the label `project=rad2v`, `maxRunDuration` with DELETE (8, 9 and 6 h) and a `shutdown` timer; none had a service account (the metadata server answers 404 for a token). [V]

**What stays:** `gs://example-bucket`, 45,657,650 bytes, of which P8b added 435,753 (113 files under `p8b/2026-12-27/`). At 0.020 USD per GB-month: under 0.001 USD a month [I].

## 3. Side effects outside the repo

| What | State |
|---|---|
| VMs, disks | Deleted. `gcloud compute instances list`, `disks list`, `images list --no-standard-images`, `snapshots list`, `addresses list`, `machine-images list`: each "Listed 0 items." [V] |
| Firewall | `default-allow-icmp`, `-internal`, `-rdp`, `-ssh`: the four that were there [V] |
| Service accounts | 6 before, 6 after; none created [V] |
| SSH keys | Project metadata has no items. The session's key was in each VM's metadata, gone with it; `~/.ssh` is unchanged; the key file goes with the scratch folder [V] |
| `gcloud` configuration | Unchanged; project and zone were given on each command [V] |
| `..\rattle-evidence\p8b-2026-12-27\` | Added, 0.6 MB: evidence, measurements, `MANIFEST.txt` (same SHA-256 as the copy in the bucket) [V] |
| Laptop temp files | The scratch folder (99 MB: compiler copy, SSH key, price pages), `gcloud`'s usage files and the test suite's Chrome profiles: removed as the last step after the push; the closing message confirms it |
| Third-party code | Ran only on the VMs. Nothing of the clone ran on the laptop [V] |

## 4. What a build costs

Memory is the largest sample that can't be dropped; the page cache comes on top and uses whatever there is. **cold**: nothing cached, so Rattle's
library is proved too. **warm**: the library's proofs are cached, the project's are not (`hello` warm has itself cached). Building again with no change takes 9 to 23 s. [V]

| Project | 2 vCPU / 8 GB, cold | 4 / 16, cold | 8 / 32, cold | 4 / 16, warm | 8 / 32, warm | 2 processors, 8 GB limit, warm* |
|---|---|---|---|---|---|---|
| hello | **out of memory**, 1,593 s | 985 s, 9.3 GB | 496 s, 16.8 GB | 15 s, 0.5 GB | 11 s, 0.6 GB | not run |
| cat | not run | 999 s, 10.0 GB | 513 s, 17.0 GB | 40 s, 1.4 GB | 33 s, 1.6 GB | 52 s, 1.4 GB |
| vec | not run | 997 s, 9.5 GB | 508 s, 17.4 GB | 49 s, 1.9 GB | 39 s, 2.0 GB | 68 s, 1.4 GB |
| exprc (2 crates, 41 functions) | not run | 1,018 s, 9.6 GB | 529 s, 16.8 GB | 100 s, 2.1 GB | 72 s, 2.2 GB | 159 s, 1.7 GB |
| zlib (18 crates, 317 functions) | not run | 1,247 s, 9.5 GB | 643 s, 12.1 GB | 277 s, 4.9 GB | 147 s, 7.6 GB | 517 s, 2.8 GB |

Every run but the first exited 0. Disk: 7.7 to 8.6 GB of build output and 7.3 to 8.0 GB of cache when cold; 3.4 to 4.4 GB of output when warm.
*A memory and processor limit set on the 16 GB VM, not a real n2-standard-2. That machine was stopped at its first failure, as the prompt asks.

**Reading it.** Almost all of a cold build is Rattle's own library: `core` 503 s and `std` 451 s on 4 vCPU, one after the other. Two processors with
8 GB fail there: the kernel killed `rattle theorem` for `core` and again for `std`, at 7.2 GB each. Memory grows with processors, since the prover runs more at once.
A cache filled inside Rattle's repository did not serve a project outside it; one outside project's cache served another. [V]

**Smallest size.** Cold: n2-standard-4 for all five. With the library already proved: 2 vCPU / 8 GB for cat, vec, exprc and zlib, by the limited runs [I for the real machine].

**Start-up.** From `create` to SSH 39 to 42 s; to the first build possible 120 to 137 s, with the packages, the clone and the compiler copied in. With a prepared image, about 40 s [I].
**Image.** System, compiler and clone 4.4 GB, plus 7.4 GB of proved library: about 12 GB, 0.60 USD a month at 0.05 per GB-month; the cache alone compresses to 1.6 GB [I].

**Cost of one job, USD, on demand / spot** (build time plus 40 s, disk and address included) [I]:

| Job | 2 / 8, warm | 4 / 16, warm | 8 / 32, warm | 4 / 16, cold | 8 / 32, cold |
|---|---|---|---|---|---|
| cat | 0.003 / 0.002 | 0.005 / 0.003 | 0.008 / 0.005 | 0.062 / 0.038 | 0.063 / 0.038 |
| vec | 0.004 / 0.002 | 0.005 / 0.003 | 0.009 / 0.005 | 0.061 / 0.038 | 0.062 / 0.038 |
| exprc | 0.006 / 0.004 | 0.008 / 0.005 | 0.013 / 0.008 | 0.063 / 0.039 | 0.064 / 0.039 |
| zlib | 0.018 / 0.012 | 0.019 / 0.012 | 0.021 / 0.013 | 0.076 / 0.047 | 0.077 / 0.047 |

**Proposed limit for a free service:** 20 crates and 350 functions, stopped after 15 minutes, on n2-standard-4 with a prepared image. The largest project measured is just under it and took 4.6 minutes
with 4.9 of 16 GB, so there is a margin of three in both. A job that uses all 15 minutes costs about 0.05 on demand, 0.03 on spot. Functions are a rough guide: proof effort varies, so the clock is the limit that holds. [I]

**What a service would need**

1. A prepared image with the library already proved for projects *outside* Rattle's repository, rebuilt when the compiler changes.
2. One disposable VM per job: a build file runs any command, so no two users may share one.
3. No credentials on it, and no network during the build; dependencies have to be in the image or refused.
4. Limits on time, memory, disk and output size, and a hard `maxRunDuration`.
5. Upload of sources through a separate service, with a size limit, and deletion after the job.
6. `rad2v capture` on the VM; rad2v itself elsewhere, on the evidence only.
7. A queue with a daily cap on spend, and a retry when a spot machine is taken back.
8. A plain warning that the evidence is unsigned, and Rattle's own warning against untrusted code, which this service would be running.

## 5. The capture wrapper

What a stranger types, in the project's folder (`docs/CAPTURE.md`):

```sh
rad2v capture --out evidence -- bazel build //:cat
rad2v build . --evidence evidence --rattle /path/to/rattle --out cat.rad2v
rad2v html cat.rad2v --out cat.html
```

```
evidence/
  MANIFEST.txt     size and SHA-256 of each file
  versions.txt     system, Python, gcc, Bazel, Rattle's commit, the compiler's SHA-256
  verdict/         run.json (command, exit status, times), stdout.txt, stderr.txt, bep.json
  trial/           the same for a `.dev` run, without bep.json
  axioms/          the lists of assumptions this build wrote, if any
```

**Against P1.** The same crate, captured by hand in P1 and by the wrapper now: 3 functions, 3 `verdict` in both, 0 differences. The two stories are the same but for the build command and the file's hash. The capture is committed as
`tests/fixtures/p8b/standalone-cat`, and a test repeats the comparison. [V]

**Privacy.** Bazel's event file holds the whole environment, keys included. The wrapper has it written to a private folder and copies only the events rad2v reads. Three of P1's fixtures, already public,
were made without that and hold the network address P1 connected from. I didn't change them. Question 2. [V]

It refuses anything but `bazel build` and `bazel run ….dev`, and passes the build's exit status on. `docs/CAPTURE.md` says that it runs a command as you, that a build file can run anything, and that the evidence is neither signed nor tied to a version of the sources.

## 6. Verdicts

Each crate named as the target of its own build, on the 4 vCPU VM, from clean, with no cache. All exit 0, no diagnostics. `NAME.verdict.axioms` is written only for crates whose rule lists axioms (`bazel/rules.bzl:244`); none of these does. [V]

| Crate | Result | Seconds | Modules its rule lists as `unproved` |
|---|---|---|---|
| `library/core` | verdict | 503 | `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved` |
| `library/alloc` | verdict | 44 | `alloc-unproved`, `object-unproved`, `vec-unproved` |
| `library/std` | verdict | 451 | `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved` |
| `library/os` | verdict | <1, built for `std` | none |
| `library/heap` | verdict | <1, built for `std` | none |
| `library/access` | verdict | <1, built for `std` | none |
| `library/global` | verdict | <1, built for `alloc` | none |
| `third_party/adler2/checksum` | verdict | 20 | none |
| `third_party/lean-zip/lean_deflate` | verdict | 50 | none |
| `third_party/lean-zip/lean_inflate` | verdict | 10 | none |

A library verdict does not cover the modules in the last column. By the calls that rad2v resolved, no example calls into one. [V]
No word was added to the status vocabulary. One template was: a crate's sentence names the modules its verdict leaves out.

**The six headlines** (fact ids left out here)

**cat**, before:

> Proof: Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `core`, `std` (2 functions), which the build's record does not mention.

after:

> Proof: Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `core` (2 functions), `std` (2 functions).

**cat-broken**, before:

> Proof: Not proved: the verdict build of crate `.` failed: error: missing field(s) of `main-needs`: abort-allowed at proofs/Lib.antt:73. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `core`, `std` (2 functions), which the build's record does not mention.

after:

> Proof: Not proved: the verdict build of crate `.` failed: error: missing field(s) of `main-needs`: abort-allowed at proofs/Lib.antt:73. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `core` (2 functions), `std` (2 functions).

**vec**, before:

> Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `alloc`, `core` (7 functions), built as part of this build.

after:

> Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (4 functions), `core` (6 functions).

**zlib-compress**, before:

> Proof: Proved (crate verdict): the verdict build of crate `examples/zlib/compress` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `alloc`, `core`, `std` (2 functions), built as part of this build.

after:

> Proof: Proved (crate verdict): the verdict build of crate `examples/zlib/compress` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: crates `examples/zlib/cli` (1 function), `examples/zlib/zip` (1 function); Rattle's library crates `alloc` (1 function), `core` (1 function), `std` (1 function).

**exprc**, before:

> Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: Rattle's library crates `alloc`, `core`, `std` (25 functions), built as part of this build.

after:

> Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (20 functions), `core` (9 functions), `std` (2 functions).

**zlib**, before:

> Proof: of this workspace's 18 crates, 18 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project with no verdict captured: crates `third_party/adler2/checksum` (1 function), `third_party/lean-zip/lean_deflate` (1 function), `third_party/lean-zip/lean_inflate` (1 function); Rattle's library crates `alloc`, `core`, `std` (167 functions), built as part of this build.

after:

> Proof: of this workspace's 18 crates, 18 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: crates `third_party/adler2/checksum` (1 function), `third_party/lean-zip/lean_deflate` (1 function), `third_party/lean-zip/lean_inflate` (1 function); Rattle's library crates `alloc` (33 functions), `core` (148 functions), `std` (7 functions).

Inside the projects, 0 functions changed status. In zlib, the three `third_party` functions went from no verdict to `verdict`. [V]

## 7. The rule

`rattle/status_rule/`: one crate, 6 functions. **rad2v doesn't run it.** The rule that ships is `rad2v/status_rule.py`; the two are compared on every input, through the table.

```rattle
/// The status of a claim. A failure is said first, then an assumption, then a verdict. A trial is no verdict.
#[total]
pub fn status_of(evidence: Evidence) -> Status
    ensures proved_only_by_a_verdict { result ≡ types.Verdict → evidence.verdict ≡ true }
    ensures failed_build_never_looks_better { evidence.build ≡ types.Failed → specs.IsFailure result }
    ensures nothing_captured_is_not_run { specs.NothingCaptured evidence → result ≡ types.NotRun }
{
    …
}
```

```antt
from RattleGenerated.Prelude use false, ⊤, ◌≡◌
from Rattle.status_rule.types use
    Assumed, BuildFailed, Evidence, GoalFailed, NotCaptured, NotNamed, NotRun, Status, TrialPassed,
    UnansweredGoal, Verdict

-- The statuses that say that a claim is not proved because something failed: none is better than `build-failed`.
abbrev pub IsFailure : Status → Type 0
IsFailure UnansweredGoal = ⊤
IsFailure GoalFailed = ⊤
IsFailure BuildFailed = ⊤
IsFailure Assumed = ⊥
IsFailure Verdict = ⊥
IsFailure TrialPassed = ⊥
IsFailure NotRun = ⊥

-- The evidence holds nothing for the claim: no verdict, no build, no error that names it, no assumption, no trial.
abbrev pub NothingCaptured : Evidence → Type 0
NothingCaptured evidence =
    (evidence.verdict ≡ false)
    × (evidence.build ≡ NotCaptured)
    × (evidence.goal ≡ NotNamed)
    × (evidence.assumed ≡ false)
    × (evidence.trial ≡ false)
```

| Contract | In words | Status |
|---|---|---|
| `proved_only_by_a_verdict` | `Verdict` only if a verdict covers the claim | `verdict` |
| `failed_build_never_looks_better` | a failed build gives one of the three failures | `verdict` |
| `nothing_captured_is_not_run` | nothing captured gives `NotRun` | `verdict` |

**Blockers: none.** Rattle's default tactic closed all three on the first trial. Part E took about 10 minutes of VM time of the 3 hours allowed. As that proves little by itself, three wrong versions were tried on the VM, and each was rejected with
"`status_of` has goals that its tactic doesn't prove": a trial that gives `Verdict`; a verdict tried before the failed build (P1's order), rejected at `failed_build_never_looks_better`; nothing captured giving `TrialPassed`. [V]

**The table**, printed by the program and by Python, 72 lines, SHA-256 `a2a6520a1caf385c4f3a8f62c8e7f0e19a7605de203b8e3b2d9dbdf8b1691bb6` for both (`verdict build goal assumed trial -> status`):

```
no none none no no -> not-run
no none none no yes -> trial-passed
no none none yes no -> assumed
no none none yes yes -> assumed
no none unanswered no no -> unanswered-goal
no none unanswered no yes -> unanswered-goal
no none unanswered yes no -> unanswered-goal
no none unanswered yes yes -> unanswered-goal
no none tactic no no -> tactic-failed
no none tactic no yes -> tactic-failed
no none tactic yes no -> tactic-failed
no none tactic yes yes -> tactic-failed
no passed none no no -> not-run
no passed none no yes -> trial-passed
no passed none yes no -> assumed
no passed none yes yes -> assumed
no passed unanswered no no -> unanswered-goal
no passed unanswered no yes -> unanswered-goal
no passed unanswered yes no -> unanswered-goal
no passed unanswered yes yes -> unanswered-goal
no passed tactic no no -> tactic-failed
no passed tactic no yes -> tactic-failed
no passed tactic yes no -> tactic-failed
no passed tactic yes yes -> tactic-failed
no failed none no no -> build-failed
no failed none no yes -> build-failed
no failed none yes no -> build-failed
no failed none yes yes -> build-failed
no failed unanswered no no -> unanswered-goal
no failed unanswered no yes -> unanswered-goal
no failed unanswered yes no -> unanswered-goal
no failed unanswered yes yes -> unanswered-goal
no failed tactic no no -> tactic-failed
no failed tactic no yes -> tactic-failed
no failed tactic yes no -> tactic-failed
no failed tactic yes yes -> tactic-failed
yes none none no no -> verdict
yes none none no yes -> verdict
yes none none yes no -> assumed
yes none none yes yes -> assumed
yes none unanswered no no -> unanswered-goal
yes none unanswered no yes -> unanswered-goal
yes none unanswered yes no -> unanswered-goal
yes none unanswered yes yes -> unanswered-goal
yes none tactic no no -> tactic-failed
yes none tactic no yes -> tactic-failed
yes none tactic yes no -> tactic-failed
yes none tactic yes yes -> tactic-failed
yes passed none no no -> verdict
yes passed none no yes -> verdict
yes passed none yes no -> assumed
yes passed none yes yes -> assumed
yes passed unanswered no no -> unanswered-goal
yes passed unanswered no yes -> unanswered-goal
yes passed unanswered yes no -> unanswered-goal
yes passed unanswered yes yes -> unanswered-goal
yes passed tactic no no -> tactic-failed
yes passed tactic no yes -> tactic-failed
yes passed tactic yes no -> tactic-failed
yes passed tactic yes yes -> tactic-failed
yes failed none no no -> build-failed
yes failed none no yes -> build-failed
yes failed none yes no -> build-failed
yes failed none yes yes -> build-failed
yes failed unanswered no no -> unanswered-goal
yes failed unanswered no yes -> unanswered-goal
yes failed unanswered yes no -> unanswered-goal
yes failed unanswered yes yes -> unanswered-goal
yes failed tactic no no -> tactic-failed
yes failed tactic no yes -> tactic-failed
yes failed tactic yes no -> tactic-failed
yes failed tactic yes yes -> tactic-failed
```

The proof is about the Rattle function. That the Python one agrees is a comparison of all inputs, not a proof. How evidence is read from files is in neither.

**The Proof section of `status-rule`, whole:**

~~~~markdown
## 3. Proof, in plain English

### Crate `.`

#### What was checked

Rattle's compiler checked crate `.`'s functions against their contracts and accepted the proof: 6 of 6 are proved. [S7, S1, S2, S3, S4, S5, S6]

#### Function by function

- Every function but `main`: It never panics. It always ends. It does no IO beyond its contract. [R2, R5, R8, R11, R14, R3, R6, R9, R12, R15, S1, S2, S3, S4, S5]
- Every function but `status_of`: It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own. [G1, S2, S3, S4, S5, S6]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `status_of` | Proved: When it returns (`proved_only_by_a_verdict`): if the result is `types.Verdict`, then `evidence.verdict` is `true`. When it returns (`failed_build_never_looks_better`): if `evidence.build` is `types.Failed`, then depending on `result`: when `UnansweredGoal`, true; when `GoalFailed`, true; when `BuildFailed`, true; when `Assumed`, false; when `Verdict`, false; when `TrialPassed`, false; when `NotRun`, false (from [`IsFailure`](#isfailure-specslibantt7)). <details><summary>More</summary>When it returns (`nothing_captured_is_not_run`): if `evidence.verdict` is `false`, and `evidence.build` is `NotCaptured`, and `evidence.goal` is `NotNamed`, and `evidence.assumed` is `false`, and `evidence.trial` is `false` (from [`NothingCaptured`](#nothingcaptured-specslibantt17)), then the result is `types.NotRun`.</details> | Nothing, of the four points that rad2v checks. | F1, S1, C1, C2, D1, C3, D2, R1, R2, R3 |
| `build_word` | Proved: what the lines above say of it, and no more. | Anything about its result. | F2, S2, R4, R5, R6 |
| `goal_word` | Proved: what the lines above say of it, and no more. | Anything about its result. | F3, S3, R7, R8, R9 |
| `yes_or_no` | Proved: what the lines above say of it, and no more. | Anything about its result. | F4, S4, R10, R11, R12 |
| `status_word` | Proved: what the lines above say of it, and no more. | Anything about its result. | F5, S5, R13, R14, R15 |
| `main` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result; what IO it does (it may exit and do any IO). | F6, S6, R24, R25, R26 |

#### What the proof rests on

- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S7, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=bep.json --disk_cache=~/work/cache-cat //:status_rule`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `ea791b575c72`). [S7]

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
~~~~

## 8. What a reader of `status-rule` still can't tell

- **That `BuildFailed` comes only when no error names the function.** The story says it ends so "when `let Build::Failed = evidence.build`" and leaves out that the `match` before it may already have returned. The sentence is incomplete, for any function with an early return. Question 3.
- What each field means. `verdict: "A compiler verdict covers the claim"` is a comment on a struct's field, and rad2v doesn't show those.
- That this crate isn't what rad2v runs. The README says so; the story quotes only the README's first paragraph.
- That the table was compared with Python, and equal. That is a test, and no fact of the crate.
- That `main` relies on Rattle's `std` to print. `println!` isn't followed, so the headline names no outside crate.
- "A call in it may still panic or never return" is said even of functions that call nothing.
- `main`'s five nested loops are spelled out in full at each of its calls, which is long to read.

Canon: `tests/canon/status-rule.md`, 6 statements written before the story; in the top-down story 4 yes, 2 partial, and those two are yes in the Proof section. My scores; steering judges.

## 9. Speed

| Example | Build on the laptop, alone |
|---|---|
| cat | 33.8 s |
| cat-broken | 33.7 s |
| vec | 32.4 s |
| zlib-compress | 33.5 s |
| exprc | 34.4 s |
| zlib | 42.6 s |
| status-rule | 33.9 s |

About 32 s of each is reading Rattle's library [I]. Recorded only, as decided: no cache was made.

**Pan** on zlib, medians in ms: 15.3 far, 15.4 middle (limit 33), beside an idle frame of 15.3 and 15.2: one frame. P8a's 35.3 was a day of 35 ms frames. Without the frame limit, far: 19.6. Zoom 15.5 far, 20.3 middle; select 25.1 and 39.7. [V]
zlib's page is 1,778,655 bytes (limit 3 MB). 30 site pictures, all under 600,000 bytes; six are new.

## 10. On disk

| What | Size |
|---|---|
| `../rattle-evidence` | 12 MB: P1's, and P8b's 0.6 |
| `../rattle-src` | From earlier phases, unchanged; not measured |
| `out/` (ignored) | From earlier phases; this session's part, `out/p8b*`, removed |
| `examples/`, `docs/img/` | 7.8 MB and 15 MB, tracked |

## 11. Git

One commit, "P8b: …", on `main`, pushed to `origin main`. A commit can't hold its own hash: it is in the closing message, with the push's result. The staged diff and `out/`, `reports/`, `examples/`, `docs/`, `tests/` were scanned first
for key prefixes and for the keys' own values. Version not bumped, nothing published. The blind set was not opened or scored. LLM: 0 calls, 0.00 USD; worded examples replay cached answers.

Format `rad2v/0.6`: `lang` on a quoted block; evidence of several folders. `--evidence` may be repeated.

## 12. Questions for steering

1. **The status order.** Is "a failed build before a verdict" the rule you want when evidence contradicts itself? I took it from your second contract.
2. **P1's fixtures.** Three public files hold the address P1 connected from. Should the next phase redact them? The history would still have it.
3. **Early returns.** An end's condition leaves out the returns before it (§8). Worth fixing before the public page? It touches every story.
4. **CLAUDE.md** says of the Fetch stage "Nothing is executed". That holds, but `rad2v capture` now runs the user's build, outside the four stages. Do you want a line there?
5. **The service.** Go with a prepared image on n2-standard-4? A real n2-standard-2 with that image was not tried; it would cost about 0.05 USD to know.
