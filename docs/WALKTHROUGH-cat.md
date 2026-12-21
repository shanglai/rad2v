# Walkthrough: one claim of `cat`, from source to screen

`cat` copies standard input to standard output. Its copy here is
`fixtures/standalone/cat`, one of Rattle's test programs set up as a project of its own. Its
story is in [examples/stories/cat/](../examples/stories/cat/). This page follows one claim,
"`cat` exits with 0, or with 1 on failure", through every layer, and shows where each word on
screen comes from. Terms are in [GLOSSARY.md](GLOSSARY.md).

## 1. The source: a contract

`fixtures/standalone/cat/src/main.rt:41-44`:

```rust
#[never_panics]
fn main() -> u8
    always io { specs.Own specs.Copying io.log }
    ensures io { specs.Exits result (specs.all_calls io.log) }
```

`ensures io` says what holds of the system calls `main` made, once it returns. `result` is the
exit status it returns. Nothing in this line says "0" or "1"; that is in the definition.

## 2. The definition it names

`fixtures/standalone/cat/specs/Lib.antt:50-51`:

```antt
abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
```

Read: either the status is 0 and the calls end in `IsDone` (the input ended and the output is
all of it), or the status is 1 and they end in `HasFailed` (the last read of fd 0 or write to
fd 1 returned an error; `is_copying` at `specs/Lib.antt:18`).

## 3. The facts rad2v makes of them

`rad2v story fixtures/standalone/cat --evidence <P1 evidence>/standalone-cat --out examples/stories/cat`
turns these into facts with ids, in `story.json`:

| Id | Kind | Template | What |
|---|---|---|---|
| C2 | contract | `clause.ensures io` | the clause above, verbatim, with `src/main.rt` and its line |
| D3 | contract | `definition` | `Exits`, verbatim, at `specs/Lib.antt:50`, depth 0 from the clause |
| D15, D19 | contract | `definition` | `HasFailed`, `IsDone`, depth 1, which `Exits` uses |
| S1 | status | `status.verdict` | `main`'s status, with the evidence below |

The kinds never mix: the author's comment "The input has ended, and the output is all of it."
above `IsDone` is a separate `comment` fact (A6), because nothing checks a comment.

## 4. The template's sentence

`STORY.md:31`:

> Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`. [C2]

The template `clause.ensures io` words the clause's kind ("Of the system calls that it made,
once it returns, this holds:") and quotes the body. It does not paraphrase the body: a rule that
rewrote AnTT into English would be a second, untested logic. The definition follows at
`STORY.md:111-120` as the original block, with the names it uses and their ids.

## 5. The evidence line

`STORY.md:377`, section 4:

> Evidence: `verdict/bep.json`, sha256 `6aaa3392c875`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-cat/verdict/bep.json //:cat`, exit 0. [S6]

This is where "proved" comes from: the verdict build of crate `.` (the whole of `cat`) succeeded,
in a captured run whose build event file has that SHA-256. So `main` is proved against C2 at the
grain of its crate (S1). rad2v does not decide this; it reads it.

## 6. The model's sentence, and its limits

With `--llm anthropic`, `STORY.llm.anthropic.md:37` adds, under the template line:

> **model-worded (anthropic, `claude-haiku-4-5`):** Once `main` returns, it exits with status 0 if the input ended and output matches it, or status 1 if a read failed. [C2]

It cites C2, which exists, so the citation check passes, and the lint finds no wording it
forbids. It is still not quite right: `HasFailed` covers a failed read **or write**. The lint
cannot see that (it knows words, not meanings), which is why the original text sits one line
above, and why `STORY.md`, which has no model sentence, is the story of record. Gemini's
reading of the same definition, "Exits defines the relationship between the exit status and the
history of system calls" (`STORY.llm.google.md:136`), is true and says almost nothing.

## 7. A sentence the guards threw out

Gemini's overview of `main` (`STORY.llm.google.md:21`) began with sentences that cited nothing,
such as "It is verified to never panic and operates under strict contracts …". A sentence
without ids is replaced by the template text of the fact it falls back on, and the header of the
file counts it: "3 of 40 were replaced by template text (citation: 3)".

The lint's own regression test is a sentence a model really wrote in P1, about Rattle's
`examples/zlib/sized` `main`, whose contract is only `always io { ⊤ }` and whose behavior is
`may-panic-may-not-end`:

```python
from rad2v import lint
sized = {"name": "main", "behavior": "may-panic-may-not-end", "panics": "may", "status": "verdict",
         "has_io_clause": True, "io": "confined"}
lint.check("This function guarantees that it will always complete its execution without "
           "violating any input or output constraints [C1].", [sized], {"names_files": False})
# [('L1', 'will always complete', 'behavior of main is not `total`')]
```

L1 rejects it: `always io { ⊤ }` promises nothing about ending, and the behavior axis says the
function may not end. The test is `tests/test_story_p2.py`, `Lint.test_p1_probe_entry_1_is_rejected`.

## 8. On screen

Open `examples/stories/cat/index.html` (no server, no network). Choose `main` under
*Crate .*, or step to it in the process strip with Next. The right panel shows four blocks;
in *contract*, C2 has its original text, its reading, and its source line; in *status*, S1 has
its evidence line. Toggle the theme with the button at the top right.
