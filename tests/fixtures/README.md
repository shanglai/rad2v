# Fixtures

Small folders of captured evidence, and one table. They are data: no test runs a compiler.

| Folder | What it is |
|---|---|
| `p1/standalone-cat` | The verdict build, the trial and one deliberate variant of `fixtures/standalone/cat` (P1) |
| `p6/cat-broken` | The failed build of the same program with one line changed (`tests/cat_broken.py`; a variant of P1's) |
| `p8b/standalone-cat` | The first of these builds again, kept by `rad2v capture` |
| `status_rule/table.txt` | What rad2v's status rule, proved in Rattle, printed for each of its 72 inputs |

**Redacted copies.** Before publication, account details were taken out of the files that a folder's `REDACTED.txt` lists: the home
folder and the user's name are replaced by neutral ones, and a build event file keeps only the events that `rad2v capture` keeps,
without the environment of the machine. A redacted file has a different SHA-256 than the file the build wrote. A story that shows
such a hash says "redacted copy" beside it. Nothing that a status rests on was changed: no exit status, no error line, no target.

The evidence of the larger examples is redacted in the same way (`tools/redact.py`) and isn't in this repository.
