# Canonical statements: `examples/zlib`

Written on 2026-12-26, before any story of this workspace was generated (P7, Part D). Every
statement comes from the authors' own text only, the README and the comments, quoted verbatim
with file and line, so a reader can check it against their words. Rattle is read at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`; paths are under `rattle/examples/zlib/`.

| # | Canonical statement | Where the authors say it (verbatim) |
|---|---|---|
| S1 | It is a compressor and decompressor for the zlib format, written in Rattle and proved down to the executable | `README.md:3`: "implementing a compressor and decompressor for the `zlib` format (RFC 1950 and 1951) in Rattle and proven correct down to the x86 executable" |
| S2 | There are three implementations, and all prove the same theorem | `README.md:3`: "We provide three implementations of the compressor and decompressor that all prove the same theorem" |
| S3 | Which implementation is used is a choice in the build file; `faster` is one of them | `README.md:162`: "swapping implementations is a choice in [`BUILD.bazel`](BUILD.bazel), and no proof above them changes"; `variants/faster/src/lib.rt:4`: "A faster algorithm, all in Rattle." |
| S4 | Correctness is measured against a small, slow reference decoder | `README.md:12`: "implementing a compact and slow reference decoder"; `format/src/lib.rt:4`: "The zlib format, defined by a slow decoder, `decode`." |
| S5 | The theorem is the contracts of `compress` and `decompress` in crate `zip` | `README.md:49`: "The correctness theorem is then the contracts of `compress` and `decompress` in [`zip/src/lib.rt`](zip/src/lib.rt)." |
| S6 | What `compress` writes, the reference decodes to the input | `README.md:49`: "`compress` writes a stream that the reference decodes to the input." |
| S7 | In `zip`, both functions end and never panic | `README.md:49`: "The crate is marked `#![total]`, so both functions are additionally proven to terminate and to never panic." |
| S8 | The programs `compress` and `decompress` go from standard input to standard output, and exit with 0, or 1 when a read or a write fails | `compress/src/main.rt:4`: "from standard input to standard output"; `compress/src/main.rt:5`: "It exits with 0, or with 1 if a read or a write fails." |
| S9 | `decompress` exits with 2 on an invalid stream | `decompress/src/main.rt:5`: "or with 2 if the stream is invalid" |
| S10 | The programs are not claimed to end | `README.md:278`: "We do not claim that the programs terminate, since a read or write may block forever." |
| S11 | That the reference matches the format used in practice is not proved, only tested | `README.md:282`: "That the reference matches the format used in practice cannot be proven, so we [test it against zlib]" |
| S12 | Crate `lemmas` holds lemmas only, no code | `lemmas/src/lib.rt:4`: "It has no code." |

## P7 (filled after the build; evidence only, steering and the owner judge)

Legend: **yes** the statement is there; **partial** only part of it, or only as quoted original text; **no** absent.
"First view" is what shows before any fold is opened; "folded" is one fold down, in the crate's own story. Line
numbers are in `examples/stories/zlib/STORY.md`. [V: lines read from the committed file]

| # | Facts | First view | Folded or elsewhere |
|---|---|---|---|
| S1 | A54 (README) | **yes** :7 | |
| S2 | A50, A51, A52 | **partial** :20, :21, :22 the three variants, each in its author's words; that all prove the same theorem is not said | |
| S3 | A51, R2341 | **partial** :21 "A faster algorithm, all in Rattle."; the choice is not said there | **yes** :20347 the alias, its 5 choices and the default (Where to look) |
| S4 | A37 | **yes** :25 "defined by a slow decoder, `decode`" | |
| S5 | C652, C653, C655 | **partial** the contracts are quoted under "What the programs call in other crates", but not called the theorem | |
| S6 | C652 | **yes** :44 `twin.decode (take result out.new)` is `Some data.now` (in symbols) | :371 |
| S7 | M53, R2308, R2319 | **no** | **yes** :389, :435 |
| S8 | A22, V737 | **yes** `compress`; for `decompress` see S9 | :115 `CALL_FAILED`, which is `1` (:5769) |
| S9 | A23 | **yes** "with 2 if the stream is invalid" | :161 |
| S10 | R940, R964 | **yes** "It may never end." for both programs; the reason (a read or a write may block) is not said | :123, :167 |
| S11 | none | **no** the first README paragraph is quoted, not its limits | **no** |
| S12 | A46 | **yes** :26 | |

## P8a (filled after the build; evidence only, steering and the owner judge)

Same legend. Line numbers are in the `STORY.md` that `README.md`'s command writes from the committed `zlib.rad2v` (P8a took
that file out of git); the page's Story tab shows the same sentences in the same order. [V: lines read from that file]

One correction to P7's table: S3 said "its 5 choices". The build file lists 3 (`BUILD.bazel:27`); rad2v had said five.
The sentence now says 3.

| # | Facts | First view | P7's first view |
|---|---|---|---|
| S1 | A54 (README) | **yes** :7 | yes |
| S2 | R2337, C641 to C649, D9, D29, D149 | **yes, as a fact about the contracts** :14 "These 3 crates state the same contract": the same clauses, word for word, over the same definitions, which it names. The authors' phrase "the same theorem" is not used | partial |
| S3 | R2336, K7, K8, K9 | **yes** :13 the name, the build file's line, its 3 choices, the default `variants/faster`, "and that is the one in this story" | partial |
| S4 | A37 | **yes** :29 "defined by a slow decoder, `decode`" | yes |
| S5 | C653 to C656 | **partial** :51 to :61 the contracts of `compress` and `decompress` in `zip`, with what `twin.decode` is; :9 the README's heading "The Top-Level Theorem" with its line; no sentence calls these contracts the theorem | partial |
| S6 | C653, D97, F261, C514 | **yes** :51, :52 `twin.decode (take result out.new)` is `Some data.now`, and `twin.decode` is what `zlib::decode` returns (partly in symbols) | yes |
| S7 | R2308, R2309, R2319, R2320 | **yes** :56, :61 "ends on every run, and never panics" | no |
| S8 | A22 | **yes** :19 | yes |
| S9 | A23 | **yes** :20 | yes |
| S10 | R940, R964 | **yes** :40, :41 "It may never end." for both programs; the reason is not said | yes |
| S11 | R2333 | **partial** :9 only the heading "What is Trusted", with its line in the README; what it says is not repeated | no |
| S12 | A46 | **yes** :30 | yes |

## P8b (filled after the build; evidence only, steering and the owner judge)

Same legend. P8b quotes each README section whole under a fold, so the lines moved. Line numbers are in the `STORY.md` that
`README.md`'s command writes from the committed `zlib.rad2v`. [V: lines read from that file]

| # | First view | One fold down | P8a's first view |
|---|---|---|---|
| S1 | **yes** :7 | | yes |
| S2 | **yes, as a fact about the contracts** :374; `README.md:3`'s "all prove the same theorem" is in the first paragraph, which :7 quotes only in part | | yes, as a fact |
| S3 | **yes** :373 | **yes** :178 the README | yes |
| S4 | **yes** :389 | | yes |
| S5 | **partial** :411 to :421 | **yes** :56 "The correctness theorem is then the contracts of `compress` and `decompress`" | partial |
| S6 | **yes** :411, :412 | :56 | yes |
| S7 | **yes** :416, :421 | :56 | yes |
| S8 | **yes** :379 | | yes |
| S9 | **yes** :380 | | yes |
| S10 | **yes** :400, :401; the reason is not said there | **yes** :339 "since a read or write may block forever" | yes |
| S11 | **partial** :345 the heading "What is Trusted" | **yes** :352 "That the reference matches the format used in practice cannot be proven" | partial |
| S12 | **yes** :390 | | yes |
