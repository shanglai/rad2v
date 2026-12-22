# P6: model prose checked by claim labels

Two samples, both checked the same way: a model labels each sentence with claims from a closed set, and code
compares each claim with the facts (`rad2v/claims.py`). Counts are of sentences; every verdict below is code's.
Raw outputs are in `out/p6/` (not in git). To rerun: `python -m tests.prose stories` and `python -m tests.prose corpus`
(cached answers cost nothing).

## P2's committed stories, re-checked (N2)

Every sentence that each model wrote for the P2 stories, read from git (`fbd38ef`), labelled by the other provider's `fast` model.

| Story / writer | Sentences | Supported | Not established | Contradicted | P2's word lint and citation check |
|---|---|---|---|---|---|
| cat/anthropic (claude-haiku-4-5) | 39 | 19 | 20 | 0 | citation 2 |
| cat/google (gemini-3.1-flash-lite) | 40 | 36 | 4 | 0 | citation 3 |
| vec/anthropic (claude-haiku-4-5) | 48 | 44 | 4 | 0 | 0 |
| vec/google (gemini-3.1-flash-lite) | 48 | 48 | 0 | 0 | 0 |
| zlib-compress/anthropic (claude-haiku-4-5) | 63 | 43 | 20 | 0 | citation 1 |
| zlib-compress/google (gemini-3.1-flash-lite) | 66 | 60 | 6 | 0 | L1 1 |

No sentence is contradicted, so none needed replacing. 42 of the Anthropic writer's 44 not-established sentences failed only on a claim that needs a quotation: the labeller must point at the words of a cited fact that say it, and code looks those words up. When the labeller points at none, or at words that aren't there, the claim is not established even if a person would accept it. So this verdict measures the labeller as much as the writer.

Three sentences of each verdict, chosen with seed 987654 (no contradicted one exists here):

- **supported**, cat/google: The caller must ensure the system state is consistent and the provided bytes do not exceed 4096 in length. [C12]  
  `requires`: C12 says `specs.Behind io.old bytes.now × (length bytes.now ≤ 4096)`
- **supported**, vec/google: This total function returns the current length of the vector. [C7, M4, R16, R17, R18, S6, S15]  
  `terminates`: `impl-Vec-T-len` ends: behavior `total`; `returns`: C7 says `result ≡ length self.now`
- **supported**, vec/google: The function returns 33. [C1]  
  `returns`: C1 says `result ≡ 33`
- **not-established**, cat/anthropic: `Exits` holds when the status is 0 and input ended with output matching it, or status is 1 and a read failed. [D3]  
  `other`: D3 says `status ≡ 0`; `other`: no fact was found that says it; `other`: D3 says `status ≡ 1`; `other`: no fact was found that says it
- **not-established**, zlib-compress/anthropic: `expect` parses a sequence of expected bytes. [D49]  
  `other`: no fact was found that says it
- **not-established**, vec/anthropic: The `ptr-copy_nonoverlapping` function's contract limits it to no side effects. [C30]  
  `does-no-io`: `ptr-copy_nonoverlapping` has a `spec` clause, which may speak of IO; rad2v doesn't read it

## Forty corpus functions

40 of the 343 corpus functions with at least one clause that no template and no comment words, drawn with seed `987654`,
from 29 packages; 49 features. Estimate before the run: 0.0086 USD (Haiku), 0.0644 USD (3.8 Flash).

| Writer | Labelled by | Functions worded | Sentences | Supported | Not established | Contradicted | Word lint |
|---|---|---|---|---|---|---|---|
| anthropic: claude-haiku-5-5 | gemini-3.5-flash-lite | 40 of 40 | 84 | 68 | 14 | 2 | 0 |
| google: gemini-3.8-flash | claude-haiku-5-5 | 2 of 40 | 2 | 2 | 0 | 0 | 0 |
| google-fast: gemini-3.5-flash-lite | claude-haiku-5-5 | 40 of 40 | 52 | 48 | 2 | 2 | 0 |

**The Google writer is a stand-in.** The key is on Google's free tier, which allows 20 requests a day to 3.8 Flash; the
rest were refused (HTTP 429), so only 2 functions have its wording. The full Google sample was worded by the provider's
`fast` model, 3.5 Flash-Lite, instead. It says nothing about 3.8 Flash.

**The contradicted verdicts are false alarms.** All 4 (2 per writer) were read by hand: each sentence is true, and the
labeller misread it. In three it took a clause's *name* or a definition for a call the function makes; in one it read a
name as a claim about IO. The check did not catch a false sentence in this sample, and it is not known that there is none:
the supported ones were not read by hand.

Ten not-supported sentences per writer (all 4 for Flash-Lite), chosen with seed 987654, in full beside the facts they cite:

### claude-haiku-5-5

1. **not-established**, `loose:tests/programs/orders/errors/associated.rt|impl-IndexMut-bool-for-Pointer-T-index_mut`: The `.old` values are those before the call and the `.new` values are those after it. [T77, C5]
   - C5: ``index_mut_gives self.old index result.old result.new self.new``
   - other: not-established, no fact was found that says it
2. **not-established**, `tests/programs/destructors/detached|impl-Drop-for-Baton-drop`: The clause is written as `ensures { dropped self }`. [C1]
   - C1: ``dropped self``
   - other: not-established, no fact was found that says it
3. **not-established**, `tests/programs/destructors/cache|impl-Drop-for-Cache-drop`: `Cache::drop` promises that, if it returns, `dropped self` holds [C1].
   - C1: ``dropped self``
   - guarantees: not-established, no fact was found that says it
4. **not-established**, `tests/programs/vec/app|impl-Clone-for-Node-clone`: The contract of `Node::clone` promises `is_clone self.now result` when it returns, so `result` is a clone of `self.now`. [C1]
   - C1: ``is_clone self.now result``
   - guarantees: supported, C1 says `is_clone self.now result`
   - guarantees: not-established, no fact was found that says it
5. **not-established**, `tests/programs/quadratic/solve|bytes-write_byte`: [C6, D4] The `Moves io.old io.new [] [ byte ]` part means `read` is `[]` and `written` is `[ byte ]`.
   - C6: ``specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]``
   - D4: ``abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0 UnlessStopped none calls _ = IsStopped calls UnlessStopped (some it) _ Holds = Holds it``
   - other: not-established, no fact was found that says it
6. **not-established**, `tests/programs/keyed/channel|impl-Receiver-T-K-receive`: The promise is stated in terms of `self.old` and `result`. [C5]
   - C5: ``K-Stream.allows self.old result``
   - other: not-established, no fact was found that says it
7. **not-established**, `tests/programs/quadratic/solve|bytes-write_byte`: [D3] `all is_standard` after must equal `all is_standard` before. [D3]
   - D3: ``pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written pub nothing_else : all is_standard after ≡ all is_standard before``
   - guarantees: not-established, no fact was found that says it
8. **contradicted**, `tests/programs/assembly/floats|f64_in_avx512`: The `for` clause is named `x86-64-v4+vbmi2+vnni+vpopcntdq` and reads `specs.in_avx512 width64`. [C8]
   - C8: ``specs.in_avx512 width64``
   - other: not-established, no fact was found that says it
   - does-io: contradicted, `f64_in_avx512` is confined and has no clause about IO
9. **not-established**, `tests/programs/assembly/floats|f64_in_avx512`: `in_avx512` is defined at `tests/programs/assembly/floats/specs/Lib.antt:90` as a function from `Width` to `Body`. [D2]
   - D2: ``abbrev pub in_avx512 : Width → Body in_avx512 w = body ( set_operands w 0 ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ]) ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1 ∷ mix) ++ tried wide (arithmetic w) ++ wide (vextract 5 4) ∷ mix_vector 4 ++ mix_vector 5)``
   - other: not-established, no fact was found that says it
10. **not-established**, `examples/ray_tracer/lanes|set-impl-Iterator-for-Set-next`: Here `self.old` and `self.new` are the values before and after the call, and `result` is the return value [C54].
   - C54: ``next_gives self.old result self.new``
   - other: not-established, no fact was found that says it
   - other: not-established, no fact was found that says it

### gemini-3.5-flash-lite

1. **contradicted**, `tests/programs/allowing/machine_code|same`: The `for` clause named `x86-64-v3` uses `specs.copy` [C2].
   - C2: ``specs.copy``
   - calls: contradicted, no call to `specs.copy` in `same`
2. **not-established**, `tests/programs/triples/marks/conditions|size_of`: It is total if `bounds-end call` and `0 < count` [C2].
   - C2: ``λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures``
   - terminates: not-established, `size_of` has no `total_if` clause
   - requires: supported, C2 says `bounds-end call × (0 < count)`
3. **not-established**, `tests/programs/assembly/floats|f64_in_avx512`: The `for` clause named `x86-64-v4+vbmi2+vnni+vpopcntdq` is `specs.in_avx512 width64` [C8]. `in_avx512` is defined as `Width → Body` as `in_avx512 w = body (...)` using `set_operands`, `each`, `vcmp`, `kmovq_out`, `tried`, `arithmetic`, `vextract`, and `mix_vector` [D2].
   - C8: ``specs.in_avx512 width64``
   - D2: ``abbrev pub in_avx512 : Width → Body in_avx512 w = body ( set_operands w 0 ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ]) ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1 ∷ mix) ++ tried wide (arithmetic w) ++ wide (vextract 5 4) ∷ mix_vector 4 ++ mix_vector 5)``
   - other: supported, C8 says `specs.in_avx512 width64`
   - other: supported, D2 says `abbrev pub in_avx512 : Width → Body in_avx512 w = body ( set_operands w 0 ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ]) ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
   - calls: not-established, rad2v has no control skeleton for it
4. **contradicted**, `tests/programs/writers|greet_twice`: Before each call named `twice`, the caller must ensure `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)` [C7].
   - C7: ``W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)``
   - requires: supported, C7 says `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)`
   - calls: contradicted, no call to `twice` in `greet_twice`
