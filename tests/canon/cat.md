# Canonical statements: standalone `cat`

Written on 2026-12-21, before any P2 story was generated. The six statements are the steering
session's (P2 prompt, "Where the project stands"). The source column says where the authors
themselves say it, quoted verbatim, so a reader can check the statement against their words.
Project: `fixtures/standalone/cat` (a copy of Rattle's `tests/programs/cat`, Rattle at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`).

| # | Canonical statement | Where the authors say it (verbatim) |
|---|---|---|
| S1 | Copies its input to its output | `src/main.rt:4`: "Copies its input to its output." |
| S2 | The output is a prefix of the input, at most one buffer (4096 bytes) behind | `specs/Lib.antt:25`: "The output is a prefix of the input, and at most one buffer behind." (`Copying`, with `length waiting ≤ 4096` at `specs/Lib.antt:28`) |
| S3 | A short write is handled (a write may take only some of the bytes) | `src/main.rt:13`: "A write may take only some of the bytes." Rattle's `tests/programs/README.md:18`, must not prove: "Ignoring a short write" |
| S4 | The run may never end | `src/main.rt:4`: "The input may never end." `tests/programs/README.md:18`: "A contract about IO, for a run that may never end" |
| S5 | It never panics | No sentence; the mark `#![never_panics]` at `src/main.rt:6` |
| S6 | It exits with status 0, or 1 on failure | No sentence; `Exits` at `specs/Lib.antt:51`: `((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)` |

## P1 (from the P2 prompt, steering's reading)

| # | In the P1 skeleton | In the P1 summaries |
|---|---|---|
| S1 | No (inferred from names) | Both; one called it a "file copying utility" |
| S2 | No | Neither |
| S3 | No | Neither |
| S4 | Yes | Neither |
| S5 | Implied only | Neither |
| S6 | Partly | One, loosely |

## P2 (filled after Parts A and B; evidence only, steering and the owner judge)

Legend: **yes** the statement is there; **partial** only part of it, or only as quoted original
text that no sentence words; **no** absent. "Skeleton" is the fact in `story.json`; line numbers
are in `examples/stories/cat/`. A model column counts a line only if it is the model's own
sentence (marked model-worded); the model stories also repeat every template line, at the
line given in brackets. [V: lines read from the committed files]

| # | Skeleton (fact ids) | `STORY.md` | `STORY.llm.anthropic.md` (Haiku 4.5) | `STORY.llm.google.md` (Gemini 3.1 Flash-Lite) |
|---|---|---|---|---|
| S1 | **yes** A2 (`//!` comment) | **yes** :11 (author's words) | template only [:11]; the overview sentence that said it was uncited and replaced | template only [:11]; overview sentence uncited and replaced |
| S2 | **yes** A4 (comment on `Copying`), D1 (`Copying`, `≤ 4096`), C1 | **yes** :67 comment, :64 definition | **yes** :31 "the output is a prefix of the input, at most one buffer behind" | **partial** :75 "lags behind the input, with a maximum buffer size of 4096" (no "prefix"); template [:77] has it |
| S3 | **partial** A11 (`///` on `write_all`); the loop that handles it is not a fact | **partial** :327 (author's words only) | **partial** template only [:383] | **partial** template only [:383] |
| S4 | **yes** A2 + R5 (`may-not-end`) | **yes** :11, :37 | **yes** template [:11, :43]; no model sentence says it | **yes** template [:11, :43]; no model sentence says it |
| S5 | **yes** M1 (`#![never_panics]`), M2, R5 | **yes** :23, :25 | **yes** template [:25, :27] | **yes** template [:25, :27] |
| S6 | **yes** C2 + D3 (`Exits`) | **partial** :31 clause and :117 `Exits` as original text; no sentence words 0/1 | **partial** :37 "status 0 if the input ended … or status 1 if a read failed": `HasFailed` is a failed read **or write**, so the sentence narrows it | **partial** :136 "defines the relationship between the exit status and the history" (no 0/1) |

K2 count: 6 of 6 statements have a fact with an id in the skeleton (S3 only as the author's comment). [V]

Beside P1: S1 is now the author's own words instead of a name guess; S2 and S3 were absent and are
now facts (S2 worded by a template and by Haiku; S3 only quoted); S6 went from "partly" to a
clause plus its definition, still not worded by a template.


## P3 (filled after the P3 stories were generated; evidence only, steering and the owner judge)

Same legend. "Skeleton" is now the viz file `examples/stories/cat/cat.rad2v` (facts and
control skeleton); line numbers are in `examples/stories/cat/STORY.md`, section 1 (the top-down
story, lines 5–49). No feature of `cat` needed a model (0 model slots), so both model stories
repeat `STORY.md`'s lines with no model sentence. [V: lines read from the committed files]

| # | Skeleton (fact ids) | `STORY.md` top-down | Model stories |
|---|---|---|---|
| S1 | **yes** A1 (`//!`) | **yes** :7 (author's words) | same as `STORY.md` |
| S2 | **yes** C9 + A3 (comment on `Copying`), D2, D3; `length bytes.now ≤ 4096` in C2 | **yes** :9 (author's words on `Copying`), :46 (`length bytes.now` is at most `4096`) | same |
| S3 | **yes** X4 (loop `while bytes.len() > 0`), X2 (`io::write(OUTPUT, bytes)` with `?`), V3, V4 (`bytes` set to `bytes.split_at(written).1`, in the loop's condition); A2 (author) | **yes** :38 author's words, then :39, :40, :42, :43: the loop runs while bytes are left and each turn drops the `written` bytes that one write took. This is T7. | same |
| S4 | **yes** A1, R19 (`may-not-end`), X12 (`loop` with no condition) | **yes** :7, :11, :26 | same |
| S5 | **yes** M1 (`#![never_panics]`), R19 | **yes** :11, :22 | same |
| S6 | **yes** C10 + D6, D7 (`Exits` unfolded once); X19, X20 (`main`'s two ends) | **yes** :10 (result `0` and `IsDone`, or `1` and `HasFailed`), :19, :20 (`main` ends with `0` on `Ok(())`, `1` on `Err(_)`) | same |

The twelve control facts of the P3 prompt, each at its line of `STORY.md` (all [V]):

| T | Statement | Line | Fact ids |
|---|---|---|---|
| T1 | `main` calls `copy` once, unguarded, as a match scrutinee | :18 | X18 |
| T2 | `main` ends with 0 on `Ok(())`, 1 on `Err(_)` | :19, :20, :21 | X19, X20, X21 |
| T3 | `copy`'s loop has no condition; it exits by `return` and two `?` | :26 | X12 |
| T4 | each iteration calls `io::read(INPUT, &mut buffer)` with `?` | :27 | X9 |
| T5 | it returns `Ok(())` when `count == 0` | :30 | X14 |
| T6 | otherwise it calls `write_all(buffer.split_at(count).0)` with `?` | :31 | X11 |
| T7 | `write_all` loops `while bytes.len() > 0`, calls `io::write(OUTPUT, bytes)` with `?`, then `bytes = bytes.split_at(written).1` | :39, :40, :43 | X4, X2, V4 |
| T8 | `write_all` ends `Ok(())` after the loop | :44 | X6 |
| T9 | `copy` has no other end | :32 | X16 |
| T10 | `INPUT` = 0, `OUTPUT` = 1, `buffer` = `[0; 4096]` | :27, :40, :25 | V6, V1, V7 |
| T11 | `count` is the result of `io::read`, used in `count == 0` and `buffer.split_at(count).0` | :29 | V8 |
| T12 | `written` is the result of `io::write`, used in `bytes.split_at(written).1`, assigned back to `bytes`, the loop's condition variable | :42, :43 | V3, V4 |

Beside P2: S3 moved from **partial** (the author's comment only) to **yes**, resting on T7; S6
moved from **partial** to **yes** (a content template words `Exits` once unfolded, and `main`'s
ends say 0 and 1 from the code).
