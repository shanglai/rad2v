# rad2v

rad2v reads a [Rattle](https://github.com/anthropics/rattle) crate and records, as plain facts, what its functions promise, what its proofs answer, what its tests reach, and where those disagree or are missing. The aim is that a developer who did not write a crate can see in minutes what it does, what is proved and what is only assumed.

rad2v is an independent project. It is not affiliated with or endorsed by Anthropic. Rattle itself is an unmaintained research preview.

## Status

| Phase | What | State |
|---|---|---|
| P0 | Static facts and metrics, and a probe of what Rattle's tools can report | Done: see [REPORT.md](REPORT.md) |
| Later | Proof status from the real compiler, a viewer, optional wording by a language model | Not started |

## Install and run

You need Python 3.11 or later, and nothing else: no packages, no network, no WSL. It runs on Windows.

```powershell
python -m rad2v.extract path\to\crate --out out\facts
```

The folder may be one crate or hold many. This writes `out\facts.sqlite` and `out\facts.json`, with the same tables. The same input gives the same output, byte for byte in the JSON.

To reproduce the corpus of P0, clone Rattle outside this folder at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, and then run:

```powershell
python -m rad2v.extract ..\rattle-src\rattle\tests\programs ..\rattle-src\rattle\tests\first_programs ..\rattle-src\rattle\examples --out out\corpus --revision 3237c1496bb7566637d2bacf51c67d8c984d4e56
```

The tests need no clone. The gates do:

```powershell
python -m unittest
```

```powershell
python -m tests.gates g1 ..\rattle-src\rattle
```

`g2`, `g3` and `g4` work the same way. `g4` takes about two minutes.

## What it records

- `items`, `clauses`, `ghosts`: each function, type, trait and impl with its exact byte span, its marks and its contract's raw text.
- `spec_references`, `spec_definitions`: each name of `specs/` that a contract uses, with the file and line that define it.
- `proof_answers`, `proof_files`, `default_tactics`: what `proofs/` answers, how, and with how many holes.
- `rules`, `crates`: what `BUILD.bazel` says, such as `proved`, `unproved` and `axioms`.
- `calls`: callees by name. These are approximate: no types are inferred.
- `functions`, `modules`, `crate_metrics`: one sufficiency level for each function, the deductions from it, and totals.
- `findings`: discrepancy candidates, each with a category, such as `missing contract` or `broken link`, and the id of the rule that found it.
- `processes`, `process_steps`: the call path from each entry point, with the contract at each step.

Each level, deduction and rule is defined beside its name at the top of [rad2v/metrics.py](rad2v/metrics.py).

## What it can't do

- **It doesn't say that code meets its contract.** Only Rattle's compiler decides that. A level says what a function claims, not what is proved. In P0 the static tier raised an alarm on 5.2% of the broken programs in Rattle's own tests, and on 4.0% of the harmless edits beside them, so its alarms aren't evidence of a wrong program.
- It doesn't expand macros, infer types, or resolve most method calls.
- It doesn't see the contracts of traits that are outside the folders it's given.
- It has no viewer and no proof status yet.
