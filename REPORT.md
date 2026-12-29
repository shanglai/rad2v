# REPORT P8c: ready to be public (clean the repo and its history, finish the stories, package 0.7.0)

Date: 2026-12-28. Evidence marks: **[V]** verified (run, or the source line read), **[I]** inferred, **[N]** not checked. Parts A, B and D are in this commit.
Part C ran twice: a rehearsal before this commit, on a throwaway mirror with this tree as its last commit, whose numbers are here; and the real one after it, in
`../rad2v-clean`, whose numbers are in the closing message, because a commit can't hold its own hash. Nothing was made public, published, tagged, deleted on GitHub or forced.

**Read first: version 0.6.0 is already public on PyPI, and it holds account details.** PyPI lists `rad2v` 0.6.0, uploaded 2026-12-26; both files have the SHA-256s of
the ones in the local `dist/` [V]. Its README (also the PyPI page) names the cloud project, the bucket and the key files. No key, no address and no e-mail is in it. Cleaning this
repository doesn't change that page: §4 step 7, question 1.

## 1. Gates

| Gate | Result | Numbers |
|---|---|---|
| X1 stories | **Pass** | 9 tests on a made-up crate and library, 3 on the committed stories. Seven examples rebuilt, seeds 1 and 42: "same data" for all 48 files compared, 0 different. §5, §6. [V] |
| X2 tree | **Pass** | Audit: 0 hits. 6 audit and 2 redaction tests with planted values, each kind found and never printed. `CLAUDE.md` has its line; nothing else in it changed. §2. [V] |
| X3 history | **Pass** in rehearsal | Every ref: 0 hits. `git fsck --full --strict`: 0 lines, exit 0. Last tree identical. 16 commits before and after, with the same messages, names and dates. In a checkout on Python 3.11: 203 tests, 0 failures, 35 of them skipped (no clone, evidence or browser there); `digest`: "same data" for all 14 files. git-filter-repo 2.47.0. §2, §3. [V] |
| X4 handover | **Pass** | Commands in §4, in order, with what is lost. None was run [N]; the options of the `gh` commands were checked against its help [V]. |
| X5 package | **Pass** | 0.7.0 in both places (a test compares them). Wheel 529,272 bytes, sdist 515,841. `twine check --strict` passes both. `rad2v demo` ran from the installed wheel in clean virtualenvs, Python 3.11 and 3.12, installed with `--no-index`. Audit of both unpacked archives: 0 hits. §7. [V] The workflows have not run on GitHub [N]. |
| X6 intact | **Pass** | Suite: 206 tests in 11 modules, all pass, 124 s with the modules side by side (183 in P8b, 23 new). P0's G1 and G2 pass. W4, W6, W7: their tests pass; two of W4's now use a made-up environment, since the fixture has none any more. 0 sentences without ids, 0 unresolved ids, 0 uncited statuses in seven stories; 0 word-lint violations. [V] |
| X7 clean | **Pass** | No cloud resource, no VM. LLM: 0 calls, 0.00 USD; the two worded examples replay cached answers. Leftovers: §8. [V] |

## 2. Audits

`tools/public_audit.py`, with the owner's address and name read at run time from the original evidence, and with a private file of known values. Matches, in files or
objects; "before" is commit `beac511`. The archives are the unpacked wheel (49 files) and sdist (55 files).

| Pattern | Tree before | Tree now | History before | Cleaned history (rehearsal) | Archives |
|---|---|---|---|---|---|
| environment | 216 in 3 | 0 | 216 in 3, 2 commits | 0 | 0 |
| home-path | 1181 in 34 | 0 | 4495 in 158, 9 commits | 0 | 0 |
| windows-path | 0 in 0 | 0 | 0 in 0, 0 commits | 0 | 0 |
| cloud-project | 20 in 8 | 0 | 28 in 16, 10 commits | 0 | 0 |
| bucket | 10 in 7 | 0 | 18 in 15, 10 commits | 0 | 0 |
| service-account | 1 in 1 | 0 | 1 in 1, 1 commits | 0 | 0 |
| key-file | 10 in 3 | 0 | 20 in 8, 7 commits | 0 | 0 |
| machine | 5 in 4 | 0 | 7 in 6, 6 commits | 0 | 0 |
| fingerprint | 1 in 1 | 0 | 2 in 2, 3 commits | 0 | 0 |
| email | 2 in 2 | 0 | 34 in 20, 15 commits | 0 | 0 |
| api-key | 0 in 0 | 0 | 0 in 0, 0 commits | 0 | 0 |
| private-key | 0 in 0 | 0 | 0 in 0, 0 commits | 0 | 0 |
| ipv4 | 32 in 4 | 0 | 34 in 5, 4 commits | 0 | 0 |
| owner's address | 30 in 3 | 0 | 30 in 3, 2 commits | 0 | 0 |
| owner's name in a path | 1188 in 36 | 0 | 4504 in 161, 10 commits | 0 | 0 |

Five more literals from the private file (project, machine name, key file names, e-mail, key fingerprint) and another project's id: 0 now, everywhere. [V]

What the audit looks into: gzip files, the data inside a page, the cells of SQLite files, the text parts of PNGs, and Bazel's `\u003d` escapes, which hid the environment from a plain
search. It can't read pictures. I ran Windows' own text recognition, offline, on all 149 pictures (127 versions in the history, 22 new): 0 with the user's name, a home folder, a project,
a bucket or an address [V]; recognition can miss text [I].

**Found beyond your list** [V]: Bazel's cache folder is named after the user, `_bazel_` and then the name, and my first audit pattern missed it, since no slash comes before the name; a machine name with
the Windows user, as an SSH key's comment, and that key's fingerprint (P1's and P2's reports); a service account; the id of a second cloud project (P1's report).

**No key was ever in the history**: 0 matches for each key prefix and for private-key headers in 680 objects. [V]

**Kept on purpose**: the owner's full name in the copyright line of `LICENSE` (question 2), and the name `Shanglai` on commits.

## 3. What was replaced

| Kind | Now | Tree: files | History: objects | Commits that held it |
|---|---|---|---|---|
| Environment block of event files | Only the events that `rad2v capture` keeps | 3 | 3 | 2 |
| Home folder and Bazel's cache folder of the user | `/home/builder`, `_bazel_builder` | 34 | 158 | 9 |
| Cloud project ids | `example-project`, `another-project` | 8 | 16 | 10 |
| Bucket | `example-bucket`; in `tests/vm/*.sh`, `$RAD2V_BUCKET` | 7 | 15 | 10 |
| Key folder and files | "a folder outside the repository", in words that fit | 3 | 8 | 7 |
| Machine name, key fingerprint | `owner@example-host`, a phrase | 4 | 6 | 6 |
| The owner's address | Gone with the environment block | 3 | 3 | 2 |
| Author and committer e-mail | `shanglai@users.noreply.github.com` | | | 15 of 15 (GitHub's own noreply address stays as the committer of the first) |

The rewrite changed 174 blobs and dropped 1: the 3,002,967-byte `examples/stories/zlib/STORY.md`, the only version over 2 MB. Largest five now: `zlib/index.html` four times (1,788,785;
1,778,631; 1,768,749; 1,717,680) and `exprc/exprc.rad2v` (1,236,996). [V]

`../rattle-evidence` is untouched: the SHA-256 over all its files' hashes is the same before and after [V]. The examples are built from a redacted copy, `../rattle-evidence-redacted`. A
folder with changed files has a `REDACTED.txt`, and a story says "redacted copy" beside such a file's hash.

**A slip of mine.** While checking the private file of replacements, one of my commands printed the owner's address in this session's own output, and another printed the owner's e-mail.
Both stayed in the local session log; neither is in a file of the repository. [V]

## 4. For the owner: from here to public

Do these in order, in PowerShell, in the folder that holds `rad2v` and `rad2v-clean`, after steering has read the closing message's numbers.

**What is lost**: stars, watchers, issues, pull requests and Actions history of the old repository, which stay with the archive; every commit hash changes, so the hashes that old reports quote
don't resolve (`reports/README.md` says so); links to old commits. The archive keeps the originals, so it must stay private.

1. Rename the current repository. It stays private.

```powershell
gh repo rename rad2v-private-archive --repo shanglai/rad2v --yes
```

2. Create the new, empty one, private.

```powershell
gh repo create shanglai/rad2v --private
```

3. Push the cleaned history: one branch, one tag. (Your GitHub login needs the `workflow` scope, since the commit adds workflows: `gh auth refresh -s workflow` if the push says so.)

```powershell
git -C rad2v-clean push https://github.com/shanglai/rad2v.git refs/heads/main refs/tags/v0.6.0
```

4. Point the working clone at it. Its address is the same as before, so only its history changes. First, these two must print nothing:

```powershell
git -C rad2v status --short
```

```powershell
git -C rad2v fetch --force --prune --tags origin; git -C rad2v diff --stat HEAD origin/main
```

Then, and this moves your branch to the cleaned history:

```powershell
git -C rad2v reset --hard origin/main
```

```powershell
git -C rad2v config user.email shanglai@users.noreply.github.com
```

```powershell
git -C rad2v status
```

It must say "up to date with 'origin/main'" and "nothing to commit". Without the `config` line the next commit would carry your real e-mail again. Never push an old branch or tag of this
clone, or of any other old clone: that would bring the old history back.

5. Settings, before going public. At `github.com/settings/emails`: turn on **Keep my email addresses private** and **Block command line pushes that expose my email**, and check that the noreply
address shown there is `shanglai@users.noreply.github.com`; newer accounts get one with a number in front, and then commits show your name but don't link to your profile. In the repository, Settings, then the
security page: **Secret scanning** and **Push protection**. On a private repository of a personal account they may only appear once it is public [N]; then turn them on right after step 6.

6. Only after steering has checked the new repository again:

```powershell
gh repo edit shanglai/rad2v --visibility public --accept-visibility-change-consequences
```

7. PyPI. The project exists, so add the publisher at `pypi.org/manage/project/rad2v/settings/publishing/` with these fields:

| Field | Value |
|---|---|
| Project | `rad2v` |
| Owner | `shanglai` |
| Repository name | `rad2v` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Create the environment `pypi` in the repository's settings, best with yourself as required reviewer. The name is this workflow's own choice; ad2v's release workflow uses the same word but has never been enabled.
Then a tag `v0.7.0` on `main` publishes. The tag must equal the version, or the job stops.

**What Actions costs**: nothing before step 6. Both workflows skip themselves while the repository is private; a skipped job uses no minutes [I]. A run by hand of `ci.yml` would be metered: four jobs, two on
Windows. On a public repository standard runners are free [I]. Pushing the tag `v0.6.0` in step 3 starts nothing: its commit has no workflow. The first CI run comes with the first push after step 6, or
by hand: `gh workflow run ci.yml --repo shanglai/rad2v`.

## 5. Story changes

| Kind | Before | After |
|---|---|---|
| After earlier arms (`status-rule`) | `status_of` ends with `Status::BuildFailed` when `let Build::Failed = evidence.build`. [X3] | `status_of` ends with `Status::BuildFailed` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build`. [X3, X1, X2] |
| After a `?` (`cat`) | `copy` ends with `Ok(())` in each iteration of `loop`, when `count == 0`. [X14] | `copy` ends with `Ok(())` if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0`. [X14, X13] |
| Long condition (`exprc`) | `true`: always. [X292] | `parse::read_word` ends with `true` if none of the returns above happened. [X292, X289, X290, X291] |
| Panic line without a call | The body of `status_of` has no other end: 7 in all, each listed above; a call in it may still panic or never return. | The body of `status_of` has no other end: 7 in all, each listed above. |
| Comment of a field | (not shown) | `Evidence.verdict`: "A compiler verdict covers the claim." (author's words) [A9] |
| Printing macro | `main` calls the macro `println!(…)` …; the proof line named no outside crate | `main` calls the library's macro `println!(…)` …; "… Rattle's library crate `std` (1 function)." |
| Redacted file | Captured in: `verdict/bep.json` (sha256 …). | Captured in: `verdict/bep.json` (sha256 …, redacted copy). |

The same conditions are in the process map's list of ends and the map's notes. A macro is followed only if all its rules lead to one library function; otherwise the call counts as unresolved, as before.
In the examples one more call of `zlib` (92 of 1,264 still lead to nothing) and one of `status-rule` are followed. [V]

**Limits.** An end in a loop doesn't mention that earlier iterations didn't end. A function without calls can still panic by an index or an overflow, and the shorter line doesn't say so (question 3).

`status-rule`'s Proof section, in full:

````markdown
## 3. Proof, in plain English

### Crate `.`

#### What was checked

Rattle's compiler checked crate `.`'s functions against their contracts and accepted the proof: 6 of 6 are proved. [S9, S1, S2, S3, S4, S5, S6]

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

- It uses the contracts of 1 library function(s): `fmt::printing::output::Arguments::begin`. Their crate `std` was proved by a verdict of its own. [S7, S8, M7] <details><summary>More</summary>The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`@rattle/rattle/library/std/BUILD.bazel:12`)</details>
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S9, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=bep.json --disk_cache=~/work/cache-cat //:status_rule`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `ea791b575c72`). [S9]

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
````

## 6. New data hashes, and what steering should run

| Example | P8b, first 16 | P8c |
|---|---|---|
| `cat` | `d3357beb501b9002` | `d228c28f56de9ff2a51c58a7f2f0ec22cf12333c6cad6117c8cc7651a8a11154` |
| `cat-broken` | `88aebb6cec120214` | `188eea0b56996c94a31c9a09201fcbbf0dfd356d8bc1e9256bd0e57b15038a96` |
| `vec` | `3a6475b11141df44` | `6193c8bb848adecceca5b4143d0aa8204a5a9c7a8bf311ab554f2a1e0062a07e` |
| `zlib-compress` | `86afae1b1e7321e6` | `9d477dbb745976b8a2c6f4476dec33d7286822789e891120bc730cec32af83e1` |
| `exprc` | `cfb19d02b03f6ecf` | `132be2fbbe7f5cbb46aa55b6cfc155eb649428ac807ce596f4c6dcfd652488a5` |
| `zlib` | `d05c00f4a4dcde7b` | `5c073422afeb11a421f23620489f34765edadd56985d9b6f93753437bc3fbe12` |
| `status-rule` | `df2ef501e45dad27` | `16b546ccc3ec94d454013ad4969ecf3ff45d8f3429824c880486f53eba94b66a` |

On Linux, on the new repository (or on a copy of `../rad2v-clean`), with no evidence and no clone:

```sh
git clone https://github.com/shanglai/rad2v.git && cd rad2v
python tools/public_audit.py history .
python tools/public_audit.py tree .
git fsck --full --strict
git log --all --format='%ae %ce' | sort | uniq -c
git rev-list --count main
python -m unittest
python -m tests.examples digest
```

Expect: "no hit" twice (the two rows that need the owner's evidence say "not checked"), no line from `fsck`, two noreply addresses, 16 commits, about 203 tests with some 35 skipped, 0 failures, "same data" 14 times.
To check the two owner rows too, add `--evidence` with the original evidence folder.

## 7. The package

- **Wheel**, 49 files: 38 modules of `rad2v/`, `diagnostics.json`, `rad2v/examples/` with `NOTICE`, `cat/cat.rad2v` (111,893 bytes), `cat-broken/cat-broken.rad2v` (115,330) and
  `status-rule/status-rule.rad2v` (152,618), together 379,841 bytes of the 500 KB allowed; and in `dist-info`: `LICENSE`, `METADATA`, `WHEEL`, `entry_points.txt`, `top_level.txt`, `RECORD`.
- **Sdist**, 55 files: the same modules and examples, `LICENSE`, `MANIFEST.in`, `PKG-INFO`, `README.md`, `pyproject.toml`, `setup.cfg` and the `egg-info` (6 files). The tests are left out: they need the repository.
- The package takes the three examples from `examples/stories/`, so there is one copy. setuptools 80.9.0 warns that it sees a data folder as a possible package; the build works. [V]
- **A bug that this phase found**: the declared minimum is Python 3.11, but since P7 one line in `workspace_view.py` parsed only on 3.12 and later, so most commands failed on 3.11. PyPI's 0.6.0 is older and its 38 modules parse on 3.11.
  Fixed; the suite passes on 3.11 and 3.12 [V].
  Python 3.13 isn't on this machine: CI will be its first run [N].
- The five actions are pinned by commit; each hash was compared with its tag on GitHub [V]. `build` 1.6.1 and `twine` 7.0.0 are pinned, the versions used here.
- README is rewritten for a first reader; its links and picture are absolute, so they work on PyPI, but only once the repository is public. The long command reference moved to `docs/REFERENCE.md`.

## 8. On disk, outside the repository

| Path | Size | What to do |
|---|---|---|
| `../rad2v-clean` | see the closing message | The cleaned mirror. Needed for step 3 |
| `../rad2v-private` | 6 KB | The real values that were replaced, and the mailmap. Needed to run the rewrite or the full audit again. Delete it after step 6 |
| `../rattle-evidence-redacted` | 2.8 MB | What the examples are built from. Keep |
| `../rattle-evidence` | 12 MB | The owner's original. Untouched |
| `../rattle-src` | 945 MB | From earlier phases, unchanged |

The bucket of P1 and P8b was not touched; it still holds the original evidence, private [N]. git-filter-repo was installed only in a scratch virtualenv (a first install into the system's Python failed halfway and was
undone). Scratch folders, the virtualenvs and trial mirrors are removed at the end; `dist/` in the repository, ignored by git, holds the 0.6.0 files from 2026-12-23, which I left.

## 9. Git

One commit, "P8c: …", on `main`, pushed normally to `origin main` (the private repository). Its hash, the push's result and the cleaned mirror's head are in the closing message. The staged diff was scanned for secrets first.

## 10. Questions for steering

1. **PyPI 0.6.0.** I recommend that the owner deletes that release once 0.7.0 is up. Yanking would leave the page and files readable. Deleting can't be undone, that version number can't be used again, and copies may exist elsewhere.
   What it shows is names, not access; is that enough reason?
2. **`LICENSE`** names the owner in full. Keep it, or write "Shanglai" or "rad2v contributors", as `pyproject.toml` does?
3. **A body without calls** can still panic by an index or arithmetic. Should the line say "an index or arithmetic in it may still panic" where the body has one? I kept to the prompt: the line comes only with a call.
4. **`diagnostics.json`** is generated from the text of Rattle's compiler, Apache 2.0. In the wheel only `examples/NOTICE` credits Rattle's authors. Should the package carry a notice for this file too?
5. **`tests/claims/blind/`** becomes public with the rest. It was not opened or scored, and the audit read it only as bytes. Is a public blind set still of use to you?
