# The story of `compress`

Written by rad2v 0.1.0 from facts alone: templates word each fact, and no language model was used. Crates: `examples/zlib/compress`. Every sentence ends with the ids of the facts it words; the [fact index](#fact-index) and `story.json` list them, and `index.html` shows the same facts. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. What this is

The README says: "This example performs the [lean-zip experiment](https://leodemoura.github.io/static/etaps2026/#/1) in Rattle, implementing a compressor and decompressor for the `zlib` format (RFC 1950 and 1951) in Rattle and proven correct down to the x86 executable. …" [A1]

The README says: "The correctness theorem is then the contracts of `compress` and `decompress` in [`zip/src/lib.rt`](zip/src/lib.rt). As in zlib, both write into a buffer provided by the caller. `compress` writes a stream that the reference decodes to the input. …" [A2]

The README says: "Having defined the top-level theorem, we provide three implementations that all satisfy it, ordered below from the most direct to the most optimized. …" [A3]

The README says: "Finally, the command-line programs state their contracts over the system calls they make, and the Rattle compiler carries the contract of `main` down to the executable running on our x86 model. …" [A4]

The README says: "To believe the theorem, a reader needs to read [`zip/src/lib.rt`](zip/src/lib.rt) and the reference decoder in [`format/src`](format/src/lib.rt). …" [A5]

The author says, of this module: "`compress [0..10]`, from standard input to standard output. It exits with 0, or with 1 if a read or a write fails. It may abort when memory runs out." (`examples/zlib/compress/src/main.rt:4`) [A6]

rad2v read 1 crate(s), 3 function(s) and 1 entry point(s): `main` (examples/zlib/compress). [R1]

Crate `examples/zlib/compress` is a binary with root `examples/zlib/compress/src/main.rt` and 3 function(s). [K1]

## 2. What it promises

### `main` (crate `examples/zlib/compress`, `examples/zlib/compress/src/main.rt:14`)

`main` is the program's entry point: a binary's `main`. `main` is a fn in crate `examples/zlib/compress`, at `examples/zlib/compress/src/main.rt:14`. [R2, F1]

Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic. [M1]

After each system call that it makes, this holds: `Own (OnCourse specs.Compresses) io.log`. [C1]

The names it uses are defined below: `OnCourse` [D1], `Own` [D2], `Compresses` [D3]. [C1, D1, D2, D3]

Of the system calls that it made, once it returns, this holds: `Exits (λ input stream. (result ≡ 0) × specs.Compresses input stream) (all_calls io.log) result`. [C2]

The names it uses are defined below: `Exits` [D4], `all_calls` [D5], `Compresses` [D3]. [C2, D4, D5, D3]

rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects). [R3]

rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). [R4]

rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R5]

### Definitions the contracts use

Each definition is shown once, in the order rad2v reached it from the clauses, to depth 3; the block under each is the original text. [G1]

#### `OnCourse`

`OnCourse` is defined at `examples/zlib/cli/specs/Filter.antt:40`, depth 0 from a clause, as the block below shows. [D1]

```antt
abbrev pub OnCourse : Type 0
  OnCourse =
      OnlyTransfers calls
      × ((bytes_out 1 calls ≡ [])
          ⊎ (ReadAll calls
              × (rest : List ℕ) × AreBytes rest
              × IsRight (bytes_in 0 calls) (bytes_out 1 calls ++ rest)))
```

The author says, of the definition `OnCourse`: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output." [A7]

It uses `AreBytes` [D6], `List` [D7], `OnlyTransfers` [D8], `ReadAll` [D9], `[]` [D7], `bytes_in` [D10], `bytes_out` [D11]. [D1, D6, D7, D8, D9, D10, D11]

#### `Own`

`Own` is defined at `library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows. [D2]

```antt
abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
Own Claim = OfLastStep (OwnStep Claim)
```

The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)." [A8]

It uses `Exchange` [D12], `List` [D7], `Log` [D13], `OfLastStep` [D14], `OwnStep` [D15]. [D2, D12, D7, D13, D14, D15]

#### `NoneFailed`

`NoneFailed` is defined at `examples/zlib/cli/specs/Filter.antt:30`, depth 0 from a clause, as the block below shows. [D16]

```antt
abbrev pub NoneFailed : Type 0
  NoneFailed = all (λ it. elim it.result [ pos _ ↦ true | negsuc _ ↦ false ]) calls ≡ true
```

The author says, of the definition `NoneFailed`: "No call returned an error." [A9]

It uses `all` [D17], `negsuc` [D18], `pos` [D18]. [D16, D17, D18]

#### `ReadAll`

`ReadAll` is defined at `examples/zlib/cli/specs/Filter.antt:34`, depth 0 from a clause, as the block below shows. [D9]

```antt
abbrev pub ReadAll : Type 0
  ReadAll =
      foldl (λ ended it. cond (is_transfer "read" 0 it) (gave_zero it) ended) false calls ≡ true
```

The author says, of the definition `ReadAll`: "The last read found the end of the input." [A10]

It uses `cond` [D19], `foldl` [D20], `gave_zero` [D21], `is_transfer` [D22]. [D9, D19, D20, D21, D22]

#### `Moved`

`Moved` is defined at `examples/zlib/cli/specs/Lib.antt:12`, depth 0 from a clause, as the block below shows. [D23]

```antt
pub record Moved (calls : List Exchange) (input output : List ℕ) : Type 0 where
  pub only : OnlyTransfers calls
  pub well : NoneFailed calls
  pub read : bytes_in 0 calls ≡ input
  pub wrote : bytes_out 1 calls ≡ output
```

The author says, of the definition `Moved`: "For this crate's functions: all went well so far, and these bytes have moved." [A11]

It uses `Exchange` [D12], `List` [D7], `NoneFailed` [D16], `OnlyTransfers` [D8], `bytes_in` [D10], `bytes_out` [D11]. [D23, D12, D7, D16, D8, D10, D11]

#### `bytes_in`

`bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 0 from a clause, as the block below shows. [D10]

```antt
abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
bytes_in file calls = joined (map (input_of file) calls)
```

The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself." [A12]

It uses `Exchange` [D12], `List` [D7], `input_of` [D24], `joined` [D25], `map` [D26]. [D10, D12, D7, D24, D25, D26]

#### `Exits`

`Exits` is defined at `examples/zlib/cli/specs/Filter.antt:49`, depth 0 from a clause, as the block below shows. [D4]

```antt
abbrev pub Exits : (status : ℕ) → Type 0
  Exits status =
      (NoneFailed calls → ReadAll calls × IsRight (bytes_in 0 calls) (bytes_out 1 calls))
      × (¬ NoneFailed calls → status ≡ 1)
```

The author says, of the definition `Exits`: "At the end: it read all and the output is right, unless a call failed. Then the status is 1." [A13]

It uses `NoneFailed` [D16], `ReadAll` [D9], `bytes_in` [D10], `bytes_out` [D11]. [D4, D16, D9, D10, D11]

#### `AreBytes`

`AreBytes` is defined at `examples/zlib/cli/specs/Filter.antt:21`, depth 1 from a clause, as the block below shows. [D6]

```antt
abbrev pub AreBytes : List ℕ → Type 0
AreBytes numbers = all (λ it. ltb it 256) numbers ≡ true
```

The author says, of the definition `AreBytes`: "Each number is below 256. A twin is tied to its function only on such lists." [A14]

It uses `List` [D7], `all` [D17], `ltb` [D27]. [D6, D7, D17, D27]

#### `OnlyTransfers`

`OnlyTransfers` is defined at `examples/zlib/cli/specs/Filter.antt:26`, depth 1 from a clause, as the block below shows. [D8]

```antt
abbrev pub OnlyTransfers : Type 0
  OnlyTransfers = all (λ it. is_transfer "read" 0 it || is_transfer "write" 1 it) calls ≡ true
```

The author says, of the definition `OnlyTransfers`: "Each call reads standard input or writes standard output." [A15]

It uses `all` [D17], `is_transfer` [D22]. [D8, D17, D22]

#### `bytes_out`

`bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows. [D11]

```antt
abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
bytes_out file calls = joined (map (output_of file) calls)
```

The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message." [A16]

It uses `Exchange` [D12], `List` [D7], `joined` [D25], `map` [D26], `output_of` [D28]. [D11, D12, D7, D25, D26, D28]

#### `gave_zero`

`gave_zero` is defined at `examples/zlib/cli/specs/Filter.antt:17`, depth 1 from a clause, as the block below shows. [D21]

```antt
abbrev pub gave_zero : Exchange → Bool
gave_zero it = elim it.result [ pos count ↦ eqb count 0 | negsuc _ ↦ false ]
```

The author says, of the definition `gave_zero`: "The call returned 0." [A17]

It uses `Bool` [D29], `Exchange` [D12], `eqb` [D30], `negsuc` [D18], `pos` [D18]. [D21, D29, D12, D30, D18]

#### `is_transfer`

`is_transfer` is defined at `library/std/specs/System/Io.antt:36`, depth 1 from a clause, as the block below shows. [D22]

```antt
abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
is_transfer name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
```

The author says, of the definition `is_transfer`: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file." [A18]

It uses `Bool` [D29], `Exchange` [D12], `eqb` [D30], `is_named` [D31]. [D22, D29, D12, D30, D31]

#### `input_of`

`input_of` is defined at `library/std/specs/System/Io.antt:74`, depth 1 from a clause, as the block below shows. [D24]

```antt
abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
input_of file call =
    cond (is_transfer "read" file call) (bytes_read call)
      (cond (is_vectored "readv" file call) (bytes_scattered call) [])
```

It uses `Exchange` [D12], `List` [D7], `[]` [D7], `bytes_read` [D32], `bytes_scattered` [D33], `cond` [D19], `is_transfer` [D22], `is_vectored` [D34]. [D24, D12, D7, D32, D33, D19, D22, D34]

#### `joined`

`joined` is defined at `library/std/specs/System/Io.antt:64`, depth 1 from a clause, as the block below shows. [D25]

```antt
abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
joined [] = []
joined (first ∷ rest) = first ++ joined rest
```

It uses `List` [D7], `[]` [D7]. [D25, D7]

#### `output_of`

`output_of` is defined at `library/std/specs/System/Io.antt:79`, depth 2 from a clause, as the block below shows. [D28]

```antt
abbrev pub output_of : (file : ℕ) → Exchange → List ℕ
output_of file call =
    cond (is_transfer "write" file call) (bytes_written call)
      (cond (is_vectored "writev" file call) (bytes_gathered call) [])
```

It uses `Exchange` [D12], `List` [D7], `[]` [D7], `bytes_gathered` [D35], `bytes_written` [D36], `cond` [D19], `is_transfer` [D22], `is_vectored` [D34]. [D28, D12, D7, D35, D36, D19, D22, D34]

#### `bytes_read`

`bytes_read` is defined at `library/std/specs/System/Io.antt:45`, depth 2 from a clause, as the block below shows. [D32]

```antt
abbrev pub bytes_read : Exchange → List ℕ
bytes_read call = take (count_of call) (get_or call.received 0 [])
```

It uses `Exchange` [D12], `List` [D7], `[]` [D7], `count_of` [D37], `get_or` [D38], `take` [D39]. [D32, D12, D7, D37, D38, D39]

#### `bytes_scattered`

`bytes_scattered` is defined at `library/std/specs/System/Io.antt:68`, depth 2 from a clause, as the block below shows. [D33]

```antt
abbrev pub bytes_scattered : Exchange → List ℕ
bytes_scattered call = take (count_of call) (joined call.received)
```

It uses `Exchange` [D12], `List` [D7], `count_of` [D37], `joined` [D25], `take` [D39]. [D33, D12, D7, D37, D25, D39]

#### `is_vectored`

`is_vectored` is defined at `library/std/specs/System/Io.antt:53`, depth 2 from a clause, as the block below shows. [D34]

```antt
abbrev pub is_vectored : (name : String) (file : ℕ) → Exchange → Bool
is_vectored name file call =
    is_named name call.request.name
    && elim call.request.arguments as (λ _. Bool) [ own ∷ _ ↦ eqb own file | [] ↦ false ]
```

The author says, of the definition `is_vectored`: "The arguments of `readv` and `writev` are a file, a count of buffers and each one's size. Any of them may be 0." [A19]

It uses `Bool` [D29], `Exchange` [D12], `[]` [D7], `eqb` [D30], `is_named` [D31]. [D34, D29, D12, D7, D30, D31]

#### `bytes_gathered`

`bytes_gathered` is defined at `library/std/specs/System/Io.antt:71`, depth 3 from a clause, as the block below shows. [D35]

```antt
abbrev pub bytes_gathered : Exchange → List ℕ
bytes_gathered call = take (count_of call) (joined call.request.sent)
```

It uses `Exchange` [D12], `List` [D7], `count_of` [D37], `joined` [D25], `take` [D39]. [D35, D12, D7, D37, D25, D39]

rad2v stops unfolding at `bytes_gathered` (depth 3 reached). [D35, G1]

#### `bytes_written`

`bytes_written` is defined at `library/std/specs/System/Io.antt:48`, depth 3 from a clause, as the block below shows. [D36]

```antt
abbrev pub bytes_written : Exchange → List ℕ
bytes_written call = take (count_of call) (get_or call.request.sent 0 [])
```

It uses `Exchange` [D12], `List` [D7], `[]` [D7], `count_of` [D37], `get_or` [D38], `take` [D39]. [D36, D12, D7, D37, D38, D39]

rad2v stops unfolding at `bytes_written` (depth 3 reached). [D36, G1]

#### `count_of`

`count_of` is defined at `library/std/specs/System/Io.antt:42`, depth 3 from a clause, as the block below shows. [D37]

```antt
abbrev pub count_of : Exchange → ℕ
count_of call = elim call.result [ pos count ↦ count | _ ↦ 0 ]
```

The author says, of the definition `count_of`: "How many bytes it moved. A negative result is an error." [A20]

It uses `Exchange` [D12], `pos` [D18]. [D37, D12, D18]

rad2v stops unfolding at `count_of` (depth 3 reached). [D37, G1]

#### `Compresses`

`Compresses` is defined at `examples/zlib/compress/specs/Lib.antt:12`, depth 0 from a clause, as the block below shows. [D3]

```antt
abbrev pub Compresses : (input stream : List ℕ) → Type 0
Compresses input stream =
    (twin.decode stream ≡ some input)
    × (length stream ≤ twin.stored_size (length input))
    × (take 1 stream ≡ [ 0x78 ])
```

The author says, of the definition `Compresses`: "What `zip::compress` ensures of the bytes that it writes." [A21]

It uses `List` [D7], `length` [D40], `some` [D41], `take` [D39], `twin.decode` [D42], `twin.stored_size` [D43]. [D3, D7, D40, D41, D39, D42, D43]

#### `decode`

`decode` is defined at `examples/zlib/format/specs/Zlib.antt:32`, depth 1 from a clause, as the block below shows. [D42]

```antt
unfoldable pub decode : List ℕ → Option (List ℕ)
decode = all_of stream
```

It uses `List` [D7], `Option` [D41], `all_of` [D44], `stream` [D45]. [D42, D7, D41, D44, D45]

#### `stored_size`

`stored_size` is defined at `examples/zlib/format/specs/Zlib.antt:37`, depth 1 from a clause, as the block below shows. [D43]

```antt
abbrev pub stored_size : ℕ → ℕ
stored_size n = 6 + n + 5 * (n / 65535 + 1)
```

The author says, of the definition `stored_size`: "The size of a stream that stores n bytes: 6 more for itself, and 5 for each block of up to 65535. It allows an empty block after a full one." [A22]

#### `all_of`

`all_of` is defined at `examples/zlib/format/specs/Parser.antt:67`, depth 2 from a clause, as the block below shows. [D44]

```antt
abbrev pub all_of : Parser A → List ℕ → Option A
  all_of p input = and_then (p input) λ x rest. if length rest == 0 then some x else none
```

The author says, of the definition `all_of`: "what p gives, if it takes the whole input" [A23]

It uses `List` [D7], `Option` [D41], `Parser` [D46], `and_then` [D47], `length` [D40], `none` [D41], `some` [D41]. [D44, D7, D41, D46, D47, D40]

#### `stream`

`stream` is defined at `examples/zlib/format/specs/Zlib.antt:23`, depth 2 from a clause, as the block below shows. [D45]

```antt
abbrev pub stream : ByteParser (List ℕ)
stream = do
  cmf ← next
  flg ← next
  require (is_header cmf flg)
  out ← inflate
  expect (trailer out)
  pure out
```

It uses `ByteParser` [D48], `List` [D7], `expect` [D49], `inflate` [D50], `is_header` [D51], `next` [D52], `pure` [D53], `require` [D54], `trailer` [D55]. [D45, D48, D7, D49, D50, D51, D52, D53, D54, D55]

#### `Parser`

`Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows. [D46]

```antt
abbrev pub Parser : Type 0 → Type 0
Parser A = List ℕ → Option (A × List ℕ)
```

The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early." [A24]

It uses `List` [D7], `Option` [D41]. [D46, D7, D41]

rad2v stops unfolding at `Parser` (depth 3 reached). [D46, G1]

#### `and_then`

`and_then` is defined at `examples/zlib/format/specs/Parser.antt:40`, depth 3 from a clause, as the block below shows. [D47]

```antt
unfoldable pub and_then {ℓ} :
    {A : Type 0} {X : Type ℓ} → Option (A × List ℕ) → (A → List ℕ → Option X) → Option X
and_then none rest = none
and_then (some found) rest = rest found.0 found.1
```

It uses `List` [D7], `Option` [D41], `none` [D41], `some` [D41]. [D47, D7, D41]

rad2v stops unfolding at `and_then` (depth 3 reached). [D47, G1]

#### `ByteParser`

`ByteParser` is defined at `examples/zlib/format/specs/Bytes.antt:10`, depth 3 from a clause, as the block below shows. [D48]

```antt
abbrev pub ByteParser : Type 0 → Type 0
ByteParser = Parser
```

It uses `Parser` [D46]. [D48, D46]

rad2v stops unfolding at `ByteParser` (depth 3 reached). [D48, G1]

#### `expect`

`expect` is defined at `examples/zlib/format/specs/Parser.antt:88`, depth 3 from a clause, as the block below shows. [D49]

```antt
unfoldable pub expect : List ℕ → Parser Unit
expect [] = pure tt
expect (x ∷ xs) = do found ← next; require (found == x); expect xs
```

It uses `List` [D7], `Parser` [D46], `[]` [D7], `next` [D52], `pure` [D53], `require` [D54]. [D49, D7, D46, D52, D53, D54]

rad2v stops unfolding at `expect` (depth 3 reached). [D49, G1]

#### `inflate`

`inflate` is defined at `examples/zlib/format/specs/Deflate.antt:143`, depth 3 from a clause, as the block below shows. [D50]

```antt
unfoldable pub inflate : ByteParser (List ℕ)
inflate = on_bits blocks
```

It uses `ByteParser` [D48], `List` [D7], `blocks` [D56], `on_bits` [D57]. [D50, D48, D7, D56, D57]

rad2v stops unfolding at `inflate` (depth 3 reached). [D50, G1]

#### `is_header`

`is_header` is defined at `examples/zlib/format/specs/Zlib.antt:16`, depth 3 from a clause, as the block below shows. [D51]

```antt
abbrev pub is_header : (cmf flg : ℕ) → Bool
is_header cmf flg =
    cmf % 16 == 8 && cmf / 16 ≤? 7 && (cmf * 256 + flg) % 31 == 0 && flg / 32 % 2 == 0
```

The author says, of the definition `is_header`: "CM is 8, CINFO is at most 7, FCHECK holds, and FDICT is clear." [A25]

It uses `Bool` [D29]. [D51, D29]

rad2v stops unfolding at `is_header` (depth 3 reached). [D51, G1]

#### `next`

`next` is defined at `examples/zlib/format/specs/Parser.antt:70`, depth 3 from a clause, as the block below shows. [D52]

```antt
unfoldable pub next : Parser ℕ
next [] = none
next (x ∷ rest) = some (x, rest)
```

It uses `Parser` [D46], `[]` [D7], `none` [D41], `some` [D41]. [D52, D46, D7, D41]

rad2v stops unfolding at `next` (depth 3 reached). [D52, G1]

#### `pure`

`pure` is defined at `examples/zlib/format/specs/Parser.antt:55`, depth 3 from a clause, as the block below shows. [D53]

```antt
abbrev pub pure : A → Parser A
  pure x input = some (x, input)
```

It uses `Parser` [D46], `some` [D41]. [D53, D46, D41]

rad2v stops unfolding at `pure` (depth 3 reached). [D53, G1]

#### `require`

`require` is defined at `examples/zlib/format/specs/Parser.antt:78`, depth 3 from a clause, as the block below shows. [D54]

```antt
abbrev pub require : Bool → Parser Unit
require holds = if holds then pure tt else fail
```

It uses `Bool` [D29], `Parser` [D46], `fail` [D58], `pure` [D53]. [D54, D29, D46, D58, D53]

rad2v stops unfolding at `require` (depth 3 reached). [D54, G1]

#### `trailer`

`trailer` is defined at `examples/zlib/format/specs/Zlib.antt:20`, depth 3 from a clause, as the block below shows. [D55]

```antt
abbrev pub trailer : List ℕ → List ℕ
trailer out = big_endian 4 (adler32 out)
```

It uses `List` [D7], `adler32` [D59], `big_endian` [D60]. [D55, D7, D59, D60]

rad2v stops unfolding at `trailer` (depth 3 reached). [D55, G1]

#### `adler32`

`adler32` is defined at `examples/zlib/format/specs/Adler32.antt:12`, depth 1 from a clause, as the block below shows. [D59]

```antt
unfoldable pub adler32 : List ℕ → ℕ
adler32 bytes = let sums = foldl step (1, 0) bytes in sums.1 * 2 ^ 16 + sums.0
```

It uses `List` [D7], `foldl` [D20], `step` [D61]. [D59, D7, D20, D61]

#### `big_endian`

`big_endian` is defined at `examples/zlib/format/specs/Bytes.antt:18`, depth 1 from a clause, as the block below shows. [D60]

```antt
abbrev pub big_endian : (n v : ℕ) → List ℕ
big_endian n v = reverse (little_endian n v)
```

It uses `List` [D7], `little_endian` [D62], `reverse` [D63]. [D60, D7, D62, D63]

#### `step`

`step` is defined at `examples/zlib/format/specs/Adler32.antt:9`, depth 2 from a clause, as the block below shows. [D61]

```antt
abbrev pub step : ℕ × ℕ → ℕ → ℕ × ℕ
step sums byte = let s1 = (sums.0 + byte) % 65521 in (s1, (sums.1 + s1) % 65521)
```

#### `little_endian`

`little_endian` is defined at `examples/zlib/format/specs/Bytes.antt:14`, depth 2 from a clause, as the block below shows. [D62]

```antt
abbrev pub little_endian : (n v : ℕ) → List ℕ
little_endian zero v = []
little_endian (suc n) v = v % 256 ∷ little_endian n (v / 256)
```

The author says, of the definition `little_endian`: "v's n low bytes, the lowest first" [A26]

It uses `List` [D7], `[]` [D7]. [D62, D7]

#### `blocks`

`blocks` is defined at `examples/zlib/format/specs/Deflate.antt:140`, depth 3 from a clause, as the block below shows. [D56]

```antt
abbrev pub blocks : BitParser (List ℕ)
blocks = loop next_block []
```

It uses `List` [D7], `[]` [D7]. [D56, D7]

rad2v stops unfolding at `blocks` (depth 3 reached; not unfolded: `BitParser`, `loop`, `next_block`). [D56, G1]

#### `on_bits`

`on_bits` is defined at `examples/zlib/format/specs/Bits.antt:40`, depth 3 from a clause, as the block below shows. [D57]

```antt
abbrev pub on_bits : {A : Type 0} → BitParser A → ByteParser A
on_bits p bytes = and_then (p (bits bytes)) λ x bits_left.
    let bytes_left = length bits_left / 8 in some (x, drop (length bytes - bytes_left) bytes)
```

The author says, of the definition `on_bits`: "Runs p on the bits of the bytes. It takes each byte of which p took a bit." [A27]

It uses `ByteParser` [D48], `and_then` [D47], `length` [D40], `some` [D41]. [D57, D48, D47, D40, D41]

rad2v stops unfolding at `on_bits` (depth 3 reached; not unfolded: `BitParser`, `bits`, `drop`). [D57, G1]

#### `fail`

`fail` is defined at `examples/zlib/format/specs/Parser.antt:58`, depth 3 from a clause, as the block below shows. [D58]

```antt
abbrev pub fail : Parser A
  fail input = none
```

It uses `Parser` [D46], `none` [D41]. [D58, D46, D41]

rad2v stops unfolding at `fail` (depth 3 reached). [D58, G1]

These names come from AnTT's logic libraries and are not unfolded: `List` (`../antt/lib/src/List/Defs.antt:36`) [D7], `Exchange` (`logic/semantics/denotation/src/Platform.antt:25`) [D12], `Log` (`logic/descriptions/src/Io/Sessions.antt:17`) [D13], `OfLastStep` (`logic/descriptions/src/Io/Sessions.antt:82`) [D14], `OwnStep` (`logic/descriptions/src/Io/Sessions.antt:87`) [D15], `all` (`logic/semantics/language/src/Options.antt:35`) [D17], `ℤ` (`logic/semantics/integers/src/Integer.antt:17`) [D18], `cond` (`../antt/lib/src/Bool.antt:34`) [D19], `foldl` (`../antt/lib/src/List.antt:1214`) [D20], `map` (`../antt/lib/src/List/Defs.antt:68`) [D26], `ltb` (`../antt/lib/native/src/Bool.antt:16`) [D27], `Bool` (`../antt/lib/src/Bool.antt:30`) [D29], `eqb` (`../antt/lib/native/src/Bool.antt:19`) [D30], `is_named` (`logic/guarantees/src/Calls.antt:28`) [D31], `get_or` (`../antt/lib/native/src/List.antt:29`) [D38], `take` (`../antt/lib/native/src/List.antt:39`) [D39], `all_calls` (`logic/descriptions/src/Io/Sessions.antt:41`) [D5], `length` (`../antt/lib/native/src/List.antt:25`) [D40], `Option` (`../antt/lib/src/Option.antt:25`) [D41], `reverse` (`../antt/lib/src/List/Defs.antt:59`) [D63]. [D7, D12, D13, D14, D15, D17, D18, D19, D20, D26, D27, D29, D30, D31, D38, D39, D5, D40, D41, D63, G1]

## 3. How it works

### Process of `main` (crate `examples/zlib/compress`)

The process of `main` has 9 step(s); 1 call(s) go outside what rad2v read and 19 are ambiguous; 9 of its 18 steps are inside dependencies, whose contracts are shown instead. [R6]

#### Step 1: `main` (project, `examples/zlib/compress/src/main.rt:14`)

Step 1 (depth 0): `main` in crate `examples/zlib/compress` (project). `main` is a fn in crate `examples/zlib/compress`, at `examples/zlib/compress/src/main.rt:14`. [R7, F1]

What it guarantees: After each system call that it makes, this holds: `Own (OnCourse specs.Compresses) io.log`. [C1, D1, D2, D3]

What it guarantees: Of the system calls that it made, once it returns, this holds: `Exits (λ input stream. (result ≡ 0) × specs.Compresses input stream) (all_calls io.log) result`. [C2, D4, D5, D3]

What it may do: rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R4, R5]

`main` calls `read_input` (rule call.resolved). [R9]

`main` calls `write_output` (rule call.resolved). [R10]

`main` calls `encode` (rule call.resolved). [R11]

`main` calls `level` (rule call.resolved). [R12]

`main` also uses these macros and constructors: `Some`. [R8]

Proved (crate verdict): `main` is part of crate `examples/zlib/compress`, whose verdict build succeeded. [S1]

#### Step 2: `read_input` (dependency, `examples/zlib/cli/src/lib.rt:28`)

Step 2 (depth 1): `read_input` in crate `examples/zlib/cli` (dependency). `read_input` is a fn in crate `examples/zlib/cli`, at `examples/zlib/cli/src/lib.rt:28`. [R13, F2]

What it needs: Of the system calls made before the call, the caller must ensure: `[] ≡ io.old`. [C3]

What it guarantees: After each system call that it makes, this holds: `Own (OnCourse λ _ _. ⊥) io.log`. [C4, D1, D2]

What it guarantees: Of the system calls that it made, once it returns, this holds: `elim result [ Some input ↦ specs.Moved io.new input [] × ReadAll io.new | None ↦ ¬ NoneFailed io.new ]`. [C5, D16, D9, D23]

What it may do: rad2v reads `read_input`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `read_input`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R15, R16]

Dependency: `read_input` is in crate `examples/zlib/cli`, outside this project; its status is that crate's. Proved (crate verdict): `read_input` is part of crate `examples/zlib/cli`, whose verdict build succeeded. [S2]

#### Step 3: `write_output` (dependency, `examples/zlib/cli/src/lib.rt:52`)

Step 3 (depth 1): `write_output` in crate `examples/zlib/cli` (dependency). `write_output` is a fn in crate `examples/zlib/cli`, at `examples/zlib/cli/src/lib.rt:52`. [R17, F3]

What it needs: Of the system calls made before the call, the caller must ensure: `specs.Moved io.old (bytes_in 0 io.old) [] × ReadAll io.old`. [C6, D9, D10, D23]

What it guarantees: After each system call that it makes, this holds: `Own (OnCourse λ read wrote. (read ≡ bytes_in 0 io.old) × (wrote ≡ output.now)) io.log`. [C7, D1, D2, D10]

What it guarantees: Of the system calls that it made, once it returns, this holds: `Exits (λ read wrote. (result ≡ 0) × (read ≡ bytes_in 0 io.old) × (wrote ≡ output.now)) io.new result`. [C8, D4, D10]

What it may do: rad2v reads `write_output`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `write_output`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R19, R20]

Dependency: `write_output` is in crate `examples/zlib/cli`, outside this project; its status is that crate's. Proved (crate verdict): `write_output` is part of crate `examples/zlib/cli`, whose verdict build succeeded. [S3]

#### Step 4: `encode` (project, `examples/zlib/compress/src/main.rt:24`)

Step 4 (depth 1): `encode` in crate `examples/zlib/compress` (project). `encode` is a fn in crate `examples/zlib/compress`, at `examples/zlib/compress/src/main.rt:24`. [R21, F4]

What it guarantees: If it returns, this holds: `specs.Compresses input.now result`. [C9, D3]

What it may do: rad2v reads `encode`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `encode`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R23, R24]

`encode` calls `vec-zeroed-impl-Vec-T-zeroed` (rule call.resolved). [R25]

`encode` calls `compress_bound` (rule call.resolved). [R26]

`encode` calls `len`, one of 98 candidates: `target-impl-Target-a-len` (examples/zlib/common), `boxed-impl-ExactSizeIterator-for-Box-I-A-len` (library/alloc), `object-iterators-impl-ExactSizeIterator-for-BoxDyn-D-len` (library/alloc), `vec-drain-impl-ExactSizeIterator-for-Drain-T-len` (library/alloc), `vec-gap-impl-Gap-T-A-len` (library/alloc), `vec-impl-Vec-T-A-len` (library/alloc), `vec-into_iter-impl-ExactSizeIterator-for-IntoIter-T-A-len` (library/alloc), `vec-replacing-impl-ExactSizeIterator-for-Splicing-a-T-I-len` (library/alloc), and 90 more (all in `story.json`) (rule call.ambiguous). [R27]

`encode` calls `compress` (rule call.resolved). [R28]

`encode` calls `truncate`, one of 6 candidates: `target-impl-Target-a-truncate` (examples/zlib/common), `vec-impl-Vec-T-A-truncate` (library/alloc), `collections-vec_deque-impl-VecDeque-T-truncate` (library/std), `fs-options-impl-OpenOptions-truncate` (library/std), `net-socket-address-impl-RawAddress-truncate` (library/std), `string-impl-String-truncate` (library/std) (rule call.ambiguous). [R29]

Proved (crate verdict): `encode` is part of crate `examples/zlib/compress`, whose verdict build succeeded. [S4]

#### Step 5: `vec-zeroed-impl-Vec-T-zeroed` (library, `library/alloc/src/vec/zeroed.rt:22`)

Step 5 (depth 2): `vec-zeroed-impl-Vec-T-zeroed` in crate `library/alloc` (library). `vec-zeroed-impl-Vec-T-zeroed` is a fn in crate `library/alloc`, at `library/alloc/src/vec/zeroed.rt:22`. [R30, F5]

What it guarantees: If it returns, this holds (named `elements`): `result ≡ specs.vec.replicate len T-Zeroable.zero`. [C10]

What it guarantees: If it returns, this holds (named `len`): `length result ≡ len`. [C11]

What it may do: rad2v reads `vec-zeroed-impl-Vec-T-zeroed`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `vec-zeroed-impl-Vec-T-zeroed`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R32, R33]

library: status not ingested. `vec-zeroed-impl-Vec-T-zeroed` is in Rattle's library; rad2v reads its contract but not its proof status. [S5]

#### Step 6: `compress_bound` (dependency, `examples/zlib/zip/src/lib.rt:18`)

Step 6 (depth 2): `compress_bound` in crate `examples/zlib/zip` (dependency). `compress_bound` is a fn in crate `examples/zlib/zip`, at `examples/zlib/zip/src/lib.rt:18`. [R34, F6]

What it needs: The caller must ensure, before each call: `2 * len < 2 ^ usize_bits`. [C12]

What it guarantees: If it returns, this holds: `result ≡ twin.stored_size len`. [C13, D43]

What it may do: rad2v reads `compress_bound`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `compress_bound`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R36, R37]

Dependency: `compress_bound` is in crate `examples/zlib/zip`, outside this project; its status is that crate's. Proved (crate verdict): `compress_bound` is part of crate `examples/zlib/zip`, whose verdict build succeeded. [S6]

#### Step 7: `compress` (dependency, `examples/zlib/zip/src/lib.rt:28`)

Step 7 (depth 2): `compress` in crate `examples/zlib/zip` (dependency). `compress` is a fn in crate `examples/zlib/zip`, at `examples/zlib/zip/src/lib.rt:28`. [R38, F7]

What it needs: The caller must ensure, before each call: `twin.stored_size (length data.now) ≤ length out.old`. [C14, D43]

What it guarantees: If it returns, this holds (named `decodes`): `twin.decode (take result out.new) ≡ Some data.now`. [C15, D42]

What it guarantees: If it returns, this holds (named `short`): `result ≤ twin.stored_size (length data.now)`. [C16, D43]

What it guarantees: If it returns, this holds (named `window`): `take 1 (take result out.new) ≡ [ 0x78 ]`. [C17]

What it may do: rad2v reads `compress`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `compress`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R40, R41]

Dependency: `compress` is in crate `examples/zlib/zip`, outside this project; its status is that crate's. Proved (crate verdict): `compress` is part of crate `examples/zlib/zip`, whose verdict build succeeded. [S7]

#### Step 8: `level` (project, `examples/zlib/compress/src/main.rt:35`)

Step 8 (depth 1): `level` in crate `examples/zlib/compress` (project). `level` is a fn in crate `examples/zlib/compress`, at `examples/zlib/compress/src/main.rt:35`. [R42, F8]

The author says, of `level`: "It is 6 unless the first argument is another." [A28]

Crate `examples/zlib/compress` is marked `#![never_panics]`: by default its functions don't panic. [M1]

`level` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M2]

What it may do: rad2v reads `level`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end). rad2v reads `level`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R44, R45]

`level` calls `env-args` (rule call.resolved). [R46]

`level` calls `next_bytes`: the only candidate rad2v found is `env-impl-Args-next_bytes` (library/std), but it matched by name alone and Rattle's library has that name, so the call stays unsure (rule call.ambiguous). [R47]

`level` calls `next_bytes`: the only candidate rad2v found is `env-impl-Args-next_bytes` (library/std), but it matched by name alone and Rattle's library has that name, so the call stays unsure (rule call.ambiguous). [R48]

`level` also uses these macros and constructors: `Some`, `Some`. [R49, R50]

Proved (crate verdict): `level` is part of crate `examples/zlib/compress`, whose verdict build succeeded. [S8]

#### Step 9: `env-args` (library, `library/std/src/env.rt:41`)

Step 9 (depth 2): `env-args` in crate `library/std` (library). `env-args` is a fn in crate `library/std`, at `library/std/src/env.rt:41`. [R51, F9]

What it guarantees: If it returns, this holds: `result ≡ specs.env.arguments this-call.ends`. [C18]

What it may do: rad2v reads `env-args`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `env-args`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R53, R54]

library: status not ingested. `env-args` is in Rattle's library; rad2v reads its contract but not its proof status. [S9]

## 4. What is proved, assumed, or unknown

A proof is per crate: rad2v shows a function as proved when its crate's verdict build succeeded and covers it. [G2]

### Crate `examples/zlib/compress`

Proved (crate verdict): the verdict build of crate `examples/zlib/compress` succeeded, so every function in it that the build covers is proved against its contract. [S10]

Evidence: `verdicts/bep.json`, sha256 `c4fdfd732bda`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/widt…`, exit 1. [S10]

Its 3 function(s): 3 `verdict`. [S10, S1, S4, S8]

- `main` (`examples/zlib/compress/src/main.rt:14`): Proved (crate verdict): `main` is part of crate `examples/zlib/compress`, whose verdict build succeeded. Evidence: `verdicts/bep.json`, sha256 `c4fdfd732bda`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/widt…`, exit 1. [F1, S1]
- `encode` (`examples/zlib/compress/src/main.rt:24`): Proved (crate verdict): `encode` is part of crate `examples/zlib/compress`, whose verdict build succeeded. Evidence: `verdicts/bep.json`, sha256 `c4fdfd732bda`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/widt…`, exit 1. [F4, S4]
- `level` (`examples/zlib/compress/src/main.rt:35`): Proved (crate verdict): `level` is part of crate `examples/zlib/compress`, whose verdict build succeeded. Evidence: `verdicts/bep.json`, sha256 `c4fdfd732bda`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/widt…`, exit 1. [F8, S8]

### Rattle's library

library: status not ingested. The processes reach these library functions: `vec-zeroed-impl-Vec-T-zeroed` [S5], `env-args` [S9]. [S5, S9]

### Dependencies

Proved (crate verdict): the verdict build of crate `examples/zlib/cli` succeeded, so every function in it that the build covers is proved against its contract. The processes reach `read_input` [S2], `write_output` [S3]. [S11, S2, S3]

Proved (crate verdict): the verdict build of crate `examples/zlib/zip` succeeded, so every function in it that the build covers is proved against its contract. The processes reach `compress` [S7], `compress_bound` [S6]. [S12, S7, S6]

## 5. Where to look

rad2v raises no review prompt that is shown by default for this project. [R55]

These calls on the processes are ambiguous, so a step may be missing after them: `len` [R27], `truncate` [R29], `next_bytes` [R47], `next_bytes` [R48]. [R27, R29, R47, R48]

## 6. How to read this

`comment` facts: The author's own description. Nothing checks it. Sentences about them start with "The author says". [G3]

`contract` facts: A clause or mark in the source, with the definitions it names. The compiler proves the code against it when the crate's verdict build succeeds. Sentences about them start with "The contract states". [G4]

`status` facts: Evidence from the compiler: what a captured build or trial printed, with its file and hash. Sentences about them start with "Status". [G5]

`derived` facts: A rule of rad2v applied to the facts above: the two axes, deductions, review prompts, calls and sizes. Each names its rule. Sentences about them start with "rad2v reads this as". [G6]

Ids: A author comment, C clause, M mark or contract source, D definition, S status, F function, K crate, R derived by a rad2v rule, G a rule of rad2v itself; `story.json` has every one. [G7]

The behavior axis value `may-not-end`: It never panics, but may not end: `#[never_panics]`, `#![never_panics]` or `panics_only_if { ⊥ }` without `total_if { ⊤ }` (REFERENCE.md:133, 191). [G8]

The behavior axis value `total`: Its effective mark says that it never panics and always ends (REFERENCE.md:134, 143). [G9]

The claim axis value `functional`: A clause states a result: an `ensures`, `ensures io` or `ensures*` other than `⊤`, or a `spec` that is more than a limit (REFERENCE.md:131-132, 189, 195-196). [G10]

The claim axis value `functional+effects`: `functional`, and confined, with a clause on IO or a limit: `requires io`, `always io`, `ensures io`, a `spec` with `this-clauses`, or an entry for its module in `specs/Allows.antt` (REFERENCE.md:193-197). [G11]

The claim axis value `safe`: Nothing above: Rattle's default promise, no undefined behavior and no IO of its own (REFERENCE.md:130). [G12]

The status `library`: Rattle's library: rad2v reads its contracts, not its proof status. [G13]

The status `verdict`: In a crate whose verdict build succeeded, and not in an unproved module. Evidence: the build event, or the exit status, of the verdict target. [G14]

A call that is `ambiguous`: several functions could be meant; the candidates are listed and none is chosen. [G15]

A call that is `constructor`: a struct or enum constructor, not a function. [G16]

A call that is `resolved`: found by its path, or by the type of `self`. [G17]

A proof is per crate: a function shows `verdict` because its crate's verdict build succeeded; rad2v has no per-function verdict. [G18]

Calls are approximate: rad2v infers no types, so a call it cannot resolve soundly stays ambiguous or external, and a process may miss steps after it. [G19]

Comments are the authors' words: nothing checks that they agree with the code or the contract. [G20]

rad2v words a clause's kind, not its body: the body is shown as the original AnTT text with its definitions. [G21]

rad2v cannot tell whether a contract says what its authors meant, whether the evidence came from the source shown, or anything about code that no build covers. [G22]

## Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.readme` | `examples/zlib/README.md:3` |
| A2 | comment | `comment.readme` | `examples/zlib/README.md:49` |
| A3 | comment | `comment.readme` | `examples/zlib/README.md:85` |
| A4 | comment | `comment.readme` | `examples/zlib/README.md:264` |
| A5 | comment | `comment.readme` | `examples/zlib/README.md:282` |
| A6 | comment | `comment.module` | `examples/zlib/compress/src/main.rt:4` |
| R1 | derived | `size.project` |  |
| K1 | derived | `crate.kind` | `examples/zlib/compress/src/main.rt` |
| R2 | derived | `entry.main` |  |
| F1 | derived | `function.where` | `examples/zlib/compress/src/main.rt:14` |
| M1 | contract | `crate_mark.never_panics` | `examples/zlib/compress/src/main.rt` |
| D1 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:40` |
| D2 | contract | `definition` | `library/std/specs/System/Io.antt:31` |
| D3 | contract | `definition` | `examples/zlib/compress/specs/Lib.antt:12` |
| C1 | contract | `clause.always io` | `examples/zlib/compress/src/main.rt:15` |
| D4 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:49` |
| D5 | contract | `definition.logic` | `logic/descriptions/src/Io/Sessions.antt:41` |
| C2 | contract | `clause.ensures io` | `examples/zlib/compress/src/main.rt:16` |
| R3 | derived | `claim.functional+effects` |  |
| R4 | derived | `behavior.may-not-end` |  |
| R5 | derived | `io.confined` |  |
| G1 | derived | `rule` | `rad2v/meaning.py` |
| A7 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:39` |
| D6 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:21` |
| D7 | contract | `definition.logic` | `../antt/lib/src/List/Defs.antt:36` |
| D8 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:26` |
| D9 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:34` |
| D10 | contract | `definition` | `library/std/specs/System/Io.antt:87` |
| D11 | contract | `definition` | `library/std/specs/System/Io.antt:91` |
| A8 | comment | `comment.definition` | `library/std/specs/System/Io.antt:29` |
| D12 | contract | `definition.logic` | `logic/semantics/denotation/src/Platform.antt:25` |
| D13 | contract | `definition.logic` | `logic/descriptions/src/Io/Sessions.antt:17` |
| D14 | contract | `definition.logic` | `logic/descriptions/src/Io/Sessions.antt:82` |
| D15 | contract | `definition.logic` | `logic/descriptions/src/Io/Sessions.antt:87` |
| D16 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:30` |
| A9 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:29` |
| D17 | contract | `definition.logic` | `logic/semantics/language/src/Options.antt:35` |
| D18 | contract | `definition.logic` | `logic/semantics/integers/src/Integer.antt:17` |
| A10 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:33` |
| D19 | contract | `definition.logic` | `../antt/lib/src/Bool.antt:34` |
| D20 | contract | `definition.logic` | `../antt/lib/src/List.antt:1214` |
| D21 | contract | `definition` | `examples/zlib/cli/specs/Filter.antt:17` |
| D22 | contract | `definition` | `library/std/specs/System/Io.antt:36` |
| D23 | contract | `definition` | `examples/zlib/cli/specs/Lib.antt:12` |
| A11 | comment | `comment.definition` | `examples/zlib/cli/specs/Lib.antt:11` |
| A12 | comment | `comment.definition` | `library/std/specs/System/Io.antt:84` |
| D24 | contract | `definition` | `library/std/specs/System/Io.antt:74` |
| D25 | contract | `definition` | `library/std/specs/System/Io.antt:64` |
| D26 | contract | `definition.logic` | `../antt/lib/src/List/Defs.antt:68` |
| A13 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:48` |
| A14 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:20` |
| D27 | contract | `definition.logic` | `../antt/lib/native/src/Bool.antt:16` |
| A15 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:25` |
| A16 | comment | `comment.definition` | `library/std/specs/System/Io.antt:90` |
| D28 | contract | `definition` | `library/std/specs/System/Io.antt:79` |
| A17 | comment | `comment.definition` | `examples/zlib/cli/specs/Filter.antt:16` |
| D29 | contract | `definition.logic` | `../antt/lib/src/Bool.antt:30` |
| D30 | contract | `definition.logic` | `../antt/lib/native/src/Bool.antt:19` |
| A18 | comment | `comment.definition` | `library/std/specs/System/Io.antt:34` |
| D31 | contract | `definition.logic` | `logic/guarantees/src/Calls.antt:28` |
| D32 | contract | `definition` | `library/std/specs/System/Io.antt:45` |
| D33 | contract | `definition` | `library/std/specs/System/Io.antt:68` |
| D34 | contract | `definition` | `library/std/specs/System/Io.antt:53` |
| D35 | contract | `definition` | `library/std/specs/System/Io.antt:71` |
| D36 | contract | `definition` | `library/std/specs/System/Io.antt:48` |
| D37 | contract | `definition` | `library/std/specs/System/Io.antt:42` |
| D38 | contract | `definition.logic` | `../antt/lib/native/src/List.antt:29` |
| D39 | contract | `definition.logic` | `../antt/lib/native/src/List.antt:39` |
| A19 | comment | `comment.definition` | `library/std/specs/System/Io.antt:51` |
| A20 | comment | `comment.definition` | `library/std/specs/System/Io.antt:41` |
| A21 | comment | `comment.definition` | `examples/zlib/compress/specs/Lib.antt:11` |
| D40 | contract | `definition.logic` | `../antt/lib/native/src/List.antt:25` |
| D41 | contract | `definition.logic` | `../antt/lib/src/Option.antt:25` |
| D42 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:32` |
| D43 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:37` |
| D44 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:67` |
| D45 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:23` |
| A22 | comment | `comment.definition` | `examples/zlib/format/specs/Zlib.antt:35` |
| A23 | comment | `comment.definition` | `examples/zlib/format/specs/Parser.antt:66` |
| D46 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:31` |
| D47 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:40` |
| D48 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:10` |
| D49 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:88` |
| D50 | contract | `definition` | `examples/zlib/format/specs/Deflate.antt:143` |
| D51 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:16` |
| D52 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:70` |
| D53 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:55` |
| D54 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:78` |
| D55 | contract | `definition` | `examples/zlib/format/specs/Zlib.antt:20` |
| A24 | comment | `comment.definition` | `examples/zlib/format/specs/Parser.antt:30` |
| D56 | contract | `definition` | `examples/zlib/format/specs/Deflate.antt:140` |
| D57 | contract | `definition` | `examples/zlib/format/specs/Bits.antt:40` |
| A25 | comment | `comment.definition` | `examples/zlib/format/specs/Zlib.antt:15` |
| D58 | contract | `definition` | `examples/zlib/format/specs/Parser.antt:58` |
| D59 | contract | `definition` | `examples/zlib/format/specs/Adler32.antt:12` |
| D60 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:18` |
| D61 | contract | `definition` | `examples/zlib/format/specs/Adler32.antt:9` |
| D62 | contract | `definition` | `examples/zlib/format/specs/Bytes.antt:14` |
| D63 | contract | `definition.logic` | `../antt/lib/src/List/Defs.antt:59` |
| A26 | comment | `comment.definition` | `examples/zlib/format/specs/Bytes.antt:13` |
| A27 | comment | `comment.definition` | `examples/zlib/format/specs/Bits.antt:39` |
| R6 | derived | `process.summary` |  |
| R7 | derived | `step` |  |
| R8 | derived | `call.other` | `examples/zlib/compress/src/main.rt:18` |
| R9 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:18` |
| R10 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| R11 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| R12 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:21` |
| S1 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R13 | derived | `step` |  |
| F2 | derived | `function.where` | `examples/zlib/cli/src/lib.rt:28` |
| C3 | contract | `clause.requires io` | `examples/zlib/cli/src/lib.rt:29` |
| C4 | contract | `clause.always io` | `examples/zlib/cli/src/lib.rt:30` |
| C5 | contract | `clause.ensures io` | `examples/zlib/cli/src/lib.rt:31` |
| R14 | derived | `claim.functional+effects` |  |
| R15 | derived | `behavior.may-not-end` |  |
| R16 | derived | `io.confined` |  |
| S2 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R17 | derived | `step` |  |
| F3 | derived | `function.where` | `examples/zlib/cli/src/lib.rt:52` |
| C6 | contract | `clause.requires io` | `examples/zlib/cli/src/lib.rt:53` |
| C7 | contract | `clause.always io` | `examples/zlib/cli/src/lib.rt:54` |
| C8 | contract | `clause.ensures io` | `examples/zlib/cli/src/lib.rt:55` |
| R18 | derived | `claim.functional+effects` |  |
| R19 | derived | `behavior.may-not-end` |  |
| R20 | derived | `io.confined` |  |
| S3 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R21 | derived | `step` |  |
| F4 | derived | `function.where` | `examples/zlib/compress/src/main.rt:24` |
| C9 | contract | `clause.ensures` | `examples/zlib/compress/src/main.rt:26` |
| R22 | derived | `claim.functional` |  |
| R23 | derived | `behavior.total` |  |
| R24 | derived | `io.confined` |  |
| R25 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:28` |
| R26 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:28` |
| R27 | derived | `call.ambiguous` | `examples/zlib/compress/src/main.rt:28` |
| R28 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:29` |
| R29 | derived | `call.ambiguous` | `examples/zlib/compress/src/main.rt:30` |
| S4 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R30 | derived | `step` |  |
| F5 | derived | `function.where` | `library/alloc/src/vec/zeroed.rt:22` |
| C10 | contract | `clause.ensures` | `library/alloc/src/vec/zeroed.rt:23` |
| C11 | contract | `clause.ensures` | `library/alloc/src/vec/zeroed.rt:24` |
| R31 | derived | `claim.functional` |  |
| R32 | derived | `behavior.total` |  |
| R33 | derived | `io.confined` |  |
| S5 | status | `status.library` |  |
| R34 | derived | `step` |  |
| F6 | derived | `function.where` | `examples/zlib/zip/src/lib.rt:18` |
| C12 | contract | `clause.requires` | `examples/zlib/zip/src/lib.rt:19` |
| C13 | contract | `clause.ensures` | `examples/zlib/zip/src/lib.rt:20` |
| R35 | derived | `claim.functional` |  |
| R36 | derived | `behavior.total` |  |
| R37 | derived | `io.confined` |  |
| S6 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R38 | derived | `step` |  |
| F7 | derived | `function.where` | `examples/zlib/zip/src/lib.rt:28` |
| C14 | contract | `clause.requires` | `examples/zlib/zip/src/lib.rt:29` |
| C15 | contract | `clause.ensures` | `examples/zlib/zip/src/lib.rt:30` |
| C16 | contract | `clause.ensures` | `examples/zlib/zip/src/lib.rt:31` |
| C17 | contract | `clause.ensures` | `examples/zlib/zip/src/lib.rt:32` |
| R39 | derived | `claim.functional` |  |
| R40 | derived | `behavior.total` |  |
| R41 | derived | `io.confined` |  |
| S7 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R42 | derived | `step` |  |
| F8 | derived | `function.where` | `examples/zlib/compress/src/main.rt:35` |
| A28 | comment | `comment.item` | `examples/zlib/compress/src/main.rt:34` |
| M2 | contract | `contract.nothing` | `examples/zlib/compress/src/main.rt:35` |
| R43 | derived | `claim.safe` |  |
| R44 | derived | `behavior.may-not-end` |  |
| R45 | derived | `io.confined` |  |
| R46 | derived | `call.resolved` | `examples/zlib/compress/src/main.rt:36` |
| R47 | derived | `call.ambiguous.one` | `examples/zlib/compress/src/main.rt:37` |
| R48 | derived | `call.ambiguous.one` | `examples/zlib/compress/src/main.rt:38` |
| R49 | derived | `call.other` | `examples/zlib/compress/src/main.rt:39` |
| R50 | derived | `call.other` | `examples/zlib/compress/src/main.rt:40` |
| S8 | status | `status.verdict` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R51 | derived | `step` |  |
| F9 | derived | `function.where` | `library/std/src/env.rt:41` |
| C18 | contract | `clause.ensures` | `library/std/src/env.rt:42` |
| R52 | derived | `claim.functional+effects` |  |
| R53 | derived | `behavior.total` |  |
| R54 | derived | `io.confined` |  |
| S9 | status | `status.library` |  |
| G2 | derived | `rule` | `rad2v/ingest.py` |
| S10 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| S11 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| S12 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `c4fdfd732bda` |
| R55 | derived | `prompt.none` |  |
| G3 | derived | `rule` | `rad2v/templates.py` |
| G4 | derived | `rule` | `rad2v/templates.py` |
| G5 | derived | `rule` | `rad2v/templates.py` |
| G6 | derived | `rule` | `rad2v/templates.py` |
| G7 | derived | `rule` | `rad2v/story.py` |
| G8 | derived | `rule` | `rad2v/metrics.py` |
| G9 | derived | `rule` | `rad2v/metrics.py` |
| G10 | derived | `rule` | `rad2v/metrics.py` |
| G11 | derived | `rule` | `rad2v/metrics.py` |
| G12 | derived | `rule` | `rad2v/metrics.py` |
| G13 | derived | `rule` | `rad2v/ingest.py` |
| G14 | derived | `rule` | `rad2v/ingest.py` |
| G15 | derived | `rule` | `rad2v/metrics.py` |
| G16 | derived | `rule` | `rad2v/metrics.py` |
| G17 | derived | `rule` | `rad2v/metrics.py` |
| G18 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G19 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G20 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G21 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G22 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
