# Canonical statements: `examples/exprc`

Written on 2026-12-26, before any story of this workspace was generated (P7, Part E). Every
statement comes from the authors' own text only, the README and the comments, quoted verbatim
with file and line, so a reader can check it against their words. Rattle is read at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`; paths are under `rattle/examples/exprc/`.

| # | Canonical statement | Where the authors say it (verbatim) |
|---|---|---|
| S1 | It is a compiler from a small expression language to x86 Linux executables | `README.md:3`: "a compiler from a small expression language to x86 Linux executables"; `src/lib.rt:4`: "A compiler from expressions to Linux programs for x86." |
| S2 | The program it generates computes the expression's value and prints it | `README.md:3`: "the generated executable computes the value of the expression and prints it" |
| S3 | The meaning of the language is an interpreter written in Rattle | `README.md:13`: "We define the semantics of the language with an interpreter" |
| S4 | The theorem is the contract of `compile`: the generated file prints what the interpreter returns | `README.md:35`: "It states that the generated file prints exactly what the interpreter returns."; `src/lib.rt:6`: "The theorem is the contract of `compile`." |
| S5 | `compile` ends and never panics | `README.md:35`: "The crate is marked `#![total]`, so `compile` is additionally proven to terminate and to never panic." |
| S6 | `compile` is made of `evaluate` and `link` | `README.md:106`: "The theorem follows by composing the two." |
| S7 | The command-line program reads an expression and writes an executable | `cli/src/main.rt:4`: "Reads an expression, and writes an executable." |
| S8 | The command-line program is proved memory-safe, and nothing about what it does | `README.md:134`: "is proven memory-safe, but has no functional contracts"; `cli/src/main.rt:4`: "This crate is proved safe, and has no contracts." |

## P7 (filled after the build; evidence only, steering and the owner judge)

Legend: **yes** the statement is there; **partial** only part of it, or only as quoted original text; **no** absent.
"First view" is what shows before any fold is opened; "folded" is one fold down, in the crate's own story. Line
numbers are in `examples/stories/exprc/STORY.md`. [V: lines read from the committed file]

| # | Facts | First view | Folded |
|---|---|---|---|
| S1 | A9 (README), A7 | **yes** :7, :14 | |
| S2 | C24, A18 | **partial** :21 "every fair run prints the text"; that the text is the expression's value is not said there | **partial** :271 the same words |
| S3 | A17, C23, F of `interpret` | **no** | **partial** :551, :553 "What a compiled program should print."; that it defines the language's meaning is not said |
| S4 | A7, C24, D23 | **yes** :14 "The theorem is the contract of `compile`"; **partial** on what it says, :21 | the link from `Prints` to `twin.interpret` is only in the original clause |
| S5 | M1, R207, R208 | **no** | **yes** :278 "`compile` never panics, ends" |
| S6 | X174, X175 | **no** | **partial** :272 "is made of `evaluate::evaluate`, `link::link`"; that the theorem is their composition is not said |
| S7 | A1 | **yes** :13 | |
| S8 | A1 | **yes** :13 "This crate is proved safe, and has no contracts." | :42 "may panic, may not end, its IO is unconfined" |

## P8a (filled after the build; evidence only, steering and the owner judge)

Same legend. Line numbers are in `examples/stories/exprc/STORY.md` as committed by P8a. [V: lines read from the committed file]

| # | Facts | First view | P7's first view |
|---|---|---|---|
| S1 | A9 (README), A7 | **yes** :7, :16 | yes |
| S2 | C24, D24, A23, D23, D26, A24, D13, C22 | **yes** :25 "every fair run prints the text", with `text` = `twin.interpret expr`; :27 `interpret e` is `line (eval e)`: "The number, and a line feed.", and `eval` is what `expr::Expr::eval` returns | partial |
| S3 | D23, F20, C23, A17 | **partial** :27 `twin.interpret` is what the function `interpret` returns, "What a compiled program should print."; the README's heading "The Top-Level Theorem" is listed with its line (:9); that the interpreter defines the language's meaning is not said | no |
| S4 | A7, C24, D24, D23, F20 | **yes** :16 "The theorem is the contract of `compile`"; :25 the program prints `twin.interpret expr`; :27 which is what `interpret` returns | partial |
| S5 | R207, R208 | **yes** :28 "ends on every run, and never panics" | no |
| S6 | X174, X175 | **partial** :28 "It is made of `evaluate::evaluate`, `link::link`"; that the theorem is their composition is not said | no |
| S7 | A1 | **yes** :15 | yes |
| S8 | A1 | **yes** :15 | yes |

## P8b (filled after the build; evidence only, steering and the owner judge)

Same legend. P8b quotes each README section whole under a fold and folds the unfolded formula of `Prints`, so the lines moved.
Line numbers are in `examples/stories/exprc/STORY.md` as committed by P8b. [V: lines read from the committed file]

| # | First view | One fold down | P8a's first view |
|---|---|---|---|
| S1 | **yes** :7, :187 | | yes |
| S2 | **yes** :196, :205 | the formula :201 | yes |
| S3 | **partial** :205 | **yes** :15 the README's own words, "We define the semantics of the language with an interpreter" | partial |
| S4 | **yes** :187, :196, :205 | **yes** :12 "The Top-Level Theorem", quoted whole | yes |
| S5 | **yes** :206 | | yes |
| S6 | **partial** :206 | **yes** :140 "The theorem follows by composing the two." | partial |
| S7 | **yes** :186 | | yes |
| S8 | **yes** :186 | **yes** :176 "proven memory-safe, but has no functional contracts" | yes |
