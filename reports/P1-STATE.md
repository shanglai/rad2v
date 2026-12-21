# P1 state (resume file)

Updated: 2026-12-21T00:06Z

## Cloud
- Project `example-project`, VM `rad2v-p1`, zone `us-central1-a`, `n2-standard-32` on demand, 200 GiB pd-balanced, Ubuntu 24.04 (`ubuntu-2404-noble-amd64-v20261217`), label `project=rad2v`.
- VM created 2026-12-21T00:02:50Z. Rate 1.553888 + 0.0274 = 1.581288 USD/h.
- Kill switch 1: `maxRunDuration` 57600 s, `instanceTerminationAction: STOP` (verified by `gcloud beta compute instances describe`).
- Kill switch 2: `shutdown -h +960`, scheduled for 2026-12-21 16:03:22 UTC (verified on VM).
- Bucket `gs://example-bucket` (us-central1, Standard, UBLA, PAP enforced, label `project=rad2v`). Not deleted at teardown.
- Service account `rad2v-vm-writer@example-project.iam.gserviceaccount.com`, only `roles/storage.objectCreator` on the bucket. Delete at teardown.
- Access: `gcloud compute ssh rad2v-p1 --project example-project --zone us-central1-a`.

## VM layout
- Rattle clone: `~/src/rattle-repo` at `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
- Bootstrap: tmux session `boot`, script `~/run_bootstrap.sh`; log `~/bootstrap.log`, `/usr/bin/time -v` in `~/bootstrap.time`, exit in `~/bootstrap.exit`, start/end in `~/bootstrap.start`/`.end`, memory samples (used bytes every 30 s) in `~/mem.log`.

## Done
- Preflight, bucket, SA, VM, kill switches, prerequisites, bootstrap started 2026-12-21T00:05:08Z.
- Part A code: library corpus (A1), two axes (A2), review prompts (A3), LLM probe run (A4, $0.0436).
- G1/G2 rerun: pass (out/g1.json, out/g2.json).
- C1 fixture `fixtures/standalone/cat`; laptop `user.bazelrc` (git-ignored) points at ../rattle-src/rattle.
- `rad2v/ingest.py` written, unit-tested on synthetic evidence.
- VM inputs uploaded to `~/inputs` (crates, functions, variants, cat_variants), runner `~/vm_runs.py`,
  fixture `~/standalone/cat`, `~/.bazelrc` = shared disk cache `~/bazel-disk`.
  Regenerate inputs: `python -m tests.p1_prepare ../rattle-src/rattle out/corpus.json out/g4.json out/p1/vm_inputs`.

## Running
- Bootstrap (Stage 1 began ~00:22Z).

## Next (on the VM, in tmux, in this order, after `~/bootstrap.exit` is 0)
1. B1: check `diff` step passed (bootstrap ends with it), `build/rattle --help`.
2. `python3 ~/vm_runs.py verdicts` (B2, 3 h box) -> ~/evidence/corpus/verdicts
3. `python3 ~/vm_runs.py standalone` then `cat-variants` (C2) -> ~/evidence/standalone-cat
4. `python3 ~/vm_runs.py trials` (B3), `functions` (B4), `variants` (B5).
5. B7: tar evidence + compiler, MANIFEST, upload to gs://example-bucket/p1/<date>/, verify, teardown.

## Cost ledger
| Time (UTC) | Hours | Estimated USD |
|---|---|---|
| 00:06 | 0.05 | 0.08 |
| 00:25 | 0.37 | 0.58 |

## vec fixture (00:35Z)
vec/src/lib.rt stub replaced by nomicon file; licenses in vec/third_party_nomicon; NOTICE updated.
Standalone vec extract: 12 project functions, 0 diagnostics. Compare in-repo vs standalone per crate (app, vec):
all tables equal row counts; 2 differing rows, both normalization only (process step item `tests/programs/vec/vec|impl-Vec-T-new` vs `vec|...`; spec definition_file `../antt/...` vs `@rattle/antt/...`).
Ledger 01:28Z: VM up 1.42h (~$2.21 VM+disk). Stage 1 crates 76/76 done ~01:10Z; bootstrap crate MIR 2679 batches at load 34.

## B1 done (verified 02:55Z)
exit 0; start 00:05:08Z end 02:51:53Z; /usr/bin/time wall 2:46:45, max RSS 7,651,052 kB; mem.log system peak used 46,804,475,904 B at 01:50:40Z.
"Stages 4 and 5 are equal."; build/rattle 111,869,920 B sha256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0; `--help` prints usage.
SA check (JSON API via curl, ~/sa_check.sh): CREATE 200, LIST 403, READ 403, DELETE 403, OVERWRITE 403. gcloud storage cp fails (needs objects.get) -> upload with curl.
Object created: gs://example-bucket/p1/probe/vm-write-check.txt (16 bytes) - delete from laptop at the end.
Verdicts started 03:00Z in tmux `verdicts` (~/verdicts.log, ~/verdicts.start/.end).
Ledger 03:00Z: VM 2.97h ~ $4.6 + disk.

## B2/B3/C2 (verified ~03:40Z)
Verdicts: one bazel build 239 labels, 402.4 s, exit 1: 238 built, //examples/ray_tracer/avx512/machine incompatible (platform constraint). Only 1 .verdict.axioms (assuming). Evidence 888K bep + 8K stderr.
ingest fixed: incompatible -> not-run reason. Corpus status (dev ingest): verdict 2020, assumed 3, not-run 156.
NOTE: ingest.py was truncated by a bad write at ~03:30Z and rebuilt from transcript; rebuilt output identical sha 012bd1b2... before the patch. Backup in scratchpad ingest_backup.py.
Trials: 235/235 exit 0, 03:09:20-03:13:45Z.
Standalone first attempt failed: fixture .bazelrc had `--@rules_rust//rust/toolchain/channel=nightly` (no repo visible) -> removed. Rerun: verdict exit 0 250.6 s; dev build 0.9 s; trial "cat passes its trial..." exit 0 2.1 s; run-hello stdout "hello\n" exit 0. axioms none.
vm_runs.py: trial() writes skipped run.json when no .dev script (uploaded as ~/vm_runs2.py).

## B3-B7 + teardown (verified 03:45Z)
functions: 100/100 exit 0, controls 3/3 exit 1; 03:13:45-03:15:07Z; per-run total 312.1 s, median 2.67, max 13.46, min 1.17; extrapolation 1.89 h serial.
variants first run: flagged 16/16 fail, must-fail 60/60 fail, control 18/20 pass (61, 62: assuming script widens --axiom at line 56).
variants-options rerun (8 assuming variants with BUILD axioms ["assuming","numbers"]): 47,49,50,54,59 fail; 58,61,62 prove -> controls 20/20.
cat variants 6/6 as expected with every reason found. Standalone vec: verdict exit 0 (16 s, 49 disk cache hits), app exit 33.
B7: rattle-compiler.tar.zst = build/rattle only (BUILD.bazel:7); tested fresh tree no build/ no disk cache: hello verdict 187 s, prints hello exit 0.
Bucket p1/2026-12-21/: MANIFEST.txt 198222, evidence.tar.zst 491898 sha cd9a3240..., rattle-compiler.tar.zst 44531402 sha de885e7f..., MANIFEST-addendum.txt 375. Laptop download hash matches.
Teardown 03:42:08Z: VM deleted (boot disk autoDelete True), binding removed, SA deleted, probe object deleted. instances 0, disks 0.
Project metadata ssh-keys holds 1 key `owner@example-host` (added by gcloud compute ssh; left in place, report it).
Ledger final: VM 00:02:42Z-03:42:08Z = 3.657 h x 1.553888 = 5.68; disk 0.10; ephemeral IPv4 0.005/h = 0.02; egress < 0.01; bucket 43.13 MiB ~0.001/month. Total ~5.81 USD.

## Final (04:2xZ)
All VM work done and torn down. Reconcile, analysis, cat variants, C5 done. REPORT.md and reports/REPORT-P1.md written. Remaining: commit "P1: ..." and push.
