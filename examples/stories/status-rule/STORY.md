# The story of `status_rule`

Rendered by rad2v 0.7.0 from the viz file (`rad2v/0.6`), from facts alone: no language model was used. Crates: `.`. Every line ends with the ids of the facts it words; the fact index at the end lists them. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. The story, top-down

**`status_rule`**: "rad2v's rule for the proof status of a claim: from what the captured evidence holds for it, one word. The program prints the rule's whole table, which rad2v's own function, in Python, is compared with." "rad2v gives every claim one word: `verdict`, `assumed`, `unanswered-goal`, `tactic-failed`, `build-failed`, `trial-passed` or `not-run`. This crate is the rule that picks the word, with three contracts:" (author's words) [A1, A2]

- rad2v reads `main`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). [R25]
- Proof: Proved (crate verdict): the verdict build of crate `.` succeeded, so every function in it that the build covers is proved against its contract. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crate `std` (1 function). [S9, S10]
- To do that it has 1 process(es): `main`. [R27, R28]

### Process `main`

- `main` is made of `status_of`, `yes_or_no`, `build_word`, `goal_word`, `status_word`. [X28, X30, X33, X34, X31, X32, X35]
- Of `main`, its author says: "Prints one line for each of the 72 inputs: `verdict build goal assumed trial -> status`." (author's words) [A5]
- `main` repeats `for verdict in [false, true]`; it leaves the loop when `[false, true]` has no more items. [X36]
- `main` repeats `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`; it leaves the loop when `[Build::NotCaptured, Build::Passed, Build::Failed]` has no more items. [X37]
- `main` repeats `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`; it leaves the loop when `[Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]` has no more items. [X38]
- `main` repeats `for assumed in [false, true]`; it leaves the loop when `[false, true]` has no more items. [X39]
- `main` repeats `for trial in [false, true]`; it leaves the loop when `[false, true]` has no more items. [X40]
- `main` calls `status_of(Evidence { verdict, build, goal, assumed, trial })` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and binds its result to `status`. [X28]
- `status` is the result of `status_of(Evidence { verdict, build, goal, assumed, trial })`, known only at run time; it is used in the argument `status` of `status_word`. [V11]
- `main` calls the library's macro `println!(…)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X29]
- `main` calls `yes_or_no(verdict)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X30]
- `main` calls `build_word(build)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X31]
- `main` calls `goal_word(goal)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X32]
- `main` calls `yes_or_no(assumed)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X33]
- `main` calls `yes_or_no(trial)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X34]
- `main` calls `status_word(status)` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`, and does not use its result. [X35]
- `main` ends with `()` after the loop `for verdict in [false, true]` ends. [X41]
- The body of `main` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X42, X41]
- `main` may panic, may not end, its IO is unconfined; status `verdict` (crate). [M6, R24, R25, R26, S6]
- `status_of` is called by `main` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`. [X28]
- Of `status_of`, its author says: "The status of a claim. A failure is said first, then an assumption, then a verdict. A trial is no verdict." (author's words) [A4]
- `status_of` ends with `Status::UnansweredGoal` on arm `Goal::Unanswered` of `match evidence.goal`. [X1]
- `status_of` ends with `Status::GoalFailed` on arm `Goal::TacticFailed` of `match evidence.goal`. [X2]
- `status_of` ends with `Status::BuildFailed` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build`. [X3, X1, X2]
- `status_of` ends with `Status::Assumed` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed`. [X4, X1, X2]
- `status_of` ends with `Status::Verdict` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict`. [X5, X1, X2]
- `status_of` ends with `Status::TrialPassed` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict` is false, when `evidence.trial`. [X6, X1, X2]
- `status_of` ends with `Status::NotRun` when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict` is false, when `evidence.trial` is false. [X7, X1, X2]
- The body of `status_of` has no other end: 7 in all, each listed above. [X8, X1, X2, X3, X4, X5, X6, X7]
- `status_of` guarantees: when it returns (`proved_only_by_a_verdict`): if the result is `types.Verdict`, then `evidence.verdict` is `true`. [C1]
- `status_of` guarantees: when it returns (`failed_build_never_looks_better`): if `evidence.build` is `types.Failed`, then `specs.IsFailure result` holds. [C2, D1]
- `status_of` guarantees: when it returns (`nothing_captured_is_not_run`): if `specs.NothingCaptured evidence` holds, then the result is `types.NotRun`. [C3, D2]
- `status_of` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R1, R2, R3, S1]
- `yes_or_no` is called by `main` at 3 call sites, each in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`. [X30, X33, X34]
- `yes_or_no` ends with `"yes"` when `holds`. [X17]
- `yes_or_no` ends with `"no"` when `holds` is false. [X18]
- The body of `yes_or_no` has no other end: 2 in all, each listed above. [X19, X17, X18]
- `yes_or_no` never panics, ends, its IO is confined; status `verdict` (crate). [M4, R10, R11, R12, S4]
- `build_word` is called by `main` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`. [X31]
- `build_word` ends with `"none"` on arm `Build::NotCaptured` of `match build`. [X9]
- `build_word` ends with `"passed"` on arm `Build::Passed` of `match build`. [X10]
- `build_word` ends with `"failed"` on arm `Build::Failed` of `match build`. [X11]
- The body of `build_word` has no other end: 3 in all, each listed above. [X12, X9, X10, X11]
- `build_word` never panics, ends, its IO is confined; status `verdict` (crate). [M2, R4, R5, R6, S2]
- `goal_word` is called by `main` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`. [X32]
- `goal_word` ends with `"none"` on arm `Goal::NotNamed` of `match goal`. [X13]
- `goal_word` ends with `"unanswered"` on arm `Goal::Unanswered` of `match goal`. [X14]
- `goal_word` ends with `"tactic"` on arm `Goal::TacticFailed` of `match goal`. [X15]
- The body of `goal_word` has no other end: 3 in all, each listed above. [X16, X13, X14, X15]
- `goal_word` never panics, ends, its IO is confined; status `verdict` (crate). [M3, R7, R8, R9, S3]
- `status_word` is called by `main` in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]`. [X35]
- `status_word` ends with `"unanswered-goal"` on arm `Status::UnansweredGoal` of `match status`. [X20]
- `status_word` ends with `"tactic-failed"` on arm `Status::GoalFailed` of `match status`. [X21]
- `status_word` ends with `"build-failed"` on arm `Status::BuildFailed` of `match status`. [X22]
- `status_word` ends with `"assumed"` on arm `Status::Assumed` of `match status`. [X23]
- `status_word` ends with `"verdict"` on arm `Status::Verdict` of `match status`. [X24]
- `status_word` ends with `"trial-passed"` on arm `Status::TrialPassed` of `match status`. [X25]
- `status_word` ends with `"not-run"` on arm `Status::NotRun` of `match status`. [X26]
- The body of `status_word` has no other end: 7 in all, each listed above. [X27, X20, X21, X22, X23, X24, X25, X26]
- `status_word` never panics, ends, its IO is confined; status `verdict` (crate). [M5, R13, R14, R15, S5]

## 2. Parts

### `main` (`src/main.rt:110`, crate `.`)

"Prints one line for each of the 72 inputs: `verdict build goal assumed trial -> status`." (author's words) [A5]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "Prints one line for each of the 72 inputs: `verdict build goal assumed trial -> status`." (author's words) | `/// comment` | A5 | n/a (comment) |
| does | `main` repeats `for verdict in [false, true]`; it leaves the loop when `[false, true]` has no more items. | `for verdict in [false, true]` | X36 | n/a (code) |
| does | `main` repeats `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`; it leaves the loop when `[Build::NotCaptured, Build::Passed, Build::Failed]` has no more items. | `for build in [Build::NotCaptured, Build::Passed, Build::Failed]` | X37 | n/a (code) |
| does | `main` repeats `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`; it leaves the loop when `[Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]` has no more items. | `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]` | X38 | n/a (code) |
| does | `main` repeats `for assumed in [false, true]`; it leaves the loop when `[false, true]` has no more items. | `for assumed in [false, true]` | X39 | n/a (code) |
| does | `main` repeats `for trial in [false, true]`; it leaves the loop when `[false, true]` has no more items. | `for trial in [false, true]` | X40 | n/a (code) |
| may | `main` is marked `#[unconfined]`: it may exit and do any IO. | `#[unconfined]` | M6 | `verdict` |
| may | rad2v reads `main`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R24 | `verdict` |
| may | rad2v reads `main`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R25 | `verdict` |
| may | rad2v reads `main`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). | rule `io.unconfined` | R26 | `verdict` |
| status | Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S6 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `status_of(Evidence { verdict, build, goal, assumed, trial })` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and binds its result to `status` | resolved to `status_of` | X28, R16 |
| `println!( "{} {} {} {} {} -> {}", yes_or_no(verdict), build_word(build), goal_word(goal), yes_or_no(assumed), yes_or_no(trial), status_word(status), )` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | by macro (library) | X29, R17 |
| `yes_or_no(verdict)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `yes_or_no` | X30, R18 |
| `build_word(build)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `build_word` | X31, R19 |
| `goal_word(goal)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `goal_word` | X32, R20 |
| `yes_or_no(assumed)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `yes_or_no` | X33, R21 |
| `yes_or_no(trial)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `yes_or_no` | X34, R22 |
| `status_word(status)` | in each iteration of `for verdict in [false, true]`, in each iteration of `for build in [Build::NotCaptured, Build::Passed, Build::Failed]`, in each iteration of `for goal in [Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]`, in each iteration of `for assumed in [false, true]`, in each iteration of `for trial in [false, true]` | and does not use its result | resolved to `status_word` | X35, R23 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | after the loop `for verdict in [false, true]` ends | tail | X41 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `verdict` | `verdict` is bound to `[false, true]` through the pattern `verdict`; it is used in the argument `Evidence { verdict, build, goal, assumed, trial }` of `status_of`, and in the argument `verdict` of `yes_or_no`. | V6 |
| `build` | `build` is bound to `[Build::NotCaptured, Build::Passed, Build::Failed]` through the pattern `build`; it is used in the argument `Evidence { verdict, build, goal, assumed, trial }` of `status_of`, and in the argument `build` of `build_word`. | V7 |
| `goal` | `goal` is bound to `[Goal::NotNamed, Goal::Unanswered, Goal::TacticFailed]` through the pattern `goal`; it is used in the argument `Evidence { verdict, build, goal, assumed, trial }` of `status_of`, and in the argument `goal` of `goal_word`. | V8 |
| `assumed` | `assumed` is bound to `[false, true]` through the pattern `assumed`; it is used in the argument `Evidence { verdict, build, goal, assumed, trial }` of `status_of`, and in the argument `assumed` of `yes_or_no`. | V9 |
| `trial` | `trial` is bound to `[false, true]` through the pattern `trial`; it is used in the argument `Evidence { verdict, build, goal, assumed, trial }` of `status_of`, and in the argument `trial` of `yes_or_no`. | V10 |
| `status` | `status` is the result of `status_of(Evidence { verdict, build, goal, assumed, trial })`, known only at run time; it is used in the argument `status` of `status_word`. | V11 |

### `status_of` (`src/main.rt:48`, crate `.`)

"The status of a claim. A failure is said first, then an assumption, then a verdict. A trial is no verdict." (author's words) [A4]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "The status of a claim. A failure is said first, then an assumption, then a verdict. A trial is no verdict." (author's words) | `/// comment` | A4 | n/a (comment) |
| may | `status_of` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M1 | `verdict` |
| may | rad2v reads `status_of`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R1 | `verdict` |
| may | rad2v reads `status_of`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R2 | `verdict` |
| may | rad2v reads `status_of`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R3 | `verdict` |
| status | Proved (crate verdict): `status_of` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S1 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`proved_only_by_a_verdict`): if the result is `types.Verdict`, then `evidence.verdict` is `true`. (template) | `ensures { result ≡ types.Verdict → evidence.verdict ≡ true }` | none | C1 |
| When it returns (`failed_build_never_looks_better`): if `evidence.build` is `types.Failed`, then `specs.IsFailure result` holds. (template) | `ensures { evidence.build ≡ types.Failed → specs.IsFailure result }` | `IsFailure` [D1] | C2, D1 |
| When it returns (`nothing_captured_is_not_run`): if `specs.NothingCaptured evidence` holds, then the result is `types.NotRun`. (template) | `ensures { specs.NothingCaptured evidence → result ≡ types.NotRun }` | `NothingCaptured` [D2] | C3, D2 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Status::UnansweredGoal` | on arm `Goal::Unanswered` of `match evidence.goal` | return | X1 |
| `Status::GoalFailed` | on arm `Goal::TacticFailed` of `match evidence.goal` | return | X2 |
| `Status::BuildFailed` | when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` | return | X3, X1, X2 |
| `Status::Assumed` | when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` | tail | X4, X1, X2 |
| `Status::Verdict` | when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict` | tail | X5, X1, X2 |
| `Status::TrialPassed` | when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict` is false, when `evidence.trial` | tail | X6, X1, X2 |
| `Status::NotRun` | when `match evidence.goal` takes none of the arms `Goal::Unanswered`, `Goal::TacticFailed`, when `let Build::Failed = evidence.build` is false, when `evidence.assumed` is false, when `evidence.verdict` is false, when `evidence.trial` is false | tail | X7, X1, X2 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `evidence` | `evidence` is a parameter; it is used as the scrutinee `evidence.goal`, in the condition `let Build::Failed = evidence.build`, in the condition `evidence.assumed`, in the condition `evidence.verdict`, and 1 more place(s). | V1 |

### `yes_or_no` (`src/main.rt:91`, crate `.`)

`yes_or_no` calls nothing, and ends with `"yes"` or `"no"`. [X17, X18]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `yes_or_no` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M4 | `verdict` |
| may | rad2v reads `yes_or_no`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R10 | `verdict` |
| may | rad2v reads `yes_or_no`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R11 | `verdict` |
| may | rad2v reads `yes_or_no`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R12 | `verdict` |
| status | Proved (crate verdict): `yes_or_no` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S4 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `"yes"` | when `holds` | tail | X17 |
| `"no"` | when `holds` is false | tail | X18 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `holds` | `holds` is a parameter; it is used in the condition `holds`. | V4 |

### `build_word` (`src/main.rt:73`, crate `.`)

`build_word` calls nothing, and ends with `"none"` or `"passed"` or `"failed"`. [X9, X10, X11]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `build_word` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M2 | `verdict` |
| may | rad2v reads `build_word`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R4 | `verdict` |
| may | rad2v reads `build_word`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R5 | `verdict` |
| may | rad2v reads `build_word`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R6 | `verdict` |
| status | Proved (crate verdict): `build_word` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S2 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `"none"` | on arm `Build::NotCaptured` of `match build` | tail | X9 |
| `"passed"` | on arm `Build::Passed` of `match build` | tail | X10 |
| `"failed"` | on arm `Build::Failed` of `match build` | tail | X11 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `build` | `build` is a parameter; it is used as the scrutinee `build`. | V2 |

### `goal_word` (`src/main.rt:82`, crate `.`)

`goal_word` calls nothing, and ends with `"none"` or `"unanswered"` or `"tactic"`. [X13, X14, X15]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `goal_word` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M3 | `verdict` |
| may | rad2v reads `goal_word`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R7 | `verdict` |
| may | rad2v reads `goal_word`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R8 | `verdict` |
| may | rad2v reads `goal_word`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R9 | `verdict` |
| status | Proved (crate verdict): `goal_word` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S3 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `"none"` | on arm `Goal::NotNamed` of `match goal` | tail | X13 |
| `"unanswered"` | on arm `Goal::Unanswered` of `match goal` | tail | X14 |
| `"tactic"` | on arm `Goal::TacticFailed` of `match goal` | tail | X15 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `goal` | `goal` is a parameter; it is used as the scrutinee `goal`. | V3 |

### `status_word` (`src/main.rt:96`, crate `.`)

`status_word` calls nothing, and ends with `"unanswered-goal"` or `"tactic-failed"` or `"build-failed"` or `"assumed"` (or more). [X20, X21, X22, X23, X24, X25, X26]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `status_word` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M5 | `verdict` |
| may | rad2v reads `status_word`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R13 | `verdict` |
| may | rad2v reads `status_word`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R14 | `verdict` |
| may | rad2v reads `status_word`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R15 | `verdict` |
| status | Proved (crate verdict): `status_word` is part of crate `.`, whose verdict build succeeded. | the build's evidence, under Proof | S5 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `"unanswered-goal"` | on arm `Status::UnansweredGoal` of `match status` | tail | X20 |
| `"tactic-failed"` | on arm `Status::GoalFailed` of `match status` | tail | X21 |
| `"build-failed"` | on arm `Status::BuildFailed` of `match status` | tail | X22 |
| `"assumed"` | on arm `Status::Assumed` of `match status` | tail | X23 |
| `"verdict"` | on arm `Status::Verdict` of `match status` | tail | X24 |
| `"trial-passed"` | on arm `Status::TrialPassed` of `match status` | tail | X25 |
| `"not-run"` | on arm `Status::NotRun` of `match status` | tail | X26 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `status` | `status` is a parameter; it is used as the scrutinee `status`. | V5 |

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

## 4. Where to look

- rad2v raises no review prompt that is shown by default for this project. [R29]

## 5. How to read this

- The story, top-down, says what the system does and walks each process part by part; the parts view gives each function's features, contract, calls and ends as tables. [G7]
- Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them. [G8]
- A feature says where its words come from: template (a fixed pattern on the fact's content), author's words (a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original. [G9]
- Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run time is said to be so. [G10]
- Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means for each function and what is not claimed, what the proof rests on, and what it does not tell you. [G11]
- rad2v infers no types and does not track aliases, fields, references or flow between functions; an ambiguous call may hide steps. [G12]

## Appendix A. Definitions

#### The authors' other notes on the project

"**What it isn't.** rad2v doesn't run this crate. The rule that ships is Python, `rad2v/status_rule.py`. The two are tied by a table: the program here prints the answer for each of the 72 possible inputs, and `tests/fixtures/status_rule/table.txt` holds the same 72 lines, which a test compares with the Python function. …" (`README.md:12`) (author's words) [A3]

#### The types that the authors describe

`Build` (`src/main.rt:7`): "What was captured of the build of the claim's own crate." (author's words) [A6]

`Goal` (`src/main.rt:15`): "The compiler's error that names the claim's function, if there is one." (author's words) [A7]

`Evidence` (`src/main.rt:23`): "All that the evidence can hold for one claim." (author's words) [A8]

- `Evidence.verdict`: "A compiler verdict covers the claim." (author's words) [A9]
- `Evidence.assumed`: "A verdict's list of axioms names the claim." (author's words) [A10]
- `Evidence.trial`: "A trial of the claim passed." (author's words) [A11]

`Status` (`src/main.rt:36`): "The words that rad2v shows. Only `Verdict` may be shown as proved." (author's words) [A12]

#### `IsFailure` (`specs/Lib.antt:7`)

```antt
abbrev pub IsFailure : Status → Type 0
IsFailure UnansweredGoal = ⊤
IsFailure GoalFailed = ⊤
IsFailure BuildFailed = ⊤
IsFailure Assumed = ⊥
IsFailure Verdict = ⊥
IsFailure TrialPassed = ⊥
IsFailure NotRun = ⊥
```

Author's comment: "The statuses that say that a claim is not proved because something failed: none is better than `build-failed`." [A13, D1]

#### `NothingCaptured` (`specs/Lib.antt:17`)

```antt
abbrev pub NothingCaptured : Evidence → Type 0
NothingCaptured evidence =
    (evidence.verdict ≡ false)
    × (evidence.build ≡ NotCaptured)
    × (evidence.goal ≡ NotNamed)
    × (evidence.assumed ≡ false)
    × (evidence.trial ≡ false)
```

Author's comment: "The evidence holds nothing for the claim: no verdict, no build, no error that names it, no assumption, no trial." [A14, D2]

In words: `evidence.verdict` is `false`, and `evidence.build` is `NotCaptured`, and `evidence.goal` is `NotNamed`, and `evidence.assumed` is `false`, and `evidence.trial` is `false`. [D2]

## Appendix B. Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.module` | `src/main.rt:1` |
| A2 | comment | `comment.readme` | `README.md:3` |
| A3 | comment | `comment.readme` | `README.md:12` |
| A4 | comment | `comment.item` | `src/main.rt:47` |
| A5 | comment | `comment.item` | `src/main.rt:109` |
| A6 | comment | `comment.item` | `src/main.rt:6` |
| A7 | comment | `comment.item` | `src/main.rt:14` |
| A8 | comment | `comment.item` | `src/main.rt:22` |
| A9 | comment | `comment.member` | `src/main.rt:25` |
| A10 | comment | `comment.member` | `src/main.rt:29` |
| A11 | comment | `comment.member` | `src/main.rt:31` |
| A12 | comment | `comment.item` | `src/main.rt:35` |
| A13 | comment | `comment.definition` | `specs/Lib.antt:6` |
| A14 | comment | `comment.definition` | `specs/Lib.antt:16` |
| C1 | contract | `clause.ensures` | `src/main.rt:50` |
| C2 | contract | `clause.ensures` | `src/main.rt:51` |
| C3 | contract | `clause.ensures` | `src/main.rt:52` |
| M1 | contract | `mark.total` | `src/main.rt:48` |
| M2 | contract | `mark.total` | `src/main.rt:73` |
| M3 | contract | `mark.total` | `src/main.rt:82` |
| M4 | contract | `mark.total` | `src/main.rt:91` |
| M5 | contract | `mark.total` | `src/main.rt:96` |
| M6 | contract | `mark.unconfined` | `src/main.rt:110` |
| M7 | contract | `library.unproved` | `@rattle/rattle/library/std/BUILD.bazel:12` |
| D1 | contract | `definition` | `specs/Lib.antt:7` |
| D2 | contract | `definition` | `specs/Lib.antt:17` |
| S1 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S2 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S3 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S4 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S5 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S6 | status | `status.verdict` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S7 | status | `crate_status.library-verdict.part` | `library:std/bep.json`, sha256 `d088cd01de6f` |
| S8 | status | `status.library-verdict` |  |
| S9 | status | `crate_status.success` | `verdict/bep.json`, sha256 `ea791b575c72` |
| S10 | status | `outside.crate` |  |
| F1 | derived | `function.where` | `src/main.rt:48` |
| F2 | derived | `function.where` | `src/main.rt:73` |
| F3 | derived | `function.where` | `src/main.rt:82` |
| F4 | derived | `function.where` | `src/main.rt:91` |
| F5 | derived | `function.where` | `src/main.rt:96` |
| F6 | derived | `function.where` | `src/main.rt:110` |
| R1 | derived | `claim.functional` |  |
| R2 | derived | `behavior.total` |  |
| R3 | derived | `io.confined` |  |
| R4 | derived | `claim.safe` |  |
| R5 | derived | `behavior.total` |  |
| R6 | derived | `io.confined` |  |
| R7 | derived | `claim.safe` |  |
| R8 | derived | `behavior.total` |  |
| R9 | derived | `io.confined` |  |
| R10 | derived | `claim.safe` |  |
| R11 | derived | `behavior.total` |  |
| R12 | derived | `io.confined` |  |
| R13 | derived | `claim.safe` |  |
| R14 | derived | `behavior.total` |  |
| R15 | derived | `io.confined` |  |
| R16 | derived | `call.resolved` | `src/main.rt:117` |
| R17 | derived | `call.by-macro` | `src/main.rt:118` |
| R18 | derived | `call.resolved` | `src/main.rt:120` |
| R19 | derived | `call.resolved` | `src/main.rt:121` |
| R20 | derived | `call.resolved` | `src/main.rt:122` |
| R21 | derived | `call.resolved` | `src/main.rt:123` |
| R22 | derived | `call.resolved` | `src/main.rt:124` |
| R23 | derived | `call.resolved` | `src/main.rt:125` |
| R24 | derived | `claim.safe` |  |
| R25 | derived | `behavior.may-panic-may-not-end` |  |
| R26 | derived | `io.unconfined` |  |
| R27 | derived | `topdown.processes` |  |
| R28 | derived | `entry.main` |  |
| R29 | derived | `prompt.none` |  |
| X1 | derived | `control.end` | `src/main.rt:55` |
| X2 | derived | `control.end` | `src/main.rt:56` |
| X3 | derived | `control.end` | `src/main.rt:60` |
| X4 | derived | `control.end` | `src/main.rt:63` |
| X5 | derived | `control.end` | `src/main.rt:65` |
| X6 | derived | `control.end` | `src/main.rt:67` |
| X7 | derived | `control.end` | `src/main.rt:69` |
| X8 | derived | `control.only_ends.no_call` | `src/main.rt:48` |
| X9 | derived | `control.end` | `src/main.rt:76` |
| X10 | derived | `control.end` | `src/main.rt:77` |
| X11 | derived | `control.end` | `src/main.rt:78` |
| X12 | derived | `control.only_ends.no_call` | `src/main.rt:73` |
| X13 | derived | `control.end` | `src/main.rt:85` |
| X14 | derived | `control.end` | `src/main.rt:86` |
| X15 | derived | `control.end` | `src/main.rt:87` |
| X16 | derived | `control.only_ends.no_call` | `src/main.rt:82` |
| X17 | derived | `control.end` | `src/main.rt:93` |
| X18 | derived | `control.end` | `src/main.rt:93` |
| X19 | derived | `control.only_ends.no_call` | `src/main.rt:91` |
| X20 | derived | `control.end` | `src/main.rt:99` |
| X21 | derived | `control.end` | `src/main.rt:100` |
| X22 | derived | `control.end` | `src/main.rt:101` |
| X23 | derived | `control.end` | `src/main.rt:102` |
| X24 | derived | `control.end` | `src/main.rt:103` |
| X25 | derived | `control.end` | `src/main.rt:104` |
| X26 | derived | `control.end` | `src/main.rt:105` |
| X27 | derived | `control.only_ends.no_call` | `src/main.rt:96` |
| X28 | derived | `control.call` | `src/main.rt:117` |
| X29 | derived | `control.call` | `src/main.rt:118` |
| X30 | derived | `control.call` | `src/main.rt:120` |
| X31 | derived | `control.call` | `src/main.rt:121` |
| X32 | derived | `control.call` | `src/main.rt:122` |
| X33 | derived | `control.call` | `src/main.rt:123` |
| X34 | derived | `control.call` | `src/main.rt:124` |
| X35 | derived | `control.call` | `src/main.rt:125` |
| X36 | derived | `control.loop` | `src/main.rt:112` |
| X37 | derived | `control.loop` | `src/main.rt:113` |
| X38 | derived | `control.loop` | `src/main.rt:114` |
| X39 | derived | `control.loop` | `src/main.rt:115` |
| X40 | derived | `control.loop` | `src/main.rt:116` |
| X41 | derived | `control.end` | `src/main.rt:112` |
| X42 | derived | `control.only_ends` | `src/main.rt:110` |
| V1 | derived | `flow.parameter` | `src/main.rt:48` |
| V2 | derived | `flow.parameter` | `src/main.rt:73` |
| V3 | derived | `flow.parameter` | `src/main.rt:82` |
| V4 | derived | `flow.parameter` | `src/main.rt:91` |
| V5 | derived | `flow.parameter` | `src/main.rt:96` |
| V6 | derived | `flow.other` | `src/main.rt:110` |
| V7 | derived | `flow.other` | `src/main.rt:110` |
| V8 | derived | `flow.other` | `src/main.rt:110` |
| V9 | derived | `flow.other` | `src/main.rt:110` |
| V10 | derived | `flow.other` | `src/main.rt:110` |
| V11 | derived | `flow.result` | `src/main.rt:117` |
| G1 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G2 | derived | `rule` | `@rattle/rattle/bazel/rules.bzl` |
| G3 | derived | `rule` | `rad2v/ingest.py` |
| G4 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G5 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G6 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G7 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G8 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G9 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G10 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G11 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G12 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| Q1 | toolchain | `toolchain.quote` | `@rattle/README.md:6` |
| Q2 | toolchain | `toolchain.quote` | `@rattle/README.md:72` |
| Q3 | toolchain | `toolchain.quote` | `@rattle/README.md:74` |
| Q4 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:21` |
| Q5 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:22` |
| Q6 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:15` |
