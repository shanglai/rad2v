# P1 LLM probe: contract readings with cited clauses

Ten contracts sampled with seed 987654 (at least two with `io` clauses and two that use `specs.*` names, then by claim kind). Each provider got the same prompt: the signature, the clauses with short ids, the `specs` definitions they use, and Rattle's `skills/rattle/SKILL.md` and `skills/antt/SKILL.md` as context. Temperature 0. The readings are **not graded** here; only their citations are checked, by `rad2v/llm.py` (`check_citations`).

| Provider | Model | Calls | Input tokens | Cache write | Cache read | Output tokens | USD | Sentences cited | Cited ids that exist |
|---|---|---|---|---|---|---|---|---|---|
| anthropic | `claude-haiku-4-5` | 10 (+0 cached) | 2787 | 11491 | 103419 | 631 | 0.0306 | 19 / 19 | 21 / 21 |
| google | `gemini-3.1-flash-lite` | 10 (+0 cached) | 42275 | 0 | 65320 | 533 | 0.0130 | 23 / 23 | 23 / 23 |

## 1. `examples/zlib/sized|main`

Claim `safe`, behavior `may-panic-may-not-end`.

Prompt (facts part):

```
Crate: examples/zlib/sized
Signature: fn main() -> u8

Clauses:
[C1] always io { ⊤ }
```

**anthropic**:

> The function `main` returns a `u8` and makes no promises about its behavior beyond what is always true [C1]. Since the contract contains only a tautology with no meaningful constraints, `main` is free to perform any input/output operations and return any byte value without restriction [C1].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

**google**:

> This function guarantees that it will always complete its execution without violating any input or output constraints [C1]. It makes no specific requirements regarding the state of the system or the values of its inputs [C1].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

## 2. `tests/programs/reopen|main`

Claim `safe`, behavior `may-not-end`.

Prompt (facts part):

```
Crate: tests/programs/reopen
Signature: #[never_panics] fn main() -> u8

Clauses:
[C1] always io { specs.Kept specs.AllExpected io.log }

Definitions of `specs` names used above:
abbrev pub AllExpected : Log → Type 0
AllExpected no_calls = Unit {0}
AllExpected (then_call earlier file call) = AllExpected earlier × IsExpected call file

  abbrev pub Kept : Log → Type κ
  Kept = OfLastStep (Preserves WithFiles)
```

**anthropic**:

> The function promises that every I/O operation it performs is expected, meaning each file access matches a predefined sequence of allowed calls [C1]. Additionally, the set of files that the function has access to is preserved throughout execution, so no new files become available and no existing files are removed [C1].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

**google**:

> The function guarantees that the program's input and output operations always maintain the expected state of the system's log [C1]. It ensures that every recorded interaction with files adheres to the predefined requirements for expected behavior [C1]. Furthermore, the contract promises that the sequence of operations preserves the integrity of the file system's state throughout the execution [C1].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.

## 3. `tests/programs/assembly/avx512_instructions|moves`

Claim `functional`, behavior `total`.

Prompt (facts part):

```
Crate: tests/programs/assembly/avx512_instructions
Signature: fn moves() -> u64

Clauses:
[C1] ensures { result ≡ 0xb2af_bb06_b74a_137e }
[C2] for x86-64-v4+vbmi2+vnni+vpopcntdq { specs.moves }

Definitions of `specs` names used above:
abbrev pub moves : Body
moves = body (
    numbers
    ++ each mix_wide [ vpdpbusd 28 17 (vreg 10), vpternlogd 28 17 (vreg 10) 0x96,
        vpternlogq 28 17 (vreg 10) 0x1c, valignd 28 17 (vreg 10) 5, valignq 28 17 (vreg 10) 7,
        vshufi64x2 28 17 (vreg 10) 0x72, vperm size8 28 17 (vreg 10), vperm size32 28 17 (vreg 10),
        vpermt2 size8 28 17 (vreg 10), vpermt2 size32 28 17 (vreg 10),
        vpermi2 size16 28 17 (vreg 10), vpermi2 size64 28 17 (vreg 10), vplzcntd 28 (vreg 17),
        vplzcntq 28 (vreg 17), vpopcntd 28 (vreg 17), vpopcntq 28 (vreg 17),
        vpbroadcast_general size8 28 rcx, vpbroadcast_general size64 28 rcx, vpmov size16 28 17,
        vextracti32x4 28 17 2, vinserti32x4 28 17 (vreg 10) 3, vpmovm2 size8 28 1,
        vpblendm size16 28 2 17 10, vpcompress size8 28 1 17, vpcompress size32 28 2 17 ])
```

**anthropic**:

> The function `moves` returns a fixed 64-bit unsigned integer value of `0xb2af_bb06_b74a_137e` [C1]. On x86-64 processors with AVX-512 support including the VBMI2, VNNI, and VPOPCNTDQ extensions, the function executes a sequence of AVX-512 instructions including permutation, compression, blending, and bit-manipulation operations on vector registers, and the result of these operations equals the specified constant [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

**google**:

> This function is guaranteed to return the specific hexadecimal value 0xb2af_bb06_b74a_137e [C1]. This behavior is defined for execution environments that support the x86-64-v4 instruction set architecture along with the VBMI2, VNNI, and VPOPCNTDQ extensions [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

## 4. `examples/zlib/common|tables-distance_extra`

Claim `functional`, behavior `total`.

Prompt (facts part):

```
Crate: examples/zlib/common
Signature: fn distance_extra(symbol: usize) -> usize

Clauses:
[C1] requires { symbol ≤ 29 }
[C2] ensures value { result ≡ specs.distance_extra symbol }
[C3] ensures bound { result ≤ 13 }

Definitions of `specs` names used above:
unfoldable pub distance_extra : ℕ → ℕ
unfolding distance_extras
distance_extra k = get_or distance_extras k 0
```

**anthropic**:

> The function takes a symbol that is at most 29 [C1]. It returns a value that equals the distance_extra specification applied to that symbol [C2]. The result is always at most 13 [C3].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.

**google**:

> This function requires that the input symbol must be no greater than 29 [C1]. The returned value is defined by the lookup of the symbol in the distance extras table [C2]. Additionally, the result of the function is guaranteed to be at most 13 [C3].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.

## 5. `tests/programs/keyed/bank|one_day`

Claim `functional`, behavior `may-panic-may-not-end`.

Prompt (facts part):

```
Crate: tests/programs/keyed/bank
Signature: fn one_day(total: u8) -> u8

Clauses:
[C1] ensures { result ≡ total }
```

**anthropic**:

> The function `one_day` takes a total amount as an unsigned 8-bit integer and promises to return that same amount unchanged [C1].

Check: 1 of 1 sentences cite an id; 1 of 1 cited ids exist.

**google**:

> This function returns a value that is identical to the input total [C1]. It guarantees that the output remains unchanged from the provided amount [C1].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

## 6. `tests/programs/triples/marks|main`

Claim `functional+effects`, behavior `may-panic-may-not-end`.

Prompt (facts part):

```
Crate: tests/programs/triples/marks
Signature: fn main() -> u8

Clauses:
[C1] ensures { result ≡ 42 }
[C2] spec { λ run. partial (λ _. any_effects) requires run ensures }
```

**anthropic**:

> The function returns the value 42 [C1]. The function may perform any effects during its execution, and makes no promise about the state after those effects occur [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

**google**:

> This function is guaranteed to return the value 42 upon completion [C1]. The contract also specifies that the function may perform arbitrary side effects during its execution [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

## 7. `tests/programs/destructors/merging|on_two_threads`

Claim `safe`, behavior `may-not-end`.

Prompt (facts part):

```
Crate: tests/programs/destructors/merging
Signature: fn on_two_threads(total: Total) -> u8

Clauses:
[C1] total_if { 2 < this-call.lock_limit }
```

**anthropic**:

> The function promises that if the lock limit of the current call is greater than 2, then the function will acquire the total lock at most that many times [C1].

Check: 1 of 1 sentences cite an id; 1 of 1 cited ids exist.

**google**:

> The function requires that the lock limit of the current call must be strictly greater than two [C1].

Check: 1 of 1 sentences cite an id; 1 of 1 cited ids exist.

## 8. `examples/ray_tracer/lanes|set-impl-Set-draw`

Claim `functional`, behavior `total`.

Prompt (facts part):

```
Crate: examples/ray_tracer/lanes
Signature: fn draw(&mut self, number: usize) -> Option<usize>

Clauses:
[C1] requires { number < 32 }
[C2] ensures { Yields self.old result self.new }

Definitions of `specs` names used above:
abbrev pub Yields : Set → Option ℕ → (rest : Set) → Type 0
Yields set none _ = IsEmpty set
Yields set (some k) rest = Has set k × (rest ≡ without set k)
```

**anthropic**:

> The function requires that the input `number` is less than 32 [C1]. If the function returns `None`, it promises that the set of drawable items becomes empty [C2]. If the function returns `Some k`, it promises that `k` was an item in the original set, and the returned set contains all items except `k` [C2].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.

**google**:

> The function requires that the provided number is strictly less than 32 [C1]. If the function returns no value, it promises that the state of the object is empty [C2]. If the function returns a value, it guarantees that the object contained that value and that the new state of the object is the original state with that value removed [C2].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.

## 9. `tests/programs/ended|main`

Claim `functional+effects`, behavior `may-not-end`.

Prompt (facts part):

```
Crate: tests/programs/ended
Signature: #[never_panics] fn main() -> u8

Clauses:
[C1] always io { specs.Kept specs.Anything io.log }
[C2] ensures io { specs.WroteOnce io.log }

Definitions of `specs` names used above:
abbrev pub Anything : Log → Type 0
Anything _ = Unit {0}

  abbrev pub Kept : Log → Type κ
  Kept = OfLastStep (Preserves WithFiles)

abbrev pub WroteOnce : Log → Type 0
WroteOnce log = (call : Exchange) × IsWrite 1 [ 10 ] call × ([ a_start, call ] ≡ history 1 log)
```

**anthropic**:

> The function `main` promises to never panic and to preserve all files throughout its execution [C1]. It also promises to write exactly once to file descriptor 10, and that this single write call appears as the only entry in the I/O history after the initial state [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

**google**:

> The function guarantees that the state of the file system and the program's internal logs are preserved throughout the execution [C1]. Additionally, the function ensures that exactly one write operation of the value 10 occurs during the program's lifetime [C2].

Check: 2 of 2 sentences cite an id; 2 of 2 cited ids exist.

## 10. `examples/zlib/deflate|planned-lay_out`

Claim `safe`, behavior `total`.

Prompt (facts part):

```
Crate: examples/zlib/deflate
Signature: fn lay_out(from: usize, len: usize, links: &[u16], leads: &mut [u32])

Clauses:
[C1] requires { (len ≤ types.links-PART) × (len ≤ length links.now) × (2 * types.links-PART ≤ length leads.old) }
```

**anthropic**:

> The function `lay_out` requires that the length parameter does not exceed the maximum number of links that can be stored [C1], that it does not exceed the actual length of the `links` slice [C1], and that the `leads` slice is at least twice as long as the maximum number of links [C1].

Check: 1 of 1 sentences cite an id; 3 of 3 cited ids exist.

**google**:

> The function requires that the provided length does not exceed the defined capacity of the links partition [C1]. It also ensures that the length is within the bounds of the available links array [C1]. Finally, the function mandates that the leads array must be at least twice as large as the specified links partition capacity [C1].

Check: 3 of 3 sentences cite an id; 3 of 3 cited ids exist.
