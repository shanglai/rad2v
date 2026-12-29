# The story of `vec`

Rendered by rad2v 0.7.0 from the viz file (`rad2v/0.6`), from facts alone: no language model was used. Crates: `app`, `vec`. Every line ends with the ids of the facts it words; the fact index at the end lists them. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. The story, top-down

**`vec`**: "`Node::clone` and `Vec::clone` call each other, though `Vec` was compiled and proved first." (author's words) [A1]

- `vec` is a workspace of 2 crates: 1 program(s) and 1 library crate(s), with 12 functions, not counting closures and what macros expand to. [R82]
- Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (4 functions), `core` (6 functions). [S21, S22, S23, S24]

### The crates, and what each is for

- `app` (program): "`Node::clone` and `Vec::clone` call each other, though `Vec` was compiled and proved first." (author's words) It uses `vec`. [A1, K1]
- `vec` (library): "A growable array. A contract sees it as the list of its elements." (author's words) [A2, K2]

### Where it starts

- Program `app`: its process goes through 8 function(s) in crates `app` → `vec`; 9 of their calls lead to nothing that rad2v resolved, so there may be more. It ends on every run. [F4, R29, X4]
- Other code can start at 6 public function(s) of the library crates `vec`; each is a process of its own. [R83, K2]

### What the programs call in other crates, and what that promises

- `Vec::new` of `vec`: When it returns: the result is `[]`. [C6, F5]
- `Vec::new` of `vec` ends on every run, and never panics. [R32, R33]
- `Vec::push` of `vec`: When it returns: `self.new` is `self.old ++ [ value ]`. [C8, F7]
- `Vec::push` of `vec` ends on every run, and never panics. [R46, R47]
- `Vec::at_mut` of `vec`: When it returns (`is_element`): `get_elem? self.old index` is `some result.old` (`IsAt` unfolded once). [C14, D3, F10]
- `Vec::at_mut` of `vec`: When it returns (`writes_back`): `self.new` is `specs.set self.old index result.new`. [C15, D4, F10]
- `Vec::at_mut` of `vec` ends on every run, and never panics. [R63, R64]
- `Vec::len` of `vec`: When it returns: the result is `length self.now`. [C7, F6]
- `Vec::len` of `vec` ends on every run, and never panics. [R35, R36]
- `Vec::at` of `vec`: When it returns: `get_elem? self.now index` is `some result.now` (`IsAt` unfolded once). [C12, D3, F9]
- `Vec::at` of `vec` ends on every run, and never panics. [R58, R59]

### Each process, crate by crate

<details>
<summary><code>app</code>: 1 process (<code>main</code>), 4 functions</summary>

#### Process `main`

- `main` promises: when it returns: the result is `33`. [C5]
- `main` is made of `Node::new`, `Vec::push`, `Vec::at_mut`, `Node::sum`. [X13, X14, X16, X15, X17, X20, X19, X24]
- `main` calls `Node::new(1)` once, unguarded, and binds its result to `mut tree`. [X13]
- `main` calls `Node::new(2)` once, unguarded, in the argument `Node::new(2)` of `push`. [X14]
- `main` calls `tree.children.push(Node::new(2))` once, unguarded, and does not use its result. [X15]
- `main` calls `Node::new(3)` once, unguarded, in the argument `Node::new(3)` of `push`. [X16]
- `main` calls `tree.children.push(Node::new(3))` once, unguarded, and does not use its result. [X17]
- `main` calls `tree.clone()` (ambiguous: 82 candidates) once, unguarded, and binds its result to `subtree`. [X18]
- `subtree` is the result of `tree.clone()`, known only at run time; it is used in the argument `subtree` of `push`. [V7]
- `main` calls `tree.children.at_mut(0)` once, unguarded, and calls `.push` on its result in `tree.children.at_mut(0).children.push(subtree)`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X19, X18]
- `main` calls `tree.children.at_mut(0).children.push(subtree)` once, unguarded, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X20, X18]
- `main` calls `tree.clone()` (ambiguous: 82 candidates) once, unguarded, and binds its result to `mut copy`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X21, X18]
- `copy.children.at_mut(0).children.at_mut(0).value` is set to `10`. [V9]
- `main` calls `tree.sum()` once, unguarded, as an operand of `tree.sum() + copy.sum()`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X24, X18]
- `main` ends with `tree.sum() + copy.sum()` always. [X26]
- The body of `main` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X27, X26]
- `main` guarantees: when it returns: the result is `33`. [C5]
- `main` never panics, ends, its IO is confined; status `verdict` (crate). [M5, R28, R29, R30, S4]
- `Node::new` is made of `Vec::new`. [X4]
- `Node::new` is called by `main` at 3 call sites, each unguarded. [X13, X14, X16]
- `Node::new` calls `Vec::new()` once, unguarded, as field `children` of `Node { value, children: Vec::new() }`. [X4]
- `Node::new` ends with `Node { value, children: Vec::new() }` always. [X5]
- The body of `Node::new` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X6, X5]
- `Node::new` guarantees: when it returns: the result is `specs.node value []`. [C2, D1]
- `Node::new` never panics, ends, its IO is confined; status `verdict` (crate). [M3, R6, R7, R8, S2]
- `Node::sum` is made of `Vec::len`, `Vec::at`. [X7, X8]
- `Node::sum` is called by `main` once, unguarded. [X24]
- `index` starts as `0`; it is used in the condition `index < self.children.len()`, and in `self.children.at(index).sum()`. [V3]
- `Node::sum` repeats `while index < self.children.len()`; it leaves the loop when `index < self.children.len()` is false. [X10]
- `Node::sum` calls `self.children.len()` once, unguarded, in the condition `index < self.children.len()`. [X7]
- `Node::sum` calls `self.children.at(index)` in each iteration of `while index < self.children.len()`, and calls `.sum` on its result in `self.children.at(index).sum()`. [X8]
- `Node::sum` calls `self.children.at(index).sum()` in each iteration of `while index < self.children.len()`, in the value assigned to `total`. [X9]
- `index` is set to `index + 1`; `index` is in the condition of `while index < self.children.len()`. [V5]
- `Node::sum` ends with `total` after the loop `while index < self.children.len()` ends. [X11]
- The body of `Node::sum` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X12, X11]
- `Node::sum` needs: it needs: `specs.sum self.now` is less than `256`. [C3, D2]
- `Node::sum` guarantees: when it returns: the result is `specs.sum self.now`. [C4, D2]
- `Node::sum` never panics, ends, its IO is confined; status `verdict` (crate). [M4, R12, R13, R14, S3]
- From `main` the process goes on in crate `vec`, at `Vec::new`, `Vec::push`, `Vec::at_mut`, `Vec::len`, `Vec::at`; that crate's part tells the inside. [X4, X15, X17, X20, X19, X7, X8]

No process reaches `Node::clone` by a call that rad2v resolved; see the parts view. [G1, F1]

</details>

<details>
<summary><code>vec</code>: 6 processes (<code>Vec::at</code>, <code>Vec::at_mut</code>, <code>Vec::len</code>, <code>Vec::new</code>, 2 more), 8 functions</summary>

#### Process `Vec::at`

- `Vec::at` promises: when it returns: `get_elem? self.now index` is `some result.now` (`IsAt` unfolded once). [C12, D3]
- `Vec::at` calls `self.buffer.as_ptr().add(index)` (ambiguous: 112 candidates) once, unguarded, and returns its result. [X50]
- `Vec::at` ends with `&*self.buffer.as_ptr().add(index)` always. [X51]
- The body of `Vec::at` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X52, X51]
- `Vec::at` needs: it needs: `index` is less than `length self.now`. [C11]
- `Vec::at` guarantees: when it returns: `get_elem? self.now index` is `some result.now` (`IsAt` unfolded once). [C12, D3]
- `Vec::at` never panics, ends, its IO is confined; status `verdict` (crate). [M10, R58, R59, R60, S9]

#### Process `Vec::at_mut`

- `Vec::at_mut` promises: when it returns (`is_element`): `get_elem? self.old index` is `some result.old` (`IsAt` unfolded once). [C14, D3]
- `Vec::at_mut` promises: when it returns (`writes_back`): `self.new` is `specs.set self.old index result.new`. [C15, D4]
- Of `Vec::at_mut`, its author says: "The vector gets back whatever the caller leaves behind the reference." (author's words) [A3]
- `Vec::at_mut` calls `self.buffer.as_ptr().add(index)` (ambiguous: 112 candidates) once, unguarded, and returns its result. [X54]
- `Vec::at_mut` ends with `&mut *self.buffer.as_ptr().add(index)` always. [X55]
- The body of `Vec::at_mut` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X56, X55]
- `Vec::at_mut` needs: it needs: `index` is less than `length self.old`. [C13]
- `Vec::at_mut` guarantees: when it returns (`is_element`): `get_elem? self.old index` is `some result.old` (`IsAt` unfolded once). [C14, D3]
- `Vec::at_mut` guarantees: when it returns (`writes_back`): `self.new` is `specs.set self.old index result.new`. [C15, D4]
- `Vec::at_mut` never panics, ends, its IO is confined; status `verdict` (crate). [M11, R63, R64, R65, S10]

#### Process `Vec::len`

- `Vec::len` promises: when it returns: the result is `length self.now`. [C7]
- `Vec::len` ends with `self.len` always. [X31]
- The body of `Vec::len` has no other end: 1 in all, each listed above. [X32, X31]
- `Vec::len` guarantees: when it returns: the result is `length self.now`. [C7]
- `Vec::len` never panics, ends, its IO is confined; status `verdict` (crate). [M7, R35, R36, R37, S6]

#### Process `Vec::new`

- `Vec::new` promises: when it returns: the result is `[]`. [C6]
- `Vec::new` ends with `Vec { buffer: allocate(0), capacity: 0, len: 0 }` always. [X29]
- The body of `Vec::new` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X30, X29]
- `Vec::new` guarantees: when it returns: the result is `[]`. [C6]
- `Vec::new` never panics, ends, its IO is confined; status `verdict` (crate). [M6, R32, R33, R34, S5]

#### Process `Vec::pop`

- `Vec::pop` promises: when it returns (`if_empty`): if the result is `None`, then `self.old` is `[]`, and `self.new` is `[]`. [C9]
- `Vec::pop` promises: when it returns (`otherwise_last`): for every `last` of `T`, if the result is `Some last`, then `self.old` is `self.new ++ [ last ]`. [C10]
- `Vec::pop` ends with `None` when `self.len == 0`. [X46]
- `Vec::pop` ends with `Some(unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) })` when `self.len == 0` is false. [X47]
- The body of `Vec::pop` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X48, X46, X47]
- `Vec::pop` guarantees: when it returns (`if_empty`): if the result is `None`, then `self.old` is `[]`, and `self.new` is `[]`. [C9]
- `Vec::pop` guarantees: when it returns (`otherwise_last`): for every `last` of `T`, if the result is `Some last`, then `self.old` is `self.new ++ [ last ]`. [C10]
- `Vec::pop` never panics, ends, its IO is confined; status `verdict` (crate). [M9, R53, R54, R55, S8]

#### Process `Vec::push`

- `Vec::push` promises: when it returns: `self.new` is `self.old ++ [ value ]`. [C8]
- `capacity` is bound to `2 * self.len + 1`; it is used in the argument `capacity` of `allocate`, and in `capacity`, which is assigned to `self.capacity`. [V11]
- `Vec::push` calls the library's `allocate::<T>(capacity)` when `self.len == self.capacity`, and binds its result to `buffer`. [X33]
- `buffer` is the result of `allocate::<T>(capacity)`, known only at run time; it is used in the argument `buffer.as_ptr()` of `ptr::copy_nonoverlapping`, and in `buffer`, which is assigned to `self.buffer`. [V12]
- `Vec::push` calls the library's `ptr::copy_nonoverlapping(self.buffer.as_ptr(), buffer.as_ptr(), self.len)` when `self.len == self.capacity`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X36, X35]
- `Vec::push` calls the library's `deallocate(self.buffer, self.capacity)` when `self.len == self.capacity`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X37, X35]
- `Vec::push` calls the library's `ptr::write(self.buffer.as_ptr().add(self.len), value)` once, unguarded, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X40, X35]
- `Vec::push` ends with `()` always. [X41]
- The body of `Vec::push` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X42, X41]
- `Vec::push` guarantees: when it returns: `self.new` is `self.old ++ [ value ]`. [C8]
- `Vec::push` never panics, ends, its IO is confined; status `verdict` (crate). [M8, R46, R47, R48, S7]

No process reaches `Vec::clone`, `Vec::drop` by a call that rad2v resolved; see the parts view. [G1, F11, F12]

</details>

## 2. Parts

<details>
<summary><code>app</code>: 4 functions</summary>

### `main` (`app/src/main.rt:54`, crate `app`)

`main` calls `Node::new`, `push`, `clone`, `at_mut`, `sum`, and ends with `tree.sum() + copy.sum()`. [X13, X15, X18, X19, X24, X26]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `main` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M5 | `verdict` |
| may | rad2v reads `main`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R28 | `verdict` |
| may | rad2v reads `main`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R29 | `verdict` |
| may | rad2v reads `main`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R30 | `verdict` |
| status | Proved (crate verdict): `main` is part of crate `app`, whose verdict build succeeded. | the build's evidence, under Proof | S4 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `33`. (template) | `ensures { result ≡ 33 }` | none | C5 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Node::new(1)` | once, unguarded | and binds its result to `mut tree` | resolved to `Node::new` | X13, R15 |
| `Node::new(2)` | once, unguarded | in the argument `Node::new(2)` of `push` | resolved to `Node::new` | X14, R17 |
| `tree.children.push(Node::new(2))` | once, unguarded | and does not use its result | by type to `Vec::push` | X15, R16 |
| `Node::new(3)` | once, unguarded | in the argument `Node::new(3)` of `push` | resolved to `Node::new` | X16, R19 |
| `tree.children.push(Node::new(3))` | once, unguarded | and does not use its result | by type to `Vec::push` | X17, R18 |
| `tree.clone()` | once, unguarded | and binds its result to `subtree` | ambiguous: 82 candidates, listed in the `.rad2v` | X18, R20 |
| `tree.children.at_mut(0)` | once, unguarded | and calls `.push` on its result in `tree.children.at_mut(0).children.push(subtree)` | by type to `Vec::at_mut` | X19, R21 |
| `tree.children.at_mut(0).children.push(subtree)` | once, unguarded | and does not use its result | by type to `Vec::push` | X20, R22 |
| `tree.clone()` | once, unguarded | and binds its result to `mut copy` | ambiguous: 82 candidates, listed in the `.rad2v` | X21, R23 |
| `copy.children.at_mut(0)` | once, unguarded | in the place `copy.children.at_mut(0).children.at_mut(0).value` that is assigned | ambiguous: 4 candidates, listed in the `.rad2v` | X22, R24 |
| `copy.children.at_mut(0).children.at_mut(0)` | once, unguarded | in the place `copy.children.at_mut(0).children.at_mut(0).value` that is assigned | ambiguous: 4 candidates, listed in the `.rad2v` | X23, R25 |
| `tree.sum()` | once, unguarded | as an operand of `tree.sum() + copy.sum()` | by type to `Node::sum` | X24, R26 |
| `copy.sum()` | once, unguarded | as an operand of `tree.sum() + copy.sum()` | ambiguous: 2 candidates, listed in the `.rad2v` | X25, R27 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `tree.sum() + copy.sum()` | always | tail | X26 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `tree` | `tree` is the result of `Node::new(1)`, known only at run time; it is used in `tree.children.push(Node::new(2))`, in `tree.children.push(Node::new(3))`, in `tree.clone()`, in `tree.children.at_mut(0).children.push(subtree)`, and 1 more place(s). | V6 |
| `subtree` | `subtree` is the result of `tree.clone()`, known only at run time; it is used in the argument `subtree` of `push`. | V7 |
| `copy` | `copy` is the result of `tree.clone()`, known only at run time; it is used in `copy.sum()`. | V8 |
| `copy.children.at_mut(0).children.at_mut(0).value` | `copy.children.at_mut(0).children.at_mut(0).value` is set to `10`. | V9 |

### `Node::new` (`app/src/main.rt:32`, crate `app`)

`Node::new` calls `Vec::new`, and ends with `Node { value, children: Vec::new() }`. [X4, X5]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Node::new` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M3 | `verdict` |
| may | rad2v reads `Node::new`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R6 | `verdict` |
| may | rad2v reads `Node::new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R7 | `verdict` |
| may | rad2v reads `Node::new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R8 | `verdict` |
| status | Proved (crate verdict): `Node::new` is part of crate `app`, whose verdict build succeeded. | the build's evidence, under Proof | S2 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `specs.node value []`. (template) | `ensures { result ≡ specs.node value [] }` | `node` [D1] | C2, D1 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Vec::new()` | once, unguarded | as field `children` of `Node { value, children: Vec::new() }` | resolved to `Vec::new` | X4, R5 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Node { value, children: Vec::new() }` | always | tail | X5 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `value` | `value` is a parameter; it is used in `Node { value, children: Vec::new() }`. | V1 |

### `Node::sum` (`app/src/main.rt:39`, crate `app`)

`Node::sum` calls `len`, `at`, `sum`, and ends with `total`. [X7, X8, X9, X11]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `Node::sum` repeats `while index < self.children.len()`; it leaves the loop when `index < self.children.len()` is false. | `while index < self.children.len()` | X10 | n/a (code) |
| may | `Node::sum` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M4 | `verdict` |
| may | rad2v reads `Node::sum`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R12 | `verdict` |
| may | rad2v reads `Node::sum`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R13 | `verdict` |
| may | rad2v reads `Node::sum`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R14 | `verdict` |
| status | Proved (crate verdict): `Node::sum` is part of crate `app`, whose verdict build succeeded. | the build's evidence, under Proof | S3 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It needs: `specs.sum self.now` is less than `256`. (template) | `requires { specs.sum self.now < 256 }` | `sum` [D2] | C3, D2 |
| When it returns: the result is `specs.sum self.now`. (template) | `ensures { result ≡ specs.sum self.now }` | `sum` [D2] | C4, D2 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `self.children.len()` | once, unguarded | in the condition `index < self.children.len()` | by type to `Vec::len` | X7, R9 |
| `self.children.at(index)` | in each iteration of `while index < self.children.len()` | and calls `.sum` on its result in `self.children.at(index).sum()` | by type to `Vec::at` | X8, R10 |
| `self.children.at(index).sum()` | in each iteration of `while index < self.children.len()` | in the value assigned to `total` | by type to `Node::sum` | X9, R11 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `total` | after the loop `while index < self.children.len()` ends | tail | X11 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `total` | `total` is bound to `self.value`; it is used in the returned value `total`. | V2 |
| `index` | `index` starts as `0`; it is used in the condition `index < self.children.len()`, and in `self.children.at(index).sum()`. | V3 |
| `total` | `total` is set to `total + self.children.at(index).sum()`, which reads `index`. | V4 |
| `index` | `index` is set to `index + 1`; `index` is in the condition of `while index < self.children.len()`. | V5 |

### `Node::clone` (`app/src/main.rt:25`, crate `app`)

`Node::clone` calls `clone`, and ends with `Node { value: self.value, children: self.children.clone() }`. [X1, X2]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Node::clone` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M1 | `verdict` |
| promises | `Node::clone` has no clause of its own; its clauses come from `clone::Clone::clone` in crate `@rattle/rattle/library/core`. | contract source | M2 | `verdict` |
| may | rad2v reads `Node::clone`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R2 | `verdict` |
| may | rad2v reads `Node::clone`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R3 | `verdict` |
| may | rad2v reads `Node::clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R4 | `verdict` |
| status | Proved (crate verdict): `Node::clone` is part of crate `app`, whose verdict build succeeded. | the build's evidence, under Proof | S1 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `is_clone self.now result` (original). | `ensures { is_clone self.now result }` | none | C1 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `self.children.clone()` | once, unguarded | as field `children` of `Node { value: self.value, children: self.children.clone() }` | ambiguous: 82 candidates, listed in the `.rad2v` | X1, R1 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Node { value: self.value, children: self.children.clone() }` | always | tail | X2 |

</details>

<details>
<summary><code>vec</code>: 8 functions</summary>

### `Vec::new` (`vec/src/lib.rt:26`, crate `vec`)

`Vec::new` calls `allocate`, and ends with `Vec { buffer: allocate(0), capacity: 0, len: 0 }`. [X28, X29]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Vec::new` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M6 | `verdict` |
| may | rad2v reads `Vec::new`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R32 | `verdict` |
| may | rad2v reads `Vec::new`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R33 | `verdict` |
| may | rad2v reads `Vec::new`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R34 | `verdict` |
| status | Proved (crate verdict): `Vec::new` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S5 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `[]`. (template) | `ensures { result ≡ [] }` | none | C6 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `allocate(0)` | once, unguarded | as field `buffer` of `Vec { buffer: allocate(0), capacity: 0, len: 0 }` | resolved (library) | X28, R31 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Vec { buffer: allocate(0), capacity: 0, len: 0 }` | always | tail | X29 |

### `Vec::push` (`vec/src/lib.rt:40`, crate `vec`)

`Vec::push` calls `allocate`, `as_ptr`, `ptr::copy_nonoverlapping`, `deallocate`, `add`, 1 more, and ends with `()`. [X33, X34, X36, X37, X39, X40, X41]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Vec::push` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M8 | `verdict` |
| may | rad2v reads `Vec::push`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R46 | `verdict` |
| may | rad2v reads `Vec::push`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R47 | `verdict` |
| may | rad2v reads `Vec::push`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R48 | `verdict` |
| status | Proved (crate verdict): `Vec::push` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S7 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `self.new` is `self.old ++ [ value ]`. (template) | `ensures { self.new ≡ self.old ++ [ value ] }` | none | C8 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `allocate::<T>(capacity)` | when `self.len == self.capacity` | and binds its result to `buffer` | resolved (library) | X33, R38 |
| `self.buffer.as_ptr()` | when `self.len == self.capacity` | in the argument `self.buffer.as_ptr()` of `ptr::copy_nonoverlapping` | by type (library) | X34, R40 |
| `buffer.as_ptr()` | when `self.len == self.capacity` | in the argument `buffer.as_ptr()` of `ptr::copy_nonoverlapping` | ambiguous: 11 candidates, listed in the `.rad2v` | X35, R41 |
| `ptr::copy_nonoverlapping(self.buffer.as_ptr(), buffer.as_ptr(), self.len)` | when `self.len == self.capacity` | and does not use its result | resolved (library) | X36, R39 |
| `deallocate(self.buffer, self.capacity)` | when `self.len == self.capacity` | and does not use its result | resolved (library) | X37, R42 |
| `self.buffer.as_ptr()` | once, unguarded | in the argument `self.buffer.as_ptr().add(self.len)` of `ptr::write` | by type (library) | X38, R44 |
| `self.buffer.as_ptr().add(self.len)` | once, unguarded | in the argument `self.buffer.as_ptr().add(self.len)` of `ptr::write` | ambiguous: 112 candidates, listed in the `.rad2v` | X39, R45 |
| `ptr::write(self.buffer.as_ptr().add(self.len), value)` | once, unguarded | and does not use its result | resolved (library) | X40, R43 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | always | tail | X41 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `value` | `value` is a parameter; it is used in the argument `value` of `ptr::write`. | V10 |
| `capacity` | `capacity` is bound to `2 * self.len + 1`; it is used in the argument `capacity` of `allocate`, and in `capacity`, which is assigned to `self.capacity`. | V11 |
| `buffer` | `buffer` is the result of `allocate::<T>(capacity)`, known only at run time; it is used in the argument `buffer.as_ptr()` of `ptr::copy_nonoverlapping`, and in `buffer`, which is assigned to `self.buffer`. | V12 |
| `self.buffer` | `self.buffer` is set to `buffer`, which reads `buffer`. | V13 |
| `self.capacity` | `self.capacity` is set to `capacity`, which reads `capacity`. | V14 |
| `self.len` | `self.len` is set to `self.len + 1`. | V15 |

### `Vec::at_mut` (`vec/src/lib.rt:77`, crate `vec`)

"The vector gets back whatever the caller leaves behind the reference." (author's words) [A3]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "The vector gets back whatever the caller leaves behind the reference." (author's words) | `/// comment` | A3 | n/a (comment) |
| may | `Vec::at_mut` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M11 | `verdict` |
| may | rad2v reads `Vec::at_mut`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R63 | `verdict` |
| may | rad2v reads `Vec::at_mut`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R64 | `verdict` |
| may | rad2v reads `Vec::at_mut`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R65 | `verdict` |
| status | Proved (crate verdict): `Vec::at_mut` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S10 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It needs: `index` is less than `length self.old`. (template) | `requires { index < length self.old }` | none | C13 |
| When it returns (`is_element`): `get_elem? self.old index` is `some result.old` (`IsAt` unfolded once). | `ensures { specs.IsAt self.old index result.old }` | `IsAt` [D3] | C14, D3 |
| When it returns (`writes_back`): `self.new` is `specs.set self.old index result.new`. (template) | `ensures { self.new ≡ specs.set self.old index result.new }` | none | C15, D4 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `self.buffer.as_ptr()` | once, unguarded | and calls `.add` on its result in `self.buffer.as_ptr().add(index)` | by type (library) | X53, R61 |
| `self.buffer.as_ptr().add(index)` | once, unguarded | and returns its result | ambiguous: 112 candidates, listed in the `.rad2v` | X54, R62 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `&mut *self.buffer.as_ptr().add(index)` | always | tail | X55 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `index` | `index` is a parameter; it is used in the argument `index` of `add`. | V18 |

### `Vec::len` (`vec/src/lib.rt:33`, crate `vec`)

`Vec::len` calls nothing, and ends with `self.len`. [X31]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Vec::len` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M7 | `verdict` |
| may | rad2v reads `Vec::len`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R35 | `verdict` |
| may | rad2v reads `Vec::len`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R36 | `verdict` |
| may | rad2v reads `Vec::len`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R37 | `verdict` |
| status | Proved (crate verdict): `Vec::len` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S6 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `length self.now`. (template) | `ensures { result ≡ length self.now }` | none | C7 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `self.len` | always | tail | X31 |

### `Vec::at` (`vec/src/lib.rt:68`, crate `vec`)

`Vec::at` calls `as_ptr`, `add`, and ends with `&*self.buffer.as_ptr().add(index)`. [X49, X50, X51]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Vec::at` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M10 | `verdict` |
| may | rad2v reads `Vec::at`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R58 | `verdict` |
| may | rad2v reads `Vec::at`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R59 | `verdict` |
| may | rad2v reads `Vec::at`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R60 | `verdict` |
| status | Proved (crate verdict): `Vec::at` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S9 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It needs: `index` is less than `length self.now`. (template) | `requires { index < length self.now }` | none | C11 |
| When it returns: `get_elem? self.now index` is `some result.now` (`IsAt` unfolded once). | `ensures { specs.IsAt self.now index result.now }` | `IsAt` [D3] | C12, D3 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `self.buffer.as_ptr()` | once, unguarded | and calls `.add` on its result in `self.buffer.as_ptr().add(index)` | by type (library) | X49, R56 |
| `self.buffer.as_ptr().add(index)` | once, unguarded | and returns its result | ambiguous: 112 candidates, listed in the `.rad2v` | X50, R57 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `&*self.buffer.as_ptr().add(index)` | always | tail | X51 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `index` | `index` is a parameter; it is used in the argument `index` of `add`. | V17 |

### `Vec::pop` (`vec/src/lib.rt:56`, crate `vec`)

`Vec::pop` calls `as_ptr`, `add`, `ptr::read`, and ends with `None` or `Some(unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) })`. [X43, X44, X45, X46, X47]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `Vec::pop` is marked `#[total]`: it doesn't panic, and it ends. | `#[total]` | M9 | `verdict` |
| may | rad2v reads `Vec::pop`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R53 | `verdict` |
| may | rad2v reads `Vec::pop`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R54 | `verdict` |
| may | rad2v reads `Vec::pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R55 | `verdict` |
| status | Proved (crate verdict): `Vec::pop` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S8 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`if_empty`): if the result is `None`, then `self.old` is `[]`, and `self.new` is `[]`. (template) | `ensures { result ≡ None → (self.old ≡ []) × (self.new ≡ []) }` | none | C9 |
| When it returns (`otherwise_last`): for every `last` of `T`, if the result is `Some last`, then `self.old` is `self.new ++ [ last ]`. (template) | `ensures { (last : T) → result ≡ Some last → self.old ≡ self.new ++ [ last ] }` | none | C10 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `self.buffer.as_ptr()` | when `self.len == 0` is false | in the argument `unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) }` of `Some` | by type (library) | X43, R51 |
| `self.buffer.as_ptr().add(self.len)` | when `self.len == 0` is false | in the argument `unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) }` of `Some` | ambiguous: 112 candidates, listed in the `.rad2v` | X44, R52 |
| `ptr::read(self.buffer.as_ptr().add(self.len))` | when `self.len == 0` is false | in the argument `unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) }` of `Some` | resolved (library) | X45, R50 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `None` | when `self.len == 0` | return | X46 |
| `Some(unsafe { ptr::read(self.buffer.as_ptr().add(self.len)) })` | when `self.len == 0` is false | tail | X47 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `self.len` | `self.len` is set to `self.len - 1`. | V16 |

### `Vec::clone` (`vec/src/lib.rt:91`, crate `vec`)

"It terminates if cloning each element does." (author's words) [A4]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "It terminates if cloning each element does." (author's words) | `/// comment` | A4 | n/a (comment) |
| does | `Vec::clone` repeats `while index != len`; it leaves the loop when `index != len` is false. | `while index != len` | X63 | n/a (code) |
| may | rad2v reads `Vec::clone`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R72 | `verdict` |
| may | rad2v reads `Vec::clone`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R73 | `verdict` |
| may | rad2v reads `Vec::clone`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R74 | `verdict` |
| status | Proved (crate verdict): `Vec::clone` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S11 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It ends if: for every `index` of `ℕ`, every `x` of `A`, if `IsAt self.now index x` holds, then `T-Clone.clone-total_if this-call (record { now = x })` holds (`All` unfolded once). | `total_if { specs.All self.now λ x. T-Clone.clone-total_if this-call (record { now = x }) }` | `All` [D5] | C16, D5 |
| It may panic only if: for some `index` of `ℕ`, for some `x` of `A`, `IsAt self.now index x` holds, and `T-Clone.clone-allows this-call (record { now = x }) panic` holds (`Any` unfolded once). | `panics_only_if { specs.Any self.now λ x. T-Clone.clone-allows this-call (record { now = x }) panic }` | `Any` [D6] | C17, D6 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `allocate::<T>(len)` | once, unguarded | and binds its result to `buffer` | resolved (library) | X57, R66 |
| `self.at(index)` | in each iteration of `while index != len` | in the argument `self.at(index)` of `T::clone` | resolved to `Vec::at` | X58, R68 |
| `T::clone(self.at(index))` | in each iteration of `while index != len` | and binds its result to `element` | resolved to `Vec::clone` | X59, R67 |
| `buffer.as_ptr()` | in each iteration of `while index != len` | in the argument `buffer.as_ptr().add(index)` of `ptr::write` | ambiguous: 11 candidates, listed in the `.rad2v` | X60, R70 |
| `buffer.as_ptr().add(index)` | in each iteration of `while index != len` | in the argument `buffer.as_ptr().add(index)` of `ptr::write` | ambiguous: 112 candidates, listed in the `.rad2v` | X61, R71 |
| `ptr::write(buffer.as_ptr().add(index), element)` | in each iteration of `while index != len` | and does not use its result | resolved (library) | X62, R69 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Vec { buffer, capacity: len, len }` | after the loop `while index != len` ends | tail | X64 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `len` | `len` is bound to `self.len`; it is used in the argument `len` of `allocate`, in the condition `index != len`, in `Vec { buffer, capacity: len, len }`. | V19 |
| `buffer` | `buffer` is the result of `allocate::<T>(len)`, known only at run time; it is used in the argument `buffer.as_ptr().add(index)` of `ptr::write`, and in `Vec { buffer, capacity: len, len }`. | V20 |
| `index` | `index` starts as `0`; it is used in the condition `index != len`, in the argument `self.at(index)` of `T::clone`, in the argument `buffer.as_ptr().add(index)` of `ptr::write`. | V21 |
| `element` | `element` is the result of `T::clone(self.at(index))`, known only at run time; it is used in the argument `element` of `ptr::write`. | V22 |
| `index` | `index` is set to `index + 1`; `index` is in the condition of `while index != len`. | V23 |

### `Vec::drop` (`vec/src/lib.rt:112`, crate `vec`)

"It terminates if dropping each element does." (author's words) [A5]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "It terminates if dropping each element does." (author's words) | `/// comment` | A5 | n/a (comment) |
| does | `Vec::drop` repeats `while index != len`; it leaves the loop when `index != len` is false. | `while index != len` | X70 | n/a (code) |
| may | rad2v reads `Vec::drop`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R79 | `verdict` |
| may | rad2v reads `Vec::drop`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R80 | `verdict` |
| may | rad2v reads `Vec::drop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R81 | `verdict` |
| status | Proved (crate verdict): `Vec::drop` is part of crate `vec`, whose verdict build succeeded. | the build's evidence, under Proof | S12 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It ends if: for every `index` of `ℕ`, every `x` of `A`, if `IsAt self index x` holds, then `T-Drop.drop-total_if this-call x` holds (`All` unfolded once). | `total_if { specs.All self (T-Drop.drop-total_if this-call) }` | `All` [D5] | C18, D5 |
| It may panic only if: for some `index` of `ℕ`, for some `x` of `A`, `IsAt self index x` holds, and `T-Drop.drop-allows this-call x panic` holds (`Any` unfolded once). | `panics_only_if { specs.Any self (λ value. T-Drop.drop-allows this-call value panic) }` | `Any` [D6] | C19, D6 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `buffer.as_ptr()` | in each iteration of `while index != len` | in the argument `buffer.as_ptr().add(index)` of `ptr::drop_in_place` | ambiguous: 11 candidates, listed in the `.rad2v` | X66, R76 |
| `buffer.as_ptr().add(index)` | in each iteration of `while index != len` | in the argument `buffer.as_ptr().add(index)` of `ptr::drop_in_place` | ambiguous: 112 candidates, listed in the `.rad2v` | X67, R77 |
| `ptr::drop_in_place(buffer.as_ptr().add(index))` | in each iteration of `while index != len` | and does not use its result | resolved (library) | X68, R75 |
| `deallocate(buffer, capacity)` | after the loop `while index != len` ends | and does not use its result | resolved (library) | X69, R78 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | after the loop `while index != len` ends | tail | X71 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `buffer` | `buffer` is bound to `*self` through the pattern `Vec { buffer, capacity, len }`; it is used in the argument `buffer.as_ptr().add(index)` of `ptr::drop_in_place`, and in the argument `buffer` of `deallocate`. | V24 |
| `capacity` | `capacity` is bound to `*self` through the pattern `Vec { buffer, capacity, len }`; it is used in the argument `capacity` of `deallocate`. | V25 |
| `len` | `len` is bound to `*self` through the pattern `Vec { buffer, capacity, len }`; it is used in the condition `index != len`. | V26 |
| `index` | `index` starts as `0`; it is used in the condition `index != len`, and in the argument `buffer.as_ptr().add(index)` of `ptr::drop_in_place`. | V27 |
| `index` | `index` is set to `index + 1`; `index` is in the condition of `while index != len`. | V28 |

</details>

## 3. Proof, in plain English

Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (4 functions), `core` (6 functions). [S21, S22, S23, S24]

- `app`: proved; the verdict build covers 4 of its 4 functions. [S21]
- `vec`: proved; the verdict build covers 8 of its 8 functions. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (4 functions), `core` (6 functions). [S22, S23, S24]

### Crate `app`

<details>
<summary>Show what was checked, function by function</summary>

#### What was checked

Rattle's compiler checked crate `app`'s functions against their contracts and accepted the proof: 4 of 4 are proved. [S21, S1, S2, S3, S4]

#### Function by function

- All 4 functions: It never panics. It always ends. It does no IO beyond its contract. [R3, R7, R13, R29, R4, R8, R14, R30, S1, S2, S3, S4]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `Node::clone` | Proved: When it returns: `is_clone self.now result` (no plain wording yet). <details><summary>More</summary>`Node::clone` has no clause of its own; its clauses come from `clone::Clone::clone` in crate `@rattle/rattle/library/core`.</details> | Nothing, of the four points that rad2v checks. | F1, S1, C1, R2, R3, R4 |
| `Node::new` | Proved: When it returns: the result is `specs.node value []` ([`node`](#node-appspecslibantt21): no plain wording yet). | Nothing, of the four points that rad2v checks. | F2, S2, C2, D1, R6, R7, R8 |
| `Node::sum` | Proved: When it returns: the result is `specs.sum self.now` ([`sum`](#sum-appspecslibantt28): the name that contracts use for what this function returns). It needs: `specs.sum self.now` is less than `256` ([`sum`](#sum-appspecslibantt28): the name that contracts use for what this function returns). | Nothing, of the four points that rad2v checks. | F3, S3, C4, D2, C3, R12, R13, R14 |
| `main` | Proved: When it returns: the result is `33`. | Nothing, of the four points that rad2v checks. | F4, S4, C5, R28, R29, R30 |

#### What the proof rests on

- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S21, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `ce24d348d2fd`, redacted copy). [S21]

</details>

</details>

### Crate `vec`

<details>
<summary>Show what was checked, function by function</summary>

#### What was checked

Rattle's compiler checked crate `vec`'s functions against their contracts and accepted the proof: 8 of 8 are proved. [S22, S5, S6, S7, S8, S9, S10, S11, S12]

#### Function by function

- All 8 functions: It does no IO beyond its contract. [R34, R37, R48, R55, R60, R65, R74, R81, S5, S6, S7, S8, S9, S10, S11, S12]
- Every function but `Vec::clone`, `Vec::drop`: It never panics. It always ends. [R33, R36, R47, R54, R59, R64, S5, S6, S7, S8, S9, S10]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `Vec::new` | Proved: When it returns: the result is `[]`. | Nothing, of the four points that rad2v checks. | F5, S5, C6, R32, R33, R34 |
| `Vec::len` | Proved: When it returns: the result is `length self.now`. | Nothing, of the four points that rad2v checks. | F6, S6, C7, R35, R36, R37 |
| `Vec::push` | Proved: When it returns: `self.new` is `self.old ++ [ value ]`. | Nothing, of the four points that rad2v checks. | F7, S7, C8, R46, R47, R48 |
| `Vec::pop` | Proved: When it returns (`if_empty`): if the result is `None`, then `self.old` is `[]`, and `self.new` is `[]`. When it returns (`otherwise_last`): for every `last` of `T`, if the result is `Some last`, then `self.old` is `self.new ++ [ last ]`. | Nothing, of the four points that rad2v checks. | F8, S8, C9, C10, R53, R54, R55 |
| `Vec::at` | Proved: When it returns: `get_elem? self.now index` is `some result.now` (from [`IsAt`](#isat-vecspecselementsantt12)). It needs: `index` is less than `length self.now`. | Nothing, of the four points that rad2v checks. | F9, S9, C12, D3, C11, R58, R59, R60 |
| `Vec::at_mut` | Proved: When it returns (`is_element`): `get_elem? self.old index` is `some result.old` (from [`IsAt`](#isat-vecspecselementsantt12)). When it returns (`writes_back`): `self.new` is `specs.set self.old index result.new`. It needs: `index` is less than `length self.old`. | Nothing, of the four points that rad2v checks. | F10, S10, C14, D3, C15, C13, R63, R64, R65 |
| `Vec::clone` | Proved: It ends if: for every `index` of `ℕ`, every `x` of `A`, if `get_elem? self.now index` is `some x` (from [`IsAt`](#isat-vecspecselementsantt12)), then `T-Clone.clone-total_if this-call (record { now = x })` holds (from [`All`](#all-vecspecselementsantt15)). It may panic only if: for some `index` of `ℕ`, for some `x` of `A`, `get_elem? self.now index` is `some x` (from [`IsAt`](#isat-vecspecselementsantt12)), and `T-Clone.clone-allows this-call (record { now = x }) panic` holds (from [`Any`](#any-vecspecselementsantt18)). | That it ends when its `total_if` condition doesn't hold; that it doesn't panic when its `panics_only_if` condition holds; anything about its result. | F11, S11, C16, D5, D3, C17, D6, R72, R73, R74 |
| `Vec::drop` | Proved: It ends if: for every `index` of `ℕ`, every `x` of `A`, if `get_elem? self index` is `some x` (from [`IsAt`](#isat-vecspecselementsantt12)), then `T-Drop.drop-total_if this-call x` holds (from [`All`](#all-vecspecselementsantt15)). It may panic only if: for some `index` of `ℕ`, for some `x` of `A`, `get_elem? self index` is `some x` (from [`IsAt`](#isat-vecspecselementsantt12)), and `T-Drop.drop-allows this-call x panic` holds (from [`Any`](#any-vecspecselementsantt18)). | That it ends when its `total_if` condition doesn't hold; that it doesn't panic when its `panics_only_if` condition holds; anything about its result. | F12, S12, C18, D5, D3, C19, D6, R79, R80, R81 |

#### What the proof rests on

- It uses the contracts of at least 6 library function(s): `alloc::allocate`, `ptr::NonNull::as_ptr`, `ptr::copy_nonoverlapping`, `alloc::deallocate`, `ptr::write`, `ptr::read`. Their crates `alloc`, `core` were proved by verdicts of their own. [S13, S15, S14, S16, S17, S18, S19, S20, M12, M13] <details><summary>More</summary>The `BUILD.bazel` of library crate `alloc` lists 3 module(s) as `unproved`: `alloc-unproved`, `object-unproved`, `vec-unproved`. (`@rattle/rattle/library/alloc/BUILD.bazel:11`) The `BUILD.bazel` of library crate `core` lists 4 module(s) as `unproved`: `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved`. (`@rattle/rattle/library/core/BUILD.bazel:11`)</details>
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S22, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/standalone-vec/verdict/bep.json //app:app //vec:vec`. Exit status: 0. Captured in: `verdict/bep.json` (sha256 `ce24d348d2fd`, redacted copy). [S22]

</details>

</details>

### What Rattle's authors say about its guarantees

- "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code." (`README.md:6`) [Q1]
- "AnTT and Rattle both have known holes, and there may be more." (`README.md:72`) [Q2]

<details>
<summary>Show 4 more</summary>

- "Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." (`README.md:74`) [Q3]
- "Its kernel and elaborator are new, and no person has read the kernel line by line." (`rattle/docs/THREAT_MODEL.md:21`) [Q4]
- "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement." (`rattle/docs/THREAT_MODEL.md:22`) [Q5]
- "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call." (`rattle/docs/THREAT_MODEL.md:15`) [Q6]

</details>

## 4. Where to look

- rad2v read 44 calls in the workspace's own functions, besides 0 macro(s) and 1 value(s) built by a constructor: 7 inside one crate; 7 from one of the workspace's crates to another; 15 to Rattle's library; 15 ambiguous, with the candidates listed. [R84]

<details>
<summary>Ambiguous calls: 15</summary>

- Ambiguous call: `Node::clone` calls `clone`, which 82 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R1]
- Ambiguous call: `main` calls `clone`, which 82 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R20]
- Ambiguous call: `main` calls `clone`, which 82 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R23]
- Ambiguous call: `main` calls `at_mut`, which 4 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R24]
- Ambiguous call: `main` calls `at_mut`, which 4 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R25]
- Ambiguous call: `main` calls `sum`, which 2 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R27]
- Ambiguous call: `Vec::push` calls `as_ptr`, which 11 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R41]
- Ambiguous call: `Vec::push` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R45]
- Ambiguous call: `Vec::pop` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R52]
- Ambiguous call: `Vec::at` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R57]
- Ambiguous call: `Vec::at_mut` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R62]
- Ambiguous call: `Vec::clone` calls `as_ptr`, which 11 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R70]
- Ambiguous call: `Vec::clone` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R71]
- Ambiguous call: `Vec::drop` calls `as_ptr`, which 11 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R76]
- Ambiguous call: `Vec::drop` calls `add`, which 112 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R77]

</details>

## 5. How to read this

- The story, top-down, says what the system does and walks each process part by part; the parts view gives each function's features, contract, calls and ends as tables. [G7]
- Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them. [G8]
- A feature says where its words come from: template (a fixed pattern on the fact's content), author's words (a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original. [G9]
- Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run time is said to be so. [G10]
- Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means for each function and what is not claimed, what the proof rests on, and what it does not tell you. [G11]
- rad2v infers no types and does not track aliases, fields, references or flow between functions; an ambiguous call may hide steps. [G12]

## Appendix A. Definitions

#### The authors' other notes on the project

"antt has no nested data types, so a node's children are a list of their own kind." (`app/specs/Lib.antt:4`) (author's words) [A6]

"A vector owns one allocation, which has its elements and then room for more." (`vec/specs/Buffer.antt:4`) (author's words) [A7]

"How a contract speaks of a list's elements." (`vec/specs/Elements.antt:4`) (author's words) [A8]

<details>
<summary>9 definitions that the contracts use</summary>

#### `node` (`app/specs/Lib.antt:21`)

```antt
abbrev pub node : (value : ℕ) (children : List Node) → Node
node value children = record { value = value; children = forest children }
```

#### `sum` (`app/specs/Lib.antt:28`)

```antt
abbrev pub sum : Node → ℕ
sum it = it.value + total it.children
```

#### `Node` (`app/specs/Lib.antt:13`)

```antt
pub record Node : Type 0 where
  pub value : ℕ
  pub children : Forest
```

#### `forest` (`app/specs/Lib.antt:17`)

```antt
abbrev pub forest : List Node → Forest
forest [] = empty
forest (node ∷ rest) = first node.value node.children (forest rest)
```

#### `total` (`app/specs/Lib.antt:24`)

```antt
abbrev pub total : Forest → ℕ
total empty = 0
total (first value children rest) = value + total children + total rest
```

#### `Forest` (`app/specs/Lib.antt:9`)

```antt
pub data Forest : Type 0 where
  empty : Forest
  first : (value : ℕ) (children rest : Forest) → Forest
```

#### `All` (`vec/specs/Elements.antt:15`)

```antt
abbrev pub All {ℓ} : {A : Type 0} → List A → (A → Type ℓ) → Type ℓ
All {A} list P = (index : ℕ) (x : A) → IsAt list index x → P x
```

In words: for every `index` of `ℕ`, every `x` of `A`, if `IsAt list index x` holds, then `P x` holds. [D5]

#### `Any` (`vec/specs/Elements.antt:18`)

```antt
abbrev pub Any {ℓ} : {A : Type 0} → List A → (A → Type ℓ) → Type ℓ
Any {A} list P = (index : ℕ) × (x : A) × IsAt list index x × P x
```

In words: for some `index` of `ℕ`, for some `x` of `A`, `IsAt list index x` holds, and `P x` holds. [D6]

#### `IsAt` (`vec/specs/Elements.antt:12`)

```antt
abbrev pub IsAt : {A : Type 0} → List A → (index : ℕ) → A → Type 0
IsAt list index x = get_elem? list index ≡ some x
```

In words: `get_elem? list index` is `some x`. [D3]

</details>

## Appendix B. Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.module` | `app/src/main.rt:4` |
| A2 | comment | `comment.module` | `vec/src/lib.rt:4` |
| A3 | comment | `comment.item` | `vec/src/lib.rt:76` |
| A4 | comment | `comment.item` | `vec/src/lib.rt:87` |
| A5 | comment | `comment.item` | `vec/src/lib.rt:108` |
| A6 | comment | `comment.file` | `app/specs/Lib.antt:4` |
| A7 | comment | `comment.file` | `vec/specs/Buffer.antt:4` |
| A8 | comment | `comment.file` | `vec/specs/Elements.antt:4` |
| C1 | contract | `clause.ensures` | `@rattle/rattle/library/core/src/clone.rt:17` |
| C2 | contract | `clause.ensures` | `app/src/main.rt:34` |
| C3 | contract | `clause.requires` | `app/src/main.rt:41` |
| C4 | contract | `clause.ensures` | `app/src/main.rt:42` |
| C5 | contract | `clause.ensures` | `app/src/main.rt:56` |
| C6 | contract | `clause.ensures` | `vec/src/lib.rt:28` |
| C7 | contract | `clause.ensures` | `vec/src/lib.rt:35` |
| C8 | contract | `clause.ensures` | `vec/src/lib.rt:42` |
| C9 | contract | `clause.ensures` | `vec/src/lib.rt:58` |
| C10 | contract | `clause.ensures` | `vec/src/lib.rt:59` |
| C11 | contract | `clause.requires` | `vec/src/lib.rt:70` |
| C12 | contract | `clause.ensures` | `vec/src/lib.rt:71` |
| C13 | contract | `clause.requires` | `vec/src/lib.rt:79` |
| C14 | contract | `clause.ensures` | `vec/src/lib.rt:80` |
| C15 | contract | `clause.ensures` | `vec/src/lib.rt:81` |
| C16 | contract | `clause.total_if` | `vec/src/lib.rt:92` |
| C17 | contract | `clause.panics_only_if` | `vec/src/lib.rt:93` |
| C18 | contract | `clause.total_if` | `vec/src/lib.rt:113` |
| C19 | contract | `clause.panics_only_if` | `vec/src/lib.rt:114` |
| M1 | contract | `mark.total` | `app/src/main.rt:25` |
| M2 | contract | `contract.from_trait` | `@rattle/rattle/library/core/src/clone.rt:16` |
| M3 | contract | `mark.total` | `app/src/main.rt:32` |
| M4 | contract | `mark.total` | `app/src/main.rt:39` |
| M5 | contract | `mark.total` | `app/src/main.rt:54` |
| M6 | contract | `mark.total` | `vec/src/lib.rt:26` |
| M7 | contract | `mark.total` | `vec/src/lib.rt:33` |
| M8 | contract | `mark.total` | `vec/src/lib.rt:40` |
| M9 | contract | `mark.total` | `vec/src/lib.rt:56` |
| M10 | contract | `mark.total` | `vec/src/lib.rt:68` |
| M11 | contract | `mark.total` | `vec/src/lib.rt:77` |
| M12 | contract | `library.unproved` | `@rattle/rattle/library/alloc/BUILD.bazel:11` |
| M13 | contract | `library.unproved` | `@rattle/rattle/library/core/BUILD.bazel:11` |
| D1 | contract | `definition` | `app/specs/Lib.antt:21` |
| D2 | contract | `definition` | `app/specs/Lib.antt:28` |
| D3 | contract | `definition` | `vec/specs/Elements.antt:12` |
| D4 | contract | `definition.logic` | `@rattle/antt/lib/native/src/List.antt:49` |
| D5 | contract | `definition` | `vec/specs/Elements.antt:15` |
| D6 | contract | `definition` | `vec/specs/Elements.antt:18` |
| D7 | contract | `definition` | `app/specs/Lib.antt:13` |
| D8 | contract | `definition` | `app/specs/Lib.antt:17` |
| D9 | contract | `definition` | `app/specs/Lib.antt:24` |
| D10 | contract | `definition` | `app/specs/Lib.antt:9` |
| S1 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S2 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S3 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S4 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S5 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S6 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S7 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S8 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S9 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S10 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S11 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S12 | status | `status.verdict` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S13 | status | `crate_status.library-verdict.part` | `library:alloc/bep.json`, sha256 `3245195495b4` |
| S14 | status | `status.library-verdict` |  |
| S15 | status | `crate_status.library-verdict.part` | `library:core/bep.json`, sha256 `5e311aa1be16` |
| S16 | status | `status.library-verdict` |  |
| S17 | status | `status.library-verdict` |  |
| S18 | status | `status.library-verdict` |  |
| S19 | status | `status.library-verdict` |  |
| S20 | status | `status.library-verdict` |  |
| S21 | status | `crate_status.success` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S22 | status | `crate_status.success` | `verdict/bep.json`, sha256 `ce24d348d2fd`, redacted copy |
| S23 | status | `outside.crate` |  |
| S24 | status | `outside.crate` |  |
| F1 | derived | `function.where` | `app/src/main.rt:25` |
| F2 | derived | `function.where` | `app/src/main.rt:32` |
| F3 | derived | `function.where` | `app/src/main.rt:39` |
| F4 | derived | `function.where` | `app/src/main.rt:54` |
| F5 | derived | `function.where` | `vec/src/lib.rt:26` |
| F6 | derived | `function.where` | `vec/src/lib.rt:33` |
| F7 | derived | `function.where` | `vec/src/lib.rt:40` |
| F8 | derived | `function.where` | `vec/src/lib.rt:56` |
| F9 | derived | `function.where` | `vec/src/lib.rt:68` |
| F10 | derived | `function.where` | `vec/src/lib.rt:77` |
| F11 | derived | `function.where` | `vec/src/lib.rt:91` |
| F12 | derived | `function.where` | `vec/src/lib.rt:112` |
| K1 | derived | `workspace.crate` | `app/BUILD.bazel` |
| K2 | derived | `workspace.crate` | `vec/BUILD.bazel` |
| R1 | derived | `call.ambiguous` | `app/src/main.rt:27` |
| R2 | derived | `claim.functional` |  |
| R3 | derived | `behavior.total` |  |
| R4 | derived | `io.confined` |  |
| R5 | derived | `call.resolved` | `app/src/main.rt:36` |
| R6 | derived | `claim.functional` |  |
| R7 | derived | `behavior.total` |  |
| R8 | derived | `io.confined` |  |
| R9 | derived | `call.resolved` | `app/src/main.rt:46` |
| R10 | derived | `call.resolved` | `app/src/main.rt:47` |
| R11 | derived | `call.resolved` | `app/src/main.rt:47` |
| R12 | derived | `claim.functional` |  |
| R13 | derived | `behavior.total` |  |
| R14 | derived | `io.confined` |  |
| R15 | derived | `call.resolved` | `app/src/main.rt:58` |
| R16 | derived | `call.resolved` | `app/src/main.rt:59` |
| R17 | derived | `call.resolved` | `app/src/main.rt:59` |
| R18 | derived | `call.resolved` | `app/src/main.rt:60` |
| R19 | derived | `call.resolved` | `app/src/main.rt:60` |
| R20 | derived | `call.ambiguous` | `app/src/main.rt:62` |
| R21 | derived | `call.resolved` | `app/src/main.rt:63` |
| R22 | derived | `call.resolved` | `app/src/main.rt:63` |
| R23 | derived | `call.ambiguous` | `app/src/main.rt:66` |
| R24 | derived | `call.ambiguous` | `app/src/main.rt:67` |
| R25 | derived | `call.ambiguous` | `app/src/main.rt:67` |
| R26 | derived | `call.resolved` | `app/src/main.rt:68` |
| R27 | derived | `call.ambiguous` | `app/src/main.rt:68` |
| R28 | derived | `claim.functional` |  |
| R29 | derived | `behavior.total` |  |
| R30 | derived | `io.confined` |  |
| R31 | derived | `call.resolved` | `vec/src/lib.rt:30` |
| R32 | derived | `claim.functional` |  |
| R33 | derived | `behavior.total` |  |
| R34 | derived | `io.confined` |  |
| R35 | derived | `claim.functional` |  |
| R36 | derived | `behavior.total` |  |
| R37 | derived | `io.confined` |  |
| R38 | derived | `call.resolved` | `vec/src/lib.rt:46` |
| R39 | derived | `call.resolved` | `vec/src/lib.rt:47` |
| R40 | derived | `call.resolved` | `vec/src/lib.rt:47` |
| R41 | derived | `call.ambiguous` | `vec/src/lib.rt:47` |
| R42 | derived | `call.resolved` | `vec/src/lib.rt:48` |
| R43 | derived | `call.resolved` | `vec/src/lib.rt:52` |
| R44 | derived | `call.resolved` | `vec/src/lib.rt:52` |
| R45 | derived | `call.ambiguous` | `vec/src/lib.rt:52` |
| R46 | derived | `claim.functional` |  |
| R47 | derived | `behavior.total` |  |
| R48 | derived | `io.confined` |  |
| R49 | derived | `call.other` | `vec/src/lib.rt:65` |
| R50 | derived | `call.resolved` | `vec/src/lib.rt:65` |
| R51 | derived | `call.resolved` | `vec/src/lib.rt:65` |
| R52 | derived | `call.ambiguous` | `vec/src/lib.rt:65` |
| R53 | derived | `claim.functional` |  |
| R54 | derived | `behavior.total` |  |
| R55 | derived | `io.confined` |  |
| R56 | derived | `call.resolved` | `vec/src/lib.rt:73` |
| R57 | derived | `call.ambiguous` | `vec/src/lib.rt:73` |
| R58 | derived | `claim.functional` |  |
| R59 | derived | `behavior.total` |  |
| R60 | derived | `io.confined` |  |
| R61 | derived | `call.resolved` | `vec/src/lib.rt:83` |
| R62 | derived | `call.ambiguous` | `vec/src/lib.rt:83` |
| R63 | derived | `claim.functional` |  |
| R64 | derived | `behavior.total` |  |
| R65 | derived | `io.confined` |  |
| R66 | derived | `call.resolved` | `vec/src/lib.rt:96` |
| R67 | derived | `call.resolved` | `vec/src/lib.rt:100` |
| R68 | derived | `call.resolved` | `vec/src/lib.rt:100` |
| R69 | derived | `call.resolved` | `vec/src/lib.rt:101` |
| R70 | derived | `call.ambiguous` | `vec/src/lib.rt:101` |
| R71 | derived | `call.ambiguous` | `vec/src/lib.rt:101` |
| R72 | derived | `claim.safe` |  |
| R73 | derived | `behavior.may-panic-may-not-end` |  |
| R74 | derived | `io.confined` |  |
| R75 | derived | `call.resolved` | `vec/src/lib.rt:120` |
| R76 | derived | `call.ambiguous` | `vec/src/lib.rt:120` |
| R77 | derived | `call.ambiguous` | `vec/src/lib.rt:120` |
| R78 | derived | `call.resolved` | `vec/src/lib.rt:123` |
| R79 | derived | `claim.safe` |  |
| R80 | derived | `behavior.may-panic-may-not-end` |  |
| R81 | derived | `io.confined` |  |
| R82 | derived | `workspace.size` |  |
| R83 | derived | `topdown.processes` |  |
| R84 | derived | `workspace.calls` |  |
| X1 | derived | `control.call` | `app/src/main.rt:27` |
| X2 | derived | `control.end` | `app/src/main.rt:27` |
| X3 | derived | `control.only_ends` | `app/src/main.rt:25` |
| X4 | derived | `control.call` | `app/src/main.rt:36` |
| X5 | derived | `control.end` | `app/src/main.rt:36` |
| X6 | derived | `control.only_ends` | `app/src/main.rt:32` |
| X7 | derived | `control.call` | `app/src/main.rt:46` |
| X8 | derived | `control.call` | `app/src/main.rt:47` |
| X9 | derived | `control.call` | `app/src/main.rt:47` |
| X10 | derived | `control.loop` | `app/src/main.rt:46` |
| X11 | derived | `control.end` | `app/src/main.rt:50` |
| X12 | derived | `control.only_ends` | `app/src/main.rt:39` |
| X13 | derived | `control.call` | `app/src/main.rt:58` |
| X14 | derived | `control.call` | `app/src/main.rt:59` |
| X15 | derived | `control.call` | `app/src/main.rt:59` |
| X16 | derived | `control.call` | `app/src/main.rt:60` |
| X17 | derived | `control.call` | `app/src/main.rt:60` |
| X18 | derived | `control.call` | `app/src/main.rt:62` |
| X19 | derived | `control.call` | `app/src/main.rt:63` |
| X20 | derived | `control.call` | `app/src/main.rt:63` |
| X21 | derived | `control.call` | `app/src/main.rt:66` |
| X22 | derived | `control.call` | `app/src/main.rt:67` |
| X23 | derived | `control.call` | `app/src/main.rt:67` |
| X24 | derived | `control.call` | `app/src/main.rt:68` |
| X25 | derived | `control.call` | `app/src/main.rt:68` |
| X26 | derived | `control.end` | `app/src/main.rt:68` |
| X27 | derived | `control.only_ends` | `app/src/main.rt:54` |
| X28 | derived | `control.call` | `vec/src/lib.rt:30` |
| X29 | derived | `control.end` | `vec/src/lib.rt:30` |
| X30 | derived | `control.only_ends` | `vec/src/lib.rt:26` |
| X31 | derived | `control.end` | `vec/src/lib.rt:37` |
| X32 | derived | `control.only_ends.no_call` | `vec/src/lib.rt:33` |
| X33 | derived | `control.call` | `vec/src/lib.rt:46` |
| X34 | derived | `control.call` | `vec/src/lib.rt:47` |
| X35 | derived | `control.call` | `vec/src/lib.rt:47` |
| X36 | derived | `control.call` | `vec/src/lib.rt:47` |
| X37 | derived | `control.call` | `vec/src/lib.rt:48` |
| X38 | derived | `control.call` | `vec/src/lib.rt:52` |
| X39 | derived | `control.call` | `vec/src/lib.rt:52` |
| X40 | derived | `control.call` | `vec/src/lib.rt:52` |
| X41 | derived | `control.end` | `vec/src/lib.rt:54` |
| X42 | derived | `control.only_ends` | `vec/src/lib.rt:40` |
| X43 | derived | `control.call` | `vec/src/lib.rt:65` |
| X44 | derived | `control.call` | `vec/src/lib.rt:65` |
| X45 | derived | `control.call` | `vec/src/lib.rt:65` |
| X46 | derived | `control.end` | `vec/src/lib.rt:62` |
| X47 | derived | `control.end` | `vec/src/lib.rt:65` |
| X48 | derived | `control.only_ends` | `vec/src/lib.rt:56` |
| X49 | derived | `control.call` | `vec/src/lib.rt:73` |
| X50 | derived | `control.call` | `vec/src/lib.rt:73` |
| X51 | derived | `control.end` | `vec/src/lib.rt:73` |
| X52 | derived | `control.only_ends` | `vec/src/lib.rt:68` |
| X53 | derived | `control.call` | `vec/src/lib.rt:83` |
| X54 | derived | `control.call` | `vec/src/lib.rt:83` |
| X55 | derived | `control.end` | `vec/src/lib.rt:83` |
| X56 | derived | `control.only_ends` | `vec/src/lib.rt:77` |
| X57 | derived | `control.call` | `vec/src/lib.rt:96` |
| X58 | derived | `control.call` | `vec/src/lib.rt:100` |
| X59 | derived | `control.call` | `vec/src/lib.rt:100` |
| X60 | derived | `control.call` | `vec/src/lib.rt:101` |
| X61 | derived | `control.call` | `vec/src/lib.rt:101` |
| X62 | derived | `control.call` | `vec/src/lib.rt:101` |
| X63 | derived | `control.loop` | `vec/src/lib.rt:99` |
| X64 | derived | `control.end` | `vec/src/lib.rt:104` |
| X65 | derived | `control.only_ends` | `vec/src/lib.rt:91` |
| X66 | derived | `control.call` | `vec/src/lib.rt:120` |
| X67 | derived | `control.call` | `vec/src/lib.rt:120` |
| X68 | derived | `control.call` | `vec/src/lib.rt:120` |
| X69 | derived | `control.call` | `vec/src/lib.rt:123` |
| X70 | derived | `control.loop` | `vec/src/lib.rt:119` |
| X71 | derived | `control.end` | `vec/src/lib.rt:124` |
| X72 | derived | `control.only_ends` | `vec/src/lib.rt:112` |
| V1 | derived | `flow.parameter` | `app/src/main.rt:32` |
| V2 | derived | `flow.other` | `app/src/main.rt:44` |
| V3 | derived | `flow.literal` | `app/src/main.rt:45` |
| V4 | derived | `flow.assign` | `app/src/main.rt:47` |
| V5 | derived | `flow.assign` | `app/src/main.rt:48` |
| V6 | derived | `flow.result` | `app/src/main.rt:58` |
| V7 | derived | `flow.result` | `app/src/main.rt:62` |
| V8 | derived | `flow.result` | `app/src/main.rt:66` |
| V9 | derived | `flow.assign` | `app/src/main.rt:67` |
| V10 | derived | `flow.parameter` | `vec/src/lib.rt:40` |
| V11 | derived | `flow.other` | `vec/src/lib.rt:45` |
| V12 | derived | `flow.result` | `vec/src/lib.rt:46` |
| V13 | derived | `flow.assign` | `vec/src/lib.rt:49` |
| V14 | derived | `flow.assign` | `vec/src/lib.rt:50` |
| V15 | derived | `flow.assign` | `vec/src/lib.rt:53` |
| V16 | derived | `flow.assign` | `vec/src/lib.rt:64` |
| V17 | derived | `flow.parameter` | `vec/src/lib.rt:68` |
| V18 | derived | `flow.parameter` | `vec/src/lib.rt:77` |
| V19 | derived | `flow.other` | `vec/src/lib.rt:95` |
| V20 | derived | `flow.result` | `vec/src/lib.rt:96` |
| V21 | derived | `flow.literal` | `vec/src/lib.rt:98` |
| V22 | derived | `flow.result` | `vec/src/lib.rt:100` |
| V23 | derived | `flow.assign` | `vec/src/lib.rt:102` |
| V24 | derived | `flow.other` | `vec/src/lib.rt:116` |
| V25 | derived | `flow.other` | `vec/src/lib.rt:116` |
| V26 | derived | `flow.other` | `vec/src/lib.rt:116` |
| V27 | derived | `flow.literal` | `vec/src/lib.rt:118` |
| V28 | derived | `flow.assign` | `vec/src/lib.rt:121` |
| G1 | derived | `rule` | `rad2v/pack.py` |
| G2 | derived | `rule` | `@rattle/rattle/bazel/rules.bzl` |
| G3 | derived | `rule` | `rad2v/ingest.py` |
| G4 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G5 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G6 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G7 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G8 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G9 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G10 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G11 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G12 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| Q1 | toolchain | `toolchain.quote` | `@rattle/README.md:6` |
| Q2 | toolchain | `toolchain.quote` | `@rattle/README.md:72` |
| Q3 | toolchain | `toolchain.quote` | `@rattle/README.md:74` |
| Q4 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:21` |
| Q5 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:22` |
| Q6 | toolchain | `toolchain.quote` | `@rattle/rattle/docs/THREAT_MODEL.md:15` |
