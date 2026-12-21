# The story of `vec`

Written by rad2v 0.1.0 from facts alone: templates word each fact, and no language model was used. Crates: `app`, `vec`. Every sentence ends with the ids of the facts it words; the [fact index](#fact-index) and `story.json` list them, and `index.html` shows the same facts. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. What this is

The project has no README.md, so the author's words here are only its comments. [R1]

The author says, of the file `app/specs/Lib.antt`: "antt has no nested data types, so a node's children are a list of their own kind." (`app/specs/Lib.antt:4`) [A1]

The author says, of this module: "`Node::clone` and `Vec::clone` call each other, though `Vec` was compiled and proved first." (`app/src/main.rt:4`) [A2]

The author says, of the file `vec/specs/Buffer.antt`: "A vector owns one allocation, which has its elements and then room for more." (`vec/specs/Buffer.antt:4`) [A3]

The author says, of the file `vec/specs/Elements.antt`: "How a contract speaks of a list's elements." (`vec/specs/Elements.antt:4`) [A4]

The author says, of this module: "A growable array. A contract sees it as the list of its elements." (`vec/src/lib.rt:4`) [A5]

rad2v read 2 crate(s), 12 function(s) and 7 entry point(s): `main` (app), `impl-Vec-T-at` (vec), `impl-Vec-T-at_mut` (vec), `impl-Vec-T-len` (vec), `impl-Vec-T-new` (vec), `impl-Vec-T-pop` (vec), `impl-Vec-T-push` (vec). [R2]

Crate `app` is a binary with root `app/src/main.rt` and 4 function(s). [K1]

Crate `vec` is a library with root `vec/src/lib.rt` and 8 function(s). [K2]

## 2. What it promises

### `main` (crate `app`, `app/src/main.rt:54`)

`main` is the program's entry point: a binary's `main`. `main` is a fn in crate `app`, at `app/src/main.rt:54`. [R3, F1]

`main` is marked `#[total]`: it doesn't panic, and it ends. [M1]

If it returns, this holds: `result ≡ 33`. [C1]

rad2v reads `main`'s claim as `functional`: its contract states a result (rule claim.functional). [R4]

rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R5]

rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R6]

### `impl-Vec-T-at` (crate `vec`, `vec/src/lib.rt:68`)

`impl-Vec-T-at` is an entry point: a public function of a library. `impl-Vec-T-at` is a fn in crate `vec`, at `vec/src/lib.rt:68`. [R7, F2]

`impl-Vec-T-at` is marked `#[total]`: it doesn't panic, and it ends. [M2]

The caller must ensure, before each call: `index < length self.now`. [C2]

If it returns, this holds: `specs.IsAt self.now index result.now`. [C3]

The names it uses are defined below: `IsAt` [D1]. [C3, D1]

rad2v reads `impl-Vec-T-at`'s claim as `functional`: its contract states a result (rule claim.functional). [R8]

rad2v reads `impl-Vec-T-at`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R9]

rad2v reads `impl-Vec-T-at`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R10]

### `impl-Vec-T-at_mut` (crate `vec`, `vec/src/lib.rt:77`)

`impl-Vec-T-at_mut` is an entry point: a public function of a library. `impl-Vec-T-at_mut` is a fn in crate `vec`, at `vec/src/lib.rt:77`. [R11, F3]

The author says, of `impl-Vec-T-at_mut`: "The vector gets back whatever the caller leaves behind the reference." [A6]

`impl-Vec-T-at_mut` is marked `#[total]`: it doesn't panic, and it ends. [M3]

The caller must ensure, before each call: `index < length self.old`. [C4]

If it returns, this holds (named `is_element`): `specs.IsAt self.old index result.old`. [C5]

The names it uses are defined below: `IsAt` [D1]. [C5, D1]

If it returns, this holds (named `writes_back`): `self.new ≡ specs.set self.old index result.new`. [C6]

The names it uses are defined below: `set` [D2]. [C6, D2]

rad2v reads `impl-Vec-T-at_mut`'s claim as `functional`: its contract states a result (rule claim.functional). [R12]

rad2v reads `impl-Vec-T-at_mut`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R13]

rad2v reads `impl-Vec-T-at_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R14]

### `impl-Vec-T-len` (crate `vec`, `vec/src/lib.rt:33`)

`impl-Vec-T-len` is an entry point: a public function of a library. `impl-Vec-T-len` is a fn in crate `vec`, at `vec/src/lib.rt:33`. [R15, F4]

`impl-Vec-T-len` is marked `#[total]`: it doesn't panic, and it ends. [M4]

If it returns, this holds: `result ≡ length self.now`. [C7]

rad2v reads `impl-Vec-T-len`'s claim as `functional`: its contract states a result (rule claim.functional). [R16]

rad2v reads `impl-Vec-T-len`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R17]

rad2v reads `impl-Vec-T-len`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R18]

### `impl-Vec-T-new` (crate `vec`, `vec/src/lib.rt:26`)

`impl-Vec-T-new` is an entry point: a public function of a library. `impl-Vec-T-new` is a fn in crate `vec`, at `vec/src/lib.rt:26`. [R19, F5]

`impl-Vec-T-new` is marked `#[total]`: it doesn't panic, and it ends. [M5]

If it returns, this holds: `result ≡ []`. [C8]

rad2v reads `impl-Vec-T-new`'s claim as `functional`: its contract states a result (rule claim.functional). [R20]

rad2v reads `impl-Vec-T-new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R21]

rad2v reads `impl-Vec-T-new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R22]

### `impl-Vec-T-pop` (crate `vec`, `vec/src/lib.rt:56`)

`impl-Vec-T-pop` is an entry point: a public function of a library. `impl-Vec-T-pop` is a fn in crate `vec`, at `vec/src/lib.rt:56`. [R23, F6]

`impl-Vec-T-pop` is marked `#[total]`: it doesn't panic, and it ends. [M6]

If it returns, this holds (named `if_empty`): `result ≡ None → (self.old ≡ []) × (self.new ≡ [])`. [C9]

If it returns, this holds (named `otherwise_last`): `(last : T) → result ≡ Some last → self.old ≡ self.new ++ [ last ]`. [C10]

rad2v reads `impl-Vec-T-pop`'s claim as `functional`: its contract states a result (rule claim.functional). [R24]

rad2v reads `impl-Vec-T-pop`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R25]

rad2v reads `impl-Vec-T-pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R26]

### `impl-Vec-T-push` (crate `vec`, `vec/src/lib.rt:40`)

`impl-Vec-T-push` is an entry point: a public function of a library. `impl-Vec-T-push` is a fn in crate `vec`, at `vec/src/lib.rt:40`. [R27, F7]

`impl-Vec-T-push` is marked `#[total]`: it doesn't panic, and it ends. [M7]

If it returns, this holds: `self.new ≡ self.old ++ [ value ]`. [C11]

rad2v reads `impl-Vec-T-push`'s claim as `functional`: its contract states a result (rule claim.functional). [R28]

rad2v reads `impl-Vec-T-push`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R29]

rad2v reads `impl-Vec-T-push`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R30]

### Functions no entry point reaches

These functions are no entry point, and no process step reaches them by a call that rad2v resolved; each is shown with its contract. [G1]

#### `impl-Clone-for-Node-clone` (crate `app`, `app/src/main.rt:25`)

`impl-Clone-for-Node-clone` is a fn in crate `app`, at `app/src/main.rt:25`. [F8]

`impl-Clone-for-Node-clone` is marked `#[total]`: it doesn't panic, and it ends. [M8]

`impl-Clone-for-Node-clone` has no clause of its own; its clauses come from `clone-Clone-clone` in crate `@rattle/rattle/library/core`. [M9]

If it returns, this holds: `is_clone self.now result`. [C12]

rad2v reads `impl-Clone-for-Node-clone`'s claim as `functional`: its contract states a result (rule claim.functional). [R31]

rad2v reads `impl-Clone-for-Node-clone`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R32]

rad2v reads `impl-Clone-for-Node-clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R33]

rad2v notes of `impl-Clone-for-Node-clone` the deduction `library-trait`: its contract comes from a trait of Rattle's library (rule deduction.library-trait). [R34]

#### `impl-Node-sum` (crate `app`, `app/src/main.rt:39`)

`impl-Node-sum` is a fn in crate `app`, at `app/src/main.rt:39`. [F9]

`impl-Node-sum` is marked `#[total]`: it doesn't panic, and it ends. [M10]

The caller must ensure, before each call: `specs.sum self.now < 256`. [C13]

The names it uses are defined below: `sum` [D3]. [C13, D3]

If it returns, this holds: `result ≡ specs.sum self.now`. [C14]

The names it uses are defined below: `sum` [D3]. [C14, D3]

rad2v reads `impl-Node-sum`'s claim as `functional`: its contract states a result (rule claim.functional). [R35]

rad2v reads `impl-Node-sum`'s behavior as `total`: it never panics, and it ends (rule behavior.total). [R36]

rad2v reads `impl-Node-sum`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R37]

#### `impl-Clone-for-Vec-T-clone` (crate `vec`, `vec/src/lib.rt:91`)

`impl-Clone-for-Vec-T-clone` is a fn in crate `vec`, at `vec/src/lib.rt:91`. [F10]

The author says, of `impl-Clone-for-Vec-T`: "It terminates if cloning each element does." [A7]

It ends if this holds: `specs.All self.now λ x. T-Clone.clone-total_if this-call (record { now = x })`. [C15]

The names it uses are defined below: `All` [D4]. [C15, D4]

If it panics, this holds: `specs.Any self.now λ x. T-Clone.clone-allows this-call (record { now = x }) panic`. [C16]

The names it uses are defined below: `Any` [D5]. [C16, D5]

rad2v reads `impl-Clone-for-Vec-T-clone`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). [R38]

rad2v reads `impl-Clone-for-Vec-T-clone`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). [R39]

rad2v reads `impl-Clone-for-Vec-T-clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R40]

rad2v notes of `impl-Clone-for-Vec-T-clone` the deduction `conditional`: it panics, or ends, only under a condition that its clauses state (REFERENCE.md:190-191) (rule deduction.conditional). [R41]

#### `impl-Drop-for-Vec-T-drop` (crate `vec`, `vec/src/lib.rt:112`)

`impl-Drop-for-Vec-T-drop` is a fn in crate `vec`, at `vec/src/lib.rt:112`. [F11]

The author says, of `impl-Drop-for-Vec-T`: "It terminates if dropping each element does." [A8]

It ends if this holds: `specs.All self (T-Drop.drop-total_if this-call)`. [C17]

The names it uses are defined below: `All` [D4]. [C17, D4]

If it panics, this holds: `specs.Any self (λ value. T-Drop.drop-allows this-call value panic)`. [C18]

The names it uses are defined below: `Any` [D5]. [C18, D5]

rad2v reads `impl-Drop-for-Vec-T-drop`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). [R42]

rad2v reads `impl-Drop-for-Vec-T-drop`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). [R43]

rad2v reads `impl-Drop-for-Vec-T-drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R44]

rad2v notes of `impl-Drop-for-Vec-T-drop` the deduction `conditional`: it panics, or ends, only under a condition that its clauses state (REFERENCE.md:190-191) (rule deduction.conditional). [R45]

### Definitions the contracts use

Each definition is shown once, in the order rad2v reached it from the clauses, to depth 3; the block under each is the original text. [G2]

#### `node`

`node` is defined at `app/specs/Lib.antt:21`, depth 0 from a clause, as the block below shows. [D6]

```antt
abbrev pub node : (value : ℕ) (children : List Node) → Node
node value children = record { value = value; children = forest children }
```

It uses `List` [D7], `Node` [D8], `forest` [D9]. [D6, D7, D8, D9]

#### `sum`

`sum` is defined at `app/specs/Lib.antt:28`, depth 0 from a clause, as the block below shows. [D3]

```antt
abbrev pub sum : Node → ℕ
sum it = it.value + total it.children
```

It uses `Node` [D8], `total` [D10]. [D3, D8, D10]

#### `Node`

`Node` is defined at `app/specs/Lib.antt:13`, depth 1 from a clause, as the block below shows. [D8]

```antt
pub record Node : Type 0 where
  pub value : ℕ
  pub children : Forest
```

It uses `Forest` [D11]. [D8, D11]

#### `forest`

`forest` is defined at `app/specs/Lib.antt:17`, depth 1 from a clause, as the block below shows. [D9]

```antt
abbrev pub forest : List Node → Forest
forest [] = empty
forest (node ∷ rest) = first node.value node.children (forest rest)
```

It uses `Forest` [D11], `List` [D7], `Node` [D8], `[]` [D7], `empty` [D11], `first` [D11], `node` [D6], `node.children` [D6], `node.value` [D6]. [D9, D11, D7, D8, D6]

rad2v stops unfolding at `forest` (a name it uses leads back to a definition on its own path). [D9, G2]

#### `total`

`total` is defined at `app/specs/Lib.antt:24`, depth 1 from a clause, as the block below shows. [D10]

```antt
abbrev pub total : Forest → ℕ
total empty = 0
total (first value children rest) = value + total children + total rest
```

It uses `Forest` [D11], `empty` [D11], `first` [D11]. [D10, D11]

#### `Forest`

`Forest` is defined at `app/specs/Lib.antt:9`, depth 2 from a clause, as the block below shows. [D11]

```antt
pub data Forest : Type 0 where
  empty : Forest
  first : (value : ℕ) (children rest : Forest) → Forest
```

#### `All`

`All` is defined at `vec/specs/Elements.antt:15`, depth 0 from a clause, as the block below shows. [D4]

```antt
abbrev pub All {ℓ} : {A : Type 0} → List A → (A → Type ℓ) → Type ℓ
All {A} list P = (index : ℕ) (x : A) → IsAt list index x → P x
```

It uses `IsAt` [D1], `List` [D7]. [D4, D1, D7]

#### `Any`

`Any` is defined at `vec/specs/Elements.antt:18`, depth 0 from a clause, as the block below shows. [D5]

```antt
abbrev pub Any {ℓ} : {A : Type 0} → List A → (A → Type ℓ) → Type ℓ
Any {A} list P = (index : ℕ) × (x : A) × IsAt list index x × P x
```

It uses `IsAt` [D1], `List` [D7]. [D5, D1, D7]

#### `IsAt`

`IsAt` is defined at `vec/specs/Elements.antt:12`, depth 0 from a clause, as the block below shows. [D1]

```antt
abbrev pub IsAt : {A : Type 0} → List A → (index : ℕ) → A → Type 0
IsAt list index x = get_elem? list index ≡ some x
```

It uses `List` [D7], `get_elem?` [D12], `some` [D13]. [D1, D7, D12, D13]

These names come from AnTT's logic libraries and are not unfolded: `List` (`@rattle/antt/lib/src/List/Defs.antt:36`) [D7], `set` (`@rattle/antt/lib/native/src/List.antt:49`) [D2], `get_elem?` (`@rattle/antt/lib/native/src/List.antt:34`) [D12], `Option` (`@rattle/antt/lib/src/Option.antt:25`) [D13]. [D7, D2, D12, D13, G2]

## 3. How it works

### Process of `main` (crate `app`)

The process of `main` has 5 step(s); 1 call(s) go outside what rad2v read and 10 are ambiguous. [R46]

#### Step 1: `main` (project, `app/src/main.rt:54`)

Step 1 (depth 0): `main` in crate `app` (project). `main` is a fn in crate `app`, at `app/src/main.rt:54`. [R47, F1]

What it guarantees: If it returns, this holds: `result ≡ 33`. [C1]

What it may do: rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R5, R6]

`main` calls `impl-Node-new` (rule call.resolved). [R48]

`main` calls `push`, one of 12 candidates: `vec-gap-impl-Gap-T-A-push` (@rattle/rattle/library/alloc), `vec-impl-Vec-T-A-push` (@rattle/rattle/library/alloc), `collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `collections-btree_map-row-impl-Row-K-V-push` (@rattle/rattle/library/std), `ffi-os_string-impl-OsString-push` (@rattle/rattle/library/std), `fmt-formatter-impl-Formatter-push` (@rattle/rattle/library/std), `lang-rust-collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `net-show-impl-Text-push` (@rattle/rattle/library/std), and 4 more (all in `story.json`) (rule call.ambiguous). [R49]

`main` calls `impl-Node-new` (rule call.resolved). [R50]

`main` calls `push`, one of 12 candidates: `vec-gap-impl-Gap-T-A-push` (@rattle/rattle/library/alloc), `vec-impl-Vec-T-A-push` (@rattle/rattle/library/alloc), `collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `collections-btree_map-row-impl-Row-K-V-push` (@rattle/rattle/library/std), `ffi-os_string-impl-OsString-push` (@rattle/rattle/library/std), `fmt-formatter-impl-Formatter-push` (@rattle/rattle/library/std), `lang-rust-collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `net-show-impl-Text-push` (@rattle/rattle/library/std), and 4 more (all in `story.json`) (rule call.ambiguous). [R51]

`main` calls `impl-Node-new` (rule call.resolved). [R52]

`main` calls `clone`, one of 61 candidates: `boxed-impl-Clone-for-Box-T-clone` (@rattle/rattle/library/alloc), `boxed-slice-impl-Clone-for-BoxSlice-T-clone` (@rattle/rattle/library/alloc), `boxed-text-impl-Clone-for-BoxStr-clone` (@rattle/rattle/library/alloc), `pin-impl-Clone-for-PinBox-T-clone` (@rattle/rattle/library/alloc), `vec-impl-Clone-for-Header-T-clone` (@rattle/rattle/library/alloc), `vec-impl-Clone-for-Vec-T-A-clone` (@rattle/rattle/library/alloc), `vec-into_iter-impl-Clone-for-IntoIter-T-A-clone` (@rattle/rattle/library/alloc), `array-iter-impl-Clone-for-IntoIter-T-N-clone` (@rattle/rattle/library/core), and 53 more (all in `story.json`) (rule call.ambiguous). [R53]

`main` calls `at_mut`, one of 4 candidates: `vec-block-impl-Slots-T-at_mut` (@rattle/rattle/library/alloc), `collections-btree_map-row-impl-Row-K-V-at_mut` (@rattle/rattle/library/std), `collections-hash_map-slots-impl-RawMap-K-V-at_mut` (@rattle/rattle/library/std), `impl-Vec-T-at_mut` (vec) (rule call.ambiguous). [R54]

`main` calls `push`, one of 12 candidates: `vec-gap-impl-Gap-T-A-push` (@rattle/rattle/library/alloc), `vec-impl-Vec-T-A-push` (@rattle/rattle/library/alloc), `collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `collections-btree_map-row-impl-Row-K-V-push` (@rattle/rattle/library/std), `ffi-os_string-impl-OsString-push` (@rattle/rattle/library/std), `fmt-formatter-impl-Formatter-push` (@rattle/rattle/library/std), `lang-rust-collections-binary_heap-impl-BinaryHeap-T-push` (@rattle/rattle/library/std), `net-show-impl-Text-push` (@rattle/rattle/library/std), and 4 more (all in `story.json`) (rule call.ambiguous). [R55]

`main` calls `clone`, one of 61 candidates: `boxed-impl-Clone-for-Box-T-clone` (@rattle/rattle/library/alloc), `boxed-slice-impl-Clone-for-BoxSlice-T-clone` (@rattle/rattle/library/alloc), `boxed-text-impl-Clone-for-BoxStr-clone` (@rattle/rattle/library/alloc), `pin-impl-Clone-for-PinBox-T-clone` (@rattle/rattle/library/alloc), `vec-impl-Clone-for-Header-T-clone` (@rattle/rattle/library/alloc), `vec-impl-Clone-for-Vec-T-A-clone` (@rattle/rattle/library/alloc), `vec-into_iter-impl-Clone-for-IntoIter-T-A-clone` (@rattle/rattle/library/alloc), `array-iter-impl-Clone-for-IntoIter-T-N-clone` (@rattle/rattle/library/core), and 53 more (all in `story.json`) (rule call.ambiguous). [R56]

`main` calls `at_mut`, one of 4 candidates: `vec-block-impl-Slots-T-at_mut` (@rattle/rattle/library/alloc), `collections-btree_map-row-impl-Row-K-V-at_mut` (@rattle/rattle/library/std), `collections-hash_map-slots-impl-RawMap-K-V-at_mut` (@rattle/rattle/library/std), `impl-Vec-T-at_mut` (vec) (rule call.ambiguous). [R57]

`main` calls `at_mut`, one of 4 candidates: `vec-block-impl-Slots-T-at_mut` (@rattle/rattle/library/alloc), `collections-btree_map-row-impl-Row-K-V-at_mut` (@rattle/rattle/library/std), `collections-hash_map-slots-impl-RawMap-K-V-at_mut` (@rattle/rattle/library/std), `impl-Vec-T-at_mut` (vec) (rule call.ambiguous). [R58]

`main` calls `sum`, one of 2 candidates: `iter-iterator-Iterator-sum` (@rattle/rattle/library/core), `impl-Node-sum` (app) (rule call.ambiguous). [R59]

`main` calls `sum`, one of 2 candidates: `iter-iterator-Iterator-sum` (@rattle/rattle/library/core), `impl-Node-sum` (app) (rule call.ambiguous). [R60]

Proved (crate verdict): `main` is part of crate `app`, whose verdict build succeeded. [S1]

#### Step 2: `impl-Node-new` (project, `app/src/main.rt:32`)

Step 2 (depth 1): `impl-Node-new` in crate `app` (project). `impl-Node-new` is a fn in crate `app`, at `app/src/main.rt:32`. [R61, F12]

What it guarantees: If it returns, this holds: `result ≡ specs.node value []`. [C19, D6]

What it may do: rad2v reads `impl-Node-new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Node-new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R63, R64]

`impl-Node-new` calls `impl-Vec-T-new` (rule call.resolved). [R65]

Proved (crate verdict): `impl-Node-new` is part of crate `app`, whose verdict build succeeded. [S2]

#### Step 3: `impl-Vec-T-new` (project, `vec/src/lib.rt:26`)

Step 3 (depth 2): `impl-Vec-T-new` in crate `vec` (project). `impl-Vec-T-new` is a fn in crate `vec`, at `vec/src/lib.rt:26`. [R66, F5]

What it guarantees: If it returns, this holds: `result ≡ []`. [C8]

What it may do: rad2v reads `impl-Vec-T-new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R21, R22]

`impl-Vec-T-new` calls `allocate`, which is outside what rad2v read (rule call.external). [R67]

Proved (crate verdict): `impl-Vec-T-new` is part of crate `vec`, whose verdict build succeeded. [S3]

Step 4 (depth 1): `impl-Node-new` again; it is shown above. [R68]

Step 5 (depth 1): `impl-Node-new` again; it is shown above. [R69]

### Process of `impl-Vec-T-at` (crate `vec`)

The process of `impl-Vec-T-at` has 1 step(s); 0 call(s) go outside what rad2v read and 2 are ambiguous. [R70]

#### Step 1: `impl-Vec-T-at` (project, `vec/src/lib.rt:68`)

Step 1 (depth 0): `impl-Vec-T-at` in crate `vec` (project). `impl-Vec-T-at` is a fn in crate `vec`, at `vec/src/lib.rt:68`. [R71, F2]

What it needs: The caller must ensure, before each call: `index < length self.now`. [C2]

What it guarantees: If it returns, this holds: `specs.IsAt self.now index result.now`. [C3, D1]

What it may do: rad2v reads `impl-Vec-T-at`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-at`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R9, R10]

`impl-Vec-T-at` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R72]

`impl-Vec-T-at` calls `add`, one of 24 candidates: `num-elementary-double-impl-Double-add` (@rattle/rattle/library/core), `ops-add-Add-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f64-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i128-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i16-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i64-add` (@rattle/rattle/library/core), and 16 more (all in `story.json`) (rule call.ambiguous). [R73]

Proved (crate verdict): `impl-Vec-T-at` is part of crate `vec`, whose verdict build succeeded. [S4]

### Process of `impl-Vec-T-at_mut` (crate `vec`)

The process of `impl-Vec-T-at_mut` has 1 step(s); 0 call(s) go outside what rad2v read and 2 are ambiguous. [R74]

#### Step 1: `impl-Vec-T-at_mut` (project, `vec/src/lib.rt:77`)

Step 1 (depth 0): `impl-Vec-T-at_mut` in crate `vec` (project). `impl-Vec-T-at_mut` is a fn in crate `vec`, at `vec/src/lib.rt:77`. [R75, F3]

The author says, of `impl-Vec-T-at_mut`: "The vector gets back whatever the caller leaves behind the reference." [A6]

What it needs: The caller must ensure, before each call: `index < length self.old`. [C4]

What it guarantees: If it returns, this holds (named `is_element`): `specs.IsAt self.old index result.old`. [C5, D1]

What it guarantees: If it returns, this holds (named `writes_back`): `self.new ≡ specs.set self.old index result.new`. [C6, D2]

What it may do: rad2v reads `impl-Vec-T-at_mut`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-at_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R13, R14]

`impl-Vec-T-at_mut` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R76]

`impl-Vec-T-at_mut` calls `add`, one of 24 candidates: `num-elementary-double-impl-Double-add` (@rattle/rattle/library/core), `ops-add-Add-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f64-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i128-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i16-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i64-add` (@rattle/rattle/library/core), and 16 more (all in `story.json`) (rule call.ambiguous). [R77]

Proved (crate verdict): `impl-Vec-T-at_mut` is part of crate `vec`, whose verdict build succeeded. [S5]

### Process of `impl-Vec-T-len` (crate `vec`)

The process of `impl-Vec-T-len` has 1 step(s); 0 call(s) go outside what rad2v read and 0 are ambiguous. [R78]

#### Step 1: `impl-Vec-T-len` (project, `vec/src/lib.rt:33`)

Step 1 (depth 0): `impl-Vec-T-len` in crate `vec` (project). `impl-Vec-T-len` is a fn in crate `vec`, at `vec/src/lib.rt:33`. [R79, F4]

What it guarantees: If it returns, this holds: `result ≡ length self.now`. [C7]

What it may do: rad2v reads `impl-Vec-T-len`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-len`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R17, R18]

Proved (crate verdict): `impl-Vec-T-len` is part of crate `vec`, whose verdict build succeeded. [S6]

### Process of `impl-Vec-T-new` (crate `vec`)

The process of `impl-Vec-T-new` has 1 step(s); 1 call(s) go outside what rad2v read and 0 are ambiguous. [R80]

#### Step 1: `impl-Vec-T-new` (project, `vec/src/lib.rt:26`)

Step 1 (depth 0): `impl-Vec-T-new` in crate `vec` (project). `impl-Vec-T-new` is a fn in crate `vec`, at `vec/src/lib.rt:26`. [R81, F5]

What it guarantees: If it returns, this holds: `result ≡ []`. [C8]

What it may do: rad2v reads `impl-Vec-T-new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R21, R22]

`impl-Vec-T-new` calls `allocate`, which is outside what rad2v read (rule call.external). [R67]

Proved (crate verdict): `impl-Vec-T-new` is part of crate `vec`, whose verdict build succeeded. [S3]

### Process of `impl-Vec-T-pop` (crate `vec`)

The process of `impl-Vec-T-pop` has 2 step(s); 0 call(s) go outside what rad2v read and 2 are ambiguous. [R82]

#### Step 1: `impl-Vec-T-pop` (project, `vec/src/lib.rt:56`)

Step 1 (depth 0): `impl-Vec-T-pop` in crate `vec` (project). `impl-Vec-T-pop` is a fn in crate `vec`, at `vec/src/lib.rt:56`. [R83, F6]

What it guarantees: If it returns, this holds (named `if_empty`): `result ≡ None → (self.old ≡ []) × (self.new ≡ [])`. [C9]

What it guarantees: If it returns, this holds (named `otherwise_last`): `(last : T) → result ≡ Some last → self.old ≡ self.new ++ [ last ]`. [C10]

What it may do: rad2v reads `impl-Vec-T-pop`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R25, R26]

`impl-Vec-T-pop` calls `ptr-read` (rule call.resolved). [R85]

`impl-Vec-T-pop` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R86]

`impl-Vec-T-pop` calls `add`, one of 24 candidates: `num-elementary-double-impl-Double-add` (@rattle/rattle/library/core), `ops-add-Add-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f64-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i128-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i16-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i64-add` (@rattle/rattle/library/core), and 16 more (all in `story.json`) (rule call.ambiguous). [R87]

`impl-Vec-T-pop` also uses these macros and constructors: `Some`. [R84]

Proved (crate verdict): `impl-Vec-T-pop` is part of crate `vec`, whose verdict build succeeded. [S7]

#### Step 2: `ptr-read` (library, `@rattle/rattle/library/core/src/ptr.rt:112`)

Step 2 (depth 1): `ptr-read` in crate `@rattle/rattle/library/core` (library). `ptr-read` is a fn in crate `@rattle/rattle/library/core`, at `@rattle/rattle/library/core/src/ptr.rt:112`. [R88, F13]

What it needs: It takes this raw memory from the caller (`requires*`, proved by hand): `specs.value_at T-name source model`. [C20]

What it guarantees: It gives back this raw memory (`ensures*`, proved by hand): `specs.fact (result-model ≡ model)`. [C21]

What it guarantees: It gives back this raw memory (`ensures*`, proved by hand): `specs.room_at T-name source`. [C22]

Other clauses: It has a parameter that only clauses see, `model`: `specs.Model`. [C23]

What it may do: rad2v reads `ptr-read`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `ptr-read`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R90, R91]

library: status not ingested. `ptr-read` is in Rattle's library; rad2v reads its contract but not its proof status. [S8]

### Process of `impl-Vec-T-push` (crate `vec`)

The process of `impl-Vec-T-push` has 3 step(s); 2 call(s) go outside what rad2v read and 4 are ambiguous. [R92]

#### Step 1: `impl-Vec-T-push` (project, `vec/src/lib.rt:40`)

Step 1 (depth 0): `impl-Vec-T-push` in crate `vec` (project). `impl-Vec-T-push` is a fn in crate `vec`, at `vec/src/lib.rt:40`. [R93, F7]

What it guarantees: If it returns, this holds: `self.new ≡ self.old ++ [ value ]`. [C11]

What it may do: rad2v reads `impl-Vec-T-push`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `impl-Vec-T-push`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R29, R30]

`impl-Vec-T-push` calls `allocate`, which is outside what rad2v read (rule call.external). [R94]

`impl-Vec-T-push` calls `ptr-copy_nonoverlapping` (rule call.resolved). [R95]

`impl-Vec-T-push` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R96]

`impl-Vec-T-push` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R97]

`impl-Vec-T-push` calls `deallocate`, which is outside what rad2v read (rule call.external). [R98]

`impl-Vec-T-push` calls `ptr-write` (rule call.resolved). [R99]

`impl-Vec-T-push` calls `as_ptr`, one of 11 candidates: `cell-plain_cell-impl-Cell-T-as_ptr` (@rattle/rattle/library/core), `mem-maybe_uninit-impl-MaybeUninit-T-as_ptr` (@rattle/rattle/library/core), `ptr-impl-NonNull-T-as_ptr` (@rattle/rattle/library/core), `ptr-references-impl-Atomic-T-as_ptr` (@rattle/rattle/library/core), `slice-impl-RefSlice-a-T-as_ptr` (@rattle/rattle/library/core), `str-edges-impl-RefStr-a-as_ptr` (@rattle/rattle/library/core), `ffi-c_string-impl-RefCStr-a-as_ptr` (@rattle/rattle/library/std), `rc-counts-impl-Counts-a-T-as_ptr` (@rattle/rattle/library/std), and 3 more (all in `story.json`) (rule call.ambiguous). [R100]

`impl-Vec-T-push` calls `add`, one of 24 candidates: `num-elementary-double-impl-Double-add` (@rattle/rattle/library/core), `ops-add-Add-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-f64-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i128-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i16-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i32-add` (@rattle/rattle/library/core), `ops-add-impl-Add-for-i64-add` (@rattle/rattle/library/core), and 16 more (all in `story.json`) (rule call.ambiguous). [R101]

Proved (crate verdict): `impl-Vec-T-push` is part of crate `vec`, whose verdict build succeeded. [S9]

#### Step 2: `ptr-copy_nonoverlapping` (library, `@rattle/rattle/library/core/src/ptr.rt:132`)

Step 2 (depth 1): `ptr-copy_nonoverlapping` in crate `@rattle/rattle/library/core` (library). `ptr-copy_nonoverlapping` is a fn in crate `@rattle/rattle/library/core`, at `@rattle/rattle/library/core/src/ptr.rt:132`. [R102, F14]

What it needs: The caller must ensure, before each call: `length models ≡ count`. [C24]

What it needs: It takes this raw memory from the caller (`requires*`, proved by hand): `specs.values_at T-name source models`. [C25]

What it needs: It takes this raw memory from the caller (`requires*`, proved by hand): `specs.rooms_at T-name target count`. [C26]

What it guarantees: It gives back this raw memory (`ensures*`, proved by hand): `specs.rooms_at T-name source count`. [C27]

What it guarantees: It gives back this raw memory (`ensures*`, proved by hand): `specs.values_at T-name target models`. [C28]

Other clauses: It has a parameter that only clauses see, `models`: `List specs.Model`. [C29]

Other clauses: Its `spec` clause, which states the whole contract or a limit on what it may do: `λ run. limited_to (λ _ _ _ _. no_effects) this-clauses run`. [C30]

What it may do: rad2v reads `ptr-copy_nonoverlapping`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `ptr-copy_nonoverlapping`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R104, R105]

library: status not ingested. `ptr-copy_nonoverlapping` is in Rattle's library; rad2v reads its contract but not its proof status. [S10]

#### Step 3: `ptr-write` (library, `@rattle/rattle/library/core/src/ptr.rt:123`)

Step 3 (depth 1): `ptr-write` in crate `@rattle/rattle/library/core` (library). `ptr-write` is a fn in crate `@rattle/rattle/library/core`, at `@rattle/rattle/library/core/src/ptr.rt:123`. [R106, F15]

What it needs: It takes this raw memory from the caller (`requires*`, proved by hand): `specs.room_at T-name target`. [C31]

What it guarantees: It gives back this raw memory (`ensures*`, proved by hand): `specs.value_at T-name target value-model`. [C32]

What it may do: rad2v reads `ptr-write`'s behavior as `total`: it never panics, and it ends (rule behavior.total). rad2v reads `ptr-write`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). [R108, R109]

library: status not ingested. `ptr-write` is in Rattle's library; rad2v reads its contract but not its proof status. [S11]

## 4. What is proved, assumed, or unknown

A proof is per crate: rad2v shows a function as proved when its crate's verdict build succeeded and covers it. [G3]

### Crate `app`

Proved (crate verdict): the verdict build of crate `app` succeeded, so every function in it that the build covers is proved against its contract. [S12]

Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [S12]

Its 4 function(s): 4 `verdict`. [S12, S13, S2, S14, S1]

- `impl-Clone-for-Node-clone` (`app/src/main.rt:25`): Proved (crate verdict): `impl-Clone-for-Node-clone` is part of crate `app`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F8, S13]
- `impl-Node-new` (`app/src/main.rt:32`): Proved (crate verdict): `impl-Node-new` is part of crate `app`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F12, S2]
- `impl-Node-sum` (`app/src/main.rt:39`): Proved (crate verdict): `impl-Node-sum` is part of crate `app`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F9, S14]
- `main` (`app/src/main.rt:54`): Proved (crate verdict): `main` is part of crate `app`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F1, S1]

### Crate `vec`

Proved (crate verdict): the verdict build of crate `vec` succeeded, so every function in it that the build covers is proved against its contract. [S15]

Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [S15]

Its 8 function(s): 8 `verdict`. [S15, S3, S6, S9, S7, S4, S5, S16, S17]

- `impl-Vec-T-new` (`vec/src/lib.rt:26`): Proved (crate verdict): `impl-Vec-T-new` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F5, S3]
- `impl-Vec-T-len` (`vec/src/lib.rt:33`): Proved (crate verdict): `impl-Vec-T-len` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F4, S6]
- `impl-Vec-T-push` (`vec/src/lib.rt:40`): Proved (crate verdict): `impl-Vec-T-push` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F7, S9]
- `impl-Vec-T-pop` (`vec/src/lib.rt:56`): Proved (crate verdict): `impl-Vec-T-pop` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F6, S7]
- `impl-Vec-T-at` (`vec/src/lib.rt:68`): Proved (crate verdict): `impl-Vec-T-at` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F2, S4]
- `impl-Vec-T-at_mut` (`vec/src/lib.rt:77`): Proved (crate verdict): `impl-Vec-T-at_mut` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F3, S5]
- `impl-Clone-for-Vec-T-clone` (`vec/src/lib.rt:91`): Proved (crate verdict): `impl-Clone-for-Vec-T-clone` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F10, S16]
- `impl-Drop-for-Vec-T-drop` (`vec/src/lib.rt:112`): Proved (crate verdict): `impl-Drop-for-Vec-T-drop` is part of crate `vec`, whose verdict build succeeded. Evidence: `verdict/bep.json`, sha256 `d33c3c06ad3a`, from `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`, exit 0. [F11, S17]

### Rattle's library

library: status not ingested. The processes reach these library functions: `ptr-copy_nonoverlapping` [S10], `ptr-read` [S8], `ptr-write` [S11]. [S10, S8, S11]

## 5. Where to look

rad2v raises no review prompt that is shown by default for this project. [R110]

These calls on the processes are ambiguous, so a step may be missing after them: `push` [R49], `push` [R51], `clone` [R53], `at_mut` [R54], `push` [R55], `clone` [R56], `at_mut` [R57], `at_mut` [R58], `sum` [R59], `sum` [R60], `as_ptr` [R72], `add` [R73], `as_ptr` [R76], `add` [R77], `as_ptr` [R86], `add` [R87], `as_ptr` [R96], `as_ptr` [R97], `as_ptr` [R100], `add` [R101]. [R49, R51, R53, R54, R55, R56, R57, R58, R59, R60, R72, R73, R76, R77, R86, R87, R96, R97, R100, R101]

## 6. How to read this

`comment` facts: The author's own description. Nothing checks it. Sentences about them start with "The author says". [G4]

`contract` facts: A clause or mark in the source, with the definitions it names. The compiler proves the code against it when the crate's verdict build succeeds. Sentences about them start with "The contract states". [G5]

`status` facts: Evidence from the compiler: what a captured build or trial printed, with its file and hash. Sentences about them start with "Status". [G6]

`derived` facts: A rule of rad2v applied to the facts above: the two axes, deductions, review prompts, calls and sizes. Each names its rule. Sentences about them start with "rad2v reads this as". [G7]

Ids: A author comment, C clause, M mark or contract source, D definition, S status, F function, K crate, R derived by a rad2v rule, G a rule of rad2v itself; `story.json` has every one. [G8]

The behavior axis value `may-panic-may-not-end`: Nothing above: the default, which may panic or never return (REFERENCE.md:130). A condition in `total_if` or `panics_only_if` counts as `may`, and adds the deduction `conditional`. [G9]

The behavior axis value `total`: Its effective mark says that it never panics and always ends (REFERENCE.md:134, 143). [G10]

The claim axis value `functional`: A clause states a result: an `ensures`, `ensures io` or `ensures*` other than `⊤`, or a `spec` that is more than a limit (REFERENCE.md:131-132, 189, 195-196). [G11]

The claim axis value `functional+effects`: `functional`, and confined, with a clause on IO or a limit: `requires io`, `always io`, `ensures io`, a `spec` with `this-clauses`, or an entry for its module in `specs/Allows.antt` (REFERENCE.md:193-197). [G12]

The claim axis value `safe`: Nothing above: Rattle's default promise, no undefined behavior and no IO of its own (REFERENCE.md:130). [G13]

The status `library`: Rattle's library: rad2v reads its contracts, not its proof status. [G14]

The status `verdict`: In a crate whose verdict build succeeded, and not in an unproved module. Evidence: the build event, or the exit status, of the verdict target. [G15]

The deduction `conditional`: It panics, or ends, only under a condition that its clauses state (REFERENCE.md:190-191). [G16]

The deduction `library-trait`: Its contract comes from a trait of Rattle's library. [G17]

A call that is `ambiguous`: several functions could be meant; the candidates are listed and none is chosen. [G18]

A call that is `constructor`: a struct or enum constructor, not a function. [G19]

A call that is `external`: nothing rad2v read has that name. [G20]

A call that is `resolved`: found by its path, or by the type of `self`. [G21]

A proof is per crate: a function shows `verdict` because its crate's verdict build succeeded; rad2v has no per-function verdict. [G22]

Calls are approximate: rad2v infers no types, so a call it cannot resolve soundly stays ambiguous or external, and a process may miss steps after it. [G23]

Comments are the authors' words: nothing checks that they agree with the code or the contract. [G24]

rad2v words a clause's kind, not its body: the body is shown as the original AnTT text with its definitions. [G25]

rad2v cannot tell whether a contract says what its authors meant, whether the evidence came from the source shown, or anything about code that no build covers. [G26]

## Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| R1 | derived | `comment.no_readme` |  |
| A1 | comment | `comment.file` | `app/specs/Lib.antt:4` |
| A2 | comment | `comment.module` | `app/src/main.rt:4` |
| A3 | comment | `comment.file` | `vec/specs/Buffer.antt:4` |
| A4 | comment | `comment.file` | `vec/specs/Elements.antt:4` |
| A5 | comment | `comment.module` | `vec/src/lib.rt:4` |
| R2 | derived | `size.project` |  |
| K1 | derived | `crate.kind` | `app/src/main.rt` |
| K2 | derived | `crate.kind` | `vec/src/lib.rt` |
| R3 | derived | `entry.main` |  |
| F1 | derived | `function.where` | `app/src/main.rt:54` |
| M1 | contract | `mark.total` | `app/src/main.rt:54` |
| C1 | contract | `clause.ensures` | `app/src/main.rt:56` |
| R4 | derived | `claim.functional` |  |
| R5 | derived | `behavior.total` |  |
| R6 | derived | `io.confined` |  |
| R7 | derived | `entry.pub` |  |
| F2 | derived | `function.where` | `vec/src/lib.rt:68` |
| M2 | contract | `mark.total` | `vec/src/lib.rt:68` |
| C2 | contract | `clause.requires` | `vec/src/lib.rt:70` |
| D1 | contract | `definition` | `vec/specs/Elements.antt:12` |
| C3 | contract | `clause.ensures` | `vec/src/lib.rt:71` |
| R8 | derived | `claim.functional` |  |
| R9 | derived | `behavior.total` |  |
| R10 | derived | `io.confined` |  |
| R11 | derived | `entry.pub` |  |
| F3 | derived | `function.where` | `vec/src/lib.rt:77` |
| A6 | comment | `comment.item` | `vec/src/lib.rt:76` |
| M3 | contract | `mark.total` | `vec/src/lib.rt:77` |
| C4 | contract | `clause.requires` | `vec/src/lib.rt:79` |
| C5 | contract | `clause.ensures` | `vec/src/lib.rt:80` |
| D2 | contract | `definition.logic` | `@rattle/antt/lib/native/src/List.antt:49` |
| C6 | contract | `clause.ensures` | `vec/src/lib.rt:81` |
| R12 | derived | `claim.functional` |  |
| R13 | derived | `behavior.total` |  |
| R14 | derived | `io.confined` |  |
| R15 | derived | `entry.pub` |  |
| F4 | derived | `function.where` | `vec/src/lib.rt:33` |
| M4 | contract | `mark.total` | `vec/src/lib.rt:33` |
| C7 | contract | `clause.ensures` | `vec/src/lib.rt:35` |
| R16 | derived | `claim.functional` |  |
| R17 | derived | `behavior.total` |  |
| R18 | derived | `io.confined` |  |
| R19 | derived | `entry.pub` |  |
| F5 | derived | `function.where` | `vec/src/lib.rt:26` |
| M5 | contract | `mark.total` | `vec/src/lib.rt:26` |
| C8 | contract | `clause.ensures` | `vec/src/lib.rt:28` |
| R20 | derived | `claim.functional` |  |
| R21 | derived | `behavior.total` |  |
| R22 | derived | `io.confined` |  |
| R23 | derived | `entry.pub` |  |
| F6 | derived | `function.where` | `vec/src/lib.rt:56` |
| M6 | contract | `mark.total` | `vec/src/lib.rt:56` |
| C9 | contract | `clause.ensures` | `vec/src/lib.rt:58` |
| C10 | contract | `clause.ensures` | `vec/src/lib.rt:59` |
| R24 | derived | `claim.functional` |  |
| R25 | derived | `behavior.total` |  |
| R26 | derived | `io.confined` |  |
| R27 | derived | `entry.pub` |  |
| F7 | derived | `function.where` | `vec/src/lib.rt:40` |
| M7 | contract | `mark.total` | `vec/src/lib.rt:40` |
| C11 | contract | `clause.ensures` | `vec/src/lib.rt:42` |
| R28 | derived | `claim.functional` |  |
| R29 | derived | `behavior.total` |  |
| R30 | derived | `io.confined` |  |
| G1 | derived | `rule` | `rad2v/story.py` |
| F8 | derived | `function.where` | `app/src/main.rt:25` |
| M8 | contract | `mark.total` | `app/src/main.rt:25` |
| M9 | contract | `contract.from_trait` | `@rattle/rattle/library/core/src/clone.rt:16` |
| C12 | contract | `clause.ensures` | `@rattle/rattle/library/core/src/clone.rt:17` |
| R31 | derived | `claim.functional` |  |
| R32 | derived | `behavior.total` |  |
| R33 | derived | `io.confined` |  |
| R34 | derived | `deduction` |  |
| F9 | derived | `function.where` | `app/src/main.rt:39` |
| M10 | contract | `mark.total` | `app/src/main.rt:39` |
| D3 | contract | `definition` | `app/specs/Lib.antt:28` |
| C13 | contract | `clause.requires` | `app/src/main.rt:41` |
| C14 | contract | `clause.ensures` | `app/src/main.rt:42` |
| R35 | derived | `claim.functional` |  |
| R36 | derived | `behavior.total` |  |
| R37 | derived | `io.confined` |  |
| F10 | derived | `function.where` | `vec/src/lib.rt:91` |
| A7 | comment | `comment.item` | `vec/src/lib.rt:87` |
| D4 | contract | `definition` | `vec/specs/Elements.antt:15` |
| C15 | contract | `clause.total_if` | `vec/src/lib.rt:92` |
| D5 | contract | `definition` | `vec/specs/Elements.antt:18` |
| C16 | contract | `clause.panics_only_if` | `vec/src/lib.rt:93` |
| R38 | derived | `claim.safe` |  |
| R39 | derived | `behavior.may-panic-may-not-end` |  |
| R40 | derived | `io.confined` |  |
| R41 | derived | `deduction` |  |
| F11 | derived | `function.where` | `vec/src/lib.rt:112` |
| A8 | comment | `comment.item` | `vec/src/lib.rt:108` |
| C17 | contract | `clause.total_if` | `vec/src/lib.rt:113` |
| C18 | contract | `clause.panics_only_if` | `vec/src/lib.rt:114` |
| R42 | derived | `claim.safe` |  |
| R43 | derived | `behavior.may-panic-may-not-end` |  |
| R44 | derived | `io.confined` |  |
| R45 | derived | `deduction` |  |
| G2 | derived | `rule` | `rad2v/meaning.py` |
| D6 | contract | `definition` | `app/specs/Lib.antt:21` |
| D7 | contract | `definition.logic` | `@rattle/antt/lib/src/List/Defs.antt:36` |
| D8 | contract | `definition` | `app/specs/Lib.antt:13` |
| D9 | contract | `definition` | `app/specs/Lib.antt:17` |
| D10 | contract | `definition` | `app/specs/Lib.antt:24` |
| D11 | contract | `definition` | `app/specs/Lib.antt:9` |
| D12 | contract | `definition.logic` | `@rattle/antt/lib/native/src/List.antt:34` |
| D13 | contract | `definition.logic` | `@rattle/antt/lib/src/Option.antt:25` |
| R46 | derived | `process.summary` |  |
| R47 | derived | `step` |  |
| R48 | derived | `call.resolved` | `app/src/main.rt:58` |
| R49 | derived | `call.ambiguous` | `app/src/main.rt:59` |
| R50 | derived | `call.resolved` | `app/src/main.rt:59` |
| R51 | derived | `call.ambiguous` | `app/src/main.rt:60` |
| R52 | derived | `call.resolved` | `app/src/main.rt:60` |
| R53 | derived | `call.ambiguous` | `app/src/main.rt:62` |
| R54 | derived | `call.ambiguous` | `app/src/main.rt:63` |
| R55 | derived | `call.ambiguous` | `app/src/main.rt:63` |
| R56 | derived | `call.ambiguous` | `app/src/main.rt:66` |
| R57 | derived | `call.ambiguous` | `app/src/main.rt:67` |
| R58 | derived | `call.ambiguous` | `app/src/main.rt:67` |
| R59 | derived | `call.ambiguous` | `app/src/main.rt:68` |
| R60 | derived | `call.ambiguous` | `app/src/main.rt:68` |
| S1 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R61 | derived | `step` |  |
| F12 | derived | `function.where` | `app/src/main.rt:32` |
| C19 | contract | `clause.ensures` | `app/src/main.rt:34` |
| R62 | derived | `claim.functional` |  |
| R63 | derived | `behavior.total` |  |
| R64 | derived | `io.confined` |  |
| R65 | derived | `call.resolved` | `app/src/main.rt:36` |
| S2 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R66 | derived | `step` |  |
| R67 | derived | `call.external` | `vec/src/lib.rt:30` |
| S3 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R68 | derived | `step.repeat` |  |
| R69 | derived | `step.repeat` |  |
| R70 | derived | `process.summary` |  |
| R71 | derived | `step` |  |
| R72 | derived | `call.ambiguous` | `vec/src/lib.rt:73` |
| R73 | derived | `call.ambiguous` | `vec/src/lib.rt:73` |
| S4 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R74 | derived | `process.summary` |  |
| R75 | derived | `step` |  |
| R76 | derived | `call.ambiguous` | `vec/src/lib.rt:83` |
| R77 | derived | `call.ambiguous` | `vec/src/lib.rt:83` |
| S5 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R78 | derived | `process.summary` |  |
| R79 | derived | `step` |  |
| S6 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R80 | derived | `process.summary` |  |
| R81 | derived | `step` |  |
| R82 | derived | `process.summary` |  |
| R83 | derived | `step` |  |
| R84 | derived | `call.other` | `vec/src/lib.rt:65` |
| R85 | derived | `call.resolved` | `vec/src/lib.rt:65` |
| R86 | derived | `call.ambiguous` | `vec/src/lib.rt:65` |
| R87 | derived | `call.ambiguous` | `vec/src/lib.rt:65` |
| S7 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R88 | derived | `step` |  |
| F13 | derived | `function.where` | `@rattle/rattle/library/core/src/ptr.rt:112` |
| C20 | contract | `clause.requires*` | `@rattle/rattle/library/core/src/ptr.rt:115` |
| C21 | contract | `clause.ensures*` | `@rattle/rattle/library/core/src/ptr.rt:116` |
| C22 | contract | `clause.ensures*` | `@rattle/rattle/library/core/src/ptr.rt:117` |
| C23 | contract | `clause.ghost` | `@rattle/rattle/library/core/src/ptr.rt:114` |
| R89 | derived | `claim.functional` |  |
| R90 | derived | `behavior.total` |  |
| R91 | derived | `io.confined` |  |
| S8 | status | `status.library` |  |
| R92 | derived | `process.summary` |  |
| R93 | derived | `step` |  |
| R94 | derived | `call.external` | `vec/src/lib.rt:46` |
| R95 | derived | `call.resolved` | `vec/src/lib.rt:47` |
| R96 | derived | `call.ambiguous` | `vec/src/lib.rt:47` |
| R97 | derived | `call.ambiguous` | `vec/src/lib.rt:47` |
| R98 | derived | `call.external` | `vec/src/lib.rt:48` |
| R99 | derived | `call.resolved` | `vec/src/lib.rt:52` |
| R100 | derived | `call.ambiguous` | `vec/src/lib.rt:52` |
| R101 | derived | `call.ambiguous` | `vec/src/lib.rt:52` |
| S9 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R102 | derived | `step` |  |
| F14 | derived | `function.where` | `@rattle/rattle/library/core/src/ptr.rt:132` |
| C24 | contract | `clause.requires` | `@rattle/rattle/library/core/src/ptr.rt:135` |
| C25 | contract | `clause.requires*` | `@rattle/rattle/library/core/src/ptr.rt:136` |
| C26 | contract | `clause.requires*` | `@rattle/rattle/library/core/src/ptr.rt:137` |
| C27 | contract | `clause.ensures*` | `@rattle/rattle/library/core/src/ptr.rt:138` |
| C28 | contract | `clause.ensures*` | `@rattle/rattle/library/core/src/ptr.rt:139` |
| C29 | contract | `clause.ghost` | `@rattle/rattle/library/core/src/ptr.rt:134` |
| C30 | contract | `clause.spec` | `@rattle/rattle/library/core/src/ptr.rt:140` |
| R103 | derived | `claim.functional+effects` |  |
| R104 | derived | `behavior.total` |  |
| R105 | derived | `io.confined` |  |
| S10 | status | `status.library` |  |
| R106 | derived | `step` |  |
| F15 | derived | `function.where` | `@rattle/rattle/library/core/src/ptr.rt:123` |
| C31 | contract | `clause.requires*` | `@rattle/rattle/library/core/src/ptr.rt:125` |
| C32 | contract | `clause.ensures*` | `@rattle/rattle/library/core/src/ptr.rt:126` |
| R107 | derived | `claim.functional` |  |
| R108 | derived | `behavior.total` |  |
| R109 | derived | `io.confined` |  |
| S11 | status | `status.library` |  |
| G3 | derived | `rule` | `rad2v/ingest.py` |
| S12 | status | `crate_status.success` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| S13 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| S14 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| S15 | status | `crate_status.success` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| S16 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| S17 | status | `status.verdict` | `verdict/bep.json`, sha256 `d33c3c06ad3a` |
| R110 | derived | `prompt.none` |  |
| G4 | derived | `rule` | `rad2v/templates.py` |
| G5 | derived | `rule` | `rad2v/templates.py` |
| G6 | derived | `rule` | `rad2v/templates.py` |
| G7 | derived | `rule` | `rad2v/templates.py` |
| G8 | derived | `rule` | `rad2v/story.py` |
| G9 | derived | `rule` | `rad2v/metrics.py` |
| G10 | derived | `rule` | `rad2v/metrics.py` |
| G11 | derived | `rule` | `rad2v/metrics.py` |
| G12 | derived | `rule` | `rad2v/metrics.py` |
| G13 | derived | `rule` | `rad2v/metrics.py` |
| G14 | derived | `rule` | `rad2v/ingest.py` |
| G15 | derived | `rule` | `rad2v/ingest.py` |
| G16 | derived | `rule` | `rad2v/metrics.py` |
| G17 | derived | `rule` | `rad2v/metrics.py` |
| G18 | derived | `rule` | `rad2v/metrics.py` |
| G19 | derived | `rule` | `rad2v/metrics.py` |
| G20 | derived | `rule` | `rad2v/metrics.py` |
| G21 | derived | `rule` | `rad2v/metrics.py` |
| G22 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G23 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G24 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G25 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G26 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
