# Canonical statements: `status-rule`

Written on 2026-12-27 (P8b), from the crate's own comments and contracts, before any story of it was generated. The source
column quotes the crate, so a reader can check the statement against it. Project: `rattle/status_rule`, rad2v's own.

| # | Canonical statement | Where the crate says it (verbatim) |
|---|---|---|
| R1 | It is rad2v's rule for the proof status of a claim: what the evidence holds goes in, one word comes out | `src/main.rt:1`: "rad2v's rule for the proof status of a claim: from what the captured evidence holds for it, one word." |
| R2 | The answer is `Verdict` only if a compiler verdict covers the claim | `src/main.rt:50`: `ensures proved_only_by_a_verdict`; `src/main.rt:35`: "Only `Verdict` may be shown as proved." |
| R3 | A failed build never gives a status better than `BuildFailed` | `src/main.rt:51`: `ensures failed_build_never_looks_better`; `specs/Lib.antt:6`: "none is better than `build-failed`" |
| R4 | With no evidence at all, the answer is `NotRun` | `src/main.rt:52`: `ensures nothing_captured_is_not_run`; `specs/Lib.antt:16`: "The evidence holds nothing for the claim" |
| R5 | A failure is said first, then an assumption, then a verdict; a trial is no verdict | `src/main.rt:47`: "A failure is said first, then an assumption, then a verdict. A trial is no verdict." |
| R6 | The program prints the rule's whole table, to compare with the Python function | `src/main.rt:2`: "The program prints the rule's whole table, which rad2v's own function, in Python, is compared with."; `src/main.rt:109`: "Prints one line for each of the 72 inputs" |

## P8b (filled after the build; evidence only, steering and the owner judge)

Legend: **yes** the statement is there, **partial** only part of it, **no** absent. Line numbers are in
`examples/stories/status-rule/STORY.md`. [V: lines read from the committed file]

| # | Facts | Story |
|---|---|---|
| R1 | A1, A2 | **yes** :7 (author's words) |
| R2 | C1 | **yes** :44 "if the result is `types.Verdict`, then `evidence.verdict` is `true`"; that `verdict` means a compiler verdict covers the claim is in a field's comment, which the story leaves out |
| R3 | C2, D1 | **partial** :45 "`specs.IsFailure result` holds" in the top-down story; **yes** in the Proof section, :299, which says for each status whether it holds |
| R4 | C3, D2 | **partial** :46 "if `specs.NothingCaptured evidence` holds" in the top-down story; **yes** in the Proof section, :299, under More |
| R5 | A4 | **yes** :35 (author's words); the order itself, from the code, :36 to :42 |
| R6 | A1, A5 | **yes** :7, :16 (author's words) |
