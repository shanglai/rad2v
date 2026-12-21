# Canonical statements: standalone `vec`

Written on 2026-12-21, before any P2 story was generated, only from text the authors wrote:
the row of Rattle's `tests/programs/README.md`, its "What the claims don't say" list, and doc
comments and `--` comments of the sources. `vec` has no README of its own. Quoted verbatim.
Project: `fixtures/standalone/vec` (Rattle's `tests/programs/vec`; `vec/src/lib.rt` comes from
the Rustonomicon, see `fixtures/standalone/NOTICE`). Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
`README` below means Rattle's `tests/programs/README.md`.

| # | Statement (verbatim) | Source |
|---|---|---|
| V1 | "Exits with" 33 | `README:11`, column "Exits with" |
| V2 | "Unsafe code, generics compiled once, a returned `&mut`, and termination across crates" | `README:11`, column "What it shows" |
| V3 | Must not prove: "Keeping the old buffer after growing" | `README:11`, column "Must not prove" |
| V4 | "A growable array. A contract sees it as the list of its elements." | `vec/src/lib.rt:4` (`//!`) |
| V5 | "The vector gets back whatever the caller leaves behind the reference." | `vec/src/lib.rt:76` (`///`) |
| V6 | "It terminates if cloning each element does." | `vec/src/lib.rt:87` (`///`) |
| V7 | "It terminates if dropping each element does." | `vec/src/lib.rt:108` (`///`) |
| V8 | "`Node::clone` and `Vec::clone` call each other, though `Vec` was compiled and proved first." | `app/src/main.rt:4` (`//!`) |
| V9 | "Writing to the copy leaves the original as it was." | `app/src/main.rt:65` (a plain `//` comment inside `main`) |
| V10 | "A vector owns one allocation, which has its elements and then room for more." | `vec/specs/Buffer.antt:4` (`--`) |
| V11 | "A freed block, and the block after a `Vec`'s, are still memory in MIR. Only the contracts rule out a use after free or a heap buffer overflow." | `README:111` |
| V12 | "A claim with no `io` clause is about one status, and a `main` that just returns it would do. What `Vec`'s methods ... do ... are only in contracts." | `README:102` |

## P2 (filled after Parts A and B; evidence only, steering and the owner judge)

Legend as in `tests/canon/cat.md`. Lines in `examples/stories/vec/`. The standalone copy has no
README (the README statements V1–V3, V11, V12 are in Rattle's `tests/programs/README.md`, which is
not part of the project folder), so rad2v cannot find them; that is by design of scope. [V]

| # | Skeleton | `STORY.md` | Haiku 4.5 | Gemini 3.1 Flash-Lite |
|---|---|---|---|---|
| V1 | **yes** C1 `result ≡ 33` | **yes** :33 (clause text) | **yes** :37 "the result equals 33"; overview :29 | **yes** :37 "The function returns 33"; overview :29 |
| V2 | no (README) | no | no | no |
| V3 | no (README) | no | no | no |
| V4 | **yes** A5 | **yes** :17 | template [:17] | template [:17] |
| V5 | **yes** A6 | **yes** :63 | template [:75] | template [:75] |
| V6 | **yes** A7 (on the `impl`), C15 `total_if` | **yes** :187 | **yes** :233 "ends if cloning each element ends" | **yes** :233 |
| V7 | **yes** A8, C17 | **yes** :209 | **yes** :259 | **yes** :259 |
| V8 | **yes** A2 | **yes** :11 | template [:11] | template [:11] |
| V9 | no (a plain `//` comment inside a body; rad2v reads only `//!` and `///`) | no | no | no |
| V10 | **yes** A3 | **yes** :13 | template [:13] | template [:13] |
| V11 | no (README) | no | no | no |
| V12 | no (README) | no | no | no |

V6 and V7 were missing from the first P2 run: the `///` sits on the `impl` block, and the two
trait methods are no entry point and no process step. Both were fixed this session (an `impl`'s
comment covers its functions; a "Functions no entry point reaches" part in section 2). [V]


## P3 (filled after the P3 stories were generated; evidence only, steering and the owner judge)

Same legend. Lines in `examples/stories/vec/`. The project still has no README, so V2, V3, V11
and V12 stay out of reach by scope. Five clauses had no template, comment or unfolding (model
slots); the model columns count only those model-worded table rows. [V]

| # | Skeleton (viz file) | `STORY.md` | Haiku 4.5 | Gemini 3.1 Flash-Lite |
|---|---|---|---|---|
| V1 | **yes** C5 `result ≡ 33`; X26 `main` ends with `tree.sum() + copy.sum()` | **yes** :9 (top-down: the result is `33`), :37 | template [:9] | template [:9] |
| V2 | no (README) | no | no | no |
| V3 | no (README) | no | no | no |
| V4 | **yes** A2 (`//!`) | **yes** :7 (top-down, author's words) | template [:7] | template [:7] |
| V5 | **yes** A3 (`///` on `at_mut`) | **yes** :63 (top-down), :274 | template [:63] | template [:63] |
| V6 | **yes** A4 (`///` on the `impl`), C16 `total_if` | **yes** :512 (author's words); the clause itself is original text at :529 | **yes** :529 "ends if for every element `x` in `self.now`, cloning `x` in this call ends" | **yes** :529 "is total if `T-Clone.clone-total_if` holds for every element" |
| V7 | **yes** A5, C18 | **yes** :561; clause original at :578 | **yes** :578 | **yes** :578 |
| V8 | **yes** A1 | **yes** :7 (top-down) | template [:7] | template [:7] |
| V9 | no (a plain `//` comment inside a body: left unread, steering decision) | no | no | no |
| V10 | **yes** A7 (`--` at the top of `vec/specs/Buffer.antt`) | **yes** :684 (Appendix A, the authors' other notes) | template [:684] | template [:684] |
| V11 | no (README) | no | no | no |
| V12 | no (README) | no | no | no |

Beside P2: the same eight statements are reached (V10 moved from section 1 to Appendix A: the
top-down story keeps only the first two description lines). V1 is now also said by the code's
end (X26). V6 and V7's clauses got a model wording, labelled, beside the original.
