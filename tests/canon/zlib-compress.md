# Canonical statements: zlib `compress` (`examples/zlib/compress`)

Chosen crate: `examples/zlib/compress`, the smallest zlib crate (43 lines of `.rt`) with both a
`specs/` folder and a mention in `examples/zlib/README.md` (lines 7, 264, 282); it is a program,
so its story has an entry point. `common` (280 lines) is a library with no entry point.
Written on 2026-12-21, before any P2 story was generated, only from text the authors wrote,
quoted verbatim. `README` means `examples/zlib/README.md`. Rattle at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`.

| # | Statement (verbatim) | Source |
|---|---|---|
| Z1 | "`compress [0..10]`, from standard input to standard output." | `compress/src/main.rt:4` (`//!`) |
| Z2 | "It exits with 0, or with 1 if a read or a write fails." | `compress/src/main.rt:5` (`//!`) |
| Z3 | "It may abort when memory runs out." | `compress/src/main.rt:5` (`//!`) |
| Z4 | "It is 6 unless the first argument is another." (the level) | `compress/src/main.rt:34` (`///` on `level`) |
| Z5 | "What `zip::compress` ensures of the bytes that it writes." (`Compresses`) | `compress/specs/Lib.antt:11` (`--`) |
| Z6 | "`compress` writes a stream that the reference decodes to the input." | `README:49` |
| Z7 | "The first n bytes of `out` are such a stream, which is no longer than stored blocks." | `README:96` (a `--` line quoted in the README) |
| Z8 | "the command-line programs state their contracts over the system calls they make" | `README:264` |
| Z9 | "`OnCourse` holds at every point of an execution, even one that fails or aborts, and `Exits` holds when the program returns." | `README:278` |
| Z10 | "We do not claim that the programs terminate, since a read or write may block forever." | `README:278` |

## P2 (filled after Parts A and B; evidence only, steering and the owner judge)

Legend as in `tests/canon/cat.md`. Lines in `examples/stories/zlib-compress/`. README
paragraphs are kept when they are the first or name a crate, up to 12, each cut to its first
sentences (at most 320 characters); Z7, Z9 and Z10 fall outside that cut. [V]

| # | Skeleton | `STORY.md` | Haiku 4.5 | Gemini 3.1 Flash-Lite |
|---|---|---|---|---|
| Z1 | **yes** A6 | **yes** :17 | template [:17] | template [:17] |
| Z2 | **yes** A6, C2 (`Exits`) | **yes** :17 (author's words) | **yes** :41 "exited with 0; otherwise it exited with 1" | **partial** :41 "if the result is 0, the input stream satisfies `Compresses`" (no 1) |
| Z3 | **yes** A6 | **yes** :17 | template [:17] | template [:17] |
| Z4 | **yes** A28 (`///` on `level`) | **yes** :750 | template [:872] | template [:872] |
| Z5 | **yes** A21, D3 | **yes** :346 | **yes** :394 "decodes to the input, fits within the stored size, and starts with byte 0x78" | **yes** :394 |
| Z6 | **yes** A2 (README) | **yes** :9 | template [:9] | template [:9] |
| Z7 | no | no | no | no |
| Z8 | **yes** A4 (README) | **yes** :13 | template [:13] | template [:13] |
| Z9 | **partial** C1 (`OnCourse` after each call) and C2 (`Exits`) are facts; the README sentence is not | **partial** :31 clause text | **yes** :35 "After each system call … either wrote nothing yet or read all input and wrote the start of a correct compressed stream" | **partial** :35 "must satisfy the `OnCourse` condition" |
| Z10 | **partial** R4: `main`'s behavior is `may-not-end` | **partial** (behavior line, not the README sentence) | **partial** template only | **partial** :27 overview "it may run indefinitely" |


## P3 (filled after the P3 stories were generated; evidence only, steering and the owner judge)

Same legend. Lines in `examples/stories/zlib-compress/`. No feature of `compress` needed a model
(0 model slots), so both model stories repeat `STORY.md`'s lines. The crate's own `//!` lines
now come before the README in the top-down story. [V]

| # | Skeleton (viz file) | `STORY.md` | Model stories |
|---|---|---|---|
| Z1 | **yes** A1 (`//!`) | **yes** :7 (top-down, author's words) | same |
| Z2 | **yes** A1, C4 + A8 (`Exits`); X5, X6 (`main` ends with `cli::CALL_FAILED` when `cli::read_input()` does not match `Some(input)`, else with `cli::write_output(…)`) | **yes** :7, :10; the ends at :20, :25 | same |
| Z3 | **yes** A1 | **yes** :7 | same |
| Z4 | **yes** A9 (`///` on `level`); X20–X22 (`level` ends with `digit - b'0'`, `10` or `6`, one per arm) | **yes** :29 (author's words), the ends at :33, :34, :35 | same |
| Z5 | **yes** A22 + D4 (`Compresses`); C5 on `encode` | **yes** :446 (author's comment), :45 (`encode` guarantees `twin.decode result` is `some input.now`, `Compresses` unfolded once) | same |
| Z6 | **yes** A3 (README) | **yes** :217 (Appendix A) | same |
| Z7 | no | no | no |
| Z8 | **yes** A5 (README) | **yes** :221 (Appendix A) | same |
| Z9 | **partial** C3 + A7 (`OnCourse`, after each call) and C4 + A8 (`Exits`) are facts; the README sentence is not | **partial** :9, :10 in the authors' words on the definitions | same |
| Z10 | **partial** M1, R7: `main`'s behavior is `may-not-end` | **partial** :11 ("it may run forever"), not the README sentence | same |

Beside P2: Z1–Z4 moved up into the top-down story; Z2 and Z4 are now also read from the code
(the ends of `main` and `level`); Z5 is worded by content templates once unfolded.
