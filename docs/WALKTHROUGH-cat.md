# Walkthrough: two claims of `cat`, from source to screen

`cat` copies standard input to standard output. Its copy here is
`fixtures/standalone/cat`, one of Rattle's test programs set up as a project of its own. Its
story is in [examples/stories/cat/](../examples/stories/cat/). This page follows two claims
through every stage of the pipeline (Fetch, Process, Pack, Render): "`cat` exits with 0, or
with 1 on failure", which rests on a contract, and "a short write is handled", which rests on
the code. Terms are in [GLOSSARY.md](GLOSSARY.md).

## 1. Fetch: the source

`fixtures/standalone/cat/src/main.rt:41-50`:

```rust
#[never_panics]
fn main() -> u8
    always io { specs.Own specs.Copying io.log }
    ensures io { specs.Exits result (specs.all_calls io.log) }
{
    match copy() {
        Ok(()) => 0,
        Err(_) => 1,
    }
}
```

and `write_all`, `src/main.rt:13-24`:

```rust
/// A write may take only some of the bytes.
fn write_all(mut bytes: &[u8]) -> Result<(), Errno>
    requires io { specs.Behind io.old bytes.now × (length bytes.now ≤ 4096) }
    always io { specs.Own specs.Copying io.log }
    ensures io { elim result [ Ok _ ↦ specs.Behind io.new [] | Err _ ↦ specs.HasFailed io.new ] }
{
    while bytes.len() > 0 {
        let written = io::write(OUTPUT, bytes)?;
        bytes = bytes.split_at(written).1;
    }
    Ok(())
}
```

`Exits` is a definition, `specs/Lib.antt:50-51`:

```antt
abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
```

The captured verdict build of the crate is in the P1 evidence folder (`standalone-cat/verdict/`).

## 2. Process: facts

`rad2v build fixtures/standalone/cat --evidence <P1 evidence>/standalone-cat --out cat.rad2v`
makes, among others, these facts (all in `signals.facts` of
[cat.rad2v](../examples/stories/cat/cat.rad2v)):

| Id | Kind | Template | What |
|---|---|---|---|
| C10 | contract | `clause.ensures io` | the `ensures io` clause above, verbatim, at `src/main.rt:44` |
| D6 | contract | `definition` | `Exits`, verbatim, at `specs/Lib.antt:50` |
| X18 | derived | `control.call` | `main` calls `copy()` once, unguarded, as the scrutinee of `match copy()` |
| X19, X20 | derived | `control.end` | `main` ends with `0` on arm `Ok(())`, and with `1` on arm `Err(_)` (`src/main.rt:47`, `:48`) |
| X21 | derived | `control.only_ends` | `main` has no other end; a call in it may still panic or never return |
| X4 | derived | `control.loop` | `write_all` repeats `while bytes.len() > 0`; it leaves the loop when the condition is false, or by one `?` |
| X2 | derived | `control.call` | `write_all` calls `io::write(OUTPUT, bytes)` in each iteration; `?` ends it with the error |
| V3, V4 | derived | `flow.result`, `flow.assign` | `written` is the result of `io::write`, used in `bytes.split_at(written).1`, which is assigned to `bytes`, the variable of the loop's condition |
| A2 | comment | `comment.item` | the author's "A write may take only some of the bytes." |
| S3, S10 | status | `status.verdict`, `crate_status.success` | the crate's verdict build succeeded, with its evidence line |

The X and V facts come from the **control skeleton** ([rad2v/control.py](../rad2v/control.py)),
a syntactic reading of each body. Conditions and values are quoted as they are in the source:
`count == 0` stays `count == 0`. `OUTPUT` is resolved to `1` because it is a constant
(`src/main.rt:11`); `written` is "known only at run time", because it is.

## 3. Process: the content template

C10's body, `specs.Exits result (specs.all_calls io.log)`, is a bare application, which no
template words by rule. `Exits` is an `abbrev` whose body has a known shape (`⊎` of `×` of `≡`),
so rad2v unfolds it once, substituting the arguments, and words the result with content
templates ([rad2v/antt_words.py](../rad2v/antt_words.py)): `body.or`, `body.both`, `body.eq`.
The feature says so: "(`Exits` unfolded once)". Names it does not unfold (`IsDone`,
`HasFailed`) stay code.

## 4. Pack and Render: the top-down story

`STORY.md`, section 1 ([examples/stories/cat/STORY.md](../examples/stories/cat/STORY.md)):

> :10 It promises: of its system calls, once it returns: either both the result is `0` and `IsDone (specs.all_calls io.log)` holds, or both the result is `1` and `HasFailed (specs.all_calls io.log)` holds (`Exits` unfolded once). [C10, D6, D7]
>
> :19 `main` ends with `0` on arm `Ok(())` of `match copy()`. [X19]
>
> :20 `main` ends with `1` on arm `Err(_)` of `match copy()`. [X20]

The first line is what the contract promises; the next two are what the code does. Both say
0 and 1, from different facts, and both point at them.

The short write:

> :38 Of `write_all`, its author says: "A write may take only some of the bytes." (author's words) [A2]
>
> :39 `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. [X4]
>
> :40 `write_all` calls the library's `io::write(OUTPUT, bytes)` in each iteration of `while bytes.len() > 0`; `?` ends `write_all` with its error (`OUTPUT` is `1` (`src/main.rt:11`)). [X2, V1]
>
> :43 `bytes` is set to `bytes.split_at(written).1`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. [V4]

The author's sentence is labelled as theirs; the three lines after it are the code's own
reading, and they are what backs it: each write drops the bytes it took and the loop goes on
while some are left.

## 5. The evidence line

`STORY.md`, section 3:

> Command: `bazel build … //:cat`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `6aaa3392c875`). [S10]

This is where "proved" comes from: the verdict build of crate `.` (the whole of `cat`) succeeded,
in a captured run whose build event file has that SHA-256. So `main` is proved against C10 at
the grain of its crate (S3, S10). rad2v does not decide this; it reads it.

## 6. A sentence the guards would throw out

No feature of `cat` needed a model: every one is worded by a template or by the author. Where a
model is used, each of its sentences must cite ids that exist and pass the
contradiction lint. The lint's regression test is a sentence a model really wrote in P1, about
Rattle's `examples/zlib/sized` `main`, whose contract is only `always io { ⊤ }` and whose behavior
is `may-panic-may-not-end`:

```python
from rad2v import lint
sized = {"name": "main", "behavior": "may-panic-may-not-end", "panics": "may", "status": "verdict",
         "has_io_clause": True, "io": "confined"}
lint.check("This function guarantees that it will always complete its execution without "
           "violating any input or output constraints [C1].", [sized], {"names_files": False})
# [('L1', 'will always complete', 'behavior of main is not `total`')]
```

The same lint runs over every template sentence of every committed story (`tests/relint.py`):
0 violations.

## 7. On screen

Open [examples/stories/cat/index.html](../examples/stories/cat/index.html) (no server, no
network). Press → twelve times, or click the `io::read` sentence: the top-down diagram lights
`copy`, and the process map shows `copy`'s `loop` as a box with its back edge, the
`let count = io::read(…)` step lit, its `? → Err` exit, the `if count == 0` branch to
`return Ok(())`, and the `write_all(…)?` call. Click a step in the map, and the sentences about
it light up on the left. Click a chip such as `X19` to see the fact: its original text, its
reading and its source line.

![cat in the viewer, light theme](img/cat-light.png)
