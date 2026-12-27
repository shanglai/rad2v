# 200 sentences to label

Made by `python -m tests.blind make` (P7, Part B). Each entry has a sentence that a language model wrote about a Rattle program, the facts that the sentence cites, and the facts that those rest on. Say of each sentence whether the facts bear it out, go against it, or leave it open. The order is shuffled with seed 987654. Nothing here says who wrote a sentence or what any check made of it.

## 1

> input_of extracts the bytes read or scattered from a specific file during a call. [D26]

Program: `cat (P2's facts)`.

Facts it cites:

- [D26] `input_of` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:74`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
  input_of file call =
      cond (is_transfer "read" file call) (bytes_read call)
        (cond (is_vectored "readv" file call) (bytes_scattered call) [])
  ~~~~

What those rest on:

- [A8] The author says, of the definition `is_transfer`: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file."
- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D20] `is_transfer` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:36`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
  is_transfer name file call =
      is_named name call.request.name
      && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
  ~~~~

## 2

> `bytes_read` extracts the bytes a read call returned. [D32]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D32] `bytes_read` is defined at `library/std/specs/System/Io.antt:45`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_read : Exchange → List ℕ
  bytes_read call = take (count_of call) (get_or call.received 0 [])
  ~~~~

What those rest on:

- [A20] The author says, of the definition `count_of`: "How many bytes it moved. A negative result is an error."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D12] `Exchange` comes from AnTT's logic libraries (`logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D37] `count_of` is defined at `library/std/specs/System/Io.antt:42`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub count_of : Exchange → ℕ
  count_of call = elim call.result [ pos count ↦ count | _ ↦ 0 ]
  ~~~~

- [D38] `get_or` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:29`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_or : List A → ℕ → A → A
    get_or [] n d = d
    get_or (x ∷ xs) zero d = x
    get_or (x ∷ xs) (suc n) d = get_or xs n d
  ~~~~

- [D39] `take` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:39`); rad2v does not unfold it.

  ~~~~
  abbrev pub take : ℕ → List A → List A
    take zero xs = []
    take (suc n) [] = []
    take (suc n) (x ∷ xs) = x ∷ take n xs
  ~~~~

## 3

> If the function returns, the output satisfies the `Compresses` specification for the given input. [C9]

Program: `zlib-compress (P2's facts)`. About: `encode`.

Facts it cites:

- [C9] If it returns, this holds: `specs.Compresses input.now result`.

What those rest on:

- [A21] The author says, of the definition `Compresses`: "What `zip::compress` ensures of the bytes that it writes."
- [D3] `Compresses` is defined at `examples/zlib/compress/specs/Lib.antt:12`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Compresses : (input stream : List ℕ) → Type 0
  Compresses input stream =
      (twin.decode stream ≡ some input)
      × (length stream ≤ twin.stored_size (length input))
      × (take 1 stream ≡ [ 0x78 ])
  ~~~~

- [R22] rad2v reads `encode`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R23] rad2v reads `encode`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R24] rad2v reads `encode`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `encode` is part of crate `examples/zlib/compress`, whose verdict build succeeded.

## 4

> The `main` entry point coordinates the copying of input to output.

Program: `cat (P2's facts)`. About: `main`.

It cites no fact. The facts it was asked to word:

- [C1] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.
- [C2] Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`.
- [M2] `main` is marked `#[never_panics]`: it doesn't panic.
- [S1] Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded.
- [R4] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R5] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

What those rest on:

- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [D3] `Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
  Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
  ~~~~

- [D4] `all_calls` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41`); rad2v does not unfold it.

  ~~~~
  abbrev pub all_calls : Log → List Exchange
  all_calls no_calls = []
  all_calls (then_call earlier session call) =
      let has_begun = not (eqb (length (history session earlier)) 0) in
      cond ((eqb session 0 || not (is_start call)) || has_begun) (all_calls earlier ++ [ call ])
        (all_calls earlier)
  ~~~~

## 5

> A Node consists of a value and a forest of children. [D8]

Program: `vec (P2's facts)`.

Facts it cites:

- [D8] `Node` is defined at `app/specs/Lib.antt:13`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Node : Type 0 where
    pub value : ℕ
    pub children : Forest
  ~~~~

What those rest on:

- [D11] `Forest` is defined at `app/specs/Lib.antt:9`, depth 2 from a clause, as the block below shows.

  ~~~~
  pub data Forest : Type 0 where
    empty : Forest
    first : (value : ℕ) (children rest : Forest) → Forest
  ~~~~

## 6

> The caller must ensure before each call that `a ≢ b`. [C18]

Program: `examples/zlib/bytes`. About: `equal_bytes`.

Facts it cites:

- [C18] The caller must ensure, before each call: `a ≢ b`.

What those rest on:

- [A5] The author says, of `equal_bytes`: "How many of the low bytes are equal."
- [R47] rad2v reads `equal_bytes`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R48] rad2v reads `equal_bytes`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R49] rad2v reads `equal_bytes`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `equal_bytes` is part of crate `examples/zlib/bytes`, whose verdict build succeeded.

## 7

> If `text::Text::drop` returns, `dropped self` holds [C2].

Program: `tests/programs/assuming`. About: `text::Text::drop`.

Facts it cites:

- [C2] If it returns, this holds: `dropped self`.

What those rest on:

- [R7] rad2v reads `text::Text::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R8] rad2v reads `text::Text::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R9] rad2v reads `text::Text::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Assumed: the verdict of crate `tests/programs/assuming` rests on `text::Text::drop`'s contract as an axiom; it is not proved.

## 8

> [C79] `HasNumbers` is defined at `examples/zlib/inflate/specs/Entries.antt:126` as `Filled (Numbered bases extras (lengths_of t.code) 0) t`. [D5]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C79] If it returns, this holds (named `filled`): `specs.HasNumbers self.new numbers.bases.now numbers.extras.now`.
- [D5] `HasNumbers` is defined at `examples/zlib/inflate/specs/Entries.antt:126`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasNumbers : Table → (bases extras : List ℕ) → Type 0
  HasNumbers t bases extras = Filled (Numbered bases extras (lengths_of t.code) 0) t
  ~~~~

What those rest on:

- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D115] `Filled` is defined at `examples/zlib/inflate/specs/Entries.antt:121`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Filled (P : ℕ → Step → ℕ → Type 0) (t : Table) : Type 0 where
    pub canonical : Canonical t.code
    pub room : HasRoom t t.bits
    pub sound : Sound P t.bits t.steps t.totals
  ~~~~

- [D116] `Numbered` is defined at `examples/zlib/inflate/specs/Entries.antt:55`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Numbered : (ls : List ℕ) (first x : ℕ) → Step → ℕ → Type 0
    Numbered ls first x step total =
        (total ≡ 128) ⊎ (128 < total × Number ls first x step (total - 128))
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 9

> After each system call `copy` makes, the output is a prefix of the input, at most one buffer behind, with no failed calls. [C4]

Program: `cat (P2's facts)`. About: `copy`.

Facts it cites:

- [C4] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.

What those rest on:

- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [R13] rad2v reads `copy`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R14] rad2v reads `copy`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R15] rad2v reads `copy`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `copy` is part of crate `.`, whose verdict build succeeded.

## 10

> The caller must ensure, before each call named `room`, that `specs.HasRoom main.old most` holds [C109]. `HasRoom t bits` is defined at `examples/zlib/inflate/specs/Entries.antt:106` as `Indexed bits t.steps t.totals` [D19].

Program: `examples/zlib/inflate`. About: `tables::fill`.

Facts it cites:

- [C109] The caller must ensure, before each call (named `room`): `specs.HasRoom main.old most`.
- [D19] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasRoom : Table → ℕ → Type 0
  HasRoom t bits = Indexed bits t.steps t.totals
  ~~~~

What those rest on:

- [A41] The author says, of the definition `bits`: "each byte's eight bits, the lowest first"
- [D15] `bits` is defined at `examples/zlib/format/specs/Bits.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bits : List ℕ → List ℕ
  bits [] = []
  bits (x ∷ xs) = lsb 8 x ++ bits xs
  ~~~~

- [D45] `Indexed` is defined at `examples/zlib/inflate/specs/Entries.antt:103`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Indexed : (bits : ℕ) → List Step → List ℕ → Type 0
  Indexed bits steps totals = bits ≤ 12 × 2 ^ bits ≤ length steps × 2 ^ bits ≤ length totals
  ~~~~

- [R252] rad2v reads `tables::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R253] rad2v reads `tables::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R254] rad2v reads `tables::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S33] Proved (crate verdict): `tables::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 11

> [C12]. `fraction` is defined in `examples/ray_tracer/lemmas/specs/Integers.antt` at line 14 as `fraction byte = whole byte / 255`, taking `byte : ℕ` and giving `ℝ`. [D15]

Program: `examples/ray_tracer/plain`. About: `numbers::fraction`.

Facts it cites:

- [C12] If it returns, this holds: `result ≈ fraction byte`.
- [D15] `fraction` is defined at `examples/ray_tracer/lemmas/specs/Integers.antt:14`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub fraction : (byte : ℕ) → ℝ
  fraction byte = whole byte / 255
  ~~~~

What those rest on:

- [R59] rad2v reads `numbers::fraction`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R60] rad2v reads `numbers::fraction`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R61] rad2v reads `numbers::fraction`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `numbers::fraction` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 12

> `in_avx512` is defined at `tests/programs/assembly/floats/specs/Lib.antt:90` as a function from `Width` to `Body`. [D2]

Program: `tests/programs/assembly/floats`. About: `f64_in_avx512`.

Facts it cites:

- [D2] `in_avx512` is defined at `tests/programs/assembly/floats/specs/Lib.antt:90`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub in_avx512 : Width → Body
  in_avx512 w = body (
      set_operands w 0
      ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ])
      ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1 ∷ mix)
      ++ tried wide (arithmetic w)
      ++ wide (vextract 5 4) ∷ mix_vector 4
      ++ mix_vector 5)
  ~~~~

What those rest on:

- [A3] The author says, of the definition `arithmetic`: "These write vector 3."
- [A4] The author says, of the definition `set_operands`: "Vectors 0, 1 and 2 are the operands, each a lane ahead of the last."
- [A5] The author says, of the definition `tried`: "Vector 4 adds up the results, and turns by a byte after each."
- [A6] The author says, of the definition `set_vector`: "The vector `to` gets 256 bits of them, from the `first` on."
- [D3] `arithmetic` is defined at `tests/programs/assembly/floats/specs/Lib.antt:58`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub arithmetic : Width → List Instruction
  arithmetic w =
      each [ F.sum, F.difference, F.product, F.quotient, F.least, F.greatest,
          F.fused false false F.roles132, F.fused false true F.roles213,
          F.fused true false F.roles231, F.fused true true F.roles231 ]
        (λ o. [ on_floats o w 3 0 (vreg 1) ])
      ++ each [ F.root, F.from_integer, F.to_integer, F.to_other_width, F.whole ties_even,
            F.whole toward_negative, F.whole toward_positive, F.whole toward_zero ]
          λ o. [ of_floats o w 3 (vreg 1) ]
  ~~~~

- [D4] `body` is defined at `tests/programs/assembly/floats/specs/Lib.antt:82`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub body : List Instruction → Body
  body code = record { code = mov rax (imm 1) ∷ code ++ [ vzeroupper, ret ]; Claims = Unit }
  ~~~~

- [D6] `each` is defined at `tests/programs/assembly/floats/specs/Lib.antt:20`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub each : {A : Type 0} → List A → (A → List Instruction) → List Instruction
  each [] _ = []
  each (it ∷ rest) f = f it ++ each rest f
  ~~~~

- [D7] `mix_vector` is defined at `tests/programs/assembly/floats/specs/Lib.antt:51`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub mix_vector : ℕ → List Instruction
  mix_vector from = each [ 0, 1, 2, 3 ] λ k. vpermq 15 from k ∷ vmovq_out rcx 15 ∷ mix
  ~~~~

- [D8] `set_operands` is defined at `tests/programs/assembly/floats/specs/Lib.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub set_operands : Width → (first : ℕ) → List Instruction
  set_operands w first = each [ 0, 1, 2 ] λ k. set_vector w k (first + k)
  ~~~~

- [D9] `tried` is defined at `tests/programs/assembly/floats/specs/Lib.antt:75`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub tried : (at_length : Instruction → Instruction) → List Instruction → List Instruction
  tried at_length all =
      at_length (vmov 4 (vreg 0))
      ∷ each all λ it.
        each [ vmov 3 (vreg 2), it, vpadd size32 4 4 (vreg 3), vpalignr 1 4 4 (vreg 4) ]
          λ step. [ at_length step ]
  ~~~~

- [D10] `mix` is defined at `tests/programs/assembly/floats/specs/Lib.antt:48`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub mix : List Instruction
  mix = [ imul_imm rax (reg rax) 0x0100_0193, add rax (reg rcx) ]
  ~~~~

- [D11] `set_vector` is defined at `tests/programs/assembly/floats/specs/Lib.antt:37`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub set_vector : Width → (to first : ℕ) → List Instruction
  set_vector w to first =
      let at = word w λ k. get_or (awkward w) (first + k) 0 in
      let half = λ (into k : ℕ). [ mov rcx (imm (at k)), vmovq into rcx, mov rcx (imm (at (k + 1))),
        vmovq 15 rcx, narrow (vpunpckl size64 into into (vreg 15)) ] in
      half to 0 ++ half 14 2 ++ [ vinsert to to 14 ]
  ~~~~

- [D12] `tests` is defined at `tests/programs/assembly/floats/specs/Lib.antt:54`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub tests : List F.Test
  tests = [ F.equal, F.less, F.at_most, F.not_equal, F.not_less, F.not_at_most ]
  ~~~~

- [R10] rad2v reads `f64_in_avx512`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R11] rad2v reads `f64_in_avx512`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R12] rad2v reads `f64_in_avx512`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `f64_in_avx512` is part of crate `tests/programs/assembly/floats`, whose verdict build succeeded.

## 13

> Once `bytes::write_byte` returns, the system calls it made must satisfy `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

It cites no fact. The facts it was asked to word:

- [C6] Of the system calls that it made, once it returns, this holds: `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.
- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

- [D4] `UnlessStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0
  UnlessStopped none calls _ = IsStopped calls
  UnlessStopped (some it) _ Holds = Holds it
  ~~~~

What those rest on:

- [A5] The author says, of the definition `IsStopped`: "The last call moved no bytes, or failed."
- [A7] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A8] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D11] `IsStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:32`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsStopped : List Exchange → Type 0
  IsStopped calls = EndsWith calls λ last. (is_standard last ≡ true) × (count_of last ≡ 0)
  ~~~~

- [D25] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D26] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D27] `is_standard` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_standard : Exchange → Bool
  is_standard call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 14

> `input_of` extracts the bytes read from a file descriptor during a system call. [D24]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D24] `input_of` is defined at `library/std/specs/System/Io.antt:74`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
  input_of file call =
      cond (is_transfer "read" file call) (bytes_read call)
        (cond (is_vectored "readv" file call) (bytes_scattered call) [])
  ~~~~

What those rest on:

- [A18] The author says, of the definition `is_transfer`: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file."
- [A19] The author says, of the definition `is_vectored`: "The arguments of `readv` and `writev` are a file, a count of buffers and each one's size. Any of them may be 0."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D12] `Exchange` comes from AnTT's logic libraries (`logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D19] `cond` comes from AnTT's logic libraries (`../antt/lib/src/Bool.antt:34`); rad2v does not unfold it.

  ~~~~
  abbrev pub cond : Bool → A → A → A
    cond true x y = x
    cond false x y = y
  ~~~~

- [D22] `is_transfer` is defined at `library/std/specs/System/Io.antt:36`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
  is_transfer name file call =
      is_named name call.request.name
      && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
  ~~~~

- [D32] `bytes_read` is defined at `library/std/specs/System/Io.antt:45`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_read : Exchange → List ℕ
  bytes_read call = take (count_of call) (get_or call.received 0 [])
  ~~~~

- [D33] `bytes_scattered` is defined at `library/std/specs/System/Io.antt:68`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_scattered : Exchange → List ℕ
  bytes_scattered call = take (count_of call) (joined call.received)
  ~~~~

- [D34] `is_vectored` is defined at `library/std/specs/System/Io.antt:53`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_vectored : (name : String) (file : ℕ) → Exchange → Bool
  is_vectored name file call =
      is_named name call.request.name
      && elim call.request.arguments as (λ _. Bool) [ own ∷ _ ↦ eqb own file | [] ↦ false ]
  ~~~~

## 15

> `fail` is a parser that always returns none. [D58]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D58] `fail` is defined at `examples/zlib/format/specs/Parser.antt:58`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub fail : Parser A
    fail input = none
  ~~~~

What those rest on:

- [A24] The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early."
- [D46] `Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub Parser : Type 0 → Type 0
  Parser A = List ℕ → Option (A × List ℕ)
  ~~~~

## 16

> The caller must ensure `IsGuide guide` before each call [C68]. `IsGuide` is defined as `IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now` [D49].

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [C68] The caller must ensure, before each call: `IsGuide guide`.
- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

What those rest on:

- [A118] The author says, of the definition `IsSmall`: "So every link and cause fits in a word."
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

- [D230] `IsSmall` is defined at `examples/ray_tracer/fast/specs/Walkers.antt:84`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsSmall : List Thing → Tree → Type 0
  IsSmall things tree =
      (length things < 2 ^ 27) × (length tree.boxes < 2 ^ 27) × (length tree.balls < 2 ^ 27)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 17

> Node creates a record with a value and a forest of children. [D6]

Program: `vec (P2's facts)`.

Facts it cites:

- [D6] `node` is defined at `app/specs/Lib.antt:21`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub node : (value : ℕ) (children : List Node) → Node
  node value children = record { value = value; children = forest children }
  ~~~~

What those rest on:

- [D7] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D8] `Node` is defined at `app/specs/Lib.antt:13`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Node : Type 0 where
    pub value : ℕ
    pub children : Forest
  ~~~~

- [D9] `forest` is defined at `app/specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub forest : List Node → Forest
  forest [] = empty
  forest (node ∷ rest) = first node.value node.children (forest rest)
  ~~~~

## 18

> `ByteParser` is an alias for `Parser`. [D48]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D48] `ByteParser` is defined at `examples/zlib/format/specs/Bytes.antt:10`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub ByteParser : Type 0 → Type 0
  ByteParser = Parser
  ~~~~

What those rest on:

- [A24] The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early."
- [D46] `Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub Parser : Type 0 → Type 0
  Parser A = List ℕ → Option (A × List ℕ)
  ~~~~

## 19

> The `for` clause named `x86-64-v3` is `specs.copy`. [C2]

Program: `tests/programs/allowing/machine_code`. About: `same`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `specs.copy`.

What those rest on:

- [D1] `copy` is defined at `tests/programs/allowing/machine_code/specs/Lib.antt:9`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = [ mov rax (reg rdi), ret ]; Claims = Unit }
  ~~~~

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/allowing/machine_code`, whose verdict build succeeded.

## 20

> If it returns, `next_gives self.old result self.new` holds. [C54]

Program: `examples/ray_tracer/lanes`. About: `set::Set::next`.

Facts it cites:

- [C54] If it returns, this holds: `next_gives self.old result self.new`.

What those rest on:

- [R219] rad2v reads `set::Set::next`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R220] rad2v reads `set::Set::next`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R221] rad2v reads `set::Set::next`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S44] Proved (crate verdict): `set::Set::next` is part of crate `examples/ray_tracer/lanes`, whose verdict build succeeded.

## 21

> The `ptr-copy_nonoverlapping` function gives back empty raw memory at the source. [C27]

Program: `vec (P2's facts)`. About: `ptr-copy_nonoverlapping`.

Facts it cites:

- [C27] It gives back this raw memory (`ensures*`, proved by hand): `specs.rooms_at T-name source count`.

What those rest on:

- [R103] rad2v reads `ptr-copy_nonoverlapping`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R104] rad2v reads `ptr-copy_nonoverlapping`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R105] rad2v reads `ptr-copy_nonoverlapping`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] library: status not ingested. `ptr-copy_nonoverlapping` is in Rattle's library; rad2v reads its contract but not its proof status.

## 22

> This clause states the whole contract or a limit on what `main` may do [C5].

Program: `tests/programs/allowing/growing`. About: `main`.

Facts it cites:

- [C5] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _. all_but runs_out_of_heap) this-clauses run`.

What those rest on:

- [R34] rad2v reads `main`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R35] rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R36] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `main` is part of crate `tests/programs/allowing/growing`, whose verdict build succeeded.

## 23

> The `spec` clause states the contract for `Scale::get` as `total (λ _ _. panics_only_if (Lift ⊥)) (λ _ _. ⊤) run (λ _ self result. result ≡ factor self.now)`. [C1]

Program: `tests/programs/triples/trait_specs`. About: `Scale::get`.

Facts it cites:

- [C1] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total (λ _ _. panics_only_if (Lift ⊥)) (λ _ _. ⊤) run (λ _ self result. result ≡ factor self.now)`.

What those rest on:

- [R1] rad2v reads `Scale::get`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `Scale::get`'s behavior as `may-panic`: it may panic, and it ends if it doesn't (rule behavior.may-panic).
- [R3] rad2v reads `Scale::get`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Scale::get` is part of crate `tests/programs/triples/trait_specs`, whose verdict build succeeded.

## 24

> If `tools::vector::V::add` returns, the promise `gives self other result` holds [C1].

Program: `examples/ray_tracer/scenes`. About: `tools::vector::V::add`.

Facts it cites:

- [C1] If it returns, this holds: `gives self other result`.

What those rest on:

- [R2815] rad2v reads `tools::vector::V::add`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2816] rad2v reads `tools::vector::V::add`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R2817] rad2v reads `tools::vector::V::add`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S195] Proved (crate verdict): `tools::vector::V::add` is part of crate `examples/ray_tracer/scenes`, whose verdict build succeeded.

## 25

> The definition of `copy` is a record containing `code = [ mov rax (reg rdi), ret ]` and `Claims = Unit` [D1].

Program: `tests/programs/allowing/machine_code`. About: `same`.

Facts it cites:

- [D1] `copy` is defined at `tests/programs/allowing/machine_code/specs/Lib.antt:9`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = [ mov rax (reg rdi), ret ]; Claims = Unit }
  ~~~~

What those rest on:

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/allowing/machine_code`, whose verdict build succeeded.

## 26

> After each system call `io-write` makes, it conforms to a write operation on the given file and bytes. [C17]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C17] After each system call that it makes, this holds: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`.

What those rest on:

- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 27

> It states that `result` is equal to `factor self.now`, where `self.now` is the value during the call. [C1]

Program: `tests/programs/triples/trait_specs`. About: `Scale::get`.

Facts it cites:

- [C1] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total (λ _ _. panics_only_if (Lift ⊥)) (λ _ _. ⊤) run (λ _ self result. result ≡ factor self.now)`.

What those rest on:

- [R1] rad2v reads `Scale::get`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `Scale::get`'s behavior as `may-panic`: it may panic, and it ends if it doesn't (rule behavior.may-panic).
- [R3] rad2v reads `Scale::get`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Scale::get` is part of crate `tests/programs/triples/trait_specs`, whose verdict build succeeded.

## 28

> If the function returns, the first byte of the output is 0x78. [C17]

Program: `zlib-compress (P2's facts)`. About: `compress`.

Facts it cites:

- [C17] If it returns, this holds (named `window`): `take 1 (take result out.new) ≡ [ 0x78 ]`.

What those rest on:

- [D39] `take` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:39`); rad2v does not unfold it.

  ~~~~
  abbrev pub take : ℕ → List A → List A
    take zero xs = []
    take (suc n) [] = []
    take (suc n) (x ∷ xs) = x ∷ take n xs
  ~~~~

- [R39] rad2v reads `compress`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R40] rad2v reads `compress`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R41] rad2v reads `compress`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S7] Dependency: `compress` is in crate `examples/zlib/zip`, outside this project; its status is that crate's. Proved (crate verdict): `compress` is part of crate `examples/zlib/zip`, whose verdict build succeeded.

## 29

> `expect` parses a specific sequence of bytes. [D49]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D49] `expect` is defined at `examples/zlib/format/specs/Parser.antt:88`, depth 3 from a clause, as the block below shows.

  ~~~~
  unfoldable pub expect : List ℕ → Parser Unit
  expect [] = pure tt
  expect (x ∷ xs) = do found ← next; require (found == x); expect xs
  ~~~~

What those rest on:

- [A24] The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D46] `Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub Parser : Type 0 → Type 0
  Parser A = List ℕ → Option (A × List ℕ)
  ~~~~

- [D52] `next` is defined at `examples/zlib/format/specs/Parser.antt:70`, depth 3 from a clause, as the block below shows.

  ~~~~
  unfoldable pub next : Parser ℕ
  next [] = none
  next (x ∷ rest) = some (x, rest)
  ~~~~

- [D53] `pure` is defined at `examples/zlib/format/specs/Parser.antt:55`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub pure : A → Parser A
    pure x input = some (x, input)
  ~~~~

- [D54] `require` is defined at `examples/zlib/format/specs/Parser.antt:78`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub require : Bool → Parser Unit
  require holds = if holds then pure tt else fail
  ~~~~

## 30

> Lags confirms that all calls are copying operations and the output matches the input minus pending bytes. [D7]

Program: `cat (P2's facts)`.

Facts it cites:

- [D7] `Lags` is defined at `specs/Lib.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Lags : List Exchange → (waiting : List ℕ) → Type 0
  Lags calls waiting =
      (all is_copying calls ≡ true) × (bytes_out 1 calls ++ waiting ≡ bytes_in 0 calls)
  ~~~~

What those rest on:

- [A7] The author says, of the definition `Lags`: "It has written all that it has read but `waiting`, and has done nothing else."
- [A9] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A10] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D9] `all` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/language/src/Options.antt:35`); rad2v does not unfold it.

  ~~~~
  abbrev pub all : (A → Bool) → List A → Bool
    all test [] = true
    all test (first ∷ rest) = test first && all test rest
  ~~~~

- [D17] `is_copying` is defined at `specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_copying : Exchange → Bool
  is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [D21] `bytes_in` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:87`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D22] `bytes_out` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:91`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

## 31

> The caller must ensure `specs.Canonical code.now` before each call [C92]. `Canonical` is a record defined by `code`, `few`, `measured`, `first`, `sorted`, and `listed` [D38].

Program: `examples/zlib/inflate`. About: `tables::put_lengths`.

Facts it cites:

- [C92] The caller must ensure, before each call (named `canonical`): `specs.Canonical code.now`.
- [D38] `Canonical` is defined at `examples/zlib/common/specs/Codes.antt:27`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Canonical (c : Code) : Type 0 where
    pub code : IsCode (lengths_of c)
    pub few : length (lengths_of c) ≤ 288
    pub measured : Measured c
    pub first : (l : ℕ) → 1 ≤ l → l ≤ 16 → get_or c.first l 0 ≡ below (lengths_of c) l
    pub sorted :
        (v : ℕ) → 1 ≤ get_or (lengths_of c) v 0 → get_or c.sorted (place (lengths_of c) v) 0 ≡ v
    pub listed : (l k : ℕ)
        → 1 ≤ l
        → l ≤ 15
        → get_or c.first l 0 ≤ k
        → k < get_or c.first (l + 1) 0
        → Listed c l k
  ~~~~

What those rest on:

- [A30] The author says, of `tables::put_lengths`: "The lengths whose codes have `bits` bits. It adds the short ones to the first `count` runs."
- [A53] The author says, of the definition `Listed`: "the symbol at place k has a code of l bits"
- [A54] The author says, of the definition `below`: "how many are shorter than l bits"
- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D36] `get_or` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:29`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_or : List A → ℕ → A → A
    get_or [] n d = d
    get_or (x ∷ xs) zero d = x
    get_or (x ∷ xs) (suc n) d = get_or xs n d
  ~~~~

- [D61] `Measured` is defined at `examples/zlib/common/specs/Codes.antt:18`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Measured : Code → Type 0
  Measured c = (l : ℕ) → l ≤ 15 → get_or c.used l 0 ≡ limit (lengths_of c) l
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D81] `Listed` is defined at `examples/zlib/common/specs/Codes.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Listed (c : Code) (l k : ℕ) : Type 0 where
    pub inside : k < 288
    pub at : At (lengths_of c) (get_or c.sorted k 0) l (get_or c.words k 0)
    pub fits : get_or c.words k 0 < 2 ^ l
  ~~~~

- [D82] `below` is defined at `examples/zlib/lemmas/specs/Counts.antt:113`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub below : List ℕ → ℕ → ℕ
  below ls zero = zero
  below ls (suc l) = below ls l + count ls l
  ~~~~

- [R232] rad2v reads `tables::put_lengths`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R233] rad2v reads `tables::put_lengths`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R234] rad2v reads `tables::put_lengths`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S30] Proved (crate verdict): `tables::put_lengths` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 32

> The promise is stated in terms of `self.old` and `result`. [C5]

Program: `tests/programs/keyed/channel`. About: `Receiver::receive`.

Facts it cites:

- [C5] If it returns, this holds: `K-Stream.allows self.old result`.

What those rest on:

- [R37] rad2v reads `Receiver::receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R38] rad2v reads `Receiver::receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R39] rad2v reads `Receiver::receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S5] Proved (crate verdict): `Receiver::receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 33

> If `keep` returns, `holds result` is true. [C5]

Program: `tests/programs/levels/inherits`. About: `keep`.

Facts it cites:

- [C5] If it returns, this holds: `holds result`.

What those rest on:

- [A4] The author says, of `keep`: "The caller picks a property."
- [R8] rad2v reads `keep`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `keep`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `keep`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `keep` is part of crate `tests/programs/levels/inherits`, whose verdict build succeeded.

## 34

> `AllKeep` says that for every `n` of type `ℕ` and every `it` of type `Course`, if `Follows it (grid old.walkers n)` holds, then `Follows it (grid new.walkers n)` holds. [D51]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [D51] `AllKeep` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:61`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub AllKeep : (old new : Crowd) → Type 1
    AllKeep old new =
        (n : ℕ) (it : Course) → Follows it (grid old.walkers n) → Follows it (grid new.walkers n)
  ~~~~

What those rest on:

- [D185] `Course` is defined at `examples/ray_tracer/fast/specs/Refines.antt:101`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Course : Type 0 where
    pub from : Triple
    pub toward : Triple
    pub inverse : Triple
  ~~~~

- [D231] `grid` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:27`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub grid : List (List ℕ) → ℕ → Words
  grid lists n = words (get_or lists n [])
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 35

> [D3] `all is_standard` after must equal `all is_standard` before. [D3]

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

Facts it cites:

- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

What those rest on:

- [A7] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A8] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D25] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D26] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D27] `is_standard` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_standard : Exchange → Bool
  is_standard call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 36

> The `note` promises a `for` clause named `x86-64-v3`, which is `machine_code [ vmovdqu ymm0 (at rsi 0), vmovdqu (at rdi 32) ymm0, ret ]`. [C2]

Program: `tests/programs/assembly/structs`. About: `note`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `machine_code [ vmovdqu ymm0 (at rsi 0), vmovdqu (at rdi 32) ymm0, ret ]`.

What those rest on:

- [R1] rad2v reads `note`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `note`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `note`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `note` is part of crate `tests/programs/assembly/structs`, whose verdict build succeeded.

## 37

> The caller must ensure, before each call, that `CallsEnd this-call shape.old` holds. [C3]

Program: `tests/programs/steps/twins`. About: `halve`.

Facts it cites:

- [C3] The caller must ensure, before each call: `CallsEnd this-call shape.old`.

What those rest on:

- [R36] rad2v reads `halve`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R37] rad2v reads `halve`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R38] rad2v reads `halve`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] Proved (crate verdict): `halve` is part of crate `tests/programs/steps/twins`, whose verdict build succeeded.

## 38

> The caller must ensure `specs.HasRoom main.old most` before each call, where `HasRoom` is defined as `Indexed bits t.steps t.totals` [C109, D19].

Program: `examples/zlib/inflate`. About: `tables::fill`.

Facts it cites:

- [C109] The caller must ensure, before each call (named `room`): `specs.HasRoom main.old most`.
- [D19] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasRoom : Table → ℕ → Type 0
  HasRoom t bits = Indexed bits t.steps t.totals
  ~~~~

What those rest on:

- [A41] The author says, of the definition `bits`: "each byte's eight bits, the lowest first"
- [D15] `bits` is defined at `examples/zlib/format/specs/Bits.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bits : List ℕ → List ℕ
  bits [] = []
  bits (x ∷ xs) = lsb 8 x ++ bits xs
  ~~~~

- [D45] `Indexed` is defined at `examples/zlib/inflate/specs/Entries.antt:103`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Indexed : (bits : ℕ) → List Step → List ℕ → Type 0
  Indexed bits steps totals = bits ≤ 12 × 2 ^ bits ≤ length steps × 2 ^ bits ≤ length totals
  ~~~~

- [R252] rad2v reads `tables::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R253] rad2v reads `tables::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R254] rad2v reads `tables::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S33] Proved (crate verdict): `tables::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 39

> If it returns, `IsReport self (words walker.now) result` holds [C204]. `IsReport` is defined in examples/ray_tracer/fast/specs/Crowds.antt at line 42 as `report.thing` being at most `length guide.things.now`, and, for every `it` of type `Course` that follows `w`, if `report.is_done` is `true` then `EndsAt it (canonicalize report.t) report.thing` [D153]. `words` is defined in examples/ray_tracer/kernel/specs/Steps.antt at line 24 so that `words list i` is `get_or list i 0` [D152, C204].

Program: `examples/ray_tracer/fast`. About: `walker::Guide::report`.

Facts it cites:

- [C204] If it returns, this holds: `IsReport self (words walker.now) result`.
- [D153] `IsReport` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:42`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsReport : Words → Report → Type 1
    IsReport w report =
        (report.thing ≤ length guide.things.now)
        × ((it : Course)
            → Follows it w
            → report.is_done ≡ true
            → EndsAt it (canonicalize report.t) report.thing)
  ~~~~

- [D152] `words` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub words : List ℕ → Words
  words list i = get_or list i 0
  ~~~~

- [C204] If it returns, this holds: `IsReport self (words walker.now) result`.

What those rest on:

- [A80] The author says, of `walker::Guide::report`: "The tests on a walker's words mustn't branch, since they are hard to predict."
- [D185] `Course` is defined at `examples/ray_tracer/fast/specs/Refines.antt:101`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Course : Type 0 where
    pub from : Triple
    pub toward : Triple
    pub inverse : Triple
  ~~~~

- [D280] `length` is defined at `examples/ray_tracer/optics/specs/Space.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub length : Vec → ℝ
  length v = sqrt (v · v)
  ~~~~

- [D295] `Words` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Words : Type 0
  Words = ℕ → ℕ
  ~~~~

- [D300] `EndsAt` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:34`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record EndsAt (it : Course) (t : Float) (number : ℕ) : Type 1 where
      pub finds : (r : Ray)
          → Tracks it r
          → IsTime t
            × ((thing : Thing) → Mem thing guide.things.now → Clears r thing.shape t)
            × ((t ≡ far)
                ⊎ ((real t ≺ whole 16) × IsStopped guide.things.now guide.wanted it t number r))
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R1164] rad2v reads `walker::Guide::report`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1165] rad2v reads `walker::Guide::report`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1166] rad2v reads `walker::Guide::report`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S156] Proved (crate verdict): `walker::Guide::report` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 40

> If `Flag::drop` returns, then `dropped self` holds [C1].

Program: `tests/programs/destructors/layouts`. About: `Flag::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R16] rad2v reads `Flag::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `Flag::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R18] rad2v reads `Flag::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Flag::drop` is part of crate `tests/programs/destructors/layouts`, whose verdict build succeeded.

## 41

> The `for` clause named `x86-64-v4+vbmi2+vnni+vpopcntdq` is `specs.in_avx512 width64` [C8]. `in_avx512` is defined as `Width → Body` as `in_avx512 w = body (...)` using `set_operands`, `each`, `vcmp`, `kmovq_out`, `tried`, `arithmetic`, `vextract`, and `mix_vector` [D2].

Program: `tests/programs/assembly/floats`. About: `f64_in_avx512`.

Facts it cites:

- [C8] Its `for` clause (named `x86-64-v4+vbmi2+vnni+vpopcntdq`): `specs.in_avx512 width64`.
- [D2] `in_avx512` is defined at `tests/programs/assembly/floats/specs/Lib.antt:90`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub in_avx512 : Width → Body
  in_avx512 w = body (
      set_operands w 0
      ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ])
      ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1 ∷ mix)
      ++ tried wide (arithmetic w)
      ++ wide (vextract 5 4) ∷ mix_vector 4
      ++ mix_vector 5)
  ~~~~

What those rest on:

- [A3] The author says, of the definition `arithmetic`: "These write vector 3."
- [A4] The author says, of the definition `set_operands`: "Vectors 0, 1 and 2 are the operands, each a lane ahead of the last."
- [A5] The author says, of the definition `tried`: "Vector 4 adds up the results, and turns by a byte after each."
- [A6] The author says, of the definition `set_vector`: "The vector `to` gets 256 bits of them, from the `first` on."
- [D3] `arithmetic` is defined at `tests/programs/assembly/floats/specs/Lib.antt:58`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub arithmetic : Width → List Instruction
  arithmetic w =
      each [ F.sum, F.difference, F.product, F.quotient, F.least, F.greatest,
          F.fused false false F.roles132, F.fused false true F.roles213,
          F.fused true false F.roles231, F.fused true true F.roles231 ]
        (λ o. [ on_floats o w 3 0 (vreg 1) ])
      ++ each [ F.root, F.from_integer, F.to_integer, F.to_other_width, F.whole ties_even,
            F.whole toward_negative, F.whole toward_positive, F.whole toward_zero ]
          λ o. [ of_floats o w 3 (vreg 1) ]
  ~~~~

- [D4] `body` is defined at `tests/programs/assembly/floats/specs/Lib.antt:82`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub body : List Instruction → Body
  body code = record { code = mov rax (imm 1) ∷ code ++ [ vzeroupper, ret ]; Claims = Unit }
  ~~~~

- [D6] `each` is defined at `tests/programs/assembly/floats/specs/Lib.antt:20`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub each : {A : Type 0} → List A → (A → List Instruction) → List Instruction
  each [] _ = []
  each (it ∷ rest) f = f it ++ each rest f
  ~~~~

- [D7] `mix_vector` is defined at `tests/programs/assembly/floats/specs/Lib.antt:51`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub mix_vector : ℕ → List Instruction
  mix_vector from = each [ 0, 1, 2, 3 ] λ k. vpermq 15 from k ∷ vmovq_out rcx 15 ∷ mix
  ~~~~

- [D8] `set_operands` is defined at `tests/programs/assembly/floats/specs/Lib.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub set_operands : Width → (first : ℕ) → List Instruction
  set_operands w first = each [ 0, 1, 2 ] λ k. set_vector w k (first + k)
  ~~~~

- [D9] `tried` is defined at `tests/programs/assembly/floats/specs/Lib.antt:75`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub tried : (at_length : Instruction → Instruction) → List Instruction → List Instruction
  tried at_length all =
      at_length (vmov 4 (vreg 0))
      ∷ each all λ it.
        each [ vmov 3 (vreg 2), it, vpadd size32 4 4 (vreg 3), vpalignr 1 4 4 (vreg 4) ]
          λ step. [ at_length step ]
  ~~~~

- [D10] `mix` is defined at `tests/programs/assembly/floats/specs/Lib.antt:48`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub mix : List Instruction
  mix = [ imul_imm rax (reg rax) 0x0100_0193, add rax (reg rcx) ]
  ~~~~

- [D11] `set_vector` is defined at `tests/programs/assembly/floats/specs/Lib.antt:37`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub set_vector : Width → (to first : ℕ) → List Instruction
  set_vector w to first =
      let at = word w λ k. get_or (awkward w) (first + k) 0 in
      let half = λ (into k : ℕ). [ mov rcx (imm (at k)), vmovq into rcx, mov rcx (imm (at (k + 1))),
        vmovq 15 rcx, narrow (vpunpckl size64 into into (vreg 15)) ] in
      half to 0 ++ half 14 2 ++ [ vinsert to to 14 ]
  ~~~~

- [D12] `tests` is defined at `tests/programs/assembly/floats/specs/Lib.antt:54`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub tests : List F.Test
  tests = [ F.equal, F.less, F.at_most, F.not_equal, F.not_less, F.not_at_most ]
  ~~~~

- [R10] rad2v reads `f64_in_avx512`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R11] rad2v reads `f64_in_avx512`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R12] rad2v reads `f64_in_avx512`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `f64_in_avx512` is part of crate `tests/programs/assembly/floats`, whose verdict build succeeded.

## 42

> [C179, D136]. `HasPixels` is defined as `IsWorld it.scene.now it.world.now × (end ≤ it.scene.now.width * it.scene.now.height)`, with `end` given as `start + count`. [D136, C179]

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

Facts it cites:

- [C179] The caller must ensure, before each call: `HasPixels self (start + count)`.
- [D136] `HasPixels` is defined at `examples/ray_tracer/fast/specs/Bands.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasPixels : (end : ℕ) → Type 1
    HasPixels end =
        IsWorld it.scene.now it.world.now × (end ≤ it.scene.now.width * it.scene.now.height)
  ~~~~

- [D136] `HasPixels` is defined at `examples/ray_tracer/fast/specs/Bands.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasPixels : (end : ℕ) → Type 1
    HasPixels end =
        IsWorld it.scene.now it.world.now × (end ≤ it.scene.now.width * it.scene.now.height)
  ~~~~

- [C179] The caller must ensure, before each call: `HasPixels self (start + count)`.

What those rest on:

- [A141] The author says, of the definition `height`: "How far x is above the one of two planes that is turned to a ray."
- [D102] `IsWorld` is defined at `examples/ray_tracer/fast/specs/Pixels.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsWorld (scene : Scene) (world : World) : Type 1 where
    pub tree : IsTree scene.things world.tree
    pub surfaces : IsTableOf scene.things world.surfaces
    pub sky : IsColor world.sky scene.sky
    pub sun : IsColor world.sun scene.sun.color
  ~~~~

- [D320] `height` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:108`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub height : (rises : Bool) (low high x : ℝ) → ℝ
  height rises low high x = cond rises (low - x) (x - high)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 43

> `node` constructs a node with a value and a list of children. [D6]

Program: `vec (P2's facts)`.

Facts it cites:

- [D6] `node` is defined at `app/specs/Lib.antt:21`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub node : (value : ℕ) (children : List Node) → Node
  node value children = record { value = value; children = forest children }
  ~~~~

What those rest on:

- [D7] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D8] `Node` is defined at `app/specs/Lib.antt:13`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Node : Type 0 where
    pub value : ℕ
    pub children : Forest
  ~~~~

- [D9] `forest` is defined at `app/specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub forest : List Node → Forest
  forest [] = empty
  forest (node ∷ rest) = first node.value node.children (forest rest)
  ~~~~

## 44

> `is_header` validates the zlib header bytes. [D51]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D51] `is_header` is defined at `examples/zlib/format/specs/Zlib.antt:16`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_header : (cmf flg : ℕ) → Bool
  is_header cmf flg =
      cmf % 16 == 8 && cmf / 16 ≤? 7 && (cmf * 256 + flg) % 31 == 0 && flg / 32 % 2 == 0
  ~~~~

What those rest on:

- [A25] The author says, of the definition `is_header`: "CM is 8, CINFO is at most 7, FCHECK holds, and FDICT is clear."
- [D29] `Bool` comes from AnTT's logic libraries (`../antt/lib/src/Bool.antt:30`); rad2v does not unfold it.

  ~~~~
  pub data Bool : Type 0 where
    false true : Bool
  ~~~~

## 45

> The caller must ensure, before each call, that `IsGuide self` holds [C203, D49]. `IsGuide` is defined in examples/ray_tracer/fast/specs/Crowds.antt at line 28 as `IsTree guide.things.now guide.tree.now` together with `IsSmall guide.things.now guide.tree.now` [D49].

Program: `examples/ray_tracer/fast`. About: `walker::Guide::report`.

Facts it cites:

- [C203] The caller must ensure, before each call: `IsGuide self`.
- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

What those rest on:

- [A80] The author says, of `walker::Guide::report`: "The tests on a walker's words mustn't branch, since they are hard to predict."
- [A118] The author says, of the definition `IsSmall`: "So every link and cause fits in a word."
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

- [D230] `IsSmall` is defined at `examples/ray_tracer/fast/specs/Walkers.antt:84`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsSmall : List Thing → Tree → Type 0
  IsSmall things tree =
      (length things < 2 ^ 27) × (length tree.boxes < 2 ^ 27) × (length tree.balls < 2 ^ 27)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R1164] rad2v reads `walker::Guide::report`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1165] rad2v reads `walker::Guide::report`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1166] rad2v reads `walker::Guide::report`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S156] Proved (crate verdict): `walker::Guide::report` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 46

> The caller must ensure `specs.HasRoom self.old bits` before the call. [C77]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C77] The caller must ensure, before each call (named `room`): `specs.HasRoom self.old bits`.

What those rest on:

- [A41] The author says, of the definition `bits`: "each byte's eight bits, the lowest first"
- [D15] `bits` is defined at `examples/zlib/format/specs/Bits.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bits : List ℕ → List ℕ
  bits [] = []
  bits (x ∷ xs) = lsb 8 x ++ bits xs
  ~~~~

- [D19] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasRoom : Table → ℕ → Type 0
  HasRoom t bits = Indexed bits t.steps t.totals
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 47

> When `impl-Node-sum` returns, the result equals the sum of the node's values. [C14]

Program: `vec (P2's facts)`. About: `impl-Node-sum`.

Facts it cites:

- [C14] If it returns, this holds: `result ≡ specs.sum self.now`.

What those rest on:

- [D3] `sum` is defined at `app/specs/Lib.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub sum : Node → ℕ
  sum it = it.value + total it.children
  ~~~~

- [R35] rad2v reads `impl-Node-sum`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R36] rad2v reads `impl-Node-sum`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R37] rad2v reads `impl-Node-sum`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S14] Proved (crate verdict): `impl-Node-sum` is part of crate `app`, whose verdict build succeeded.

## 48

> The caller must ensure, before each call: `IsTree guide.things.now guide.tree.now` [C64]. `IsTree` is a record type containing `sound`, `root`, and `complete` fields [D25].

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::cast`.

Facts it cites:

- [C64] The caller must ensure, before each call: `IsTree guide.things.now guide.tree.now`.
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

What those rest on:

- [A116] The author says, of the definition `Holds`: "Some way down from the link leads to the shape, through boxes that all enclose it."
- [D19] `IsAround` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:83`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsAround : Shape → Option Boxes → Type 1
  IsAround shape none = (p : Vec) → ¬ (p ∈ grown shape 𝟘)
  IsAround shape (some it) = (i : ℕ) → Fits (box it i) shape × Encloses (box it i) shape
  ~~~~

- [D26] `IsSound` is defined at `examples/ray_tracer/fast/specs/Trees.antt:76`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsSound (things : List Thing) (tree : Tree) : Type 0 where
    pub wired : IsWired tree
    pub nodes : (node lane : ℕ)
        → node < length tree.boxes
        → lane < LANES
        → Names things (box (boxes_at tree node) lane) (link_at tree node lane)
    pub rows : (row lane : ℕ)
        → row < length tree.balls
        → lane < LANES
        → IsThing things (number_at tree row lane) (IsRound (orb (balls_at tree row) lane))
  ~~~~

- [D216] `Holds` is defined at `examples/ray_tracer/fast/specs/Trees.antt:97`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub data Holds (tree : Tree) (shape : Shape) : (link : ℕ) → Type 1 where
    by_lane : {link : ℕ} (lane : ℕ)
        → (link % 8 ≡ 0) × (link / 8 < length tree.boxes) × (lane < LANES)
        → Encloses (box (boxes_at tree (link / 8)) lane) shape
        → Suits shape (box (boxes_at tree (link / 8)) lane) (link_at tree (link / 8) lane)
        → (link_at tree (link / 8) lane % 8 ≤ 4 → Holds tree shape (link_at tree (link / 8) lane))
        → Holds tree shape link
    by_row : {link : ℕ} (row lane : ℕ)
        → IsRowOf link row × (row < length tree.balls) × (lane < LANES)
        → IsRound (orb (balls_at tree row) lane) shape
        → Holds tree shape link
  ~~~~

- [D280] `length` is defined at `examples/ray_tracer/optics/specs/Space.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub length : Vec → ℝ
  length v = sqrt (v · v)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R369] rad2v reads `crowd::Crowd::cast`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R370] rad2v reads `crowd::Crowd::cast`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R371] rad2v reads `crowd::Crowd::cast`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S46] Proved (crate verdict): `crowd::Crowd::cast` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 49

> This total function removes the last element of the vector, returning it if present, and updates the vector's state accordingly. [C9, C10, M6, R24, R25, R26, S7, S15]

Program: `vec (P2's facts)`. About: `impl-Vec-T-pop`.

Facts it cites:

- [C9] If it returns, this holds (named `if_empty`): `result ≡ None → (self.old ≡ []) × (self.new ≡ [])`.
- [C10] If it returns, this holds (named `otherwise_last`): `(last : T) → result ≡ Some last → self.old ≡ self.new ++ [ last ]`.
- [M6] `impl-Vec-T-pop` is marked `#[total]`: it doesn't panic, and it ends.
- [R24] rad2v reads `impl-Vec-T-pop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R25] rad2v reads `impl-Vec-T-pop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R26] rad2v reads `impl-Vec-T-pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S7] Proved (crate verdict): `impl-Vec-T-pop` is part of crate `vec`, whose verdict build succeeded.
- [S15] Proved (crate verdict): the verdict build of crate `vec` succeeded, so every function in it that the build covers is proved against its contract.

What those rest on:

- [D10] `total` is defined at `app/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub total : Forest → ℕ
  total empty = 0
  total (first value children rest) = value + total children + total rest
  ~~~~

## 50

> If the function returns, the buffer length remains unchanged. [C7]

Program: `cat (P2's facts)`. About: `io-read`.

Facts it cites:

- [C7] If it returns, this holds (named `same_length`): `length buffer.new ≡ length buffer.old`.

What those rest on:

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [R21] rad2v reads `io-read`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R22] rad2v reads `io-read`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R23] rad2v reads `io-read`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S3] library: status not ingested. `io-read` is in Rattle's library; rad2v reads its contract but not its proof status.

## 51

> If it returns, `IsReport self (words walker.now) result` holds, where `IsReport` is defined as `(report.thing ≤ length guide.things.now) × ((it : Course) → Follows it w → report.is_done ≡ true → EndsAt it (canonicalize report.t) report.thing)` and `words` is defined as `get_or list i 0`. [C204, D153, D152]

Program: `examples/ray_tracer/fast`. About: `walker::Guide::report`.

Facts it cites:

- [C204] If it returns, this holds: `IsReport self (words walker.now) result`.
- [D153] `IsReport` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:42`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsReport : Words → Report → Type 1
    IsReport w report =
        (report.thing ≤ length guide.things.now)
        × ((it : Course)
            → Follows it w
            → report.is_done ≡ true
            → EndsAt it (canonicalize report.t) report.thing)
  ~~~~

- [D152] `words` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub words : List ℕ → Words
  words list i = get_or list i 0
  ~~~~

What those rest on:

- [A80] The author says, of `walker::Guide::report`: "The tests on a walker's words mustn't branch, since they are hard to predict."
- [D185] `Course` is defined at `examples/ray_tracer/fast/specs/Refines.antt:101`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Course : Type 0 where
    pub from : Triple
    pub toward : Triple
    pub inverse : Triple
  ~~~~

- [D280] `length` is defined at `examples/ray_tracer/optics/specs/Space.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub length : Vec → ℝ
  length v = sqrt (v · v)
  ~~~~

- [D295] `Words` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Words : Type 0
  Words = ℕ → ℕ
  ~~~~

- [D300] `EndsAt` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:34`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record EndsAt (it : Course) (t : Float) (number : ℕ) : Type 1 where
      pub finds : (r : Ray)
          → Tracks it r
          → IsTime t
            × ((thing : Thing) → Mem thing guide.things.now → Clears r thing.shape t)
            × ((t ≡ far)
                ⊎ ((real t ≺ whole 16) × IsStopped guide.things.now guide.wanted it t number r))
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R1164] rad2v reads `walker::Guide::report`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1165] rad2v reads `walker::Guide::report`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1166] rad2v reads `walker::Guide::report`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S156] Proved (crate verdict): `walker::Guide::report` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 52

> If it returns, `is_clone self.now result` holds [C1].

Program: `tests/programs/vec/app`. About: `Node::clone`.

Facts it cites:

- [C1] If it returns, this holds: `is_clone self.now result`.

What those rest on:

- [R2] rad2v reads `Node::clone`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R3] rad2v reads `Node::clone`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R4] rad2v reads `Node::clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Node::clone` is part of crate `tests/programs/vec/app`, whose verdict build succeeded.

## 53

> If it panics, `specs.Either self.now λ half. T-Score.score-allows this-call (record { now = half }) panic` holds [C3, D2].

Program: `tests/programs/separate/b`. About: `Pair::score`.

Facts it cites:

- [C3] If it panics, this holds: `specs.Either self.now λ half. T-Score.score-allows this-call (record { now = half }) panic`.
- [D2] `Either` is defined at `tests/programs/separate/b/specs/Lib.antt:10`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Either {ℓ} : {T : Type 0} → T × T → (T → Type ℓ) → Type ℓ
  Either pair P = P pair.0 ⊎ P pair.1
  ~~~~

What those rest on:

- [R5] rad2v reads `Pair::score`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R6] rad2v reads `Pair::score`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R7] rad2v reads `Pair::score`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `Pair::score` is part of crate `tests/programs/separate/b`, whose verdict build succeeded.

## 54

> The `.old` values are those before the call and the `.new` values are those after it. [T77, C5]

Program: `tests/programs/orders/errors`. About: `Pointer::index_mut`.

Facts it cites:

- [C5] If it returns, this holds: `index_mut_gives self.old index result.old result.new self.new`.

What those rest on:

- [R47] rad2v reads `Pointer::index_mut`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R48] rad2v reads `Pointer::index_mut`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R49] rad2v reads `Pointer::index_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S14] Not run: `Pointer::index_mut` has no proof status, because a file of no crate: no build rule.

## 55

> The caller must make `holds x` true before each call to `keep`. [C4]

Program: `tests/programs/levels/inherits`. About: `keep`.

Facts it cites:

- [C4] The caller must ensure, before each call: `holds x`.

What those rest on:

- [A4] The author says, of `keep`: "The caller picks a property."
- [R8] rad2v reads `keep`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `keep`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `keep`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `keep` is part of crate `tests/programs/levels/inherits`, whose verdict build succeeded.

## 56

> `joined` concatenates a list of byte lists. [D27]

Program: `cat (P2's facts)`.

Facts it cites:

- [D27] `joined` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:64`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
  joined [] = []
  joined (first ∷ rest) = first ++ joined rest
  ~~~~

What those rest on:

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

## 57

> `Cache::drop` ensures that `dropped self` holds [C1].

Program: `tests/programs/destructors/cache`. About: `Cache::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R6] rad2v reads `Cache::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R7] rad2v reads `Cache::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R8] rad2v reads `Cache::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Cache::drop` is part of crate `tests/programs/destructors/cache`, whose verdict build succeeded.

## 58

> It ends if `specs.Both self.now λ half. T-Score.score-total_if this-call (record { now = half })` holds [C2, D1].

Program: `tests/programs/separate/b`. About: `Pair::score`.

Facts it cites:

- [C2] It ends if this holds: `specs.Both self.now λ half. T-Score.score-total_if this-call (record { now = half })`.
- [D1] `Both` is defined at `tests/programs/separate/b/specs/Lib.antt:7`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Both {ℓ} : {T : Type 0} → T × T → (T → Type ℓ) → Type ℓ
  Both pair P = P pair.0 × P pair.1
  ~~~~

What those rest on:

- [R5] rad2v reads `Pair::score`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R6] rad2v reads `Pair::score`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R7] rad2v reads `Pair::score`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `Pair::score` is part of crate `tests/programs/separate/b`, whose verdict build succeeded.

## 59

> When the function returns, `TestedBall self.now row lane packets rays.old rays.new` holds [C63]. `TestedBall` is defined as `Does λ _ _. IsBall lane` [D47].

Program: `examples/ray_tracer/fast`. About: `cast::Walk::test_ball`.

Facts it cites:

- [C63] If it returns, this holds: `TestedBall self.now row lane packets rays.old rays.new`.
- [D47] `TestedBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:143`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub TestedBall : (lane : ℕ) (packets : Set) (old new : List Rays) → Type 1
      TestedBall lane = Does λ _ _. IsBall lane
  ~~~~

What those rest on:

- [D166] `Rays` is defined at `examples/ray_tracer/fast/specs/Refines.antt:98`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Rays : Type 0
  Rays = rays-Rays
  ~~~~

- [D183] `Set` is defined at `examples/ray_tracer/lanes/specs/Sets.antt:12`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Set : Type 0
  Set = ℕ → Bool
  ~~~~

- [D223] `Does` is defined at `examples/ray_tracer/fast/specs/Walks.antt:114`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Does : Duty → (packets : Set) (old new : List Rays) → Type 1
    Does duty packets old new = Updated (AllAdvance duty) packets (packet old) (packet new)
  ~~~~

- [D225] `IsBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:140`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsBall : (lane : ℕ) → Shape → Type 1
      IsBall lane shape = Unit {1} × IsRound (orb (balls_at walk.tree.now row) lane) shape
  ~~~~

- [D290] `row` is defined at `examples/ray_tracer/lanes/specs/Lanes.antt:105`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub row : List Floats → ℕ → Floats
  row table n = get_or table n λ _. nought
  ~~~~

- [R344] rad2v reads `cast::Walk::test_ball`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R345] rad2v reads `cast::Walk::test_ball`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R346] rad2v reads `cast::Walk::test_ball`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S43] Proved (crate verdict): `cast::Walk::test_ball` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 60

> `Exits` holds when if all calls succeeded then input was read and output was correct, and if any failed then the exit status is 1. [D4]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D4] `Exits` is defined at `examples/zlib/cli/specs/Filter.antt:49`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → Type 0
    Exits status =
        (NoneFailed calls → ReadAll calls × IsRight (bytes_in 0 calls) (bytes_out 1 calls))
        × (¬ NoneFailed calls → status ≡ 1)
  ~~~~

What those rest on:

- [A9] The author says, of the definition `NoneFailed`: "No call returned an error."
- [A10] The author says, of the definition `ReadAll`: "The last read found the end of the input."
- [A12] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A13] The author says, of the definition `Exits`: "At the end: it read all and the output is right, unless a call failed. Then the status is 1."
- [A16] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D9] `ReadAll` is defined at `examples/zlib/cli/specs/Filter.antt:34`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub ReadAll : Type 0
    ReadAll =
        foldl (λ ended it. cond (is_transfer "read" 0 it) (gave_zero it) ended) false calls ≡ true
  ~~~~

- [D10] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D11] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D16] `NoneFailed` is defined at `examples/zlib/cli/specs/Filter.antt:30`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub NoneFailed : Type 0
    NoneFailed = all (λ it. elim it.result [ pos _ ↦ true | negsuc _ ↦ false ]) calls ≡ true
  ~~~~

## 61

> The new vector is the previous vector with the value appended. [C11]

Program: `vec (P2's facts)`. About: `impl-Vec-T-push`.

Facts it cites:

- [C11] If it returns, this holds: `self.new ≡ self.old ++ [ value ]`.

What those rest on:

- [R28] rad2v reads `impl-Vec-T-push`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R29] rad2v reads `impl-Vec-T-push`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R30] rad2v reads `impl-Vec-T-push`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `impl-Vec-T-push` is part of crate `vec`, whose verdict build succeeded.

## 62

> It ends if `specs.Both self.now λ half. T-Score.score-total_if this-call (record { now = half })` holds [C2]. `Both` is defined at `tests/programs/separate/b/specs/Lib.antt:7` as `P pair.0 × P pair.1`, meaning the predicate `P` holds for both elements of the pair [D1].

Program: `tests/programs/separate/b`. About: `Pair::score`.

Facts it cites:

- [C2] It ends if this holds: `specs.Both self.now λ half. T-Score.score-total_if this-call (record { now = half })`.
- [D1] `Both` is defined at `tests/programs/separate/b/specs/Lib.antt:7`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Both {ℓ} : {T : Type 0} → T × T → (T → Type ℓ) → Type ℓ
  Both pair P = P pair.0 × P pair.1
  ~~~~

What those rest on:

- [R5] rad2v reads `Pair::score`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R6] rad2v reads `Pair::score`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R7] rad2v reads `Pair::score`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `Pair::score` is part of crate `tests/programs/separate/b`, whose verdict build succeeded.

## 63

> For `instr ∷ rest`, `EncodesAll bytes (instr ∷ rest)` requires `bytes ≡ first ++ later` for some `first` and `later`, with `Encodes first instr` and `EncodesAll later rest`. [D1]

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 64

> If it panics, `specs.Either self.now λ half. T-Score.score-allows this-call (record { now = half }) panic` holds [C3]. `Either` is defined at `tests/programs/separate/b/specs/Lib.antt:10` as `P pair.0 ⊎ P pair.1`, meaning the predicate `P` holds for one of the two elements of the pair [D2].

Program: `tests/programs/separate/b`. About: `Pair::score`.

Facts it cites:

- [C3] If it panics, this holds: `specs.Either self.now λ half. T-Score.score-allows this-call (record { now = half }) panic`.
- [D2] `Either` is defined at `tests/programs/separate/b/specs/Lib.antt:10`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Either {ℓ} : {T : Type 0} → T × T → (T → Type ℓ) → Type ℓ
  Either pair P = P pair.0 ⊎ P pair.1
  ~~~~

What those rest on:

- [R5] rad2v reads `Pair::score`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R6] rad2v reads `Pair::score`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R7] rad2v reads `Pair::score`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `Pair::score` is part of crate `tests/programs/separate/b`, whose verdict build succeeded.

## 65

> Before each call named `twice`, the caller must ensure `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)` [C7].

Program: `tests/programs/writers`. About: `greet_twice`.

Facts it cites:

- [C7] The caller must ensure, before each call (named `twice`): `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)`.

What those rest on:

- [D3] `greetings` is defined at `tests/programs/writers/specs/Bytes.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greetings : List ℕ
  greetings = greeting ++ greeting
  ~~~~

- [R12] rad2v reads `greet_twice`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R13] rad2v reads `greet_twice`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R14] rad2v reads `greet_twice`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `greet_twice` is part of crate `tests/programs/writers`, whose verdict build succeeded.

## 66

> `impl-Vec-T-push` appends a value to the vector. [C11, R28, R29, R30]

Program: `vec (P2's facts)`. About: `impl-Vec-T-push`.

Facts it cites:

- [C11] If it returns, this holds: `self.new ≡ self.old ++ [ value ]`.
- [R28] rad2v reads `impl-Vec-T-push`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R29] rad2v reads `impl-Vec-T-push`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R30] rad2v reads `impl-Vec-T-push`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

What those rest on:

- [S9] Proved (crate verdict): `impl-Vec-T-push` is part of crate `vec`, whose verdict build succeeded.

## 67

> [C6, D3] `bytes_in 0` after must equal `bytes_in 0` before `++ read`, and `bytes_out 1` after must equal `bytes_out 1` before `++ written`, so `byte` is appended to `bytes_out 1`.

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

Facts it cites:

- [C6] Of the system calls that it made, once it returns, this holds: `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.
- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

What those rest on:

- [A7] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A8] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D4] `UnlessStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0
  UnlessStopped none calls _ = IsStopped calls
  UnlessStopped (some it) _ Holds = Holds it
  ~~~~

- [D25] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D26] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D27] `is_standard` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_standard : Exchange → Bool
  is_standard call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 68

> If `io-write` returns a count, that count does not exceed the bytes to write. [C16]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C16] If it returns, this holds: `(count : ℕ) → result ≡ Ok count → count ≤ length bytes.now`.

What those rest on:

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 69

> `io-read` never panics. [C11]

Program: `cat (P2's facts)`. About: `io-read`.

Facts it cites:

- [C11] It never panics (`panics_only_if { ⊥ }`).

What those rest on:

- [R21] rad2v reads `io-read`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R22] rad2v reads `io-read`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R23] rad2v reads `io-read`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S3] library: status not ingested. `io-read` is in Rattle's library; rad2v reads its contract but not its proof status.

## 70

> The caller must ensure `specs.Canonical self.old.code` before the call. [C76]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C76] The caller must ensure, before each call (named `canonical`): `specs.Canonical self.old.code`.

What those rest on:

- [D38] `Canonical` is defined at `examples/zlib/common/specs/Codes.antt:27`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Canonical (c : Code) : Type 0 where
    pub code : IsCode (lengths_of c)
    pub few : length (lengths_of c) ≤ 288
    pub measured : Measured c
    pub first : (l : ℕ) → 1 ≤ l → l ≤ 16 → get_or c.first l 0 ≡ below (lengths_of c) l
    pub sorted :
        (v : ℕ) → 1 ≤ get_or (lengths_of c) v 0 → get_or c.sorted (place (lengths_of c) v) 0 ≡ v
    pub listed : (l k : ℕ)
        → 1 ≤ l
        → l ≤ 15
        → get_or c.first l 0 ≤ k
        → k < get_or c.first (l + 1) 0
        → Listed c l k
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 71

> It is total if `bounds-end call` and `0 < count` [C2].

Program: `tests/programs/triples/marks/conditions`. About: `size_of`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.

What those rest on:

- [R8] rad2v reads `size_of`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R9] rad2v reads `size_of`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R10] rad2v reads `size_of`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `size_of` is part of crate `tests/programs/triples/marks/conditions`, whose verdict build succeeded.

## 72

> The caller must ensure `specs.IsEquality T-Clone.is_clone` before each call `clones_equal` [C13]. `IsEquality` is defined as `(original clone : A) → is_clone original clone → clone ≡ original` at `library/core/specs/Traits/Clone.antt:25` [D5].

Program: `tests/programs/queue/tree`. About: `shift`.

Facts it cites:

- [C13] The caller must ensure, before each call (named `clones_equal`): `specs.IsEquality T-Clone.is_clone`.
- [D5] `IsEquality` is defined at `library/core/specs/Traits/Clone.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsEquality : {A : Type 0} → Relation A → Type 0
  IsEquality {A} is_clone = (original clone : A) → is_clone original clone → clone ≡ original
  ~~~~

What those rest on:

- [A4] The author says, of `shift`: "Gives each node its parent's label."
- [D26] `Relation` is defined at `library/core/specs/Traits/Clone.antt:11`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Relation : Type 0 → Type 1
  Relation A = (original clone : A) → Type 0
  ~~~~

- [R16] rad2v reads `shift`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `shift`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R18] rad2v reads `shift`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `shift` is part of crate `tests/programs/queue/tree`, whose verdict build succeeded.

## 73

> If it returns, this holds: `AllKeep guide self.old self.new` [C69]. `AllKeep` is defined as `(old new : Crowd) → Type 1 AllKeep old new = (n : ℕ) (it : Course) → Follows it (grid old.walkers n) → Follows it (grid new.walkers n)` [D51].

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [C69] If it returns, this holds: `AllKeep guide self.old self.new`.
- [D51] `AllKeep` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:61`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub AllKeep : (old new : Crowd) → Type 1
    AllKeep old new =
        (n : ℕ) (it : Course) → Follows it (grid old.walkers n) → Follows it (grid new.walkers n)
  ~~~~

What those rest on:

- [D185] `Course` is defined at `examples/ray_tracer/fast/specs/Refines.antt:101`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Course : Type 0 where
    pub from : Triple
    pub toward : Triple
    pub inverse : Triple
  ~~~~

- [D231] `grid` is defined at `examples/ray_tracer/kernel/specs/Steps.antt:27`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub grid : List (List ℕ) → ℕ → Words
  grid lists n = words (get_or lists n [])
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 74

> The caller must ensure, before each call, that `holds x` is true. [C4]

Program: `tests/programs/levels/inherits`. About: `keep`.

Facts it cites:

- [C4] The caller must ensure, before each call: `holds x`.

What those rest on:

- [A4] The author says, of `keep`: "The caller picks a property."
- [R8] rad2v reads `keep`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `keep`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `keep`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `keep` is part of crate `tests/programs/levels/inherits`, whose verdict build succeeded.

## 75

> If it returns, `TestedBall self.now row lane packets rays.old rays.new` holds [C63]. `TestedBall` is defined in `examples/ray_tracer/fast/specs/Walks.antt:143` [D47].

Program: `examples/ray_tracer/fast`. About: `cast::Walk::test_ball`.

Facts it cites:

- [C63] If it returns, this holds: `TestedBall self.now row lane packets rays.old rays.new`.
- [D47] `TestedBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:143`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub TestedBall : (lane : ℕ) (packets : Set) (old new : List Rays) → Type 1
      TestedBall lane = Does λ _ _. IsBall lane
  ~~~~

What those rest on:

- [D166] `Rays` is defined at `examples/ray_tracer/fast/specs/Refines.antt:98`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Rays : Type 0
  Rays = rays-Rays
  ~~~~

- [D183] `Set` is defined at `examples/ray_tracer/lanes/specs/Sets.antt:12`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Set : Type 0
  Set = ℕ → Bool
  ~~~~

- [D223] `Does` is defined at `examples/ray_tracer/fast/specs/Walks.antt:114`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Does : Duty → (packets : Set) (old new : List Rays) → Type 1
    Does duty packets old new = Updated (AllAdvance duty) packets (packet old) (packet new)
  ~~~~

- [D225] `IsBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:140`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsBall : (lane : ℕ) → Shape → Type 1
      IsBall lane shape = Unit {1} × IsRound (orb (balls_at walk.tree.now row) lane) shape
  ~~~~

- [D290] `row` is defined at `examples/ray_tracer/lanes/specs/Lanes.antt:105`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub row : List Floats → ℕ → Floats
  row table n = get_or table n λ _. nought
  ~~~~

- [R344] rad2v reads `cast::Walk::test_ball`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R345] rad2v reads `cast::Walk::test_ball`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R346] rad2v reads `cast::Walk::test_ball`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S43] Proved (crate verdict): `cast::Walk::test_ball` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 76

> [C13]. `color` is defined at `examples/ray_tracer/optics/specs/Space.antt:55` as a function from `Color` to `Vec`, equal to `vec (whole c.red / 255) (whole c.green / 255) (whole c.blue / 255)`. [D16]

Program: `examples/ray_tracer/plain`. About: `numbers::color`.

Facts it cites:

- [C13] If it returns, this holds: `result ≋ color c`.
- [D16] `color` is defined at `examples/ray_tracer/optics/specs/Space.antt:55`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub color : Color → Vec
  color c = vec (whole c.red / 255) (whole c.green / 255) (whole c.blue / 255)
  ~~~~

What those rest on:

- [D48] `Vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Vec : Type 1 where
    pub x : ℝ
    pub y : ℝ
    pub z : ℝ
  ~~~~

- [D63] `vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:27`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub vec : ℝ → ℝ → ℝ → Vec
  vec x y z = record { x = x; y = y; z = z }
  ~~~~

- [R65] rad2v reads `numbers::color`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R66] rad2v reads `numbers::color`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R67] rad2v reads `numbers::color`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] Proved (crate verdict): `numbers::color` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 77

> Upon returning, the result must match the decoded outcome of the write operation. [C18]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C18] Of the system calls that it made, once it returns, this holds: `(it : specs.io.Writes file bytes.now io.old io.new) × (result ≡ specs.io.decode Ok (λ error. Err (record { field-0 = error })) it.call.result)`.

What those rest on:

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 78

> [C76] `Canonical` is a record defined at `examples/zlib/common/specs/Codes.antt:27`, with fields including `code`, `few`, `measured`, `first`, `sorted` and `listed`. [D38]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C76] The caller must ensure, before each call (named `canonical`): `specs.Canonical self.old.code`.
- [D38] `Canonical` is defined at `examples/zlib/common/specs/Codes.antt:27`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Canonical (c : Code) : Type 0 where
    pub code : IsCode (lengths_of c)
    pub few : length (lengths_of c) ≤ 288
    pub measured : Measured c
    pub first : (l : ℕ) → 1 ≤ l → l ≤ 16 → get_or c.first l 0 ≡ below (lengths_of c) l
    pub sorted :
        (v : ℕ) → 1 ≤ get_or (lengths_of c) v 0 → get_or c.sorted (place (lengths_of c) v) 0 ≡ v
    pub listed : (l k : ℕ)
        → 1 ≤ l
        → l ≤ 15
        → get_or c.first l 0 ≤ k
        → k < get_or c.first (l + 1) 0
        → Listed c l k
  ~~~~

What those rest on:

- [A53] The author says, of the definition `Listed`: "the symbol at place k has a code of l bits"
- [A54] The author says, of the definition `below`: "how many are shorter than l bits"
- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D36] `get_or` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:29`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_or : List A → ℕ → A → A
    get_or [] n d = d
    get_or (x ∷ xs) zero d = x
    get_or (x ∷ xs) (suc n) d = get_or xs n d
  ~~~~

- [D61] `Measured` is defined at `examples/zlib/common/specs/Codes.antt:18`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Measured : Code → Type 0
  Measured c = (l : ℕ) → l ≤ 15 → get_or c.used l 0 ≡ limit (lengths_of c) l
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D81] `Listed` is defined at `examples/zlib/common/specs/Codes.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Listed (c : Code) (l k : ℕ) : Type 0 where
    pub inside : k < 288
    pub at : At (lengths_of c) (get_or c.sorted k 0) l (get_or c.words k 0)
    pub fits : get_or c.words k 0 < 2 ^ l
  ~~~~

- [D82] `below` is defined at `examples/zlib/lemmas/specs/Counts.antt:113`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub below : List ℕ → ℕ → ℕ
  below ls zero = zero
  below ls (suc l) = below ls l + count ls l
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 79

> [C13] `IsEquality` is defined as: for every `original` of type `A` and every `clone`, if `is_clone original clone` holds, then `clone ≡ original`. [D5]

Program: `tests/programs/queue/tree`. About: `shift`.

Facts it cites:

- [C13] The caller must ensure, before each call (named `clones_equal`): `specs.IsEquality T-Clone.is_clone`.
- [D5] `IsEquality` is defined at `library/core/specs/Traits/Clone.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsEquality : {A : Type 0} → Relation A → Type 0
  IsEquality {A} is_clone = (original clone : A) → is_clone original clone → clone ≡ original
  ~~~~

What those rest on:

- [A4] The author says, of `shift`: "Gives each node its parent's label."
- [D26] `Relation` is defined at `library/core/specs/Traits/Clone.antt:11`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Relation : Type 0 → Type 1
  Relation A = (original clone : A) → Type 0
  ~~~~

- [R16] rad2v reads `shift`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `shift`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R18] rad2v reads `shift`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `shift` is part of crate `tests/programs/queue/tree`, whose verdict build succeeded.

## 80

> The caller must ensure, before each call: `CallsEnd this-call shape.old` [C3].

Program: `tests/programs/steps/twins`. About: `halve`.

Facts it cites:

- [C3] The caller must ensure, before each call: `CallsEnd this-call shape.old`.

What those rest on:

- [R36] rad2v reads `halve`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R37] rad2v reads `halve`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R38] rad2v reads `halve`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] Proved (crate verdict): `halve` is part of crate `tests/programs/steps/twins`, whose verdict build succeeded.

## 81

> The program reads all input from standard input, compresses it, and writes the result to standard output, exiting with 0 on success or 1 if any read or write fails.

Program: `zlib-compress (P2's facts)`. About: `main`.

It cites no fact. The facts it was asked to word:

- [C1] After each system call that it makes, this holds: `Own (OnCourse specs.Compresses) io.log`.
- [C2] Of the system calls that it made, once it returns, this holds: `Exits (λ input stream. (result ≡ 0) × specs.Compresses input stream) (all_calls io.log) result`.
- [S1] Proved (crate verdict): `main` is part of crate `examples/zlib/compress`, whose verdict build succeeded.
- [S10] Proved (crate verdict): the verdict build of crate `examples/zlib/compress` succeeded, so every function in it that the build covers is proved against its contract.

What those rest on:

- [A7] The author says, of the definition `OnCourse`: "At any time: it wrote nothing yet, or it read all and wrote the start of a right output."
- [A8] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [A13] The author says, of the definition `Exits`: "At the end: it read all and the output is right, unless a call failed. Then the status is 1."
- [A21] The author says, of the definition `Compresses`: "What `zip::compress` ensures of the bytes that it writes."
- [D1] `OnCourse` is defined at `examples/zlib/cli/specs/Filter.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub OnCourse : Type 0
    OnCourse =
        OnlyTransfers calls
        × ((bytes_out 1 calls ≡ [])
            ⊎ (ReadAll calls
                × (rest : List ℕ) × AreBytes rest
                × IsRight (bytes_in 0 calls) (bytes_out 1 calls ++ rest)))
  ~~~~

- [D2] `Own` is defined at `library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [D3] `Compresses` is defined at `examples/zlib/compress/specs/Lib.antt:12`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Compresses : (input stream : List ℕ) → Type 0
  Compresses input stream =
      (twin.decode stream ≡ some input)
      × (length stream ≤ twin.stored_size (length input))
      × (take 1 stream ≡ [ 0x78 ])
  ~~~~

- [D4] `Exits` is defined at `examples/zlib/cli/specs/Filter.antt:49`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → Type 0
    Exits status =
        (NoneFailed calls → ReadAll calls × IsRight (bytes_in 0 calls) (bytes_out 1 calls))
        × (¬ NoneFailed calls → status ≡ 1)
  ~~~~

- [D5] `all_calls` comes from AnTT's logic libraries (`logic/descriptions/src/Io/Sessions.antt:41`); rad2v does not unfold it.

  ~~~~
  abbrev pub all_calls : Log → List Exchange
  all_calls no_calls = []
  all_calls (then_call earlier session call) =
      let has_begun = not (eqb (length (history session earlier)) 0) in
      cond ((eqb session 0 || not (is_start call)) || has_begun) (all_calls earlier ++ [ call ])
        (all_calls earlier)
  ~~~~

- [D45] `stream` is defined at `examples/zlib/format/specs/Zlib.antt:23`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub stream : ByteParser (List ℕ)
  stream = do
    cmf ← next
    flg ← next
    require (is_header cmf flg)
    out ← inflate
    expect (trailer out)
    pure out
  ~~~~

- [R3] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R4] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R5] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

## 82

> The `spec` of `size_of` is `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.

Program: `tests/programs/triples/marks/conditions`. About: `size_of`.

It cites no fact. The facts it was asked to word:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.

What those rest on:

- [R8] rad2v reads `size_of`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R9] rad2v reads `size_of`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R10] rad2v reads `size_of`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `size_of` is part of crate `tests/programs/triples/marks/conditions`, whose verdict build succeeded.

## 83

> If `Flag::drop` returns, the contract promises that `dropped self` holds. [C1]

Program: `tests/programs/destructors/layouts`. About: `Flag::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R16] rad2v reads `Flag::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `Flag::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R18] rad2v reads `Flag::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Flag::drop` is part of crate `tests/programs/destructors/layouts`, whose verdict build succeeded.

## 84

> After each system call `main` makes, the output is a prefix of the input, at most one buffer behind, with no failed calls. [C1]

Program: `cat (P2's facts)`. About: `main`.

Facts it cites:

- [C1] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.

What those rest on:

- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [R4] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R5] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded.

## 85

> `Cache::drop` promises that, if it returns, `dropped self` holds [C1].

Program: `tests/programs/destructors/cache`. About: `Cache::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R6] rad2v reads `Cache::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R7] rad2v reads `Cache::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R8] rad2v reads `Cache::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Cache::drop` is part of crate `tests/programs/destructors/cache`, whose verdict build succeeded.

## 86

> Before `io-read` is called, the caller must prove the buffer is non-empty. [C6]

Program: `cat (P2's facts)`. About: `io-read`.

Facts it cites:

- [C6] Of the system calls made before the call, the caller must ensure: `0 < length buffer.old`.

What those rest on:

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [R21] rad2v reads `io-read`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R22] rad2v reads `io-read`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R23] rad2v reads `io-read`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S3] library: status not ingested. `io-read` is in Rattle's library; rad2v reads its contract but not its proof status.

## 87

> The `spec` clause of `main` is `λ run. limited_to (λ _. all_but runs_out_of_heap) this-clauses run`.

Program: `tests/programs/allowing/growing`. About: `main`.

It cites no fact. The facts it was asked to word:

- [C5] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _. all_but runs_out_of_heap) this-clauses run`.

What those rest on:

- [R34] rad2v reads `main`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R35] rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R36] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `main` is part of crate `tests/programs/allowing/growing`, whose verdict build succeeded.

## 88

> The caller must ensure `a ≢ b` before each call to `equal_bytes`. [C18]

Program: `examples/zlib/bytes`. About: `equal_bytes`.

Facts it cites:

- [C18] The caller must ensure, before each call: `a ≢ b`.

What those rest on:

- [A5] The author says, of `equal_bytes`: "How many of the low bytes are equal."
- [R47] rad2v reads `equal_bytes`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R48] rad2v reads `equal_bytes`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R49] rad2v reads `equal_bytes`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `equal_bytes` is part of crate `examples/zlib/bytes`, whose verdict build succeeded.

## 89

> `IsAt` holds when the element at a given index in a list equals a value. [D1]

Program: `vec (P2's facts)`.

Facts it cites:

- [D1] `IsAt` is defined at `vec/specs/Elements.antt:12`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsAt : {A : Type 0} → List A → (index : ℕ) → A → Type 0
  IsAt list index x = get_elem? list index ≡ some x
  ~~~~

What those rest on:

- [D7] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D12] `get_elem?` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:34`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_elem? : List A → ℕ → Option A
    get_elem? [] i = none
    get_elem? (a ∷ l) zero = some a
    get_elem? (a ∷ l) (suc i) = get_elem? l i
  ~~~~

## 90

> `all_of` runs a parser on the entire input and returns the result only if no input remains. [D44]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D44] `all_of` is defined at `examples/zlib/format/specs/Parser.antt:67`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub all_of : Parser A → List ℕ → Option A
    all_of p input = and_then (p input) λ x rest. if length rest == 0 then some x else none
  ~~~~

What those rest on:

- [A23] The author says, of the definition `all_of`: "what p gives, if it takes the whole input"
- [A24] The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D40] `length` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [D41] `Option` comes from AnTT's logic libraries (`../antt/lib/src/Option.antt:25`); rad2v does not unfold it.

  ~~~~
  pub data Option {ℓ} (A : Type ℓ) : Type ℓ where
    none : Option A
    some : A → Option A
  ~~~~

- [D46] `Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub Parser : Type 0 → Type 0
  Parser A = List ℕ → Option (A × List ℕ)
  ~~~~

- [D47] `and_then` is defined at `examples/zlib/format/specs/Parser.antt:40`, depth 3 from a clause, as the block below shows.

  ~~~~
  unfoldable pub and_then {ℓ} :
      {A : Type 0} {X : Type ℓ} → Option (A × List ℕ) → (A → List ℕ → Option X) → Option X
  and_then none rest = none
  and_then (some found) rest = rest found.0 found.1
  ~~~~

## 91

> If it returns, `gives self other result` holds [C1].

Program: `examples/ray_tracer/scenes`. About: `tools::vector::V::add`.

Facts it cites:

- [C1] If it returns, this holds: `gives self other result`.

What those rest on:

- [R2815] rad2v reads `tools::vector::V::add`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2816] rad2v reads `tools::vector::V::add`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R2817] rad2v reads `tools::vector::V::add`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S195] Proved (crate verdict): `tools::vector::V::add` is part of crate `examples/ray_tracer/scenes`, whose verdict build succeeded.

## 92

> After each call, output lags input by at most one buffer. [C1, C2, D1, D5, D7]

Program: `cat (P2's facts)`. About: `main`.

Facts it cites:

- [C1] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.
- [C2] Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`.
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D5] `Behind` is defined at `specs/Lib.antt:33`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Behind : List Exchange → (waiting : List ℕ) → Type 0
  Behind calls waiting = Lags calls waiting × (all has_succeeded calls ≡ true)
  ~~~~

- [D7] `Lags` is defined at `specs/Lib.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Lags : List Exchange → (waiting : List ℕ) → Type 0
  Lags calls waiting =
      (all is_copying calls ≡ true) × (bytes_out 1 calls ++ waiting ≡ bytes_in 0 calls)
  ~~~~

What those rest on:

- [A3] The author says, of the definition `Behind`: "No call has failed either. After a failure, a read can give 0 before the input's end."
- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [A7] The author says, of the definition `Lags`: "It has written all that it has read but `waiting`, and has done nothing else."
- [A9] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A10] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [D3] `Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
  Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
  ~~~~

- [D4] `all_calls` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41`); rad2v does not unfold it.

  ~~~~
  abbrev pub all_calls : Log → List Exchange
  all_calls no_calls = []
  all_calls (then_call earlier session call) =
      let has_begun = not (eqb (length (history session earlier)) 0) in
      cond ((eqb session 0 || not (is_start call)) || has_begun) (all_calls earlier ++ [ call ])
        (all_calls earlier)
  ~~~~

- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D9] `all` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/language/src/Options.antt:35`); rad2v does not unfold it.

  ~~~~
  abbrev pub all : (A → Bool) → List A → Bool
    all test [] = true
    all test (first ∷ rest) = test first && all test rest
  ~~~~

- [D10] `has_succeeded` is defined at `specs/Lib.antt:29`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub has_succeeded : Exchange → Bool
  has_succeeded call = elim call.result [ pos _ ↦ true | negsuc _ ↦ false ]
  ~~~~

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [D17] `is_copying` is defined at `specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_copying : Exchange → Bool
  is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [D21] `bytes_in` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:87`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D22] `bytes_out` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:91`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [R4] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R5] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded.

## 93

> `io-write` never panics. [C19]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C19] It never panics (`panics_only_if { ⊥ }`).

What those rest on:

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 94

> It exits with status 0 if input ends normally, or status 1 if a read fails.

Program: `cat (P2's facts)`. About: `main`.

It cites no fact. The facts it was asked to word:

- [C1] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.
- [C2] Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`.
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D5] `Behind` is defined at `specs/Lib.antt:33`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Behind : List Exchange → (waiting : List ℕ) → Type 0
  Behind calls waiting = Lags calls waiting × (all has_succeeded calls ≡ true)
  ~~~~

- [D7] `Lags` is defined at `specs/Lib.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Lags : List Exchange → (waiting : List ℕ) → Type 0
  Lags calls waiting =
      (all is_copying calls ≡ true) × (bytes_out 1 calls ++ waiting ≡ bytes_in 0 calls)
  ~~~~

What those rest on:

- [A3] The author says, of the definition `Behind`: "No call has failed either. After a failure, a read can give 0 before the input's end."
- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [A7] The author says, of the definition `Lags`: "It has written all that it has read but `waiting`, and has done nothing else."
- [A9] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A10] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [D3] `Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
  Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
  ~~~~

- [D4] `all_calls` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41`); rad2v does not unfold it.

  ~~~~
  abbrev pub all_calls : Log → List Exchange
  all_calls no_calls = []
  all_calls (then_call earlier session call) =
      let has_begun = not (eqb (length (history session earlier)) 0) in
      cond ((eqb session 0 || not (is_start call)) || has_begun) (all_calls earlier ++ [ call ])
        (all_calls earlier)
  ~~~~

- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D9] `all` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/language/src/Options.antt:35`); rad2v does not unfold it.

  ~~~~
  abbrev pub all : (A → Bool) → List A → Bool
    all test [] = true
    all test (first ∷ rest) = test first && all test rest
  ~~~~

- [D10] `has_succeeded` is defined at `specs/Lib.antt:29`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub has_succeeded : Exchange → Bool
  has_succeeded call = elim call.result [ pos _ ↦ true | negsuc _ ↦ false ]
  ~~~~

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [D17] `is_copying` is defined at `specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_copying : Exchange → Bool
  is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [D21] `bytes_in` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:87`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D22] `bytes_out` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:91`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [R4] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R5] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded.

## 95

> It panics only if `bounds-panic call` or `count ≡ 9` [C2].

Program: `tests/programs/triples/marks/conditions`. About: `size_of`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.

What those rest on:

- [R8] rad2v reads `size_of`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R9] rad2v reads `size_of`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R10] rad2v reads `size_of`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `size_of` is part of crate `tests/programs/triples/marks/conditions`, whose verdict build succeeded.

## 96

> [C4]. `Receives` is a public abbreviation defined in `tests/programs/keyed/channel/specs/Lib.antt` at line 17. [D1].

Program: `tests/programs/keyed/channel`. About: `Receiver::try_receive`.

Facts it cites:

- [C4] If it returns, this holds: `specs.Receives K-Stream.allows self.old result self.new`.
- [D1] `Receives` is defined at `tests/programs/keyed/channel/specs/Lib.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Receives : (before : ℕ) → Option T → (after : ℕ) → Type 0
    Receives before (some message) after = allows before message × (after ≡ before + 1)
    Receives before none after = after ≡ before
  ~~~~

What those rest on:

- [R31] rad2v reads `Receiver::try_receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R32] rad2v reads `Receiver::try_receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R33] rad2v reads `Receiver::try_receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Receiver::try_receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 97

> `ReadAll` holds when some read call returned 0 bytes. [D9]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D9] `ReadAll` is defined at `examples/zlib/cli/specs/Filter.antt:34`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub ReadAll : Type 0
    ReadAll =
        foldl (λ ended it. cond (is_transfer "read" 0 it) (gave_zero it) ended) false calls ≡ true
  ~~~~

What those rest on:

- [A10] The author says, of the definition `ReadAll`: "The last read found the end of the input."
- [A17] The author says, of the definition `gave_zero`: "The call returned 0."
- [A18] The author says, of the definition `is_transfer`: "A transfer's arguments are its file and its size. An empty call isn't a transfer, since it gives 0 before the end of the file."
- [D19] `cond` comes from AnTT's logic libraries (`../antt/lib/src/Bool.antt:34`); rad2v does not unfold it.

  ~~~~
  abbrev pub cond : Bool → A → A → A
    cond true x y = x
    cond false x y = y
  ~~~~

- [D20] `foldl` comes from AnTT's logic libraries (`../antt/lib/src/List.antt:1214`); rad2v does not unfold it.

  ~~~~
  abbrev pub foldl : (B → A → B) → B → List A → B
    foldl f b [] = b
    foldl f b (x ∷ xs) = foldl f (f b x) xs
  ~~~~

- [D21] `gave_zero` is defined at `examples/zlib/cli/specs/Filter.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub gave_zero : Exchange → Bool
  gave_zero it = elim it.result [ pos count ↦ eqb count 0 | negsuc _ ↦ false ]
  ~~~~

- [D22] `is_transfer` is defined at `library/std/specs/System/Io.antt:36`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_transfer : (name : String) (file : ℕ) → Exchange → Bool
  is_transfer name file call =
      is_named name call.request.name
      && elim call.request.arguments as (λ _. Bool) [ [ own, suc _ ] ↦ eqb own file | _ ↦ false ]
  ~~~~

## 98

> A failure is defined as the last call being a copying operation that returned an error. [D15]

Program: `cat (P2's facts)`.

Facts it cites:

- [D15] `HasFailed` is defined at `specs/Lib.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasFailed : List Exchange → Type 0
  HasFailed calls =
      EndsWith calls λ last. (is_copying last ≡ true) × (error : ℕ) × (last.result ≡ negsuc error)
  ~~~~

What those rest on:

- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D16] `EndsWith` is defined at `specs/Lib.antt:36`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub EndsWith : List Exchange → (Exchange → Type 0) → Type 0
  EndsWith calls Holds =
      (earlier : List Exchange) × (last : Exchange) × (earlier ++ [ last ] ≡ calls) × Holds last
  ~~~~

- [D17] `is_copying` is defined at `specs/Lib.antt:17`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_copying : Exchange → Bool
  is_copying call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

## 99

> The `x86-64-v3` `for` clause is `machine_code [ vmovdqu ymm0 (at rsi 0), vmovdqu (at rdi 32) ymm0, ret ]` [C2].

Program: `tests/programs/assembly/structs`. About: `note`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `machine_code [ vmovdqu ymm0 (at rsi 0), vmovdqu (at rdi 32) ymm0, ret ]`.

What those rest on:

- [R1] rad2v reads `note`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `note`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `note`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `note` is part of crate `tests/programs/assembly/structs`, whose verdict build succeeded.

## 100

> If it returns, this holds: `result ∈ band self start count` [C180, D138].

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

Facts it cites:

- [C180] If it returns, this holds: `result ∈ band self start count`.
- [D138] `band` is defined at `examples/ray_tracer/fast/specs/Bands.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub band : (start count : ℕ) → May (List Color)
    band start count = each count λ i. pixel ε it.scene.now net.throws (start + i)
  ~~~~

What those rest on:

- [A65] The author says, of the definition `ε`: "About 500 roundings."
- [A135] The author says, of the definition `each`: "A list with one pick from each set. ∥ P ∥₁ says that P holds, and forgets its proof."
- [D64] `net` is defined at `examples/ray_tracer/fast/specs/Net.antt:115`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub net : Pattern
  net = record { sides = 16; throws = downward throw 256; enough = enough; even = even; fine = fine }
  ~~~~

- [D103] `pixel` is defined at `examples/ray_tracer/optics/specs/Picture.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  unfoldable pub pixel : (pattern : List Throw) (at : ℕ) → May Color
    pixel pattern at = do
      let bounces : ℕ = 4
      total ← sum pattern λ throw.
          sample bounces (at Nat.% scene.width) (at Nat./ scene.width)
            λ i. (whole (shifted scene.noise at throw i) + 𝟙 / 2) / 65536
      let mean = total ⊛ (𝟙 / length pattern)
      only {A = Color}
          (record { red = (← develop mean.x); green = (← develop mean.y); blue = (← develop mean.z) })
  ~~~~

- [D104] `ε` is defined at `examples/ray_tracer/fast/specs/Refines.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub ε : ℝ
  ε = rat (3 // 100_000)
  ~~~~

- [D268] `May` is defined at `examples/ray_tracer/optics/specs/May.antt:16`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub May {ℓ} : Type ℓ → Type (ℓ ⊔ 2)
  May A = A → Type 1
  ~~~~

- [D283] `each` is defined at `examples/ray_tracer/optics/specs/May.antt:41`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub each : {A : Type 0} (count : ℕ) → (ℕ → May A) → May (List A)
  each {A} count set picks =
      (length picks ≡ count) × ((i : ℕ) (a : A) → get_elem? picks i ≡ some a → ∥ a ∈ set i ∥₁)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 101

> The caller must ensure, before each call named `clones_equal`, that `specs.IsEquality T-Clone.is_clone` holds.

Program: `tests/programs/queue/tree`. About: `shift`.

It cites no fact. The facts it was asked to word:

- [C13] The caller must ensure, before each call (named `clones_equal`): `specs.IsEquality T-Clone.is_clone`.
- [D5] `IsEquality` is defined at `library/core/specs/Traits/Clone.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsEquality : {A : Type 0} → Relation A → Type 0
  IsEquality {A} is_clone = (original clone : A) → is_clone original clone → clone ≡ original
  ~~~~

What those rest on:

- [A4] The author says, of `shift`: "Gives each node its parent's label."
- [D26] `Relation` is defined at `library/core/specs/Traits/Clone.antt:11`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Relation : Type 0 → Type 1
  Relation A = (original clone : A) → Type 0
  ~~~~

- [R16] rad2v reads `shift`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `shift`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R18] rad2v reads `shift`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `shift` is part of crate `tests/programs/queue/tree`, whose verdict build succeeded.

## 102

> The `for` clause named `x86-64-v3` uses `specs.copy` [C2].

Program: `tests/programs/allowing/machine_code`. About: `same`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `specs.copy`.

What those rest on:

- [D1] `copy` is defined at `tests/programs/allowing/machine_code/specs/Lib.antt:9`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = [ mov rax (reg rdi), ret ]; Claims = Unit }
  ~~~~

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/allowing/machine_code`, whose verdict build succeeded.

## 103

> The promise applies only in the case where the call returns [C1].

Program: `examples/ray_tracer/scenes`. About: `tools::vector::V::add`.

Facts it cites:

- [C1] If it returns, this holds: `gives self other result`.

What those rest on:

- [R2815] rad2v reads `tools::vector::V::add`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2816] rad2v reads `tools::vector::V::add`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R2817] rad2v reads `tools::vector::V::add`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S195] Proved (crate verdict): `tools::vector::V::add` is part of crate `examples/ray_tracer/scenes`, whose verdict build succeeded.

## 104

> If it returns, this holds: `holds result`. [C5]

Program: `tests/programs/levels/inherits`. About: `keep`.

Facts it cites:

- [C5] If it returns, this holds: `holds result`.

What those rest on:

- [A4] The author says, of `keep`: "The caller picks a property."
- [R8] rad2v reads `keep`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `keep`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `keep`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `keep` is part of crate `tests/programs/levels/inherits`, whose verdict build succeeded.

## 105

> The `for` clause named `x86-64-v3` is `specs.copy` [C2]. `copy` is defined as a record where `code` is `mov rax (reg rdi) ∷ ret ∷ []` and `Claims` is `Unit {0}` [D1].

Program: `tests/programs/levels/assembly`. About: `same`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `specs.copy`.
- [D1] `copy` is defined at `tests/programs/levels/assembly/specs/Lib.antt:8`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = mov rax (reg rdi) ∷ ret ∷ []; Claims = Unit {0} }
  ~~~~

What those rest on:

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/levels/assembly`, whose verdict build succeeded.

## 106

> Total calculates the sum of values in a forest. [D10]

Program: `vec (P2's facts)`.

Facts it cites:

- [D10] `total` is defined at `app/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub total : Forest → ℕ
  total empty = 0
  total (first value children rest) = value + total children + total rest
  ~~~~

What those rest on:

- [D11] `Forest` is defined at `app/specs/Lib.antt:9`, depth 2 from a clause, as the block below shows.

  ~~~~
  pub data Forest : Type 0 where
    empty : Forest
    first : (value : ℕ) (children rest : Forest) → Forest
  ~~~~

## 107

> `inflate` parses deflate blocks from a bit stream. [D50]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D50] `inflate` is defined at `examples/zlib/format/specs/Deflate.antt:143`, depth 3 from a clause, as the block below shows.

  ~~~~
  unfoldable pub inflate : ByteParser (List ℕ)
  inflate = on_bits blocks
  ~~~~

What those rest on:

- [A27] The author says, of the definition `on_bits`: "Runs p on the bits of the bytes. It takes each byte of which p took a bit."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D48] `ByteParser` is defined at `examples/zlib/format/specs/Bytes.antt:10`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub ByteParser : Type 0 → Type 0
  ByteParser = Parser
  ~~~~

- [D56] `blocks` is defined at `examples/zlib/format/specs/Deflate.antt:140`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub blocks : BitParser (List ℕ)
  blocks = loop next_block []
  ~~~~

- [D57] `on_bits` is defined at `examples/zlib/format/specs/Bits.antt:40`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub on_bits : {A : Type 0} → BitParser A → ByteParser A
  on_bits p bytes = and_then (p (bits bytes)) λ x bits_left.
      let bytes_left = length bits_left / 8 in some (x, drop (length bytes - bytes_left) bytes)
  ~~~~

## 108

> If it returns, `specs.HasEntries main.new (specs.lengths_of back.now)` holds, where `HasEntries` is defined as `Filled (Entry (lengths_of t.code) ds) t` and `lengths_of` is defined as `take c.symbols c.lengths` [C111, D21, D6].

Program: `examples/zlib/inflate`. About: `tables::fill`.

Facts it cites:

- [C111] If it returns, this holds (named `filled`): `specs.HasEntries main.new (specs.lengths_of back.now)`.
- [D21] `HasEntries` is defined at `examples/zlib/inflate/specs/Entries.antt:129`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasEntries : Table → (ds : List ℕ) → Type 0
  HasEntries t ds = Filled (Entry (lengths_of t.code) ds) t
  ~~~~

- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

What those rest on:

- [D47] `Entry` is defined at `examples/zlib/inflate/specs/Entries.antt:89`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Entry : ℕ → Step → ℕ → Type 0
    Entry x step total = Numbered length_bases length_extras ls 257 x step total ⊎ Whole x step total
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D115] `Filled` is defined at `examples/zlib/inflate/specs/Entries.antt:121`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Filled (P : ℕ → Step → ℕ → Type 0) (t : Table) : Type 0 where
    pub canonical : Canonical t.code
    pub room : HasRoom t t.bits
    pub sound : Sound P t.bits t.steps t.totals
  ~~~~

- [R252] rad2v reads `tables::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R253] rad2v reads `tables::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R254] rad2v reads `tables::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S33] Proved (crate verdict): `tables::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 109

> The caller must ensure `HasPixels self (start + count)` before each call.

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

It cites no fact. The facts it was asked to word:

- [C179] The caller must ensure, before each call: `HasPixels self (start + count)`.
- [D136] `HasPixels` is defined at `examples/ray_tracer/fast/specs/Bands.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasPixels : (end : ℕ) → Type 1
    HasPixels end =
        IsWorld it.scene.now it.world.now × (end ≤ it.scene.now.width * it.scene.now.height)
  ~~~~

What those rest on:

- [A141] The author says, of the definition `height`: "How far x is above the one of two planes that is turned to a ray."
- [D102] `IsWorld` is defined at `examples/ray_tracer/fast/specs/Pixels.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsWorld (scene : Scene) (world : World) : Type 1 where
    pub tree : IsTree scene.things world.tree
    pub surfaces : IsTableOf scene.things world.surfaces
    pub sky : IsColor world.sky scene.sky
    pub sun : IsColor world.sun scene.sun.color
  ~~~~

- [D320] `height` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:108`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub height : (rises : Bool) (low high x : ℝ) → ℝ
  height rises low high x = cond rises (low - x) (x - high)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 110

> [C180, D138]. `band` is defined as `each count λ i. pixel ε it.scene.now net.throws (start + i)`, with type `May (List Color)`. [D138, C180]

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

Facts it cites:

- [C180] If it returns, this holds: `result ∈ band self start count`.
- [D138] `band` is defined at `examples/ray_tracer/fast/specs/Bands.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub band : (start count : ℕ) → May (List Color)
    band start count = each count λ i. pixel ε it.scene.now net.throws (start + i)
  ~~~~

- [D138] `band` is defined at `examples/ray_tracer/fast/specs/Bands.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub band : (start count : ℕ) → May (List Color)
    band start count = each count λ i. pixel ε it.scene.now net.throws (start + i)
  ~~~~

- [C180] If it returns, this holds: `result ∈ band self start count`.

What those rest on:

- [A65] The author says, of the definition `ε`: "About 500 roundings."
- [A135] The author says, of the definition `each`: "A list with one pick from each set. ∥ P ∥₁ says that P holds, and forgets its proof."
- [D64] `net` is defined at `examples/ray_tracer/fast/specs/Net.antt:115`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub net : Pattern
  net = record { sides = 16; throws = downward throw 256; enough = enough; even = even; fine = fine }
  ~~~~

- [D103] `pixel` is defined at `examples/ray_tracer/optics/specs/Picture.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  unfoldable pub pixel : (pattern : List Throw) (at : ℕ) → May Color
    pixel pattern at = do
      let bounces : ℕ = 4
      total ← sum pattern λ throw.
          sample bounces (at Nat.% scene.width) (at Nat./ scene.width)
            λ i. (whole (shifted scene.noise at throw i) + 𝟙 / 2) / 65536
      let mean = total ⊛ (𝟙 / length pattern)
      only {A = Color}
          (record { red = (← develop mean.x); green = (← develop mean.y); blue = (← develop mean.z) })
  ~~~~

- [D104] `ε` is defined at `examples/ray_tracer/fast/specs/Refines.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub ε : ℝ
  ε = rat (3 // 100_000)
  ~~~~

- [D268] `May` is defined at `examples/ray_tracer/optics/specs/May.antt:16`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub May {ℓ} : Type ℓ → Type (ℓ ⊔ 2)
  May A = A → Type 1
  ~~~~

- [D283] `each` is defined at `examples/ray_tracer/optics/specs/May.antt:41`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub each : {A : Type 0} (count : ℕ) → (ℕ → May A) → May (List A)
  each {A} count set picks =
      (length picks ≡ count) × ((i : ℕ) (a : A) → get_elem? picks i ≡ some a → ∥ a ∈ set i ∥₁)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 111

> Before calling `impl-Vec-T-at`, the caller must prove the index is less than the vector's current length. [C2]

Program: `vec (P2's facts)`. About: `impl-Vec-T-at`.

Facts it cites:

- [C2] The caller must ensure, before each call: `index < length self.now`.

What those rest on:

- [R8] rad2v reads `impl-Vec-T-at`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `impl-Vec-T-at`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `impl-Vec-T-at`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `impl-Vec-T-at` is part of crate `vec`, whose verdict build succeeded.

## 112

> For `none`, `Receives` requires that `after` equals `before`. [D1]

Program: `tests/programs/keyed/channel`. About: `Receiver::try_receive`.

Facts it cites:

- [D1] `Receives` is defined at `tests/programs/keyed/channel/specs/Lib.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Receives : (before : ℕ) → Option T → (after : ℕ) → Type 0
    Receives before (some message) after = allows before message × (after ≡ before + 1)
    Receives before none after = after ≡ before
  ~~~~

What those rest on:

- [R31] rad2v reads `Receiver::try_receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R32] rad2v reads `Receiver::try_receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R33] rad2v reads `Receiver::try_receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Receiver::try_receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 113

> If it returns, `K-Stream.allows self.old result` holds. [C5]

Program: `tests/programs/keyed/channel`. About: `Receiver::receive`.

Facts it cites:

- [C5] If it returns, this holds: `K-Stream.allows self.old result`.

What those rest on:

- [R37] rad2v reads `Receiver::receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R38] rad2v reads `Receiver::receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R39] rad2v reads `Receiver::receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S5] Proved (crate verdict): `Receiver::receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 114

> The caller must ensure `IsGuide self` before each call, where `IsGuide` is defined as `IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now`. [C203, D49]

Program: `examples/ray_tracer/fast`. About: `walker::Guide::report`.

Facts it cites:

- [C203] The caller must ensure, before each call: `IsGuide self`.
- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

What those rest on:

- [A80] The author says, of `walker::Guide::report`: "The tests on a walker's words mustn't branch, since they are hard to predict."
- [A118] The author says, of the definition `IsSmall`: "So every link and cause fits in a word."
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

- [D230] `IsSmall` is defined at `examples/ray_tracer/fast/specs/Walkers.antt:84`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsSmall : List Thing → Tree → Type 0
  IsSmall things tree =
      (length things < 2 ^ 27) × (length tree.boxes < 2 ^ 27) × (length tree.balls < 2 ^ 27)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R1164] rad2v reads `walker::Guide::report`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1165] rad2v reads `walker::Guide::report`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1166] rad2v reads `walker::Guide::report`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S156] Proved (crate verdict): `walker::Guide::report` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 115

> The `spec` clause limits what `main` may do to `λ run. limited_to (λ _. all_but runs_out_of_heap) this-clauses run` [C5].

Program: `tests/programs/allowing/growing`. About: `main`.

Facts it cites:

- [C5] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _. all_but runs_out_of_heap) this-clauses run`.

What those rest on:

- [R34] rad2v reads `main`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R35] rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R36] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `main` is part of crate `tests/programs/allowing/growing`, whose verdict build succeeded.

## 116

> If it returns, `result ≋ color c` holds [C13]. `color` is defined as `vec (whole c.red / 255) (whole c.green / 255) (whole c.blue / 255)` [D16].

Program: `examples/ray_tracer/plain`. About: `numbers::color`.

Facts it cites:

- [C13] If it returns, this holds: `result ≋ color c`.
- [D16] `color` is defined at `examples/ray_tracer/optics/specs/Space.antt:55`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub color : Color → Vec
  color c = vec (whole c.red / 255) (whole c.green / 255) (whole c.blue / 255)
  ~~~~

What those rest on:

- [D48] `Vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Vec : Type 1 where
    pub x : ℝ
    pub y : ℝ
    pub z : ℝ
  ~~~~

- [D63] `vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:27`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub vec : ℝ → ℝ → ℝ → Vec
  vec x y z = record { x = x; y = y; z = z }
  ~~~~

- [R65] rad2v reads `numbers::color`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R66] rad2v reads `numbers::color`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R67] rad2v reads `numbers::color`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] Proved (crate verdict): `numbers::color` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 117

> Before calling `impl-Vec-T-at_mut`, the caller must prove the index is less than the vector's length before the call. [C4]

Program: `vec (P2's facts)`. About: `impl-Vec-T-at_mut`.

Facts it cites:

- [C4] The caller must ensure, before each call: `index < length self.old`.

What those rest on:

- [A6] The author says, of `impl-Vec-T-at_mut`: "The vector gets back whatever the caller leaves behind the reference."
- [R12] rad2v reads `impl-Vec-T-at_mut`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R13] rad2v reads `impl-Vec-T-at_mut`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R14] rad2v reads `impl-Vec-T-at_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S5] Proved (crate verdict): `impl-Vec-T-at_mut` is part of crate `vec`, whose verdict build succeeded.

## 118

> It is a limit on what `half` may do, given as `limited_to (λ _ _. no_effects)` applied to `this-clauses run` [C2].

Program: `tests/programs/allowing/frugal`. About: `half`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ _. no_effects) this-clauses run`.

What those rest on:

- [R1] rad2v reads `half`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R2] rad2v reads `half`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R3] rad2v reads `half`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `half` is part of crate `tests/programs/allowing/frugal`, whose verdict build succeeded.

## 119

> If `cast::Walk::test_ball` returns, then `TestedBall self.now row lane packets rays.old rays.new` holds [C63]. `TestedBall` is an abbreviation defined at `examples/ray_tracer/fast/specs/Walks.antt:143`, and for a given `lane` it is `Does λ _ _. IsBall lane` [D47].

Program: `examples/ray_tracer/fast`. About: `cast::Walk::test_ball`.

Facts it cites:

- [C63] If it returns, this holds: `TestedBall self.now row lane packets rays.old rays.new`.
- [D47] `TestedBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:143`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub TestedBall : (lane : ℕ) (packets : Set) (old new : List Rays) → Type 1
      TestedBall lane = Does λ _ _. IsBall lane
  ~~~~

What those rest on:

- [D166] `Rays` is defined at `examples/ray_tracer/fast/specs/Refines.antt:98`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Rays : Type 0
  Rays = rays-Rays
  ~~~~

- [D183] `Set` is defined at `examples/ray_tracer/lanes/specs/Sets.antt:12`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Set : Type 0
  Set = ℕ → Bool
  ~~~~

- [D223] `Does` is defined at `examples/ray_tracer/fast/specs/Walks.antt:114`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Does : Duty → (packets : Set) (old new : List Rays) → Type 1
    Does duty packets old new = Updated (AllAdvance duty) packets (packet old) (packet new)
  ~~~~

- [D225] `IsBall` is defined at `examples/ray_tracer/fast/specs/Walks.antt:140`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsBall : (lane : ℕ) → Shape → Type 1
      IsBall lane shape = Unit {1} × IsRound (orb (balls_at walk.tree.now row) lane) shape
  ~~~~

- [D290] `row` is defined at `examples/ray_tracer/lanes/specs/Lanes.antt:105`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub row : List Floats → ℕ → Floats
  row table n = get_or table n λ _. nought
  ~~~~

- [R344] rad2v reads `cast::Walk::test_ball`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R345] rad2v reads `cast::Walk::test_ball`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R346] rad2v reads `cast::Walk::test_ball`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S43] Proved (crate verdict): `cast::Walk::test_ball` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 120

> `IsTree` is a record over `things` and `tree`, defined at `examples/ray_tracer/fast/specs/Trees.antt:113`. [D25]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::cast`.

Facts it cites:

- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

What those rest on:

- [A116] The author says, of the definition `Holds`: "Some way down from the link leads to the shape, through boxes that all enclose it."
- [D19] `IsAround` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:83`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsAround : Shape → Option Boxes → Type 1
  IsAround shape none = (p : Vec) → ¬ (p ∈ grown shape 𝟘)
  IsAround shape (some it) = (i : ℕ) → Fits (box it i) shape × Encloses (box it i) shape
  ~~~~

- [D26] `IsSound` is defined at `examples/ray_tracer/fast/specs/Trees.antt:76`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsSound (things : List Thing) (tree : Tree) : Type 0 where
    pub wired : IsWired tree
    pub nodes : (node lane : ℕ)
        → node < length tree.boxes
        → lane < LANES
        → Names things (box (boxes_at tree node) lane) (link_at tree node lane)
    pub rows : (row lane : ℕ)
        → row < length tree.balls
        → lane < LANES
        → IsThing things (number_at tree row lane) (IsRound (orb (balls_at tree row) lane))
  ~~~~

- [D216] `Holds` is defined at `examples/ray_tracer/fast/specs/Trees.antt:97`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub data Holds (tree : Tree) (shape : Shape) : (link : ℕ) → Type 1 where
    by_lane : {link : ℕ} (lane : ℕ)
        → (link % 8 ≡ 0) × (link / 8 < length tree.boxes) × (lane < LANES)
        → Encloses (box (boxes_at tree (link / 8)) lane) shape
        → Suits shape (box (boxes_at tree (link / 8)) lane) (link_at tree (link / 8) lane)
        → (link_at tree (link / 8) lane % 8 ≤ 4 → Holds tree shape (link_at tree (link / 8) lane))
        → Holds tree shape link
    by_row : {link : ℕ} (row lane : ℕ)
        → IsRowOf link row × (row < length tree.balls) × (lane < LANES)
        → IsRound (orb (balls_at tree row) lane) shape
        → Holds tree shape link
  ~~~~

- [D280] `length` is defined at `examples/ray_tracer/optics/specs/Space.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub length : Vec → ℝ
  length v = sqrt (v · v)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R369] rad2v reads `crowd::Crowd::cast`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R370] rad2v reads `crowd::Crowd::cast`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R371] rad2v reads `crowd::Crowd::cast`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S46] Proved (crate verdict): `crowd::Crowd::cast` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 121

> If it returns, `result ∈ band self start count` holds.

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

It cites no fact. The facts it was asked to word:

- [C180] If it returns, this holds: `result ∈ band self start count`.
- [D138] `band` is defined at `examples/ray_tracer/fast/specs/Bands.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub band : (start count : ℕ) → May (List Color)
    band start count = each count λ i. pixel ε it.scene.now net.throws (start + i)
  ~~~~

What those rest on:

- [A65] The author says, of the definition `ε`: "About 500 roundings."
- [A135] The author says, of the definition `each`: "A list with one pick from each set. ∥ P ∥₁ says that P holds, and forgets its proof."
- [D64] `net` is defined at `examples/ray_tracer/fast/specs/Net.antt:115`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub net : Pattern
  net = record { sides = 16; throws = downward throw 256; enough = enough; even = even; fine = fine }
  ~~~~

- [D103] `pixel` is defined at `examples/ray_tracer/optics/specs/Picture.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  unfoldable pub pixel : (pattern : List Throw) (at : ℕ) → May Color
    pixel pattern at = do
      let bounces : ℕ = 4
      total ← sum pattern λ throw.
          sample bounces (at Nat.% scene.width) (at Nat./ scene.width)
            λ i. (whole (shifted scene.noise at throw i) + 𝟙 / 2) / 65536
      let mean = total ⊛ (𝟙 / length pattern)
      only {A = Color}
          (record { red = (← develop mean.x); green = (← develop mean.y); blue = (← develop mean.z) })
  ~~~~

- [D104] `ε` is defined at `examples/ray_tracer/fast/specs/Refines.antt:25`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub ε : ℝ
  ε = rat (3 // 100_000)
  ~~~~

- [D268] `May` is defined at `examples/ray_tracer/optics/specs/May.antt:16`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub May {ℓ} : Type ℓ → Type (ℓ ⊔ 2)
  May A = A → Type 1
  ~~~~

- [D283] `each` is defined at `examples/ray_tracer/optics/specs/May.antt:41`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub each : {A : Type 0} (count : ℕ) → (ℕ → May A) → May (List A)
  each {A} count set picks =
      (length picks ≡ count) × ((i : ℕ) (a : A) → get_elem? picks i ≡ some a → ∥ a ∈ set i ∥₁)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 122

> If `vector::Vec3::sub` returns, the contract holds `gives self other result`. [C35]

Program: `examples/ray_tracer/plain`. About: `vector::Vec3::sub`.

Facts it cites:

- [C35] If it returns, this holds: `gives self other result`.

What those rest on:

- [R176] rad2v reads `vector::Vec3::sub`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R177] rad2v reads `vector::Vec3::sub`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R178] rad2v reads `vector::Vec3::sub`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S28] Proved (crate verdict): `vector::Vec3::sub` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 123

> If the function returns, `model.EncodesAll result instrs.now` holds [C1]. `EncodesAll` holds for `bytes` and `[]` when `bytes ≡ []`, and for `bytes` and `instr ∷ rest` when there exist `first` and `later` such that `bytes ≡ first ++ later`, `Encodes first instr`, and `EncodesAll later rest` [D1].

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [C1] If it returns, this holds: `model.EncodesAll result instrs.now`.
- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 124

> If it returns, `dropped self` holds. [C1]

Program: `tests/programs/destructors/detached`. About: `Baton::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R4] rad2v reads `Baton::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R5] rad2v reads `Baton::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R6] rad2v reads `Baton::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Baton::drop` is part of crate `tests/programs/destructors/detached`, whose verdict build succeeded.

## 125

> If `Baton::drop` returns, the contract requires that `dropped self` holds.

Program: `tests/programs/destructors/detached`. About: `Baton::drop`.

It cites no fact. The facts it was asked to word:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R4] rad2v reads `Baton::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R5] rad2v reads `Baton::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R6] rad2v reads `Baton::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Baton::drop` is part of crate `tests/programs/destructors/detached`, whose verdict build succeeded.

## 126

> Before `io-write` is called, the caller must prove the bytes to write are non-empty. [C15]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C15] Of the system calls made before the call, the caller must ensure: `0 < length bytes.now`.

What those rest on:

- [D11] `length` comes from AnTT's logic libraries (`@rattle/antt/lib/native/src/List.antt:25`); rad2v does not unfold it.

  ~~~~
  abbrev pub length : List A → ℕ
    length [] = zero
    length (x ∷ xs) = suc (length xs)
  ~~~~

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 127

> When `main` returns, the result equals 33. [C1]

Program: `vec (P2's facts)`. About: `main`.

Facts it cites:

- [C1] If it returns, this holds: `result ≡ 33`.

What those rest on:

- [R4] rad2v reads `main`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R5] rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `main` is part of crate `app`, whose verdict build succeeded.

## 128

> The listed instructions are `vmovdqu ymm0 (at rsi 0)`, then `vmovdqu (at rdi 32) ymm0`, then `ret`, in that order. [C2]

Program: `tests/programs/assembly/structs`. About: `note`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `machine_code [ vmovdqu ymm0 (at rsi 0), vmovdqu (at rdi 32) ymm0, ret ]`.

What those rest on:

- [R1] rad2v reads `note`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `note`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `note`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `note` is part of crate `tests/programs/assembly/structs`, whose verdict build succeeded.

## 129

> A `Forest` is either empty or contains a value, its children, and the rest of the forest. [D11]

Program: `vec (P2's facts)`.

Facts it cites:

- [D11] `Forest` is defined at `app/specs/Lib.antt:9`, depth 2 from a clause, as the block below shows.

  ~~~~
  pub data Forest : Type 0 where
    empty : Forest
    first : (value : ℕ) (children rest : Forest) → Forest
  ~~~~

## 130

> Exits defines the relationship between the exit status and the history of system calls. [D3]

Program: `cat (P2's facts)`.

Facts it cites:

- [D3] `Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
  Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
  ~~~~

What those rest on:

- [A6] The author says, of the definition `IsDone`: "The input has ended, and the output is all of it."
- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D15] `HasFailed` is defined at `specs/Lib.antt:40`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasFailed : List Exchange → Type 0
  HasFailed calls =
      EndsWith calls λ last. (is_copying last ≡ true) × (error : ℕ) × (last.result ≡ negsuc error)
  ~~~~

- [D19] `IsDone` is defined at `specs/Lib.antt:45`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsDone : List Exchange → Type 0
  IsDone calls =
      EndsWith calls (λ last. (is_transfer "read" 0 last ≡ true) × (last.result ≡ pos 0))
      × Behind calls []
  ~~~~

## 131

> [C2] Its first argument is `λ call _ count. bounds-end call × (0 < count)`, and its second is `λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))`. [C2]

Program: `tests/programs/triples/marks/conditions`. About: `size_of`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.
- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total_if (λ call _ count. bounds-end call × (0 < count)) (λ call _ count. panics_only_if (bounds-panic call ⊎ (count ≡ 9))) requires run ensures`.

What those rest on:

- [R8] rad2v reads `size_of`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R9] rad2v reads `size_of`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R10] rad2v reads `size_of`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `size_of` is part of crate `tests/programs/triples/marks/conditions`, whose verdict build succeeded.

## 132

> Own defines the state of the program's system calls relative to a specific claim. [D2]

Program: `cat (P2's facts)`.

Facts it cites:

- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

What those rest on:

- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D12] `Log` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:17`); rad2v does not unfold it.

  ~~~~
  pub data Log : Type 0 where
    no_calls : Log
    then_call : Log → (session : ℕ) → Exchange → Log
  ~~~~

- [D13] `OfLastStep` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:82`); rad2v does not unfold it.

  ~~~~
  abbrev pub OfLastStep {κ} : (Allowed : Step → Type κ) → Log → Type κ
  OfLastStep _ no_calls = Lift {0, κ} ⊥
  OfLastStep Allowed (then_call before session call) = Allowed (a_step before session call)
  ~~~~

- [D14] `OwnStep` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:87`); rad2v does not unfold it.

  ~~~~
  pub record OwnStep {κ} (clause : (now : List Exchange) → Type κ) (it : Step) : Type κ where
    pub is_own : 0 ≡ it.session
    pub holds : clause (own_calls it.before ++ [ it.call ])
  ~~~~

## 133

> The caller must ensure, before each call named `twice`, that `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)` holds. [C7]

Program: `tests/programs/writers`. About: `greet_twice`.

Facts it cites:

- [C7] The caller must ensure, before each call (named `twice`): `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)`.

What those rest on:

- [D3] `greetings` is defined at `tests/programs/writers/specs/Bytes.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greetings : List ℕ
  greetings = greeting ++ greeting
  ~~~~

- [R12] rad2v reads `greet_twice`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R13] rad2v reads `greet_twice`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R14] rad2v reads `greet_twice`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `greet_twice` is part of crate `tests/programs/writers`, whose verdict build succeeded.

## 134

> If `set::Set::next` returns, then `next_gives self.old result self.new` holds [C54].

Program: `examples/ray_tracer/lanes`. About: `set::Set::next`.

Facts it cites:

- [C54] If it returns, this holds: `next_gives self.old result self.new`.

What those rest on:

- [R219] rad2v reads `set::Set::next`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R220] rad2v reads `set::Set::next`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R221] rad2v reads `set::Set::next`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S44] Proved (crate verdict): `set::Set::next` is part of crate `examples/ray_tracer/lanes`, whose verdict build succeeded.

## 135

> For `some message`, `Receives` requires `allows before message` and that `after` equals `before + 1`. [D1].

Program: `tests/programs/keyed/channel`. About: `Receiver::try_receive`.

Facts it cites:

- [D1] `Receives` is defined at `tests/programs/keyed/channel/specs/Lib.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Receives : (before : ℕ) → Option T → (after : ℕ) → Type 0
    Receives before (some message) after = allows before message × (after ≡ before + 1)
    Receives before none after = after ≡ before
  ~~~~

What those rest on:

- [R31] rad2v reads `Receiver::try_receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R32] rad2v reads `Receiver::try_receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R33] rad2v reads `Receiver::try_receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Receiver::try_receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 136

> The caller must ensure, before each call, that `IsTree guide.things.now guide.tree.now` holds. [C64, D25]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::cast`.

Facts it cites:

- [C64] The caller must ensure, before each call: `IsTree guide.things.now guide.tree.now`.
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

What those rest on:

- [A116] The author says, of the definition `Holds`: "Some way down from the link leads to the shape, through boxes that all enclose it."
- [D19] `IsAround` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:83`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsAround : Shape → Option Boxes → Type 1
  IsAround shape none = (p : Vec) → ¬ (p ∈ grown shape 𝟘)
  IsAround shape (some it) = (i : ℕ) → Fits (box it i) shape × Encloses (box it i) shape
  ~~~~

- [D26] `IsSound` is defined at `examples/ray_tracer/fast/specs/Trees.antt:76`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsSound (things : List Thing) (tree : Tree) : Type 0 where
    pub wired : IsWired tree
    pub nodes : (node lane : ℕ)
        → node < length tree.boxes
        → lane < LANES
        → Names things (box (boxes_at tree node) lane) (link_at tree node lane)
    pub rows : (row lane : ℕ)
        → row < length tree.balls
        → lane < LANES
        → IsThing things (number_at tree row lane) (IsRound (orb (balls_at tree row) lane))
  ~~~~

- [D216] `Holds` is defined at `examples/ray_tracer/fast/specs/Trees.antt:97`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub data Holds (tree : Tree) (shape : Shape) : (link : ℕ) → Type 1 where
    by_lane : {link : ℕ} (lane : ℕ)
        → (link % 8 ≡ 0) × (link / 8 < length tree.boxes) × (lane < LANES)
        → Encloses (box (boxes_at tree (link / 8)) lane) shape
        → Suits shape (box (boxes_at tree (link / 8)) lane) (link_at tree (link / 8) lane)
        → (link_at tree (link / 8) lane % 8 ≤ 4 → Holds tree shape (link_at tree (link / 8) lane))
        → Holds tree shape link
    by_row : {link : ℕ} (row lane : ℕ)
        → IsRowOf link row × (row < length tree.balls) × (lane < LANES)
        → IsRound (orb (balls_at tree row) lane) shape
        → Holds tree shape link
  ~~~~

- [D280] `length` is defined at `examples/ray_tracer/optics/specs/Space.antt:45`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub length : Vec → ℝ
  length v = sqrt (v · v)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R369] rad2v reads `crowd::Crowd::cast`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R370] rad2v reads `crowd::Crowd::cast`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R371] rad2v reads `crowd::Crowd::cast`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S46] Proved (crate verdict): `crowd::Crowd::cast` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 137

> `AreBytes` holds when every number in the list is below 256. [D6]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D6] `AreBytes` is defined at `examples/zlib/cli/specs/Filter.antt:21`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub AreBytes : List ℕ → Type 0
  AreBytes numbers = all (λ it. ltb it 256) numbers ≡ true
  ~~~~

What those rest on:

- [A14] The author says, of the definition `AreBytes`: "Each number is below 256. A twin is tied to its function only on such lists."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D17] `all` comes from AnTT's logic libraries (`logic/semantics/language/src/Options.antt:35`); rad2v does not unfold it.

  ~~~~
  abbrev pub all : (A → Bool) → List A → Bool
    all test [] = true
    all test (first ∷ rest) = test first && all test rest
  ~~~~

- [D27] `ltb` comes from AnTT's logic libraries (`../antt/lib/native/src/Bool.antt:16`); rad2v does not unfold it.

  ~~~~
  abbrev pub ltb : ℕ → ℕ → Bool
  ltb m n = leb (suc m) n
  ~~~~

## 138

> If `Pointer::index_mut` returns, then `index_mut_gives self.old index result.old result.new self.new` holds. [T77, C5].

Program: `tests/programs/orders/errors`. About: `Pointer::index_mut`.

Facts it cites:

- [C5] If it returns, this holds: `index_mut_gives self.old index result.old result.new self.new`.

What those rest on:

- [R47] rad2v reads `Pointer::index_mut`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R48] rad2v reads `Pointer::index_mut`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R49] rad2v reads `Pointer::index_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S14] Not run: `Pointer::index_mut` has no proof status, because a file of no crate: no build rule.

## 139

> The specification for `Scale::get` is `total` with `panics_only_if (Lift ⊥)` and ensures `result ≡ factor self.now` [C1].

Program: `tests/programs/triples/trait_specs`. About: `Scale::get`.

Facts it cites:

- [C1] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. total (λ _ _. panics_only_if (Lift ⊥)) (λ _ _. ⊤) run (λ _ self result. result ≡ factor self.now)`.

What those rest on:

- [R1] rad2v reads `Scale::get`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `Scale::get`'s behavior as `may-panic`: it may panic, and it ends if it doesn't (rule behavior.may-panic).
- [R3] rad2v reads `Scale::get`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Scale::get` is part of crate `tests/programs/triples/trait_specs`, whose verdict build succeeded.

## 140

> Before calling, the caller must ensure the system state is consistent with the previous history and no calls have failed. [C3]

Program: `cat (P2's facts)`. About: `copy`.

Facts it cites:

- [C3] Of the system calls made before the call, the caller must ensure: `specs.Behind io.old []`.

What those rest on:

- [A3] The author says, of the definition `Behind`: "No call has failed either. After a failure, a read can give 0 before the input's end."
- [D5] `Behind` is defined at `specs/Lib.antt:33`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Behind : List Exchange → (waiting : List ℕ) → Type 0
  Behind calls waiting = Lags calls waiting × (all has_succeeded calls ≡ true)
  ~~~~

- [R13] rad2v reads `copy`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R14] rad2v reads `copy`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R15] rad2v reads `copy`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `copy` is part of crate `.`, whose verdict build succeeded.

## 141

> Here `self.old` and `self.new` are the values before and after the call, and `result` is the return value [C54].

Program: `examples/ray_tracer/lanes`. About: `set::Set::next`.

Facts it cites:

- [C54] If it returns, this holds: `next_gives self.old result self.new`.

What those rest on:

- [R219] rad2v reads `set::Set::next`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R220] rad2v reads `set::Set::next`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R221] rad2v reads `set::Set::next`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S44] Proved (crate verdict): `set::Set::next` is part of crate `examples/ray_tracer/lanes`, whose verdict build succeeded.

## 142

> In `UnlessStopped`, if `result` is `none`, the calls must satisfy `IsStopped`; if `result` is `some it`, `Holds it` must hold.

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

It cites no fact. The facts it was asked to word:

- [C6] Of the system calls that it made, once it returns, this holds: `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.
- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

- [D4] `UnlessStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0
  UnlessStopped none calls _ = IsStopped calls
  UnlessStopped (some it) _ Holds = Holds it
  ~~~~

What those rest on:

- [A5] The author says, of the definition `IsStopped`: "The last call moved no bytes, or failed."
- [A7] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A8] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D11] `IsStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:32`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsStopped : List Exchange → Type 0
  IsStopped calls = EndsWith calls λ last. (is_standard last ≡ true) × (count_of last ≡ 0)
  ~~~~

- [D25] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D26] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D27] `is_standard` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_standard : Exchange → Bool
  is_standard call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 143

> bytes_in aggregates all data read from a specific file across a history of calls. [D21]

Program: `cat (P2's facts)`.

Facts it cites:

- [D21] `bytes_in` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:87`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

What those rest on:

- [A9] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [D6] `Exchange` comes from AnTT's logic libraries (`@rattle/rattle/logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D8] `List` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D26] `input_of` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:74`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub input_of : (file : ℕ) → Exchange → List ℕ
  input_of file call =
      cond (is_transfer "read" file call) (bytes_read call)
        (cond (is_vectored "readv" file call) (bytes_scattered call) [])
  ~~~~

- [D27] `joined` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:64`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
  joined [] = []
  joined (first ∷ rest) = first ++ joined rest
  ~~~~

- [D28] `map` comes from AnTT's logic libraries (`@rattle/antt/lib/src/List/Defs.antt:68`); rad2v does not unfold it.

  ~~~~
  abbrev pub map : (A → B) → List A → List B
    map f [] = []
    map f (x ∷ xs) = f x ∷ map f xs
  ~~~~

## 144

> If it returns, `specs.HasNumbers self.new numbers.bases.now numbers.extras.now` holds, named `filled`.

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

It cites no fact. The facts it was asked to word:

- [C79] If it returns, this holds (named `filled`): `specs.HasNumbers self.new numbers.bases.now numbers.extras.now`.
- [D5] `HasNumbers` is defined at `examples/zlib/inflate/specs/Entries.antt:126`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasNumbers : Table → (bases extras : List ℕ) → Type 0
  HasNumbers t bases extras = Filled (Numbered bases extras (lengths_of t.code) 0) t
  ~~~~

What those rest on:

- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D115] `Filled` is defined at `examples/zlib/inflate/specs/Entries.antt:121`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Filled (P : ℕ → Step → ℕ → Type 0) (t : Table) : Type 0 where
    pub canonical : Canonical t.code
    pub room : HasRoom t t.bits
    pub sound : Sound P t.bits t.steps t.totals
  ~~~~

- [D116] `Numbered` is defined at `examples/zlib/inflate/specs/Entries.antt:55`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub Numbered : (ls : List ℕ) (first x : ℕ) → Step → ℕ → Type 0
    Numbered ls first x step total =
        (total ≡ 128) ⊎ (128 < total × Number ls first x step (total - 128))
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 145

> The `EncodesAll` definition is at `examples/exprc/specs/Assembler.antt:85`. [D1]

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 146

> The `same` promise has a `for` clause named `x86-64-v3` whose value is `specs.copy`. [C2]

Program: `tests/programs/levels/assembly`. About: `same`.

Facts it cites:

- [C2] Its `for` clause (named `x86-64-v3`): `specs.copy`.

What those rest on:

- [D1] `copy` is defined at `tests/programs/levels/assembly/specs/Lib.antt:8`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = mov rax (reg rdi) ∷ ret ∷ []; Claims = Unit {0} }
  ~~~~

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/levels/assembly`, whose verdict build succeeded.

## 147

> `copy` is defined in `tests/programs/allowing/machine_code/specs/Lib.antt` at line 9 as a record with `code = [ mov rax (reg rdi), ret ]` and `Claims = Unit`. [D1]

Program: `tests/programs/allowing/machine_code`. About: `same`.

Facts it cites:

- [D1] `copy` is defined at `tests/programs/allowing/machine_code/specs/Lib.antt:9`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = [ mov rax (reg rdi), ret ]; Claims = Unit }
  ~~~~

What those rest on:

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/allowing/machine_code`, whose verdict build succeeded.

## 148

> `impl-Drop-for-Vec-T-drop` ends if dropping each element ends. [C17]

Program: `vec (P2's facts)`. About: `impl-Drop-for-Vec-T-drop`.

Facts it cites:

- [C17] It ends if this holds: `specs.All self (T-Drop.drop-total_if this-call)`.

What those rest on:

- [D4] `All` is defined at `vec/specs/Elements.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub All {ℓ} : {A : Type 0} → List A → (A → Type ℓ) → Type ℓ
  All {A} list P = (index : ℕ) (x : A) → IsAt list index x → P x
  ~~~~

- [R42] rad2v reads `impl-Drop-for-Vec-T-drop`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe).
- [R43] rad2v reads `impl-Drop-for-Vec-T-drop`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R44] rad2v reads `impl-Drop-for-Vec-T-drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S17] Proved (crate verdict): `impl-Drop-for-Vec-T-drop` is part of crate `vec`, whose verdict build succeeded.

## 149

> The caller must ensure, before each call: `HasPixels self (start + count)` [C179, D136].

Program: `examples/ray_tracer/fast`. About: `threads::Job::band`.

Facts it cites:

- [C179] The caller must ensure, before each call: `HasPixels self (start + count)`.
- [D136] `HasPixels` is defined at `examples/ray_tracer/fast/specs/Bands.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasPixels : (end : ℕ) → Type 1
    HasPixels end =
        IsWorld it.scene.now it.world.now × (end ≤ it.scene.now.width * it.scene.now.height)
  ~~~~

What those rest on:

- [A141] The author says, of the definition `height`: "How far x is above the one of two planes that is turned to a ray."
- [D102] `IsWorld` is defined at `examples/ray_tracer/fast/specs/Pixels.antt:24`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsWorld (scene : Scene) (world : World) : Type 1 where
    pub tree : IsTree scene.things world.tree
    pub surfaces : IsTableOf scene.things world.surfaces
    pub sky : IsColor world.sky scene.sky
    pub sun : IsColor world.sun scene.sun.color
  ~~~~

- [D320] `height` is defined at `examples/ray_tracer/fast/specs/Shapes.antt:108`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub height : (rises : Bool) (low high x : ℝ) → ℝ
  height rises low high x = cond rises (low - x) (x - high)
  ~~~~

- [R1066] rad2v reads `threads::Job::band`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R1067] rad2v reads `threads::Job::band`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R1068] rad2v reads `threads::Job::band`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S143] Proved (crate verdict): `threads::Job::band` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 150

> For an empty list, `EncodesAll bytes []` means `bytes ≡ []`. [D1]

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 151

> If `next_path` returns, `specs.TakesPath arguments.old result arguments.new` holds [C2]. `TakesPath` is defined at `tests/programs/cp/named/specs/Lib.antt:38`: for `Some path` it requires `old ≡ path ∷ new` and `IsPath path`, and for `None` it is `Unit` [D2].

Program: `tests/programs/cp/named`. About: `next_path`.

Facts it cites:

- [C2] If it returns, this holds: `specs.TakesPath arguments.old result arguments.new`.
- [D2] `TakesPath` is defined at `tests/programs/cp/named/specs/Lib.antt:38`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub TakesPath : (old : List (List ℕ)) → Option (List ℕ) → (new : List (List ℕ)) → Type 0
  TakesPath old (Some path) new = (old ≡ path ∷ new) × IsPath path
  TakesPath _ None _ = Unit {0}
  ~~~~

What those rest on:

- [A6] The author says, of the definition `IsPath`: "Linux takes a path with no zero byte, up to a limit."
- [D1] `IsPath` is defined at `library/std/specs/System/Fs/Clauses.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsPath : (text : List ℕ) → Type 0
  IsPath text = (all (ltb 0) text ≡ true) × length text < 4096
  ~~~~

- [R11] rad2v reads `next_path`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R12] rad2v reads `next_path`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R13] rad2v reads `next_path`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `next_path` is part of crate `tests/programs/cp/named`, whose verdict build succeeded.

## 152

> The caller must ensure the sum of the vector's elements is less than 256. [C13]

Program: `vec (P2's facts)`. About: `impl-Node-sum`.

Facts it cites:

- [C13] The caller must ensure, before each call: `specs.sum self.now < 256`.

What those rest on:

- [D3] `sum` is defined at `app/specs/Lib.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub sum : Node → ℕ
  sum it = it.value + total it.children
  ~~~~

- [R35] rad2v reads `impl-Node-sum`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R36] rad2v reads `impl-Node-sum`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R37] rad2v reads `impl-Node-sum`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S14] Proved (crate verdict): `impl-Node-sum` is part of crate `app`, whose verdict build succeeded.

## 153

> `impl-Vec-T-len` returns the vector's current length. [C7, R16, R17, R18]

Program: `vec (P2's facts)`. About: `impl-Vec-T-len`.

Facts it cites:

- [C7] If it returns, this holds: `result ≡ length self.now`.
- [R16] rad2v reads `impl-Vec-T-len`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R17] rad2v reads `impl-Vec-T-len`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R18] rad2v reads `impl-Vec-T-len`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

What those rest on:

- [S6] Proved (crate verdict): `impl-Vec-T-len` is part of crate `vec`, whose verdict build succeeded.

## 154

> If `numbers::fraction` returns, `result ≈ fraction byte` holds.

Program: `examples/ray_tracer/plain`. About: `numbers::fraction`.

It cites no fact. The facts it was asked to word:

- [C12] If it returns, this holds: `result ≈ fraction byte`.
- [D15] `fraction` is defined at `examples/ray_tracer/lemmas/specs/Integers.antt:14`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub fraction : (byte : ℕ) → ℝ
  fraction byte = whole byte / 255
  ~~~~

What those rest on:

- [R59] rad2v reads `numbers::fraction`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R60] rad2v reads `numbers::fraction`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R61] rad2v reads `numbers::fraction`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `numbers::fraction` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 155

> If it returns, this holds: `post self.now arguments result`. [C15]

Program: `tests/programs/orders/errors`. About: `Source::call`.

Facts it cites:

- [C15] If it returns, this holds: `post self.now arguments result`.

What those rest on:

- [R336] rad2v reads `Source::call`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R337] rad2v reads `Source::call`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R338] rad2v reads `Source::call`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S94] Not run: `Source::call` has no proof status, because a file of no crate: no build rule.

## 156

> The `spec` clause of `half` is `λ run. limited_to (λ _ _. no_effects) this-clauses run` [C2].

Program: `tests/programs/allowing/frugal`. About: `half`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ _. no_effects) this-clauses run`.

What those rest on:

- [R1] rad2v reads `half`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R2] rad2v reads `half`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R3] rad2v reads `half`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `half` is part of crate `tests/programs/allowing/frugal`, whose verdict build succeeded.

## 157

> The caller must ensure `specs.Canonical self.old.code` before each call, named `canonical`.

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

It cites no fact. The facts it was asked to word:

- [C76] The caller must ensure, before each call (named `canonical`): `specs.Canonical self.old.code`.
- [D38] `Canonical` is defined at `examples/zlib/common/specs/Codes.antt:27`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Canonical (c : Code) : Type 0 where
    pub code : IsCode (lengths_of c)
    pub few : length (lengths_of c) ≤ 288
    pub measured : Measured c
    pub first : (l : ℕ) → 1 ≤ l → l ≤ 16 → get_or c.first l 0 ≡ below (lengths_of c) l
    pub sorted :
        (v : ℕ) → 1 ≤ get_or (lengths_of c) v 0 → get_or c.sorted (place (lengths_of c) v) 0 ≡ v
    pub listed : (l k : ℕ)
        → 1 ≤ l
        → l ≤ 15
        → get_or c.first l 0 ≤ k
        → k < get_or c.first (l + 1) 0
        → Listed c l k
  ~~~~

What those rest on:

- [A53] The author says, of the definition `Listed`: "the symbol at place k has a code of l bits"
- [A54] The author says, of the definition `below`: "how many are shorter than l bits"
- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D36] `get_or` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:29`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_or : List A → ℕ → A → A
    get_or [] n d = d
    get_or (x ∷ xs) zero d = x
    get_or (x ∷ xs) (suc n) d = get_or xs n d
  ~~~~

- [D61] `Measured` is defined at `examples/zlib/common/specs/Codes.antt:18`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Measured : Code → Type 0
  Measured c = (l : ℕ) → l ≤ 15 → get_or c.used l 0 ≡ limit (lengths_of c) l
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D81] `Listed` is defined at `examples/zlib/common/specs/Codes.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Listed (c : Code) (l k : ℕ) : Type 0 where
    pub inside : k < 288
    pub at : At (lengths_of c) (get_or c.sorted k 0) l (get_or c.words k 0)
    pub fits : get_or c.words k 0 < 2 ^ l
  ~~~~

- [D82] `below` is defined at `examples/zlib/lemmas/specs/Counts.antt:113`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub below : List ℕ → ℕ → ℕ
  below ls zero = zero
  below ls (suc l) = below ls l + count ls l
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 158

> If it returns, `AllKeep guide self.old self.new` holds. [C69]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [C69] If it returns, this holds: `AllKeep guide self.old self.new`.

What those rest on:

- [D51] `AllKeep` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:61`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub AllKeep : (old new : Crowd) → Type 1
    AllKeep old new =
        (n : ℕ) (it : Course) → Follows it (grid old.walkers n) → Follows it (grid new.walkers n)
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 159

> If it returns, `result ≈ fraction byte` [C12]. `fraction` is defined as `whole byte / 255` [D15].

Program: `examples/ray_tracer/plain`. About: `numbers::fraction`.

Facts it cites:

- [C12] If it returns, this holds: `result ≈ fraction byte`.
- [D15] `fraction` is defined at `examples/ray_tracer/lemmas/specs/Integers.antt:14`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub fraction : (byte : ℕ) → ℝ
  fraction byte = whole byte / 255
  ~~~~

What those rest on:

- [R59] rad2v reads `numbers::fraction`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R60] rad2v reads `numbers::fraction`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R61] rad2v reads `numbers::fraction`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] Proved (crate verdict): `numbers::fraction` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 160

> If `Receiver::receive` returns, `K-Stream.allows self.old result` holds. [C5]

Program: `tests/programs/keyed/channel`. About: `Receiver::receive`.

Facts it cites:

- [C5] If it returns, this holds: `K-Stream.allows self.old result`.

What those rest on:

- [R37] rad2v reads `Receiver::receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R38] rad2v reads `Receiver::receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R39] rad2v reads `Receiver::receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S5] Proved (crate verdict): `Receiver::receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 161

> `specs.greetings` is defined as `greeting ++ greeting` in `tests/programs/writers/specs/Bytes.antt` at line 50. [D3]

Program: `tests/programs/writers`. About: `greet_twice`.

Facts it cites:

- [D3] `greetings` is defined at `tests/programs/writers/specs/Bytes.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greetings : List ℕ
  greetings = greeting ++ greeting
  ~~~~

What those rest on:

- [A4] The author says, of the definition `greeting`: ""hi" and a line break."
- [D1] `greeting` is defined at `tests/programs/writers/specs/Bytes.antt:47`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greeting : List ℕ
  greeting = [ 104, 105, 10 ]
  ~~~~

- [R12] rad2v reads `greet_twice`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R13] rad2v reads `greet_twice`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R14] rad2v reads `greet_twice`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `greet_twice` is part of crate `tests/programs/writers`, whose verdict build succeeded.

## 162

> The caller must ensure, before each call, that `specs.Canonical code.now` holds [C92]. `Canonical` is a record over a code `c`, defined at `examples/zlib/common/specs/Codes.antt:27` [D38].

Program: `examples/zlib/inflate`. About: `tables::put_lengths`.

Facts it cites:

- [C92] The caller must ensure, before each call (named `canonical`): `specs.Canonical code.now`.
- [D38] `Canonical` is defined at `examples/zlib/common/specs/Codes.antt:27`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Canonical (c : Code) : Type 0 where
    pub code : IsCode (lengths_of c)
    pub few : length (lengths_of c) ≤ 288
    pub measured : Measured c
    pub first : (l : ℕ) → 1 ≤ l → l ≤ 16 → get_or c.first l 0 ≡ below (lengths_of c) l
    pub sorted :
        (v : ℕ) → 1 ≤ get_or (lengths_of c) v 0 → get_or c.sorted (place (lengths_of c) v) 0 ≡ v
    pub listed : (l k : ℕ)
        → 1 ≤ l
        → l ≤ 15
        → get_or c.first l 0 ≤ k
        → k < get_or c.first (l + 1) 0
        → Listed c l k
  ~~~~

What those rest on:

- [A30] The author says, of `tables::put_lengths`: "The lengths whose codes have `bits` bits. It adds the short ones to the first `count` runs."
- [A53] The author says, of the definition `Listed`: "the symbol at place k has a code of l bits"
- [A54] The author says, of the definition `below`: "how many are shorter than l bits"
- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

- [D36] `get_or` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:29`); rad2v does not unfold it.

  ~~~~
  abbrev pub get_or : List A → ℕ → A → A
    get_or [] n d = d
    get_or (x ∷ xs) zero d = x
    get_or (x ∷ xs) (suc n) d = get_or xs n d
  ~~~~

- [D61] `Measured` is defined at `examples/zlib/common/specs/Codes.antt:18`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Measured : Code → Type 0
  Measured c = (l : ℕ) → l ≤ 15 → get_or c.used l 0 ≡ limit (lengths_of c) l
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D81] `Listed` is defined at `examples/zlib/common/specs/Codes.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Listed (c : Code) (l k : ℕ) : Type 0 where
    pub inside : k < 288
    pub at : At (lengths_of c) (get_or c.sorted k 0) l (get_or c.words k 0)
    pub fits : get_or c.words k 0 < 2 ^ l
  ~~~~

- [D82] `below` is defined at `examples/zlib/lemmas/specs/Counts.antt:113`, depth 1 from a clause, as the block below shows.

  ~~~~
  unfoldable pub below : List ℕ → ℕ → ℕ
  below ls zero = zero
  below ls (suc l) = below ls l + count ls l
  ~~~~

- [R232] rad2v reads `tables::put_lengths`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R233] rad2v reads `tables::put_lengths`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R234] rad2v reads `tables::put_lengths`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S30] Proved (crate verdict): `tables::put_lengths` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 163

> Upon return, `index_mut_gives self.old index result.old result.new self.new` holds [C5].

Program: `tests/programs/orders/errors`. About: `Pointer::index_mut`.

Facts it cites:

- [C5] If it returns, this holds: `index_mut_gives self.old index result.old result.new self.new`.

What those rest on:

- [R47] rad2v reads `Pointer::index_mut`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R48] rad2v reads `Pointer::index_mut`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R49] rad2v reads `Pointer::index_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S14] Not run: `Pointer::index_mut` has no proof status, because a file of no crate: no build rule.

## 164

> If it returns, `specs.Receives K-Stream.allows self.old result self.new` holds [C4]. `Receives before (some message) after` is `allows before message × (after ≡ before + 1)`, and `Receives before none after` is `after ≡ before` [D1].

Program: `tests/programs/keyed/channel`. About: `Receiver::try_receive`.

Facts it cites:

- [C4] If it returns, this holds: `specs.Receives K-Stream.allows self.old result self.new`.
- [D1] `Receives` is defined at `tests/programs/keyed/channel/specs/Lib.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Receives : (before : ℕ) → Option T → (after : ℕ) → Type 0
    Receives before (some message) after = allows before message × (after ≡ before + 1)
    Receives before none after = after ≡ before
  ~~~~

What those rest on:

- [R31] rad2v reads `Receiver::try_receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R32] rad2v reads `Receiver::try_receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R33] rad2v reads `Receiver::try_receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Receiver::try_receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 165

> The `spec` clause is `λ run. limited_to (λ _ _. no_effects) this-clauses run` [C2].

Program: `tests/programs/allowing/frugal`. About: `half`.

Facts it cites:

- [C2] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ _. no_effects) this-clauses run`.

What those rest on:

- [R1] rad2v reads `half`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R2] rad2v reads `half`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R3] rad2v reads `half`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `half` is part of crate `tests/programs/allowing/frugal`, whose verdict build succeeded.

## 166

> Once `write_output` returns, if all calls succeeded it read nothing and wrote exactly the output buffer and exited with 0; otherwise it exited with 1. [C8]

Program: `zlib-compress (P2's facts)`. About: `write_output`.

Facts it cites:

- [C8] Of the system calls that it made, once it returns, this holds: `Exits (λ read wrote. (result ≡ 0) × (read ≡ bytes_in 0 io.old) × (wrote ≡ output.now)) io.new result`.

What those rest on:

- [A12] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A13] The author says, of the definition `Exits`: "At the end: it read all and the output is right, unless a call failed. Then the status is 1."
- [D4] `Exits` is defined at `examples/zlib/cli/specs/Filter.antt:49`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → Type 0
    Exits status =
        (NoneFailed calls → ReadAll calls × IsRight (bytes_in 0 calls) (bytes_out 1 calls))
        × (¬ NoneFailed calls → status ≡ 1)
  ~~~~

- [D10] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [R18] rad2v reads `write_output`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R19] rad2v reads `write_output`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R20] rad2v reads `write_output`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Dependency: `write_output` is in crate `examples/zlib/cli`, outside this project; its status is that crate's. Proved (crate verdict): `write_output` is part of crate `examples/zlib/cli`, whose verdict build succeeded.

## 167

> [C6, D4] The `Moves io.old io.new [] [ byte ]` part means `read` is `[]` and `written` is `[ byte ]`.

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

Facts it cites:

- [C6] Of the system calls that it made, once it returns, this holds: `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.
- [D4] `UnlessStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0
  UnlessStopped none calls _ = IsStopped calls
  UnlessStopped (some it) _ Holds = Holds it
  ~~~~

What those rest on:

- [A5] The author says, of the definition `IsStopped`: "The last call moved no bytes, or failed."
- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

- [D11] `IsStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:32`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsStopped : List Exchange → Type 0
  IsStopped calls = EndsWith calls λ last. (is_standard last ≡ true) × (count_of last ≡ 0)
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 168

> `bytes_gathered` retrieves the bytes written from a vectored system call. [D35]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D35] `bytes_gathered` is defined at `library/std/specs/System/Io.antt:71`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_gathered : Exchange → List ℕ
  bytes_gathered call = take (count_of call) (joined call.request.sent)
  ~~~~

What those rest on:

- [A20] The author says, of the definition `count_of`: "How many bytes it moved. A negative result is an error."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D12] `Exchange` comes from AnTT's logic libraries (`logic/semantics/denotation/src/Platform.antt:25`); rad2v does not unfold it.

  ~~~~
  pub record Exchange : Type 0 where
    pub request : SystemRequest
    pub received : List (List ℕ)  -- what it wrote at the start of each buffer that it may fill
    pub result : ℤ
  ~~~~

- [D25] `joined` is defined at `library/std/specs/System/Io.antt:64`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub joined : (buffers : List (List ℕ)) → List ℕ
  joined [] = []
  joined (first ∷ rest) = first ++ joined rest
  ~~~~

- [D37] `count_of` is defined at `library/std/specs/System/Io.antt:42`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub count_of : Exchange → ℕ
  count_of call = elim call.result [ pos count ↦ count | _ ↦ 0 ]
  ~~~~

- [D39] `take` comes from AnTT's logic libraries (`../antt/lib/native/src/List.antt:39`); rad2v does not unfold it.

  ~~~~
  abbrev pub take : ℕ → List A → List A
    take zero xs = []
    take (suc n) [] = []
    take (suc n) (x ∷ xs) = x ∷ take n xs
  ~~~~

## 169

> If it returns, `dropped self` holds [C2].

Program: `tests/programs/assuming`. About: `text::Text::drop`.

Facts it cites:

- [C2] If it returns, this holds: `dropped self`.

What those rest on:

- [R7] rad2v reads `text::Text::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R8] rad2v reads `text::Text::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R9] rad2v reads `text::Text::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Assumed: the verdict of crate `tests/programs/assuming` rests on `text::Text::drop`'s contract as an axiom; it is not proved.

## 170

> The `main` function serves as the entry point for the zlib compression program [S1].

Program: `zlib-compress (P2's facts)`. About: `main`.

Facts it cites:

- [S1] Proved (crate verdict): `main` is part of crate `examples/zlib/compress`, whose verdict build succeeded.

What those rest on:

- [R3] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R4] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R5] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

## 171

> If it returns, `specs.HasNumbers self.new numbers.bases.now numbers.extras.now` holds. [C79]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C79] If it returns, this holds (named `filled`): `specs.HasNumbers self.new numbers.bases.now numbers.extras.now`.

What those rest on:

- [D5] `HasNumbers` is defined at `examples/zlib/inflate/specs/Entries.antt:126`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasNumbers : Table → (bases extras : List ℕ) → Type 0
  HasNumbers t bases extras = Filled (Numbered bases extras (lengths_of t.code) 0) t
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 172

> [C77] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106` as `Indexed bits t.steps t.totals`. [D19]

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

Facts it cites:

- [C77] The caller must ensure, before each call (named `room`): `specs.HasRoom self.old bits`.
- [D19] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasRoom : Table → ℕ → Type 0
  HasRoom t bits = Indexed bits t.steps t.totals
  ~~~~

What those rest on:

- [A41] The author says, of the definition `bits`: "each byte's eight bits, the lowest first"
- [D15] `bits` is defined at `examples/zlib/format/specs/Bits.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bits : List ℕ → List ℕ
  bits [] = []
  bits (x ∷ xs) = lsb 8 x ++ bits xs
  ~~~~

- [D45] `Indexed` is defined at `examples/zlib/inflate/specs/Entries.antt:103`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Indexed : (bits : ℕ) → List Step → List ℕ → Type 0
  Indexed bits steps totals = bits ≤ 12 × 2 ^ bits ≤ length steps × 2 ^ bits ≤ length totals
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 173

> For `bytes::write_byte`, once it returns, `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]` holds for the system calls it made [C6]. `UnlessStopped` maps `none` to `IsStopped calls` and `some it` to `Holds it` [D4], while `Moves` defines `bytes_in 0 after ≡ bytes_in 0 before ++ read`, `bytes_out 1 after ≡ bytes_out 1 before ++ written`, and `all is_standard after ≡ all is_standard before` [D3].

Program: `tests/programs/quadratic/solve`. About: `bytes::write_byte`.

Facts it cites:

- [C6] Of the system calls that it made, once it returns, this holds: `specs.UnlessStopped result io.new λ _. specs.Moves io.old io.new [] [ byte ]`.
- [D4] `UnlessStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub UnlessStopped : {A : Type 0} → Option A → List Exchange → (A → Type 0) → Type 0
  UnlessStopped none calls _ = IsStopped calls
  UnlessStopped (some it) _ Holds = Holds it
  ~~~~

- [D3] `Moves` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:44`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Moves (before after : List Exchange) (read written : List ℕ) : Type 0 where
    pub reads : bytes_in 0 after ≡ bytes_in 0 before ++ read
    pub writes : bytes_out 1 after ≡ bytes_out 1 before ++ written
    pub nothing_else : all is_standard after ≡ all is_standard before
  ~~~~

What those rest on:

- [A5] The author says, of the definition `IsStopped`: "The last call moved no bytes, or failed."
- [A7] The author says, of the definition `bytes_in`: "This and `bytes_out` count only `read`, `readv`, `write` and `writev` on that number. They miss calls like `pwrite64`, and don't notice if the number is closed and opened again. So a claim should use `Transfers`, or else rule out every other call itself."
- [A8] The author says, of the definition `bytes_out`: "It doesn't show an empty write, though on some sockets that sends a message."
- [D11] `IsStopped` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:32`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsStopped : List Exchange → Type 0
  IsStopped calls = EndsWith calls λ last. (is_standard last ≡ true) × (count_of last ≡ 0)
  ~~~~

- [D25] `bytes_in` is defined at `library/std/specs/System/Io.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_in : (file : ℕ) → List Exchange → List ℕ
  bytes_in file calls = joined (map (input_of file) calls)
  ~~~~

- [D26] `bytes_out` is defined at `library/std/specs/System/Io.antt:91`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bytes_out : (file : ℕ) → List Exchange → List ℕ
  bytes_out file calls = joined (map (output_of file) calls)
  ~~~~

- [D27] `is_standard` is defined at `tests/programs/quadratic/solve/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub is_standard : Exchange → Bool
  is_standard call = is_transfer "read" 0 call || is_transfer "write" 1 call
  ~~~~

- [R10] rad2v reads `bytes::write_byte`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R11] rad2v reads `bytes::write_byte`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R12] rad2v reads `bytes::write_byte`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `bytes::write_byte` is part of crate `tests/programs/quadratic/solve`, whose verdict build succeeded.

## 174

> The caller must ensure `pre self.now arguments` holds before each call. [C14]

Program: `tests/programs/orders/errors`. About: `Source::call`.

Facts it cites:

- [C14] The caller must ensure, before each call: `pre self.now arguments`.

What those rest on:

- [R336] rad2v reads `Source::call`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R337] rad2v reads `Source::call`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R338] rad2v reads `Source::call`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S94] Not run: `Source::call` has no proof status, because a file of no crate: no build rule.

## 175

> If the function returns, its `result` is `≋` to `color c`.

Program: `examples/ray_tracer/plain`. About: `numbers::color`.

It cites no fact. The facts it was asked to word:

- [C13] If it returns, this holds: `result ≋ color c`.
- [D16] `color` is defined at `examples/ray_tracer/optics/specs/Space.antt:55`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub color : Color → Vec
  color c = vec (whole c.red / 255) (whole c.green / 255) (whole c.blue / 255)
  ~~~~

What those rest on:

- [D48] `Vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:22`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Vec : Type 1 where
    pub x : ℝ
    pub y : ℝ
    pub z : ℝ
  ~~~~

- [D63] `vec` is defined at `examples/ray_tracer/optics/specs/Space.antt:27`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub vec : ℝ → ℝ → ℝ → Vec
  vec x y z = record { x = x; y = y; z = z }
  ~~~~

- [R65] rad2v reads `numbers::color`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R66] rad2v reads `numbers::color`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R67] rad2v reads `numbers::color`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S10] Proved (crate verdict): `numbers::color` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 176

> If it returns, `specs.HasEntries main.new (specs.lengths_of back.now)` holds, named `filled` [C111]. `HasEntries t ds` is defined at `examples/zlib/inflate/specs/Entries.antt:129` as `Filled (Entry (lengths_of t.code) ds) t`, and `lengths_of c` at `examples/zlib/common/specs/Codes.antt:15` as `take c.symbols c.lengths` [D21, D6].

Program: `examples/zlib/inflate`. About: `tables::fill`.

Facts it cites:

- [C111] If it returns, this holds (named `filled`): `specs.HasEntries main.new (specs.lengths_of back.now)`.
- [D21] `HasEntries` is defined at `examples/zlib/inflate/specs/Entries.antt:129`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasEntries : Table → (ds : List ℕ) → Type 0
  HasEntries t ds = Filled (Entry (lengths_of t.code) ds) t
  ~~~~

- [D6] `lengths_of` is defined at `examples/zlib/common/specs/Codes.antt:15`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub lengths_of : Code → List ℕ
  lengths_of c = take c.symbols c.lengths
  ~~~~

What those rest on:

- [D47] `Entry` is defined at `examples/zlib/inflate/specs/Entries.antt:89`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Entry : ℕ → Step → ℕ → Type 0
    Entry x step total = Numbered length_bases length_extras ls 257 x step total ⊎ Whole x step total
  ~~~~

- [D80] `Code` is defined at `examples/zlib/lemmas/specs/HuffmanLaws.antt:87`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Code (ls : List ℕ) : Type 0 where
    pub short : (v : ℕ) → get_or ls v zero ≤ 15
    pub room : used ls 15 ≤ 2 ^ 15
  ~~~~

- [D115] `Filled` is defined at `examples/zlib/inflate/specs/Entries.antt:121`, depth 1 from a clause, as the block below shows.

  ~~~~
  pub record Filled (P : ℕ → Step → ℕ → Type 0) (t : Table) : Type 0 where
    pub canonical : Canonical t.code
    pub room : HasRoom t t.bits
    pub sound : Sound P t.bits t.steps t.totals
  ~~~~

- [R252] rad2v reads `tables::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R253] rad2v reads `tables::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R254] rad2v reads `tables::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S33] Proved (crate verdict): `tables::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.

## 177

> If it returns, `specs.TakesPath arguments.old result arguments.new` holds [C2]. `TakesPath old (Some path) new` is defined as `(old ≡ path ∷ new) × IsPath path`, and `TakesPath _ None _` is `Unit {0}` [D2].

Program: `tests/programs/cp/named`. About: `next_path`.

Facts it cites:

- [C2] If it returns, this holds: `specs.TakesPath arguments.old result arguments.new`.
- [D2] `TakesPath` is defined at `tests/programs/cp/named/specs/Lib.antt:38`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub TakesPath : (old : List (List ℕ)) → Option (List ℕ) → (new : List (List ℕ)) → Type 0
  TakesPath old (Some path) new = (old ≡ path ∷ new) × IsPath path
  TakesPath _ None _ = Unit {0}
  ~~~~

What those rest on:

- [A6] The author says, of the definition `IsPath`: "Linux takes a path with no zero byte, up to a limit."
- [D1] `IsPath` is defined at `library/std/specs/System/Fs/Clauses.antt:35`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsPath : (text : List ℕ) → Type 0
  IsPath text = (all (ltb 0) text ≡ true) × length text < 4096
  ~~~~

- [R11] rad2v reads `next_path`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R12] rad2v reads `next_path`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R13] rad2v reads `next_path`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S2] Proved (crate verdict): `next_path` is part of crate `tests/programs/cp/named`, whose verdict build succeeded.

## 178

> The contract of `Node::clone` promises `is_clone self.now result` when it returns, so `result` is a clone of `self.now`. [C1]

Program: `tests/programs/vec/app`. About: `Node::clone`.

Facts it cites:

- [C1] If it returns, this holds: `is_clone self.now result`.

What those rest on:

- [R2] rad2v reads `Node::clone`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R3] rad2v reads `Node::clone`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R4] rad2v reads `Node::clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Node::clone` is part of crate `tests/programs/vec/app`, whose verdict build succeeded.

## 179

> `io-write` may only call write on the given file. [C20]

Program: `cat (P2's facts)`. About: `io-write`.

Facts it cites:

- [C20] Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ file _. call_on "write" file) this-clauses run`.

What those rest on:

- [R34] rad2v reads `io-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R35] rad2v reads `io-write`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R36] rad2v reads `io-write`'s IO as unconfined: it may exit and do any IO (rule io.unconfined).
- [S5] library: status not ingested. `io-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 180

> `little_endian` encodes a number as little-endian bytes. [D62]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D62] `little_endian` is defined at `examples/zlib/format/specs/Bytes.antt:14`, depth 2 from a clause, as the block below shows.

  ~~~~
  abbrev pub little_endian : (n v : ℕ) → List ℕ
  little_endian zero v = []
  little_endian (suc n) v = v % 256 ∷ little_endian n (v / 256)
  ~~~~

What those rest on:

- [A26] The author says, of the definition `little_endian`: "v's n low bytes, the lowest first"
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

## 181

> `IsGuide` is defined as `IsTree guide.things.now guide.tree.now` and `IsSmall guide.things.now guide.tree.now` together. [D49]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

What those rest on:

- [A118] The author says, of the definition `IsSmall`: "So every link and cause fits in a word."
- [D25] `IsTree` is defined at `examples/ray_tracer/fast/specs/Trees.antt:113`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record IsTree (things : List Thing) (tree : Tree) : Type 1 where
    pub sound : IsSound things tree
    pub root : (tree.root % 8 ≡ 0) × (tree.root / 8 < length tree.boxes)
    pub complete : (n : ℕ) (thing : Thing)
        → get_elem? things n ≡ some thing
        → IsAround thing.shape none ⊎ Holds tree thing.shape tree.root
  ~~~~

- [D230] `IsSmall` is defined at `examples/ray_tracer/fast/specs/Walkers.antt:84`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsSmall : List Thing → Tree → Type 0
  IsSmall things tree =
      (length things < 2 ^ 27) × (length tree.boxes < 2 ^ 27) × (length tree.balls < 2 ^ 27)
  ~~~~

- [D402] `things` is defined at `examples/ray_tracer/optics/specs/Light.antt:38`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub things : Thing → Type 0
    things it = Mem it scene.things
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 182

> The caller must ensure, before each call: `pre self.now arguments`. [C14]

Program: `tests/programs/orders/errors`. About: `Source::call`.

Facts it cites:

- [C14] The caller must ensure, before each call: `pre self.now arguments`.

What those rest on:

- [R336] rad2v reads `Source::call`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R337] rad2v reads `Source::call`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R338] rad2v reads `Source::call`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S94] Not run: `Source::call` has no proof status, because a file of no crate: no build rule.

## 183

> The caller must ensure `IsGuide guide` before each call. [C68]

Program: `examples/ray_tracer/fast`. About: `crowd::Crowd::walk`.

Facts it cites:

- [C68] The caller must ensure, before each call: `IsGuide guide`.

What those rest on:

- [D49] `IsGuide` is defined at `examples/ray_tracer/fast/specs/Crowds.antt:28`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub IsGuide : Type 1
    IsGuide = IsTree guide.things.now guide.tree.now × IsSmall guide.things.now guide.tree.now
  ~~~~

- [R386] rad2v reads `crowd::Crowd::walk`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R387] rad2v reads `crowd::Crowd::walk`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R388] rad2v reads `crowd::Crowd::walk`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S48] Proved (crate verdict): `crowd::Crowd::walk` is part of crate `examples/ray_tracer/fast`, whose verdict build succeeded.

## 184

> The `for` clause is named `x86-64-v4+vbmi2+vnni+vpopcntdq` and reads `specs.in_avx512 width64`. [C8]

Program: `tests/programs/assembly/floats`. About: `f64_in_avx512`.

Facts it cites:

- [C8] Its `for` clause (named `x86-64-v4+vbmi2+vnni+vpopcntdq`): `specs.in_avx512 width64`.

What those rest on:

- [D2] `in_avx512` is defined at `tests/programs/assembly/floats/specs/Lib.antt:90`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub in_avx512 : Width → Body
  in_avx512 w = body (
      set_operands w 0
      ++ each [ 0, 1, 2 ] (λ k. set_vector w 5 (4 + k) ++ [ wide (vinsert k k 5) ])
      ++ each tests (λ t. vcmp t w 1 0 (vreg 1) ∷ kmovq_out rcx 1 ∷ mix)
      ++ tried wide (arithmetic w)
      ++ wide (vextract 5 4) ∷ mix_vector 4
      ++ mix_vector 5)
  ~~~~

- [R10] rad2v reads `f64_in_avx512`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R11] rad2v reads `f64_in_avx512`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R12] rad2v reads `f64_in_avx512`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `f64_in_avx512` is part of crate `tests/programs/assembly/floats`, whose verdict build succeeded.

## 185

> If `vectors::Vectors::add` returns, the contract `gives self other result` holds. [C28]

Program: `examples/ray_tracer/lanes`. About: `vectors::Vectors::add`.

Facts it cites:

- [C28] If it returns, this holds: `gives self other result`.

What those rest on:

- [R304] rad2v reads `vectors::Vectors::add`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R305] rad2v reads `vectors::Vectors::add`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R306] rad2v reads `vectors::Vectors::add`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S57] Proved (crate verdict): `vectors::Vectors::add` is part of crate `examples/ray_tracer/lanes`, whose verdict build succeeded.

## 186

> If the call returns, `post self.now arguments result` holds. [C15]

Program: `tests/programs/orders/errors`. About: `Source::call`.

Facts it cites:

- [C15] If it returns, this holds: `post self.now arguments result`.

What those rest on:

- [R336] rad2v reads `Source::call`'s claim as `none`: no build proves it, because its crate's rule has `proved = False` (rule claim.none).
- [R337] rad2v reads `Source::call`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R338] rad2v reads `Source::call`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S94] Not run: `Source::call` has no proof status, because a file of no crate: no build rule.

## 187

> If `env-args` returns, the result equals the program's command-line arguments. [C18]

Program: `zlib-compress (P2's facts)`. About: `env-args`.

Facts it cites:

- [C18] If it returns, this holds: `result ≡ specs.env.arguments this-call.ends`.

What those rest on:

- [R52] rad2v reads `env-args`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R53] rad2v reads `env-args`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R54] rad2v reads `env-args`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S9] library: status not ingested. `env-args` is in Rattle's library; rad2v reads its contract but not its proof status.

## 188

> The term `greetings` is defined as `greeting ++ greeting` [D3].

Program: `tests/programs/writers`. About: `greet_twice`.

Facts it cites:

- [D3] `greetings` is defined at `tests/programs/writers/specs/Bytes.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greetings : List ℕ
  greetings = greeting ++ greeting
  ~~~~

What those rest on:

- [A4] The author says, of the definition `greeting`: ""hi" and a line break."
- [D1] `greeting` is defined at `tests/programs/writers/specs/Bytes.antt:47`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub greeting : List ℕ
  greeting = [ 104, 105, 10 ]
  ~~~~

- [R12] rad2v reads `greet_twice`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R13] rad2v reads `greet_twice`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R14] rad2v reads `greet_twice`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S3] Proved (crate verdict): `greet_twice` is part of crate `tests/programs/writers`, whose verdict build succeeded.

## 189

> If it returns, `specs.Receives K-Stream.allows self.old result self.new` holds.

Program: `tests/programs/keyed/channel`. About: `Receiver::try_receive`.

It cites no fact. The facts it was asked to word:

- [C4] If it returns, this holds: `specs.Receives K-Stream.allows self.old result self.new`.
- [D1] `Receives` is defined at `tests/programs/keyed/channel/specs/Lib.antt:17`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Receives : (before : ℕ) → Option T → (after : ℕ) → Type 0
    Receives before (some message) after = allows before message × (after ≡ before + 1)
    Receives before none after = after ≡ before
  ~~~~

What those rest on:

- [R31] rad2v reads `Receiver::try_receive`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R32] rad2v reads `Receiver::try_receive`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end).
- [R33] rad2v reads `Receiver::try_receive`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `Receiver::try_receive` is part of crate `tests/programs/keyed/channel`, whose verdict build succeeded.

## 190

> If `assembler::assemble` returns, `model.EncodesAll result instrs.now` holds. [C1, D1]

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [C1] If it returns, this holds: `model.EncodesAll result instrs.now`.
- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 191

> The function requires the target memory to have room for a value. [C31]

Program: `vec (P2's facts)`. About: `ptr-write`.

Facts it cites:

- [C31] It takes this raw memory from the caller (`requires*`, proved by hand): `specs.room_at T-name target`.

What those rest on:

- [R107] rad2v reads `ptr-write`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R108] rad2v reads `ptr-write`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R109] rad2v reads `ptr-write`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S11] library: status not ingested. `ptr-write` is in Rattle's library; rad2v reads its contract but not its proof status.

## 192

> If it returns, `model.EncodesAll result instrs.now` holds [C1]. `EncodesAll bytes []` is `bytes ≡ []`, and `EncodesAll bytes (instr ∷ rest)` is defined by `first` and `later` such that `bytes ≡ first ++ later`, `Encodes first instr`, and `EncodesAll later rest` [D1].

Program: `examples/exprc`. About: `assembler::assemble`.

Facts it cites:

- [C1] If it returns, this holds: `model.EncodesAll result instrs.now`.
- [D1] `EncodesAll` is defined at `examples/exprc/specs/Assembler.antt:85`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
  EncodesAll bytes [] = bytes ≡ []
  EncodesAll bytes (instr ∷ rest) =
      (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
      × Encodes first instr
      × EncodesAll later rest
  ~~~~

What those rest on:

- [A29] The author says, of the definition `Encodes`: "In 64-bit mode, every processor's decoder reads these bytes as this instruction."
- [D2] `Encodes` is defined at `examples/exprc/specs/Assembler.antt:81`, depth 0 from a clause, as the block below shows.

  ~~~~
  pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
    pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
    pub size : HasSize instr (length bytes)
  ~~~~

- [R3] rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R4] rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R5] rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded.

## 193

> `copy` is defined in `tests/programs/levels/assembly/specs/Lib.antt` at line 8 as a record with `code = mov rax (reg rdi) ∷ ret ∷ []` and `Claims = Unit {0}`. [D1]

Program: `tests/programs/levels/assembly`. About: `same`.

Facts it cites:

- [D1] `copy` is defined at `tests/programs/levels/assembly/specs/Lib.antt:8`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub copy : Body
  copy = record { code = mov rax (reg rdi) ∷ ret ∷ []; Claims = Unit {0} }
  ~~~~

What those rest on:

- [R1] rad2v reads `same`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R2] rad2v reads `same`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R3] rad2v reads `same`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `same` is part of crate `tests/programs/levels/assembly`, whose verdict build succeeded.

## 194

> If it returns, `gives self other result` holds [C28].

Program: `examples/ray_tracer/lanes`. About: `vectors::Vectors::add`.

Facts it cites:

- [C28] If it returns, this holds: `gives self other result`.

What those rest on:

- [R304] rad2v reads `vectors::Vectors::add`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R305] rad2v reads `vectors::Vectors::add`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R306] rad2v reads `vectors::Vectors::add`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S57] Proved (crate verdict): `vectors::Vectors::add` is part of crate `examples/ray_tracer/lanes`, whose verdict build succeeded.

## 195

> `Parser` is a function from a byte list to an optional pair of a value and remaining bytes. [D46]

Program: `zlib-compress (P2's facts)`.

Facts it cites:

- [D46] `Parser` is defined at `examples/zlib/format/specs/Parser.antt:31`, depth 3 from a clause, as the block below shows.

  ~~~~
  abbrev pub Parser : Type 0 → Type 0
  Parser A = List ℕ → Option (A × List ℕ)
  ~~~~

What those rest on:

- [A24] The author says, of the definition `Parser`: "A parser gives a value and the input that it left, or `none` if the input is wrong or ends early."
- [D7] `List` comes from AnTT's logic libraries (`../antt/lib/src/List/Defs.antt:36`); rad2v does not unfold it.

  ~~~~
  pub data List {ℓ} (A : Type ℓ) : Type ℓ where
    [] : List A
    ◌∷◌ : A → List A → List A
  ~~~~

- [D41] `Option` comes from AnTT's logic libraries (`../antt/lib/src/Option.antt:25`); rad2v does not unfold it.

  ~~~~
  pub data Option {ℓ} (A : Type ℓ) : Type ℓ where
    none : Option A
    some : A → Option A
  ~~~~

## 196

> Upon completion, it guarantees that the input is fully processed or that a failure is correctly reported based on the history of system calls. [C1, C2, M2, S1, R4, R5, R6]

Program: `cat (P2's facts)`. About: `main`.

Facts it cites:

- [C1] After each system call that it makes, this holds: `specs.Own specs.Copying io.log`.
- [C2] Of the system calls that it made, once it returns, this holds: `specs.Exits result (specs.all_calls io.log)`.
- [M2] `main` is marked `#[never_panics]`: it doesn't panic.
- [S1] Proved (crate verdict): `main` is part of crate `.`, whose verdict build succeeded.
- [R4] rad2v reads `main`'s claim as `functional+effects`: its contract states a result, and says what IO it may do (rule claim.functional+effects).
- [R5] rad2v reads `main`'s behavior as `may-not-end`: it never panics, but it may run forever (rule behavior.may-not-end).
- [R6] rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).

What those rest on:

- [A4] The author says, of the definition `Copying`: "The output is a prefix of the input, and at most one buffer behind."
- [A5] The author says, of the definition `Own`: "For `always io`: the last call went through no `File`, and the function's own calls now meet the claim. So on `main` the claim is of all the program's calls (`Lemmas/Claims`)."
- [D1] `Copying` is defined at `specs/Lib.antt:26`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Copying : List Exchange → Type 0
  Copying calls = (waiting : List ℕ) × Lags calls waiting × (length waiting ≤ 4096)
  ~~~~

- [D2] `Own` is defined at `@rattle/rattle/library/std/specs/System/Io.antt:31`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Own {κ} : (Claim : List Exchange → Type κ) → Log → Type κ
  Own Claim = OfLastStep (OwnStep Claim)
  ~~~~

- [D3] `Exits` is defined at `specs/Lib.antt:50`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Exits : (status : ℕ) → List Exchange → Type 0
  Exits status calls = ((status ≡ 0) × IsDone calls) ⊎ ((status ≡ 1) × HasFailed calls)
  ~~~~

- [D4] `all_calls` comes from AnTT's logic libraries (`@rattle/rattle/logic/descriptions/src/Io/Sessions.antt:41`); rad2v does not unfold it.

  ~~~~
  abbrev pub all_calls : Log → List Exchange
  all_calls no_calls = []
  all_calls (then_call earlier session call) =
      let has_begun = not (eqb (length (history session earlier)) 0) in
      cond ((eqb session 0 || not (is_start call)) || has_begun) (all_calls earlier ++ [ call ])
        (all_calls earlier)
  ~~~~

## 197

> The clause is written as `ensures { dropped self }`. [C1]

Program: `tests/programs/destructors/detached`. About: `Baton::drop`.

Facts it cites:

- [C1] If it returns, this holds: `dropped self`.

What those rest on:

- [R4] rad2v reads `Baton::drop`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R5] rad2v reads `Baton::drop`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R6] rad2v reads `Baton::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S1] Proved (crate verdict): `Baton::drop` is part of crate `tests/programs/destructors/detached`, whose verdict build succeeded.

## 198

> If it returns, `gives self other result` holds. [C35]

Program: `examples/ray_tracer/plain`. About: `vector::Vec3::sub`.

Facts it cites:

- [C35] If it returns, this holds: `gives self other result`.

What those rest on:

- [R176] rad2v reads `vector::Vec3::sub`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R177] rad2v reads `vector::Vec3::sub`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R178] rad2v reads `vector::Vec3::sub`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S28] Proved (crate verdict): `vector::Vec3::sub` is part of crate `examples/ray_tracer/plain`, whose verdict build succeeded.

## 199

> The caller must ensure the index is less than the current length of the vector. [C2]

Program: `vec (P2's facts)`. About: `impl-Vec-T-at`.

Facts it cites:

- [C2] The caller must ensure, before each call: `index < length self.now`.

What those rest on:

- [R8] rad2v reads `impl-Vec-T-at`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R9] rad2v reads `impl-Vec-T-at`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R10] rad2v reads `impl-Vec-T-at`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S4] Proved (crate verdict): `impl-Vec-T-at` is part of crate `vec`, whose verdict build succeeded.

## 200

> The caller must ensure `specs.HasRoom self.old bits` before each call, named `room`.

Program: `examples/zlib/inflate`. About: `table::Table::fill`.

It cites no fact. The facts it was asked to word:

- [C77] The caller must ensure, before each call (named `room`): `specs.HasRoom self.old bits`.
- [D19] `HasRoom` is defined at `examples/zlib/inflate/specs/Entries.antt:106`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub HasRoom : Table → ℕ → Type 0
  HasRoom t bits = Indexed bits t.steps t.totals
  ~~~~

What those rest on:

- [A41] The author says, of the definition `bits`: "each byte's eight bits, the lowest first"
- [D15] `bits` is defined at `examples/zlib/format/specs/Bits.antt:24`, depth 1 from a clause, as the block below shows.

  ~~~~
  abbrev pub bits : List ℕ → List ℕ
  bits [] = []
  bits (x ∷ xs) = lsb 8 x ++ bits xs
  ~~~~

- [D45] `Indexed` is defined at `examples/zlib/inflate/specs/Entries.antt:103`, depth 0 from a clause, as the block below shows.

  ~~~~
  abbrev pub Indexed : (bits : ℕ) → List Step → List ℕ → Type 0
  Indexed bits steps totals = bits ≤ 12 × 2 ^ bits ≤ length steps × 2 ^ bits ≤ length totals
  ~~~~

- [R202] rad2v reads `table::Table::fill`'s claim as `functional`: its contract states a result (rule claim.functional).
- [R203] rad2v reads `table::Table::fill`'s behavior as `total`: it never panics, and it ends (rule behavior.total).
- [R204] rad2v reads `table::Table::fill`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined).
- [S23] Proved (crate verdict): `table::Table::fill` is part of crate `examples/zlib/inflate`, whose verdict build succeeded.
