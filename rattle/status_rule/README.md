# rad2v's status rule, in Rattle

rad2v gives every claim one word: `verdict`, `assumed`, `unanswered-goal`, `tactic-failed`, `build-failed`, `trial-passed`
or `not-run`. This crate is the rule that picks the word, with three contracts:

| Contract | In words |
|---|---|
| `proved_only_by_a_verdict` | The answer is `verdict` only if a compiler verdict covers the claim |
| `failed_build_never_looks_better` | If the build failed, the answer is one of the three failures |
| `nothing_captured_is_not_run` | If nothing was captured, the answer is `not-run` |

**What it isn't.** rad2v doesn't run this crate. The rule that ships is Python, `rad2v/status_rule.py`. The two are tied by a
table: the program here prints the answer for each of the 72 possible inputs, and `tests/fixtures/status_rule/table.txt` holds
the same 72 lines, which a test compares with the Python function. The proof is about the Rattle function. That Python agrees
with it is a comparison of all inputs, not a proof. Nothing here covers how rad2v reads evidence from files.

## Build it

Rattle's folder is a setting. Write it to `user.bazelrc`, which isn't tracked:

```sh
echo "common --override_module=rattle=/path/to/rattle-repo/rattle" > user.bazelrc
bazel build //:status_rule
bazel-bin/status_rule | diff - ../../tests/fixtures/status_rule/table.txt
```

It needs a Linux x86-64 machine with the compiler in `rattle/build/rattle`, as Rattle's README says. See `NOTICE` for what
follows Rattle's own files.
